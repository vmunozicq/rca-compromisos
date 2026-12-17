"""Medición de precisión contra una extracción manual (gold standard).

Flujo:
1. `crear_plantilla()` genera un Excel vacío donde una persona lista, leyendo
   la RCA, cada compromiso con su página, frecuencia, responsable y medio de
   verificación. Esa persona NO mira la salida del modelo antes de terminar.
2. `emparejar()` cruza la lista manual con la extracción automática
   (misma página ±1 y similitud de texto).
3. Los compromisos automáticos sin pareja pueden ser errores del modelo o
   compromisos que la persona pasó por alto. `exportar_revision()` los deja
   en una hoja para que la persona los juzgue; esa decisión entra al cálculo
   de precisión. Así la precisión no se castiga por omisiones del humano.

Métricas:
- Recall (cobertura) = compromisos manuales encontrados / total manual.
- Precisión = automáticos correctos / total automático, donde "correcto" es
  emparejado con uno manual o marcado como válido en la revisión.
- F1 = media armónica.
- Exactitud por campo (página, frecuencia, responsable, medio de verificación)
  sobre los pares emparejados.
"""

from __future__ import annotations

import json
import random
from dataclasses import asdict, dataclass, field
from pathlib import Path

import pandas as pd
from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.worksheet.datavalidation import DataValidation
from rapidfuzz import fuzz

from .schema import ResultadoRCA
from .verificacion import normalizar

COLUMNAS_MANUAL = [
    ("id_manual", 10, "M001, M002…"),
    ("pagina", 8, "Página del PDF (como la muestra el visor)"),
    ("compromiso", 60, "Qué debe hacer el titular, con tus palabras"),
    ("frecuencia", 22, "Tal como la dice la RCA; vacío si no la dice"),
    ("responsable", 20, "Tal como lo dice la RCA; vacío si no lo dice"),
    ("medio_verificacion", 34, "Tal como lo dice la RCA; vacío si no lo dice"),
    ("notas", 30, "Dudas o ambigüedades"),
]
UMBRAL_PAREJA = 55.0
UMBRAL_CAMPO = 70.0
VEREDICTOS = ["válido (omitido en manual)", "falso positivo", "duplicado", "dudoso"]


# ---------------------------------------------------------------- muestra de páginas
def sortear_paginas(
    desde: int, hasta: int, n: int, semilla: int, excluir: list[int] | None = None
) -> list[int]:
    """Muestra aleatoria simple, sin reemplazo y reproducible, de páginas del
    tramo [desde, hasta]. Se sortea sobre el tramo de la RCA donde están las
    obligaciones (no sobre las páginas que extrajo el modelo), para no sesgar
    el recall a favor del modelo. `excluir` deja fuera páginas de una muestra
    anterior, para validar una versión nueva en páginas que no se usaron al
    diseñarla."""
    if not 1 <= desde <= hasta:
        raise ValueError("Tramo de páginas inválido")
    fuera = set(excluir or [])
    universo = [p for p in range(desde, hasta + 1) if p not in fuera]
    return sorted(random.Random(semilla).sample(universo, min(n, len(universo))))


def leer_muestra(path: Path) -> list[int]:
    """Páginas sorteadas guardadas en la plantilla; lista vacía si es RCA completa."""
    wb = load_workbook(path, read_only=True)
    if "Muestra" not in wb.sheetnames:
        return []
    return [int(r[0]) for r in wb["Muestra"].iter_rows(min_row=2, values_only=True) if r and r[0] is not None]


