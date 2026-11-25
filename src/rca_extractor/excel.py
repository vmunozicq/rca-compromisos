"""Matriz de cumplimiento en Excel.

La hoja "Matriz" trae los compromisos extraídos más columnas de seguimiento
(estado, fecha, evidencia) para que un encargado ambiental la use tal cual.
La hoja "Resumen" usa fórmulas COUNTIFS, así que se actualiza sola al
cambiar los estados.
"""

from __future__ import annotations

from pathlib import Path

from openpyxl import Workbook
from openpyxl.formatting.rule import FormulaRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation

from .schema import Componente, ResultadoRCA, TipoCompromiso

ESTADOS = ["Pendiente", "En proceso", "Cumple", "No cumple", "No aplica"]

COLUMNAS = [
    # (encabezado, clave, ancho)
    ("ID", "id", 7),
    ("Compromiso", "titulo", 32),
    ("Descripción", "descripcion", 60),
    ("Tipo", "tipo", 20),
    ("Componente", "componente", 18),
    ("Fase", "fase", 13),
    ("Frecuencia", "frecuencia", 22),
    ("Plazo / hito", "plazo", 22),
    ("Responsable", "responsable", 20),
    ("Medio de verificación", "medio_verificacion", 34),
    ("Indicador de cumplimiento", "indicador_cumplimiento", 28),
    ("Normativa asociada", "normativa_asociada", 18),
    ("Sección RCA", "seccion_rca", 18),
    ("Pág.", "paginas", 8),
    ("Cita textual", "cita_textual", 60),
    ("Cita verificada", "cita_verificada", 10),
]
SEGUIMIENTO = [
    ("Estado", 13),
    ("Fecha última verificación", 14),
    ("Evidencia (ruta o enlace)", 30),
    ("Observaciones", 34),
]

AZUL = "1F4E79"
FINO = Side(style="thin", color="BFBFBF")
BORDE = Border(left=FINO, right=FINO, top=FINO, bottom=FINO)


def _etiqueta(valor: str) -> str:
    return valor.replace("_", " ").capitalize() if isinstance(valor, str) else valor


def _encabezado(ws, fila: int, textos: list[str], color: str = AZUL) -> None:
    for j, t in enumerate(textos, start=1):
        c = ws.cell(row=fila, column=j, value=t)
        c.font = Font(bold=True, color="FFFFFF")
        c.fill = PatternFill("solid", fgColor=color)
        c.alignment = Alignment(wrap_text=True, vertical="center", horizontal="center")
        c.border = BORDE


def _hoja_matriz(wb: Workbook, r: ResultadoRCA) -> None:
    ws = wb.active
    ws.title = "Matriz"
    m = r.metadatos
    ws["A1"] = f"Matriz de cumplimiento · {m.proyecto or m.archivo}"
    ws["A1"].font = Font(bold=True, size=14, color=AZUL)
    ws["A2"] = (
        f"RCA {m.numero_rca or 's/n'} · {m.paginas} páginas · extraído con {m.modelo} el "
        f"{m.fecha_extraccion[:10]} · revisar compromisos con 'Cita verificada = NO' antes de usar."
    )
    ws["A2"].font = Font(italic=True, color="595959")

    fila0 = 4
    nombres = [h for h, _, _ in COLUMNAS] + [h for h, _ in SEGUIMIENTO]
    _encabezado(ws, fila0, nombres)
    for j in range(len(COLUMNAS) + 1, len(nombres) + 1):
        ws.cell(row=fila0, column=j).fill = PatternFill("solid", fgColor="375623")

    for i, c in enumerate(r.compromisos, start=fila0 + 1):
        d = c.model_dump(mode="json")
        d["paginas"] = (
            str(c.pagina_inicio) if c.pagina_inicio == c.pagina_fin else f"{c.pagina_inicio}-{c.pagina_fin}"
        )
        d["cita_verificada"] = "SÍ" if c.cita_verificada else "NO"
        for j, (_, clave, _) in enumerate(COLUMNAS, start=1):
            v = d.get(clave)
            if clave in ("tipo", "componente", "fase"):
                v = _etiqueta(v)
            cell = ws.cell(row=i, column=j, value=v if v is not None else "—")
            cell.alignment = Alignment(wrap_text=True, vertical="top")
            cell.border = BORDE
        cell = ws.cell(row=i, column=len(COLUMNAS) + 1, value="Pendiente")
        for j in range(len(COLUMNAS) + 1, len(nombres) + 1):
            ws.cell(row=i, column=j).border = BORDE
            ws.cell(row=i, column=j).alignment = Alignment(wrap_text=True, vertical="top")
        ws.cell(row=i, column=len(COLUMNAS) + 2).number_format = "DD-MM-YYYY"

    ultima = fila0 + max(len(r.compromisos), 1)
    for j, (_, _, ancho) in enumerate(COLUMNAS, start=1):
        ws.column_dimensions[get_column_letter(j)].width = ancho
    for k, (_, ancho) in enumerate(SEGUIMIENTO):
        ws.column_dimensions[get_column_letter(len(COLUMNAS) + 1 + k)].width = ancho

    col_estado = get_column_letter(len(COLUMNAS) + 1)
    col_cita = get_column_letter(len(COLUMNAS))
    dv = DataValidation(type="list", formula1='"' + ",".join(ESTADOS) + '"', allow_blank=True)
    dv.add(f"{col_estado}{fila0 + 1}:{col_estado}{ultima + 200}")
    ws.add_data_validation(dv)

    rango_estado = f"{col_estado}{fila0 + 1}:{col_estado}{ultima + 200}"
    for estado, color in [("Cumple", "C6EFCE"), ("No cumple", "FFC7CE"), ("En proceso", "FFEB9C"), ("No aplica", "D9D9D9")]:
        ws.conditional_formatting.add(
            rango_estado,
            FormulaRule(formula=[f'{col_estado}{fila0 + 1}="{estado}"'], fill=PatternFill("solid", fgColor=color)),
        )
    ws.conditional_formatting.add(
        f"{col_cita}{fila0 + 1}:{col_cita}{ultima}",
        FormulaRule(formula=[f'{col_cita}{fila0 + 1}="NO"'], fill=PatternFill("solid", fgColor="F8CBAD")),
    )
    ws.freeze_panes = ws.cell(row=fila0 + 1, column=3)
    ws.auto_filter.ref = f"A{fila0}:{get_column_letter(len(nombres))}{ultima}"
    ws.row_dimensions[fila0].height = 32


