"""Línea de comandos.

    python -m rca_extractor descargar                      # baja las RCA de data/raw/fuentes.json
    python -m rca_extractor extraer data/raw/RCA_x.pdf     # llama a la API (requiere ANTHROPIC_API_KEY)
    python -m rca_extractor extraer --todas                # todas las de fuentes.json
    python -m rca_extractor sesion data/raw/RCA_x.pdf      # arma el resultado desde data/sesion/RCA_x.jsonl (sin API)
    python -m rca_extractor excel data/processed/RCA_x.json
    python -m rca_extractor plantilla data/raw/RCA_x.pdf   # plantilla de validación manual
    python -m rca_extractor evaluar --manual validacion/manual_x.xlsx --auto data/processed/RCA_x.json
    python -m rca_extractor referencia data/processed/RCA_x_sesion.json ...  # recall contra las fichas de la RCA
"""

from __future__ import annotations

import argparse
import json
import sys
import urllib.request
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
RAW = RAIZ / "data" / "raw"
PROCESSED = RAIZ / "data" / "processed"
VALIDACION = RAIZ / "validacion"


def _fuentes() -> list[dict]:
    return json.loads((RAW / "fuentes.json").read_text(encoding="utf-8"))


def cmd_descargar(_args) -> None:
    from .pdf_text import sha256

    for f in _fuentes():
        destino = RAW / f["archivo"]
        if destino.exists():
            print(f"ya existe {destino.name}")
        else:
            print(f"descargando {destino.name}…")
            req = urllib.request.Request(f["url_descarga"], headers={"User-Agent": "rca-compromisos/0.1"})
            with urllib.request.urlopen(req, timeout=120) as r, open(destino, "wb") as out:
                out.write(r.read())
        if f.get("sha256") and sha256(destino) != f["sha256"]:
            sys.exit(f"SHA-256 distinto en {destino.name}: el archivo no es el registrado.")


def cmd_extraer(args) -> None:
    from .excel import generar_excel
    from .extractor import extraer_rca, guardar

    fuentes = {f["archivo"]: f for f in _fuentes()}
    pdfs = [RAW / a for a in fuentes] if args.todas else [Path(p) for p in args.pdf]
    for pdf in pdfs:
        f = fuentes.get(pdf.name, {})
        print(f"→ {pdf.name}")
        r = extraer_rca(
            pdf,
            effort=args.effort,
            fuente_url=f.get("url_original"),
            proyecto=f.get("proyecto"),
            numero_rca=f.get("numero_rca"),
        )
        js = guardar(r, PROCESSED / f"{pdf.stem}.json")
        xl = generar_excel(r, PROCESSED / f"{pdf.stem}_matriz.xlsx")
        print(f"  guardado {js.relative_to(RAIZ)} y {xl.relative_to(RAIZ)}")


def cmd_sesion(args) -> None:
    """Compromisos extraídos por Claude dentro de una sesión de Claude Code,
    guardados en data/sesion/<rca>.jsonl. Pasan por la misma validación,
    verificación de citas y deduplicación que el pipeline de la API."""
    from .excel import generar_excel
    from .extractor import ensamblar_desde_sesion, guardar

    fuentes = {f["archivo"]: f for f in _fuentes()}
    for pdf in map(Path, args.pdf):
        f = fuentes.get(pdf.name, {})
        jsonl = RAIZ / "data" / "sesion" / f"{pdf.stem}.jsonl"
        crudos = [json.loads(linea) for linea in jsonl.read_text(encoding="utf-8").splitlines() if linea.strip()]
        r = ensamblar_desde_sesion(
            pdf, crudos, fuente_url=f.get("url_original"), proyecto=f.get("proyecto"), numero_rca=f.get("numero_rca")
        )
        js = guardar(r, PROCESSED / f"{pdf.stem}_sesion.json")
        xl = generar_excel(r, PROCESSED / f"{pdf.stem}_sesion_matriz.xlsx")
        ok = sum(c.cita_verificada for c in r.compromisos)
        print(f"{pdf.name}: {len(crudos)} filas → {len(r.compromisos)} compromisos, {ok} citas verificadas")
        print(f"  guardado {js.relative_to(RAIZ)} y {xl.relative_to(RAIZ)}")


def cmd_excel(args) -> None:
    from .excel import generar_excel
    from .extractor import cargar

    for p in args.json:
        p = Path(p)
        print(generar_excel(cargar(p), p.with_name(f"{p.stem}_matriz.xlsx")))


def cmd_plantilla(args) -> None:
    from .evaluacion import crear_plantilla, leer_muestra, sortear_paginas
    from .pdf_text import leer_paginas

    pdf = Path(args.pdf)
    n = len(leer_paginas(pdf)) if pdf.exists() else None
    muestra = tramo = None
    if args.muestra:
        if not (args.desde and args.hasta):
            sys.exit("--muestra requiere --desde y --hasta (tramo de la RCA con obligaciones)")
        tramo = (args.desde, args.hasta)
        excluir = leer_muestra(Path(args.excluir)) if args.excluir else []
        muestra = sortear_paginas(args.desde, args.hasta, args.muestra, args.semilla, excluir)
        print(f"Páginas sorteadas: {muestra}" + (f" (excluidas {len(excluir)} de {args.excluir})" if excluir else ""))
    destino = VALIDACION / f"manual_{pdf.stem}{args.sufijo}.xlsx"
    print(crear_plantilla(destino, pdf.name, n, muestra=muestra, tramo=tramo, semilla=args.semilla))


