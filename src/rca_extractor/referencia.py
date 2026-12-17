"""Recall parcial contra la estructura que la propia RCA trae.

Las RCA del SEIA ordenan las obligaciones en fichas numeradas que escribe
la autoridad, no el modelo:

- Considerando 6: una ficha por permiso ambiental sectorial (PAS).
- Considerando 7: una ficha por norma aplicable ("Norma", "Forma de
  cumplimiento", "Forma de control y seguimiento").
- Considerando 8: condiciones o exigencias de la Comisión de Evaluación.
- Considerando 9: compromisos ambientales voluntarios (CAV).
- Considerando 10: medidas del plan de contingencias, una por riesgo.

Cada ficha es una *unidad de referencia*. Una unidad queda cubierta si al
menos un compromiso extraído tiene su cita textual dentro del texto de esa
ficha (similitud parcial ≥ `UMBRAL_CITA`, el mismo umbral de la
verificación de citas). El corte se hace con expresiones regulares fijas,
sin intervención del modelo, así la referencia es reproducible.

Qué mide y qué no:
- Mide recall a nivel de ficha: si el extractor dejó una ficha completa sin
  ningún compromiso. No mide si dentro de una ficha faltan obligaciones.
- No mide precisión ni la exactitud de frecuencia o responsable.
- No cubre los considerandos 4 y 5 ni las obligaciones genéricas de los
  considerandos 12 a 18.
"""

from __future__ import annotations

import csv
import re
from dataclasses import asdict, dataclass
from pathlib import Path

from rapidfuzz import fuzz

from .pdf_text import Pagina
from .schema import ResultadoRCA
from .verificacion import UMBRAL_CITA, UMBRAL_DUPLICADO, normalizar

# Inicio de cada considerando ("6. Que", "6°. Que", "9º. Que", "10° Que"…).
RE_CONSIDERANDO = re.compile(r"^(?P<n>[5-9]|1[0-4])\s*[°º]?\s*\.?\s+Que\b", re.M)

# El tema de cada considerando se reconoce por su primera frase y no por su
# número, porque cambia entre EIA y DIA (en una DIA los compromisos
# voluntarios pueden ser el considerando 8 y las contingencias el 9).
TEMAS = {
    "pas": re.compile(r"permisos ambientales sectoriales", re.I),
    "normativa": re.compile(r"normativa", re.I),
    "condiciones": re.compile(r"condiciones o exigencias", re.I),
    "cav": re.compile(r"compromisos?\s+(ambientales\s+)?voluntarios|propuso los siguientes compromisos", re.I),
    "contingencias": re.compile(r"contingencia", re.I),
}
LARGO_ENCABEZADO = 300  # caracteres de la primera frase en que se busca el tema

# Inicio de cada ficha según el tema. Para cada tema se prueban los patrones
# en orden y se usa el primero que encuentra fichas: así conviven las
# plantillas de las RCA del repositorio.
RE_FICHA = {
    "pas": [re.compile(r"^(PAS \d{3}\.|\d+\.\d+(\.\d+)?\.?\s+Permiso\s+(para|de)\b)", re.M)],
    "normativa": [re.compile(r"^Norma(:|\s)", re.M)],
    "condiciones": [re.compile(r"^(\d+\.\d+\.\s+\S|Tabla \d+\.\d+\.)", re.M)],
    "cav": [re.compile(r"^(CAV \d+\.|\d+\.\d+\.\s+(Compromiso|CAV)\b)", re.M)],
    "contingencias": [
        re.compile(r"^(\d+\.\d+\.\d+\.\s+)?Riesgo o contingencia\b", re.M),
        re.compile(r"^\d+\.\d+\.\s+\S", re.M),
    ],
}
NOMBRE = {
    "pas": "Permisos ambientales sectoriales",
    "normativa": "Normativa aplicable",
    "condiciones": "Condiciones o exigencias",
    "cav": "Compromisos ambientales voluntarios",
    "contingencias": "Plan de contingencias",
}
RE_CONTROL_NO_APLICA = re.compile(r"Forma de control y seguimiento\s*No aplica", re.I)
RE_FORMA_CUMPLIMIENTO = re.compile(r"Forma de cumplimiento(.*?)(Indicador que acredit|$)", re.S)
LARGO_CITA_REFERENCIA = 160


