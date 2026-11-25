from openpyxl import load_workbook

from rca_extractor.excel import generar_excel
from rca_extractor.extractor import MODELO, cargar, extraer_rca, guardar
from rca_extractor.pdf_text import formatear_paginas, leer_paginas, trocear
from rca_extractor.verificacion import deduplicar, verificar_cita


def test_lee_paginas_con_numero(rca_pdf):
    paginas = leer_paginas(rca_pdf)
    assert [p.numero for p in paginas] == [1, 2, 3]
    assert "humectará" in paginas[1].texto
    assert "=== PÁGINA 3 ===" in formatear_paginas(paginas)


def test_trocear_respeta_limite_y_solapa(rca_pdf):
    paginas = leer_paginas(rca_pdf)
    bloques = trocear(paginas, max_chars=400, solape=1)
    assert len(bloques) >= 2
    assert bloques[1][0].numero == bloques[0][-1].numero  # solape de una página
    assert {p.numero for b in bloques for p in b} == {1, 2, 3}


def test_verificar_cita_detecta_inventada(rca_pdf):
    textos = {p.numero: p.texto for p in leer_paginas(rca_pdf)}
    ok, sim, pag = verificar_cita("humectará los caminos internos no pavimentados tres veces al día", 2, textos)
    assert ok and pag == 2 and sim >= 95
    ok, _, pag = verificar_cita("el titular reforestará cinco hectáreas con especies nativas", 3, textos)
    assert not ok and pag is None


def test_verificar_cita_tolera_pagina_vecina(rca_pdf):
    textos = {p.numero: p.texto for p in leer_paginas(rca_pdf)}
    ok, _, pag = verificar_cita("monitoreo mensual de DBO5, sólidos suspendidos", 2, textos)
    assert ok and pag == 3


def test_deduplicar_quita_repetidos_del_solape():
    base = dict(titulo="Monitoreo mensual efluente", descripcion="Monitorear DBO5 cada mes",
                pagina_inicio=3, pagina_fin=3, cita_textual="monitoreo mensual de DBO5", cita_verificada=True)
    otro = dict(base, titulo="Pantallas acústicas", descripcion="Instalar pantallas",
                cita_textual="pantallas acústicas de 3 metros", pagina_inicio=2, pagina_fin=2)
    assert len(deduplicar([base, dict(base), otro])) == 2


def test_pipeline_completo_con_cliente_falso(rca_pdf, cliente_falso, tmp_path):
    r = extraer_rca(rca_pdf, client=cliente_falso, progreso=lambda *_: None)
    llamada = cliente_falso.llamadas[0]
    assert llamada["model"] == MODELO == "claude-opus-5-5"
    assert "=== PÁGINA 2 ===" in llamada["messages"][0]["content"]
    assert [c.id for c in r.compromisos] == ["C001", "C002", "C003", "C004"]
    verificadas = {c.titulo: c.cita_verificada for c in r.compromisos}
    assert verificadas["Reforestación compensatoria"] is False
    assert sum(verificadas.values()) == 3
    assert r.metadatos.paginas == 3 and r.metadatos.costo_usd_estimado > 0

    js = guardar(r, tmp_path / "out.json")
    assert cargar(js).compromisos[0].titulo == r.compromisos[0].titulo

    xl = generar_excel(r, tmp_path / "matriz.xlsx")
    wb = load_workbook(xl)
    assert wb.sheetnames == ["Matriz", "Resumen", "Metadatos"]
    ws = wb["Matriz"]
    assert ws["A5"].value == "C001" and ws["Q5"].value == "Pendiente"
    assert wb["Resumen"]["B3"].value == 4


def test_detecta_rca_desfavorable(tmp_path, cliente_falso):
    import pytest
    from reportlab.pdfgen import canvas

    from rca_extractor.pdf_text import calificacion

    pdf = tmp_path / "rechazada.pdf"
    c = canvas.Canvas(str(pdf))
    c.drawString(50, 700, "RESUELVO: 1. Calificar desfavorablemente la Declaracion de Impacto Ambiental")
    c.showPage()
    c.save()
    assert calificacion(leer_paginas(pdf)) == "desfavorable"
    with pytest.raises(RuntimeError, match="DESFAVORABLEMENTE"):
        extraer_rca(pdf, client=cliente_falso, progreso=lambda *_: None)
