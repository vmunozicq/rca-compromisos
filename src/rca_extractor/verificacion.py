"""Verificación de citas y eliminación de duplicados.

Un LLM puede equivocarse de página o parafrasear. Por eso cada compromiso
trae una `cita_textual` que buscamos en el texto real de la página citada
(y en las vecinas, por si la obligación cruza un salto de página). Si no
aparece, el compromiso queda marcado para revisión humana.
"""

from __future__ import annotations

import re
import unicodedata

from rapidfuzz import fuzz

UMBRAL_CITA = 85.0
UMBRAL_DUPLICADO = 88.0


def normalizar(texto: str) -> str:
    texto = unicodedata.normalize("NFKD", texto.lower())
    texto = "".join(c for c in texto if not unicodedata.combining(c))
    texto = re.sub(r"[^a-z0-9%/.,]+", " ", texto)
    return re.sub(r"\s+", " ", texto).strip()


def similitud_en_pagina(cita: str, texto_pagina: str) -> float:
    c, t = normalizar(cita), normalizar(texto_pagina)
    if not c or not t:
        return 0.0
    if c in t:
        return 100.0
    return float(fuzz.partial_ratio(c, t))


def verificar_cita(
    cita: str, pagina: int, textos: dict[int, str], margen: int = 1
) -> tuple[bool, float, int | None]:
    """Devuelve (verificada, mejor_similitud, pagina_donde_se_encontró)."""
    mejor, donde = 0.0, None
    for p in range(pagina - margen, pagina + margen + 1):
        if p in textos:
            s = similitud_en_pagina(cita, textos[p])
            if s > mejor:
                mejor, donde = s, p
    # La cita también puede cruzar el salto de página.
    if pagina in textos and pagina + 1 in textos:
        s = similitud_en_pagina(cita, textos[pagina] + " " + textos[pagina + 1])
        if s > mejor:
            mejor, donde = s, pagina
    return mejor >= UMBRAL_CITA, round(mejor, 1), donde if mejor >= UMBRAL_CITA else None


def _clave(c: dict) -> str:
    return normalizar(f"{c['titulo']} {c['descripcion']}")


def _riesgos_distintos(a: dict, b: dict) -> bool:
    """Dos filas del plan de contingencias de fichas de riesgo distintas no son
    duplicados aunque repitan la misma medida: docs/modelo.md pide una fila por
    riesgo (aprobado por Vicente, 2026-12-16)."""
    tipo = "plan_contingencia"
    sa, sb = (a.get("seccion_rca") or "").strip(), (b.get("seccion_rca") or "").strip()
    return a.get("tipo") == tipo and b.get("tipo") == tipo and bool(sa) and bool(sb) and sa != sb


def deduplicar(compromisos: list[dict]) -> list[dict]:
    """Quita repetidos que aparecen por el solape entre bloques o por tablas
    resumen. Conserva el que tiene la cita verificada y más campos llenos."""

    def puntaje(c: dict) -> tuple[int, int, int]:
        llenos = sum(
            1 for k in ("frecuencia", "responsable", "medio_verificacion", "plazo", "indicador_cumplimiento")
            if c.get(k)
        )
        return (int(c.get("cita_verificada", False)), llenos, len(c.get("descripcion", "")))

    unicos: list[dict] = []
    for c in sorted(compromisos, key=puntaje, reverse=True):
        clave = _clave(c)
        repetido = False
        for u in unicos:
            if _riesgos_distintos(c, u):
                continue
            cerca = abs(u["pagina_inicio"] - c["pagina_inicio"]) <= 1
            sim = fuzz.token_set_ratio(clave, _clave(u))
            mismas_citas = fuzz.ratio(normalizar(c["cita_textual"]), normalizar(u["cita_textual"])) >= 90
            if mismas_citas or (cerca and sim >= UMBRAL_DUPLICADO):
                repetido = True
                break
        if not repetido:
            unicos.append(c)
    return sorted(unicos, key=lambda c: (c["pagina_inicio"], c["pagina_fin"]))
