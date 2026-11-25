"""Pipeline: PDF → bloques de páginas → Claude (salida estructurada) →
verificación de citas → deduplicación → JSON."""

from __future__ import annotations

import json
import logging
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path

from . import prompts
from .pdf_text import calificacion, formatear_paginas, leer_paginas, sha256, trocear
from .schema import Compromiso, CompromisoVerificado, Metadatos, ResultadoFragmento, ResultadoRCA
from .verificacion import deduplicar, verificar_cita

log = logging.getLogger(__name__)

MODELO = "claude-opus-5-5"
# Precio público por millón de tokens (USD) para estimar costo; revisar en
# https://platform.claude.com/docs/en/about-claude/pricing antes de citarlo.
PRECIO_ENTRADA = 4.00
PRECIO_SALIDA = 20.00
FALLBACK_BETA = "server-side-fallback-2026-07-01"


class ExtraccionRechazada(RuntimeError):
    pass


def _llamar_claude(client, texto_bloque: str, desde: int, hasta: int, total: int, effort: str):
    """Una llamada por bloque. Streaming porque la salida puede ser larga;
    `output_format` obliga a que la respuesta cumpla el esquema Pydantic;
    `fallbacks` reintenta en otro modelo si el primero declina."""
    with client.beta.messages.stream(
        model=MODELO,
        max_tokens=64_000,
        system=prompts.SYSTEM,
        messages=[{"role": "user", "content": prompts.mensaje_usuario(texto_bloque, desde, hasta, total)}],
        output_config={"effort": effort},
        output_format=ResultadoFragmento,
        betas=[FALLBACK_BETA],
        fallbacks="default",
    ) as stream:
        msg = stream.get_final_message()

    if msg.stop_reason == "refusal":
        raise ExtraccionRechazada(f"Páginas {desde}-{hasta}: {getattr(msg, 'stop_details', None)}")
    if msg.stop_reason == "max_tokens":
        raise RuntimeError(f"Páginas {desde}-{hasta}: salida truncada; reduce el tamaño de bloque.")
    parsed: ResultadoFragmento | None = msg.parsed_output
    if parsed is None:
        raise RuntimeError(f"Páginas {desde}-{hasta}: respuesta sin JSON válido.")
    return parsed, msg.usage


def extraer_rca(
    pdf: Path,
    client=None,
    effort: str = "high",
    max_chars_bloque: int = 90_000,
    fuente_url: str | None = None,
    proyecto: str | None = None,
    numero_rca: str | None = None,
    progreso: Callable[[str], None] = print,
) -> ResultadoRCA:
    if client is None:
        import anthropic

        client = anthropic.Anthropic()

    paginas = leer_paginas(pdf)
    textos: dict[int, str] = {p.numero: p.texto for p in paginas}
    sin_texto = [p.numero for p in paginas if not p.tiene_texto]
    if len(sin_texto) > 0.5 * len(paginas):
        raise RuntimeError(
            f"{pdf.name}: {len(sin_texto)}/{len(paginas)} páginas sin texto. "
            "Parece escaneado; aplica OCR (p. ej. `ocrmypdf`) antes de extraer."
        )

    if calificacion(paginas) == "desfavorable":
        raise RuntimeError(
            f"{pdf.name}: la RCA califica DESFAVORABLEMENTE el proyecto; no hay compromisos exigibles que extraer."
        )
    bloques = trocear(paginas, max_chars=max_chars_bloque)
    crudos: list[dict] = []
    tok_in = tok_out = 0
    for i, bloque in enumerate(bloques, start=1):
        desde, hasta = bloque[0].numero, bloque[-1].numero
        progreso(f"  bloque {i}/{len(bloques)} (págs. {desde}-{hasta})…")
        parsed, usage = _llamar_claude(client, formatear_paginas(bloque), desde, hasta, len(paginas), effort)
        tok_in += usage.input_tokens or 0
        tok_out += usage.output_tokens or 0
        for c in parsed.compromisos:
            d = c.model_dump(mode="json")
            # Un compromiso no puede citar páginas fuera de su bloque.
            d["pagina_inicio"] = min(max(d["pagina_inicio"], desde), hasta)
            d["pagina_fin"] = min(max(d["pagina_fin"], d["pagina_inicio"]), hasta)
            ok, sim, pag = verificar_cita(d["cita_textual"], d["pagina_inicio"], textos)
            d.update(cita_verificada=ok, similitud_cita=sim, pagina_cita_encontrada=pag)
            crudos.append(d)

    unicos = deduplicar(crudos)
    compromisos = [
        CompromisoVerificado(id=f"C{n:03d}", **c) for n, c in enumerate(unicos, start=1)
    ]
    meta = Metadatos(
        archivo=pdf.name,
        sha256=sha256(pdf),
        paginas=len(paginas),
        modelo=MODELO,
        fecha_extraccion=datetime.now(UTC).isoformat(timespec="seconds"),
        fuente_url=fuente_url,
        proyecto=proyecto,
        numero_rca=numero_rca,
        tokens_entrada=tok_in,
        tokens_salida=tok_out,
        costo_usd_estimado=round(tok_in / 1e6 * PRECIO_ENTRADA + tok_out / 1e6 * PRECIO_SALIDA, 3),
        paginas_sin_texto=sin_texto,
    )
    progreso(
        f"  {len(crudos)} filas crudas → {len(compromisos)} compromisos únicos; "
        f"{sum(c.cita_verificada for c in compromisos)} con cita verificada; "
        f"costo estimado US${meta.costo_usd_estimado}"
    )
    return ResultadoRCA(metadatos=meta, compromisos=compromisos)