@dataclass
class Unidad:
    id_ref: str
    considerando: int
    seccion: str
    titulo: str
    pagina_inicio: int
    pagina_fin: int
    control_no_aplica: bool
    cita_referencia: str
    inicio: int  # posición en el texto completo (no se exporta al CSV)
    fin: int
    forma_cumplimiento: str = ""  # texto de ese campo de la ficha (uso interno)
    cubierta: bool = False
    compromisos: str = ""
    mejor_similitud: float = 0.0
    misma_obligacion_que: str = ""


def _texto_con_offsets(paginas: list[Pagina]) -> tuple[str, list[tuple[int, int]]]:
    partes, offsets, pos = [], [], 0
    for p in paginas:
        offsets.append((pos, p.numero))
        partes.append(p.texto)
        pos += len(p.texto) + 1
    return "\n".join(partes), offsets


def _pagina_de(pos: int, offsets: list[tuple[int, int]]) -> int:
    pagina = offsets[0][1]
    for inicio, numero in offsets:
        if inicio > pos:
            break
        pagina = numero
    return pagina


def _numero(texto: str) -> str | None:
    m = re.match(r"(\d+(?:\.\d+)+)", texto)
    return m.group(1).rstrip(".") if m else None


def _forma_cumplimiento(cuerpo: str) -> str:
    m = RE_FORMA_CUMPLIMIENTO.search(cuerpo)
    return re.sub(r"\s+", " ", m.group(1)).strip() if m else ""


def segmentar(paginas: list[Pagina]) -> tuple[list[Unidad], str]:
    """Corta en fichas los considerandos de PAS, normativa, condiciones, CAV y contingencias, en el orden del documento.
    Devuelve las fichas y el texto completo sobre el que se definieron."""
    texto, offsets = _texto_con_offsets(paginas)
    marcas = [(m.start(), int(m.group("n"))) for m in RE_CONSIDERANDO.finditer(texto)]
    # Primera aparición de cada número, en orden creciente de número y posición.
    limites: list[tuple[int, int]] = []
    for pos, n in marcas:
        if not limites or (n > limites[-1][1] and pos > limites[-1][0]):
            limites.append((pos, n))
    tramos: list[tuple[int, int, int, str]] = []  # (inicio, fin, número, tema)
    for k, (ini, n) in enumerate(limites):
        fin = limites[k + 1][0] if k + 1 < len(limites) else len(texto)
        encabezado = texto[ini:min(fin, ini + LARGO_ENCABEZADO)]
        tema = next((t for t, rx in TEMAS.items() if rx.search(encabezado)), None)
        if tema and all(t != tema for *_, t in tramos):
            tramos.append((ini, fin, n, tema))
    if not any(t == "normativa" for *_, t in tramos):
        raise ValueError("No se encontró el considerando de normativa aplicable; la RCA no sigue la plantilla esperada.")

    unidades: list[Unidad] = []
    for ini, fin, n, tema in tramos:
        bloque = texto[ini:fin]
        starts: list[int] = []
        for rx in RE_FICHA[tema]:
            starts = [m.start() for m in rx.finditer(bloque)]
            if starts:
                break
        # Encabezados repetidos en líneas consecutivas (p. ej. "6.1.1 …" dos veces) cuentan una vez.
        # Mismo número de ficha repetido ("6.1.3" y luego "6.1.3.") también.
        filtrados: list[int] = []
        for s in starts:
            if filtrados:
                previo = bloque[filtrados[-1]:s]
                mismo_num = _numero(previo) is not None and _numero(previo) == _numero(bloque[s:s + 20])
                if previo.count("\n") <= 3 or mismo_num:
                    continue
            filtrados.append(s)
        for k, s in enumerate(filtrados):
            e = filtrados[k + 1] if k + 1 < len(filtrados) else len(bloque)
            cuerpo = bloque[s:e]
            titulo = re.sub(r"\s+", " ", cuerpo.split("\n", 1)[0]).strip()
            cita = re.sub(r"\s+", " ", cuerpo).strip()[:LARGO_CITA_REFERENCIA]
            unidades.append(
                Unidad(
                    id_ref=f"C{n}-{k + 1:02d}",
                    considerando=n,
                    seccion=NOMBRE[tema],
                    titulo=titulo[:120],
                    pagina_inicio=_pagina_de(ini + s, offsets),
                    pagina_fin=_pagina_de(ini + e - 1, offsets),
                    control_no_aplica=bool(RE_CONTROL_NO_APLICA.search(re.sub(r"\s+", " ", cuerpo))),
                    cita_referencia=cita,
                    inicio=ini + s,
                    fin=ini + e,
                    forma_cumplimiento=_forma_cumplimiento(cuerpo),
                )
            )
    return unidades, texto


