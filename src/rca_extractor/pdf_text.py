"""Lectura de la RCA en PDF, página por página.

Se extrae el texto localmente (pdfplumber) en vez de mandar el PDF entero
a la API por dos razones: (1) el número de página queda fijado por nosotros
con un marcador, así la cita de página es auditable; (2) es más barato y
permite trocear documentos largos.
"""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass
from pathlib import Path

import pdfplumber

MIN_CHARS_PAGINA_CON_TEXTO = 40


@dataclass
class Pagina:
    numero: int  # 1-indexado, igual al visor de PDF
    texto: str

    @property
    def tiene_texto(self) -> bool:
        return len(self.texto.strip()) >= MIN_CHARS_PAGINA_CON_TEXTO


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for bloque in iter(lambda: f.read(1 << 20), b""):
            h.update(bloque)
    return h.hexdigest()


def _limpiar(texto: str) -> str:
    texto = texto.replace("­", "")  # guion blando
    texto = re.sub(r"-\n(?=[a-záéíóúñ])", "", texto)  # palabras cortadas
    texto = re.sub(r"[ \t]+", " ", texto)
    texto = re.sub(r"\n{3,}", "\n\n", texto)
    return texto.strip()


def leer_paginas(path: Path) -> list[Pagina]:
    paginas: list[Pagina] = []
    with pdfplumber.open(path) as pdf:
        for i, page in enumerate(pdf.pages, start=1):
            texto = page.extract_text(x_tolerance=1.5, y_tolerance=3) or ""
            paginas.append(Pagina(numero=i, texto=_limpiar(texto)))
    return paginas


def formatear_paginas(paginas: list[Pagina]) -> str:
    """Texto con marcadores explícitos que el modelo usa para citar página."""
    partes = []
    for p in paginas:
        cuerpo = p.texto if p.tiene_texto else "[PÁGINA SIN TEXTO EXTRAÍBLE: posible imagen escaneada]"
        partes.append(f"=== PÁGINA {p.numero} ===\n{cuerpo}")
    return "\n\n".join(partes)


def trocear(paginas: list[Pagina], max_chars: int = 90_000, solape: int = 1) -> list[list[Pagina]]:
    """Agrupa páginas en bloques de hasta `max_chars`, con `solape` páginas
    repetidas entre bloques para no cortar una obligación a la mitad.
    Los duplicados que genera el solape se eliminan después."""
    bloques: list[list[Pagina]] = []
    actual: list[Pagina] = []
    largo = 0
    for p in paginas:
        n = len(p.texto) + 30
        if actual and largo + n > max_chars:
            bloques.append(actual)
            actual = actual[-solape:] if solape else []
            largo = sum(len(x.texto) + 30 for x in actual)
        actual.append(p)
        largo += n
    if actual:
        bloques.append(actual)
    return bloques


def calificacion(paginas: list[Pagina]) -> str | None:
    """Lee el RESUELVO: "favorable", "desfavorable" o None si no se encuentra.
    Una RCA desfavorable no genera compromisos exigibles."""
    texto = " ".join(p.texto for p in paginas[-15:]).lower()
    i = texto.rfind("resuelvo")
    tramo = re.sub(r"\s+", " ", texto[i if i >= 0 else 0:])
    m = re.search(r"calificar (des)?favorablemente", tramo)
    if not m:
        return None
    return "desfavorable" if m.group(1) else "favorable"
