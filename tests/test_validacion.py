"""Caso de validación de las métricas con números calculables a mano.

Gold manual: 3 compromisos (M001 humectación, M002 pantallas, M003 monitoreo
efluente) + 1 que el modelo no encontró (M004 capacitación).
Modelo: 4 compromisos; C004 (reforestación) no tiene pareja.

A mano:
- Emparejados = 3 → recall = 3/4 = 0,75.
- Precisión estricta = 3/4 = 0,75.
- Si la revisión marca C004 como "falso positivo": precisión = 3/4 = 0,75.
  Si la marca "válido (omitido en manual)": precisión = 4/4 = 1,0.
- F1 (caso falso positivo) = 2·0,75·0,75/1,5 = 0,75.
- Frecuencia: M001 "3 veces al día" vs "tres veces al día" → coincide
  (umbral 70); M002 vacío vs "una vez, antes del inicio" → no coincide;
  M003 "mensual" vs "mensual" → coincide. 2/3 = 0,667.
"""

import pandas as pd
import pytest

from rca_extractor import evaluacion as ev
from rca_extractor.extractor import extraer_rca


@pytest.fixture
def auto(rca_pdf, cliente_falso):
    return extraer_rca(rca_pdf, client=cliente_falso, progreso=lambda *_: None)


@pytest.fixture
def manual():
    return pd.DataFrame(
        [
            ["M001", 2, "Humectar caminos internos no pavimentados durante construcción",
             "3 veces al día", "titular", "libro de obra", None],
            ["M002", 2, "Instalar pantallas acústicas de 3 m en deslinde norte", None, None, None, None],
            ["M003", 3, "Monitoreo mensual de DBO5, SST y coliformes fecales del efluente con ETFA",
             "mensual", "titular (laboratorio ETFA)", "informes de laboratorio a la SMA", None],
            ["M004", 1, "Capacitar a los trabajadores en manejo de residuos peligrosos",
             "anual", None, None, None],
        ],
        columns=[c for c, _, _ in ev.COLUMNAS_MANUAL],
    )


def test_emparejamiento(manual, auto):
    pares = ev.emparejar(manual, auto)
    assert [(manual.loc[i, "id_manual"], auto.compromisos[j].id) for i, j, _ in pares] == [
        ("M001", "C001"), ("M002", "C002"), ("M003", "C003")
    ]


def test_metricas_con_revision_falso_positivo(manual, auto):
    pares = ev.emparejar(manual, auto)
    m = ev.calcular_metricas(manual, auto, pares, {"C004": "falso positivo"})
    assert m.recall == pytest.approx(0.75)
    assert m.precision == pytest.approx(0.75)
    assert m.f1 == pytest.approx(0.75)
    assert m.exactitud_campos["pagina"] == pytest.approx(1.0)
    assert m.exactitud_campos["frecuencia"] == pytest.approx(0.667, abs=1e-3)
    assert m.no_encontrados == ["M004"]


def test_revision_valida_sube_precision(manual, auto):
    pares = ev.emparejar(manual, auto)
    m = ev.calcular_metricas(manual, auto, pares, {"C004": "válido (omitido en manual)"})
    assert m.precision == pytest.approx(1.0) and m.precision_estricta == pytest.approx(0.75)


def test_plantilla_ida_y_vuelta(tmp_path, manual):
    path = ev.crear_plantilla(tmp_path / "manual.xlsx", "RCA_sintetica.pdf", 3)
    from openpyxl import load_workbook

    wb = load_workbook(path)
    ws = wb["Manual"]
    for k, fila in enumerate(manual.itertuples(index=False), start=3):
        for j, v in enumerate(fila, start=1):
            ws.cell(row=k, column=j, value=v)
    wb.save(path)
    leido = ev.leer_manual(path)
    assert len(leido) == 4 and leido.loc[0, "pagina"] == 2


def test_revision_exporta_solo_no_emparejados(tmp_path, manual, auto):
    pares = ev.emparejar(manual, auto)
    path = ev.exportar_revision(manual, auto, pares, tmp_path / "rev.xlsx")
    from openpyxl import load_workbook

    ws = load_workbook(path)["Revision"]
    ws["F2"] = "falso positivo"
    ws.parent.save(path)
    assert ev.leer_revision(path) == {"C004": "falso positivo"}


def test_muestra_reproducible_y_en_tramo():
    a = ev.sortear_paginas(25, 78, 15, semilla=2026)
    assert a == ev.sortear_paginas(25, 78, 15, semilla=2026)
    assert len(a) == len(set(a)) == 15 and all(25 <= p <= 78 for p in a) and a == sorted(a)


def test_plantilla_con_muestra_rechaza_paginas_fuera(tmp_path):
    xl = ev.crear_plantilla(tmp_path / "m.xlsx", "x.pdf", 10, muestra=[2, 5], tramo=(1, 10), semilla=1)
    assert ev.leer_muestra(xl) == [2, 5]
    df = pd.DataFrame([["ayuda"] * 7,
                       ["M001", 5, "algo", None, None, None, None],
                       ["M002", 7, "otro", None, None, None, None]], columns=[c for c, _, _ in ev.COLUMNAS_MANUAL])
    df.to_excel(tmp_path / "lleno.xlsx", sheet_name="Manual", index=False, startrow=0)
    with pytest.raises(ValueError, match="M002"):
        ev.leer_manual(tmp_path / "lleno.xlsx", [2, 5])


def test_precision_con_muestra_ignora_automaticos_fuera(tmp_path, manual, auto):
    """Muestra = página 2. Cuentan los emparejados (C001, C002, C003) y los que
    tocan la página 2; C004 (pág. 3, sin pareja) queda fuera y no se revisa."""
    pares = ev.emparejar(manual, auto)
    m = ev.calcular_metricas(manual, auto, pares, {}, muestra=[2])
    assert m.n_auto == 3 and m.n_sin_revisar == 0
    assert m.precision_estricta == pytest.approx(1.0)
    path = ev.exportar_revision(manual, auto, pares, tmp_path / "rev.xlsx", muestra=[2])
    assert ev.leer_revision(path) == {}


def test_dedup_no_fusiona_contingencias_de_riesgos_distintos():
    from rca_extractor.verificacion import deduplicar

    base = {
        "titulo": "Desvío a estanque de emergencia", "descripcion": "Desviar el efluente al estanque.",
        "tipo": "plan_contingencia", "pagina_inicio": 76, "pagina_fin": 76,
        "cita_textual": "se desviará el efluente al estanque de emergencia", "cita_verificada": True,
    }
    r = deduplicar([{**base, "seccion_rca": "Considerando 9.10"}, {**base, "seccion_rca": "Considerando 9.11"}])
    assert len(r) == 2
    # Sin sección distinta sí son duplicados.
    assert len(deduplicar([{**base, "seccion_rca": "Considerando 9.10"}, dict(base, seccion_rca="Considerando 9.10")])) == 1


def test_sorteo_excluye_muestra_anterior():
    from rca_extractor.evaluacion import sortear_paginas

    primera = sortear_paginas(25, 78, 15, 2026)
    segunda = sortear_paginas(25, 78, 15, 2027, excluir=primera)
    assert len(segunda) == 15 and not set(primera) & set(segunda)
    assert segunda == sortear_paginas(25, 78, 15, 2027, excluir=primera)  # reproducible