def ensamblar_desde_sesion(
    pdf: Path,
    crudos: list[dict],
    fuente_url: str | None = None,
    proyecto: str | None = None,
    numero_rca: str | None = None,
) -> ResultadoRCA:
    """Arma un resultado a partir de compromisos que Claude extrajo dentro de
    una sesión de Claude Code (sin la API). Aplica exactamente la misma
    validación de esquema, verificación de citas y deduplicación que el
    pipeline, para que ambos resultados sean comparables."""
    paginas = leer_paginas(pdf)
    textos = {p.numero: p.texto for p in paginas}
    if calificacion(paginas) == "desfavorable":
        raise RuntimeError(
            f"{pdf.name}: la RCA califica DESFAVORABLEMENTE el proyecto; no hay compromisos exigibles que extraer."
        )
    filas = []
    for c in crudos:
        d = Compromiso.model_validate(c).model_dump(mode="json")
        d["pagina_inicio"] = min(max(d["pagina_inicio"], 1), len(paginas))
        d["pagina_fin"] = min(max(d["pagina_fin"], d["pagina_inicio"]), len(paginas))
        ok, sim, pag = verificar_cita(d["cita_textual"], d["pagina_inicio"], textos)
        d.update(cita_verificada=ok, similitud_cita=sim, pagina_cita_encontrada=pag)
        filas.append(d)
    filas.sort(key=lambda d: (d["pagina_inicio"], d["pagina_fin"]))
    unicos = deduplicar(filas)
    meta = Metadatos(
        archivo=pdf.name, sha256=sha256(pdf), paginas=len(paginas),
        modelo=f"{MODELO} (sesión Claude Code)", metodo="sesion_claude_code",
        fecha_extraccion=datetime.now(UTC).isoformat(timespec="seconds"),
        fuente_url=fuente_url, proyecto=proyecto, numero_rca=numero_rca,
        paginas_sin_texto=[p.numero for p in paginas if not p.tiene_texto],
    )
    return ResultadoRCA(
        metadatos=meta,
        compromisos=[CompromisoVerificado(id=f"C{n:03d}", **c) for n, c in enumerate(unicos, start=1)],
    )


def guardar(resultado: ResultadoRCA, destino: Path) -> Path:
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_text(
        json.dumps(resultado.model_dump(mode="json"), ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return destino


def cargar(path: Path) -> ResultadoRCA:
    return ResultadoRCA.model_validate_json(path.read_text(encoding="utf-8"))