# ---------------------------------------------------------------- plantilla
def crear_plantilla(
    destino: Path,
    archivo_rca: str = "",
    paginas: int | None = None,
    muestra: list[int] | None = None,
    tramo: tuple[int, int] | None = None,
    semilla: int | None = None,
) -> Path:
    wb = Workbook()
    ins = wb.active
    ins.title = "Instrucciones"
    lectura = (
        "1. Lee la RCA completa ANTES de mirar la matriz generada por el modelo (evita sesgo)."
        if not muestra else
        f"1. Lee SOLO estas {len(muestra)} páginas, completas: {', '.join(map(str, muestra))}. "
        "No mires la matriz del modelo antes de terminar."
    )
    lineas = [
        "Plantilla de extracción manual de compromisos (gold standard)",
        "",
        f"RCA: {archivo_rca or '(nombre del PDF)'}" + (f" · {paginas} páginas" if paginas else ""),
        "",
        lectura,
        "2. En la hoja 'Manual', una fila por obligación verificable del titular: medidas de",
        "   mitigación/reparación/compensación, planes de seguimiento, condiciones, compromisos",
        "   voluntarios, PAS con exigencias concretas y obligaciones de informar.",
        "3. Si una medida tiene acciones con frecuencias distintas, sepáralas en filas.",
        "4. Si un compromiso aparece en el texto y en una tabla resumen, anótalo una vez.",
        "5. 'pagina' = número de página del PDF (el del visor), no el impreso en el documento.",
        "6. Frecuencia, responsable y medio de verificación: copia lo que dice la RCA.",
        "   Si no lo dice, deja la celda vacía (no supongas 'el titular').",
        "7. Anota el tiempo total que te tomó en la celda B20 (minutos).",
        "",
        "Después: python -m rca_extractor evaluar --manual <este archivo> --auto <json>",
    ]
    if muestra:
        lineas += [
            "",
            f"Muestra: {len(muestra)} páginas sorteadas al azar entre la {tramo[0]} y la {tramo[1]} "
            f"(semilla {semilla}), el tramo de la RCA con obligaciones.",
            "Anota solo compromisos que estén en esas páginas. Si uno empieza en una página sorteada",
            "y sigue en la siguiente, anótalo con la página sorteada.",
        ]
    for i, t in enumerate(lineas, start=1):
        ins.cell(row=i, column=1, value=t)
    ins["A1"].font = Font(bold=True, size=13)
    ins["A20"], ins["A20"].font = "Minutos invertidos:", Font(bold=True)
    ins.column_dimensions["A"].width = 95

    ws = wb.create_sheet("Manual")
    for j, (col, ancho, ayuda) in enumerate(COLUMNAS_MANUAL, start=1):
        c = ws.cell(row=1, column=j, value=col)
        c.font = Font(bold=True, color="FFFFFF")
        c.fill = PatternFill("solid", fgColor="375623")
        h = ws.cell(row=2, column=j, value=ayuda)
        h.font = Font(italic=True, color="7F7F7F")
        h.alignment = Alignment(wrap_text=True)
        ws.column_dimensions[c.column_letter].width = ancho
    for i in range(3, 203):
        ws.cell(row=i, column=1, value=f"M{i - 2:03d}")
    if muestra:
        dv = DataValidation(type="list", formula1='"' + ",".join(map(str, muestra)) + '"', allow_blank=True)
    else:
        dv = DataValidation(type="whole", operator="greaterThan", formula1="0", allow_blank=True)
    dv.add("B3:B202")
    ws.add_data_validation(dv)
    ws.freeze_panes = "A3"
    if muestra:
        hm = wb.create_sheet("Muestra")
        hm["A1"] = "pagina"
        hm["A1"].font = Font(bold=True)
        for i, p in enumerate(muestra, start=2):
            hm.cell(row=i, column=1, value=p)
    destino.parent.mkdir(parents=True, exist_ok=True)
    wb.save(destino)
    return destino


def leer_manual(path: Path, muestra: list[int] | None = None) -> pd.DataFrame:
    df = pd.read_excel(path, sheet_name="Manual", skiprows=[1], dtype=str)
    df = df[df["compromiso"].notna() & (df["compromiso"].str.strip() != "")].copy()
    df["pagina"] = pd.to_numeric(df["pagina"], errors="coerce")
    if df["pagina"].isna().any():
        faltan = df.loc[df["pagina"].isna(), "id_manual"].tolist()
        raise ValueError(f"Filas manuales sin página válida: {faltan}")
    df["pagina"] = df["pagina"].astype(int)
    if muestra:
        fuera = df.loc[~df["pagina"].isin(muestra), "id_manual"].tolist()
        if fuera:
            raise ValueError(f"Filas manuales fuera de las páginas sorteadas: {fuera}")
    for c in ("frecuencia", "responsable", "medio_verificacion"):
        df[c] = df[c].where(df[c].notna(), None)
    return df.reset_index(drop=True)


# ---------------------------------------------------------------- emparejamiento
def _texto_auto(c) -> str:
    return f"{c.titulo}. {c.descripcion}. {c.cita_textual}"


def _sim(a: str, b: str) -> float:
    return float(fuzz.token_set_ratio(normalizar(a), normalizar(b)))