def _hoja_resumen(wb: Workbook, r: ResultadoRCA) -> None:
    ws = wb.create_sheet("Resumen")
    n = len(r.compromisos)
    fila0, ultima = 5, 4 + max(n, 1)
    col = {h: get_column_letter(j) for j, (h, _, _) in enumerate(COLUMNAS, start=1)}
    est = get_column_letter(len(COLUMNAS) + 1)
    rng = lambda c: f"Matriz!${c}${fila0}:${c}${ultima}"  # noqa: E731

    ws["A1"] = "Resumen de cumplimiento"
    ws["A1"].font = Font(bold=True, size=14, color=AZUL)
    ws["A3"], ws["B3"] = "Compromisos totales", n
    ws["A4"], ws["B4"] = "% con estado 'Cumple' (sobre los que aplican)", (
        f'=IFERROR(COUNTIF({rng(est)},"Cumple")/(B3-COUNTIF({rng(est)},"No aplica")),0)'
    )
    ws["B4"].number_format = "0%"
    ws["A5"], ws["B5"] = "Citas verificadas automáticamente", f'=COUNTIF({rng(col["Cita verificada"])},"SÍ")'

    fila = 7
    _encabezado(ws, fila, ["Componente"] + ESTADOS + ["Total"])
    presentes = sorted({c.componente.value for c in r.compromisos}, key=[x.value for x in Componente].index)
    for comp in presentes:
        fila += 1
        ws.cell(row=fila, column=1, value=_etiqueta(comp))
        for j, e in enumerate(ESTADOS, start=2):
            ws.cell(row=fila, column=j, value=f'=COUNTIFS({rng(col["Componente"])},A{fila},{rng(est)},"{e}")')
        ws.cell(row=fila, column=len(ESTADOS) + 2, value=f'=COUNTIF({rng(col["Componente"])},A{fila})')

    fila += 2
    _encabezado(ws, fila, ["Tipo de compromiso", "Cantidad"])
    presentes_t = sorted({c.tipo.value for c in r.compromisos}, key=[x.value for x in TipoCompromiso].index)
    for t in presentes_t:
        fila += 1
        ws.cell(row=fila, column=1, value=_etiqueta(t))
        ws.cell(row=fila, column=2, value=f'=COUNTIF({rng(col["Tipo"])},A{fila})')

    ws.column_dimensions["A"].width = 44
    for j in range(2, len(ESTADOS) + 3):
        ws.column_dimensions[get_column_letter(j)].width = 13


def _hoja_metadatos(wb: Workbook, r: ResultadoRCA) -> None:
    ws = wb.create_sheet("Metadatos")
    for i, (k, v) in enumerate(r.metadatos.model_dump(mode="json").items(), start=1):
        ws.cell(row=i, column=1, value=k).font = Font(bold=True)
        ws.cell(row=i, column=2, value=", ".join(map(str, v)) if isinstance(v, list) else v)
    ws.cell(row=i + 2, column=1, value="Aviso").font = Font(bold=True)
    ws.cell(
        row=i + 2,
        column=2,
        value=(
            "Proyecto personal de portafolio. Extracción automática con IA a partir de una RCA "
            "pública; no reemplaza la lectura de la RCA ni constituye asesoría de cumplimiento."
        ),
    )
    ws.column_dimensions["A"].width = 22
    ws.column_dimensions["B"].width = 90


def generar_excel(resultado: ResultadoRCA, destino: Path) -> Path:
    wb = Workbook()
    _hoja_matriz(wb, resultado)
    _hoja_resumen(wb, resultado)
    _hoja_metadatos(wb, resultado)
    destino.parent.mkdir(parents=True, exist_ok=True)
    wb.save(destino)
    return destino
