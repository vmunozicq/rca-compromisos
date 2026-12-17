"""Segunda pasada: qué páginas conviene volver a leer.

La validación de Planta Osorno mostró dos causas de omisión:

1. Fichas de la propia RCA (PAS, normativa, CAV, contingencias) que quedaron
   sin ningún compromiso. Se detectan con `referencia.py`.
2. Páginas con muchas frases de obligación y pocos compromisos extraídos
   (medidas en prosa o en tablas de medidas preventivas).

Este módulo junta ambas señales en una lista de páginas a releer. No decide
qué es un compromiso: solo dirige la segunda lectura, que se hace con el
mismo criterio de `docs/modelo.md`.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from .pdf_text import Pagina
from .referencia import Unidad
from .schema import ResultadoRCA

# Lista de expresiones de obligación de docs/modelo.md (aprobada por Vicente,
# 2026-12-16). Verbos en futuro y fórmulas de prohibición que la RCA
# usa para imponer una acción al titular.
RE_OBLIGACION = re.compile(
    r"\b("
    r"deber[aá]n?"
    r"|se\s+\w+(?:ar|er|ir)[aá]n?"
    r"|(?:contar|mantendr|dispondr|realizar|implementar|efectuar|ejecutar|instalar|retirar|informar)[aá]n?"
    r"|ser[aá]n?\s+\w+(?:ad|id)[oa]s?"
    r"|(?:es|son)\s+(?:\w+mente\s+)?\w+(?:ad|id)[oa]s?"
    r"|prohibid[oa]s?"
    r"|no\s+se\s+podr[aá]n?"
    r")\b",
    re.I,
)
# Regla aprobada (docs/modelo.md). Una página se relee si sus frases de obligación
# superan en UMBRAL_EXCESO o más al doble de los compromisos que la citan.
FRASES_POR_COMPROMISO = 2
UMBRAL_EXCESO = 3


@dataclass
class PaginaRevisar:
    numero: int
    frases_obligacion: int
    compromisos: int
    motivos: list[str]


def contar_frases_obligacion(texto: str) -> int:
    """Número de expresiones de obligación en un texto."""
    return len(RE_OBLIGACION.findall(texto))


def compromisos_por_pagina(auto: ResultadoRCA) -> dict[int, int]:
    """Cuántos compromisos citan cada página (rango inicio-fin)."""
    cuenta: dict[int, int] = {}
    for c in auto.compromisos:
        for p in range(c.pagina_inicio, c.pagina_fin + 1):
            cuenta[p] = cuenta.get(p, 0) + 1
    return cuenta


def paginas_a_revisar(
    paginas: list[Pagina],
    auto: ResultadoRCA,
    fichas: list[Unidad] | None = None,
    frases_por_compromiso: int = FRASES_POR_COMPROMISO,
    umbral_exceso: int = UMBRAL_EXCESO,
) -> list[PaginaRevisar]:
    """Páginas que una segunda lectura debe revisar, ordenadas por número.

    Motivos posibles: "densa" (exceso de frases de obligación sobre
    compromisos) y "ficha C7-31 sin cubrir" (una por ficha). Las fichas con
    control "No aplica" o con la misma forma de cumplimiento que una ficha
    cubierta no generan motivo, porque no indican una omisión.
    """
    if frases_por_compromiso < 0 or umbral_exceso < 1:
        raise ValueError("frases_por_compromiso debe ser ≥ 0 y umbral_exceso ≥ 1.")
    por_pag = compromisos_por_pagina(auto)
    motivos: dict[int, list[str]] = {}
    frases = {p.numero: contar_frases_obligacion(p.texto) for p in paginas}
    for p in paginas:
        k = por_pag.get(p.numero, 0)
        if frases[p.numero] - frases_por_compromiso * k >= umbral_exceso:
            motivos.setdefault(p.numero, []).append("densa")
    for u in fichas or []:
        if u.cubierta or u.control_no_aplica or u.misma_obligacion_que:
            continue
        for n in range(u.pagina_inicio, u.pagina_fin + 1):
            motivos.setdefault(n, []).append(f"ficha {u.id_ref} sin cubrir")
    return [
        PaginaRevisar(n, frases.get(n, 0), por_pag.get(n, 0), m)
        for n, m in sorted(motivos.items())
    ]


def reporte_markdown(archivo: str, revisar: list[PaginaRevisar], total_paginas: int) -> str:
    out = [
        f"# Páginas a releer · {archivo}",
        "",
        f"{len(revisar)} de {total_paginas} páginas. Generado con `python -m rca_extractor revisar`; "
        "regla en `src/rca_extractor/revision.py` y `docs/modelo.md`.",
        "",
        "| Pág. | Frases de obligación | Compromisos que la citan | Motivo |",
        "| --- | --- | --- | --- |",
    ]
    out += [f"| {r.numero} | {r.frases_obligacion} | {r.compromisos} | {'; '.join(r.motivos)} |" for r in revisar]
    return "\n".join(out) + "\n"