def emparejar(manual: pd.DataFrame, auto: ResultadoRCA, margen_pag: int = 1) -> list[tuple[int, int, float]]:
    """Emparejamiento voraz 1 a 1 por similitud, restringido a páginas
    cercanas. Devuelve (índice_manual, índice_auto, similitud)."""
    candidatos = []
    for i, m in manual.iterrows():
        for j, c in enumerate(auto.compromisos):
            if c.pagina_inicio - margen_pag <= m["pagina"] <= c.pagina_fin + margen_pag:
                s = _sim(m["compromiso"], _texto_auto(c))
                if s >= UMBRAL_PAREJA:
                    candidatos.append((s, i, j))
    usados_m, usados_a, pares = set(), set(), []
    for s, i, j in sorted(candidatos, reverse=True):
        if i not in usados_m and j not in usados_a:
            usados_m.add(i)
            usados_a.add(j)
            pares.append((i, j, round(s, 1)))
    return sorted(pares)


def campo_coincide(manual: str | None, auto: str | None) -> bool:
    vacio_m = manual is None or str(manual).strip() in ("", "nan")
    vacio_a = auto is None or str(auto).strip() in ("", "—")
    if vacio_m and vacio_a:
        return True
    if vacio_m != vacio_a:
        return False
    return max(fuzz.token_set_ratio(normalizar(manual), normalizar(auto)),
               fuzz.partial_ratio(normalizar(manual), normalizar(auto))) >= UMBRAL_CAMPO


# ---------------------------------------------------------------- revisión de no emparejados
def en_muestra(c, muestra: list[int] | None) -> bool:
    """Sin muestra, todo compromiso cuenta. Con muestra, solo los que tocan
    alguna página sorteada."""
    return not muestra or any(c.pagina_inicio <= p <= c.pagina_fin for p in muestra)


def exportar_revision(
    manual: pd.DataFrame, auto: ResultadoRCA, pares, destino: Path, muestra: list[int] | None = None
) -> Path:
    """Hoja para que la persona juzgue los automáticos sin pareja (con
    muestra, solo los de las páginas sorteadas: fuera de ellas no hay lista
    manual contra la que compararlos)."""
    emparejados = {j for _, j, _ in pares}
    filas = [c for j, c in enumerate(auto.compromisos) if j not in emparejados and en_muestra(c, muestra)]
    wb = Workbook()
    ws = wb.active
    ws.title = "Revision"
    enc = ["id", "pagina", "titulo", "descripcion", "cita_textual", "veredicto"]
    for k, h in enumerate(enc, start=1):
        ws.cell(row=1, column=k, value=h).font = Font(bold=True)
    for i, c in enumerate(filas, start=2):
        for k, v in enumerate([c.id, c.pagina_inicio, c.titulo, c.descripcion, c.cita_textual], start=1):
            ws.cell(row=i, column=k, value=v).alignment = Alignment(wrap_text=True, vertical="top")
    dv = DataValidation(type="list", formula1='"' + ",".join(VEREDICTOS) + '"', allow_blank=True)
    dv.add(f"F2:F{max(len(filas) + 1, 2)}")
    ws.add_data_validation(dv)
    for col, ancho in zip("ABCDEF", (7, 7, 30, 60, 60, 26), strict=False):
        ws.column_dimensions[col].width = ancho
    destino.parent.mkdir(parents=True, exist_ok=True)
    wb.save(destino)
    return destino


def leer_revision(path: Path | None) -> dict[str, str]:
    if path is None or not Path(path).exists():
        return {}
    ws = load_workbook(path, read_only=True)["Revision"]
    return {
        str(r[0]): str(r[5]).strip()
        for r in ws.iter_rows(min_row=2, values_only=True)
        if r[0] and r[5]
    }


# ---------------------------------------------------------------- métricas
@dataclass
class Metricas:
    n_manual: int
    n_auto: int
    n_emparejados: int
    n_validos_extra: int
    n_sin_revisar: int
    recall: float
    precision: float
    precision_estricta: float
    f1: float
    exactitud_campos: dict[str, float] = field(default_factory=dict)
    citas_verificadas: float = 0.0
    no_encontrados: list[str] = field(default_factory=list)
    paginas_muestra: list[int] = field(default_factory=list)