def cubrir(unidades: list[Unidad], auto: ResultadoRCA, texto: str) -> list[Unidad]:
    """Marca como cubierta cada unidad que contiene la cita de algún compromiso."""
    norm = [normalizar(texto[u.inicio:u.fin]) for u in unidades]
    for c in auto.compromisos:
        cita = normalizar(c.cita_textual)
        if not cita:
            continue
        # Si la misma frase aparece en dos fichas (pasa con textos repetidos
        # entre riesgos), gana la ficha que contiene la página citada.
        mejor_clave, mejor, idx = None, 0.0, None
        for i, u in enumerate(unidades):
            if u.pagina_fin < c.pagina_inicio - 1 or u.pagina_inicio > c.pagina_fin + 1:
                continue
            s = 100.0 if cita in norm[i] else float(fuzz.partial_ratio(cita, norm[i]))
            contiene = u.pagina_inicio <= c.pagina_inicio <= u.pagina_fin
            distancia = abs(u.pagina_inicio - c.pagina_inicio)
            clave = (round(s, 1), contiene, -distancia)
            if mejor_clave is None or clave > mejor_clave:
                mejor_clave, mejor, idx = clave, s, i
        if idx is not None and mejor >= UMBRAL_CITA:
            u = unidades[idx]
            u.cubierta = True
            u.compromisos = ",".join(filter(None, [u.compromisos, c.id]))
            u.mejor_similitud = max(u.mejor_similitud, round(mejor, 1))
    return unidades


def marcar_misma_obligacion(unidades: list[Unidad]) -> list[Unidad]:
    """Para cada ficha no cubierta, busca una ficha
    cubierta cuya "Forma de cumplimiento" sea prácticamente el mismo texto
    (similitud ≥ `UMBRAL_DUPLICADO`). Pasa cuando la RCA repite la misma
    medida bajo varias normas (p. ej. revisión técnica para D.S. 54 y D.S. 4):
    el extractor la anota una vez, como pide `docs/modelo.md`."""
    cubiertas = [u for u in unidades if u.cubierta and u.forma_cumplimiento]
    for u in unidades:
        if u.cubierta or not u.forma_cumplimiento:
            continue
        a = normalizar(u.forma_cumplimiento)
        mejor, cual = 0.0, None
        for v in cubiertas:
            sim = float(fuzz.token_set_ratio(a, normalizar(v.forma_cumplimiento)))
            if sim > mejor:
                mejor, cual = sim, v
        if cual is not None and mejor >= UMBRAL_DUPLICADO:
            u.misma_obligacion_que = cual.id_ref
    return unidades


@dataclass
class ResumenRecall:
    archivo: str
    n_unidades: int
    n_cubiertas: int
    recall: float
    n_unidades_con_control: int
    n_cubiertas_con_control: int
    recall_con_control: float
    n_misma_obligacion: int
    recall_ajustado: float
    por_considerando: dict[str, tuple[int, int]]
    no_cubiertas: list[str]