def cmd_evaluar(args) -> None:
    from . import evaluacion as ev
    from .extractor import cargar

    auto = cargar(Path(args.auto))
    muestra = ev.leer_muestra(Path(args.manual))
    manual = ev.leer_manual(Path(args.manual), muestra)
    pares = ev.emparejar(manual, auto)
    rev_path = Path(args.revision) if args.revision else VALIDACION / f"revision_{Path(args.auto).stem}.xlsx"
    if not rev_path.exists():
        ev.exportar_revision(manual, auto, pares, rev_path, muestra)
        print(f"Creada hoja de revisión de no emparejados: {rev_path}")
        print("Marca el veredicto de cada fila y vuelve a correr este comando para la precisión final.")
    revision = ev.leer_revision(rev_path)
    m = ev.calcular_metricas(manual, auto, pares, revision, muestra)
    md = ev.reporte_markdown(m, auto)
    print(md)
    base = VALIDACION / f"resultado_{Path(args.auto).stem}"
    base.with_suffix(".md").write_text(md, encoding="utf-8")
    ev.guardar_metricas(m, base.with_suffix(".json"))


def cmd_referencia(args) -> None:
    """Recall parcial contra las fichas numeradas de la propia RCA
    (considerandos 6 a 10). Escribe un CSV por RCA en data/reference/ y un
    resumen en validacion/recall_referencia.md."""
    from . import referencia as rf
    from .extractor import cargar
    from .pdf_text import leer_paginas

    resumenes, por_rca = [], {}
    for js in map(Path, args.auto):
        auto = cargar(js)
        pdf = RAW / auto.metadatos.archivo
        unidades, texto = rf.segmentar(leer_paginas(pdf))
        rf.cubrir(unidades, auto, texto)
        rf.marcar_misma_obligacion(unidades)
        csv = rf.guardar_csv(unidades, RAIZ / "data" / "reference" / f"fichas_{pdf.stem}.csv")
        s = rf.resumir(unidades, pdf.stem)
        resumenes.append(s)
        por_rca[pdf.stem] = unidades
        print(f"{pdf.stem}: {s.n_cubiertas}/{s.n_unidades} fichas cubiertas → {csv.relative_to(RAIZ)}")
    md = rf.reporte_markdown(resumenes, por_rca)
    (VALIDACION / "recall_referencia.md").write_text(md, encoding="utf-8")
    print(md)


def cmd_revisar(args) -> None:
    """Lista las páginas que una segunda lectura debe revisar: fichas de la
    RCA sin compromiso y páginas densas en frases de obligación."""
    from . import referencia as rf
    from . import revision as rv
    from .extractor import cargar
    from .pdf_text import leer_paginas

    for js in map(Path, args.auto):
        auto = cargar(js)
        pdf = RAW / auto.metadatos.archivo
        paginas = leer_paginas(pdf)
        try:
            fichas, texto = rf.segmentar(paginas)
            rf.cubrir(fichas, auto, texto)
            rf.marcar_misma_obligacion(fichas)
        except ValueError as e:
            print(f"{pdf.stem}: sin fichas ({e}); solo se usan las páginas densas.")
            fichas = []
        revisar = rv.paginas_a_revisar(paginas, auto, fichas)
        destino = VALIDACION / f"revisar_{pdf.stem}.md"
        destino.write_text(rv.reporte_markdown(pdf.stem, revisar, len(paginas)), encoding="utf-8")
        print(f"{pdf.stem}: {len(revisar)} páginas a releer → {destino.relative_to(RAIZ)}")


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(prog="rca_extractor", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("descargar").set_defaults(fn=cmd_descargar)
    e = sub.add_parser("extraer")
    e.add_argument("pdf", nargs="*")
    e.add_argument("--todas", action="store_true")
    e.add_argument("--effort", default="high", choices=["low", "medium", "high", "xhigh", "max"])
    e.set_defaults(fn=cmd_extraer)
    s = sub.add_parser("sesion")
    s.add_argument("pdf", nargs="+")
    s.set_defaults(fn=cmd_sesion)
    x = sub.add_parser("excel")
    x.add_argument("json", nargs="+")
    x.set_defaults(fn=cmd_excel)
    p = sub.add_parser("plantilla")
    p.add_argument("pdf")
    p.add_argument("--muestra", type=int, help="N páginas a sortear en vez de leer la RCA completa")
    p.add_argument("--desde", type=int, help="primera página del tramo con obligaciones")
    p.add_argument("--hasta", type=int, help="última página del tramo con obligaciones")
    p.add_argument("--semilla", type=int, default=2026, help="semilla del sorteo (reproducible)")
    p.add_argument("--excluir", help="plantilla anterior cuyas páginas sorteadas no se repiten")
    p.add_argument("--sufijo", default="", help="sufijo del archivo, p. ej. _muestra2")
    p.set_defaults(fn=cmd_plantilla)
    v = sub.add_parser("evaluar")
    v.add_argument("--manual", required=True)
    v.add_argument("--auto", required=True)
    v.add_argument("--revision")
    v.set_defaults(fn=cmd_evaluar)
    r = sub.add_parser("referencia")
    r.add_argument("auto", nargs="+", help="JSON de data/processed/")
    r.set_defaults(fn=cmd_referencia)
    rv = sub.add_parser("revisar", help="páginas a releer en una segunda pasada")
    rv.add_argument("auto", nargs="+", help="resultados JSON en data/processed/")
    rv.set_defaults(fn=cmd_revisar)
    args = ap.parse_args(argv)
    if args.cmd == "extraer" and not args.pdf and not args.todas:
        ap.error("indica uno o más PDF, o --todas")
    args.fn(args)


if __name__ == "__main__":
    main()