def calcular_metricas(
    manual: pd.DataFrame, auto: ResultadoRCA, pares, revision: dict[str, str], muestra: list[int] | None = None
) -> Metricas:
    """Con `muestra`, recall y precisión se estiman sobre esas páginas: la
    lista manual cubre solo esas, y los automáticos que cuentan son los que
    tocan una página sorteada o quedaron emparejados (la pareja admite ±1
    página). Los automáticos fuera de la muestra no se juzgan."""
    emparejados = {auto.compromisos[j].id for _, j, _ in pares}
    considerados = [c for c in auto.compromisos if c.id in emparejados or en_muestra(c, muestra)]
    n_m, n_a, n_p = len(manual), len(considerados), len(pares)
    extra = [c.id for c in considerados if c.id not in emparejados]
    validos_extra = sum(1 for i in extra if revision.get(i, "").startswith("válido"))
    sin_revisar = sum(1 for i in extra if i not in revision)

    recall = n_p / n_m if n_m else 0.0
    precision_estricta = n_p / n_a if n_a else 0.0
    precision = (n_p + validos_extra) / n_a if n_a else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0

    aciertos = {"pagina": 0, "frecuencia": 0, "responsable": 0, "medio_verificacion": 0}
    for i, j, _ in pares:
        m, c = manual.loc[i], auto.compromisos[j]
        aciertos["pagina"] += int(c.pagina_inicio <= m["pagina"] <= c.pagina_fin)
        for campo in ("frecuencia", "responsable", "medio_verificacion"):
            aciertos[campo] += int(campo_coincide(m[campo], getattr(c, campo)))
    exact = {k: round(v / n_p, 3) if n_p else 0.0 for k, v in aciertos.items()}

    usados_m = {i for i, _, _ in pares}
    no_encontrados = manual.loc[[i for i in manual.index if i not in usados_m], "id_manual"].tolist()
    citas = sum(c.cita_verificada for c in auto.compromisos) / len(auto.compromisos) if auto.compromisos else 0.0
    return Metricas(
        n_manual=n_m, n_auto=n_a, n_emparejados=n_p, n_validos_extra=validos_extra,
        n_sin_revisar=sin_revisar, recall=round(recall, 3), precision=round(precision, 3),
        precision_estricta=round(precision_estricta, 3), f1=round(f1, 3),
        exactitud_campos=exact, citas_verificadas=round(citas, 3), no_encontrados=no_encontrados,
        paginas_muestra=list(muestra or []),
    )


def reporte_markdown(m: Metricas, auto: ResultadoRCA) -> str:
    pct = lambda x: f"{100 * x:.1f} %"  # noqa: E731
    filas = [
        ("Compromisos en extracción manual", m.n_manual),
        ("Compromisos extraídos por el modelo" + (" (en la muestra)" if m.paginas_muestra else ""), m.n_auto),
        ("Pares emparejados", m.n_emparejados),
        ("Extra del modelo validados en revisión", m.n_validos_extra),
        ("Extra sin revisar", m.n_sin_revisar),
        ("Recall (cobertura)", pct(m.recall)),
        ("Precisión", pct(m.precision)),
        ("Precisión estricta (sin revisión)", pct(m.precision_estricta)),
        ("F1", pct(m.f1)),
        ("Página correcta (pares)", pct(m.exactitud_campos.get("pagina", 0))),
        ("Frecuencia correcta (pares)", pct(m.exactitud_campos.get("frecuencia", 0))),
        ("Responsable correcto (pares)", pct(m.exactitud_campos.get("responsable", 0))),
        ("Medio de verificación correcto (pares)", pct(m.exactitud_campos.get("medio_verificacion", 0))),
        ("Citas verificadas automáticamente", pct(m.citas_verificadas)),
    ]
    out = [f"## Validación · {auto.metadatos.archivo}", "", "| Métrica | Valor |", "| --- | --- |"]
    out += [f"| {a} | {b} |" for a, b in filas]
    if m.paginas_muestra:
        out += ["", f"Recall estimado sobre una muestra de {len(m.paginas_muestra)} páginas sorteadas "
                f"({', '.join(map(str, m.paginas_muestra))}). La precisión cubre los compromisos del modelo en esas "
                "páginas; las citas verificadas, todos los de la RCA."]
    if m.no_encontrados:
        out += ["", f"Compromisos manuales que el modelo no encontró: {', '.join(m.no_encontrados)}"]
    return "\n".join(out) + "\n"


def guardar_metricas(m: Metricas, destino: Path) -> None:
    destino.write_text(json.dumps(asdict(m), ensure_ascii=False, indent=2), encoding="utf-8")