def resumir(unidades: list[Unidad], archivo: str) -> ResumenRecall:
    def r(a: int, b: int) -> float:
        return round(a / b, 3) if b else 0.0

    con = [u for u in unidades if not u.control_no_aplica]
    por = {}
    for nombre in NOMBRE.values():
        us = [u for u in unidades if u.seccion == nombre]
        if us:
            por[nombre] = (sum(u.cubierta for u in us), len(us))
    cub = sum(u.cubierta for u in unidades)
    cub_con = sum(u.cubierta for u in con)
    misma = sum(1 for u in con if not u.cubierta and u.misma_obligacion_que)
    return ResumenRecall(
        archivo=archivo,
        n_unidades=len(unidades),
        n_cubiertas=cub,
        recall=r(cub, len(unidades)),
        n_unidades_con_control=len(con),
        n_cubiertas_con_control=cub_con,
        recall_con_control=r(cub_con, len(con)),
        n_misma_obligacion=misma,
        recall_ajustado=r(cub_con + misma, len(con)),
        por_considerando=por,
        no_cubiertas=[u.id_ref for u in unidades if not u.cubierta],
    )


COLUMNAS_CSV = [
    "id_ref", "considerando", "seccion", "titulo", "pagina_inicio", "pagina_fin",
    "control_no_aplica", "cita_referencia", "cubierta", "compromisos", "mejor_similitud",
    "misma_obligacion_que",
]


def guardar_csv(unidades: list[Unidad], destino: Path) -> Path:
    destino.parent.mkdir(parents=True, exist_ok=True)
    with open(destino, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=COLUMNAS_CSV)
        w.writeheader()
        for u in unidades:
            d = asdict(u)
            w.writerow({k: d[k] for k in COLUMNAS_CSV})
    return destino


def reporte_markdown(resumenes: list[ResumenRecall], unidades: dict[str, list[Unidad]] | None = None) -> str:
    pct = lambda x: f"{100 * x:.1f} %"  # noqa: E731
    out = [
        "# Recall parcial contra las fichas de la propia RCA",
        "",
        "Generado con `python -m rca_extractor referencia`. Método y límites en "
        "`src/rca_extractor/referencia.py`: cada ficha numerada de los considerandos 6 a 10 "
        "(PAS, normas, condiciones, compromisos voluntarios, contingencias) es una unidad de referencia "
        "escrita por la autoridad, cortada con expresiones regulares fijas. Una ficha queda cubierta si "
        f"contiene la cita textual de al menos un compromiso extraído (similitud ≥ {UMBRAL_CITA:.0f}). "
        "Mide si el extractor dejó fichas completas sin ningún compromiso; no mide precisión ni "
        "omisiones dentro de una ficha cubierta.",
        "",
        "| RCA | Fichas | Cubiertas | Recall bruto | Sin fichas \"control: No aplica\" "
        "| + misma obligación ya extraída en otra ficha |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for s in resumenes:
        out.append(
            f"| {s.archivo} | {s.n_unidades} | {s.n_cubiertas} | {pct(s.recall)} | "
            f"{pct(s.recall_con_control)} ({s.n_cubiertas_con_control}/{s.n_unidades_con_control}) | "
            f"{pct(s.recall_ajustado)} ({s.n_cubiertas_con_control + s.n_misma_obligacion}"
            f"/{s.n_unidades_con_control}) |"
        )
    out += ["", "| Considerando | " + " | ".join(s.archivo for s in resumenes) + " |",
            "| --- |" + " --- |" * len(resumenes)]
    claves = [n for n in NOMBRE.values() if any(n in s.por_considerando for s in resumenes)]
    for clave in claves:
        celdas = [
            f"{s.por_considerando[clave][0]}/{s.por_considerando[clave][1]}" if clave in s.por_considerando else "—"
            for s in resumenes
        ]
        out.append(f"| {clave} | " + " | ".join(celdas) + " |")
    for archivo, us in (unidades or {}).items():
        faltan = [u for u in us if not u.cubierta]
        if not faltan:
            continue
        out += ["", f"## Fichas sin compromiso · {archivo}", "", "| Ficha | Pág. | Título | Situación |",
                "| --- | --- | --- | --- |"]
        for u in faltan:
            if u.control_no_aplica:
                sit = "Forma de control: No aplica"
            elif u.misma_obligacion_que:
                sit = f"Misma forma de cumplimiento que {u.misma_obligacion_que} (cubierta)"
            else:
                sit = "**Sin cubrir**"
            out.append(f"| {u.id_ref} | {u.pagina_inicio} | {u.titulo[:80].replace('|', '/')} | {sit} |")
    return "\n".join(out) + "\n"
