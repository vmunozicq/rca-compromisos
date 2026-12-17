"""Recall contra las fichas de la RCA, con un documento sintético calculable a mano.

Fichas esperadas (5 considerandos, 7 fichas):
- C6-01 PAS 138 (pág. 1)          → cubierta por A1
- C7-01 Norma D.S. 54 (pág. 2)    → cubierta por A2
- C7-02 Norma D.S. 4  (pág. 2)    → no cubierta, misma "Forma de cumplimiento" que C7-01
- C7-03 Norma PRC     (pág. 2)    → no cubierta, "Forma de control y seguimiento No aplica"
- C8-01 Condición     (pág. 3)    → no cubierta
- C9-01 CAV 1         (pág. 3)    → cubierta por A3
- C10-01 Riesgo       (pág. 3)    → cubierta por A4

Recall bruto = 4/7. Sin la ficha "No aplica" = 4/6.
Más la ficha con la misma obligación = 5/6.
"""

import pytest

from rca_extractor import referencia as rf
from rca_extractor.pdf_text import Pagina
from rca_extractor.schema import ResultadoRCA

PAG1 = """5. Que, texto previo sin obligaciones.
6. Que resultan aplicables al Proyecto los siguientes permisos ambientales sectoriales:
PAS 138. Permiso para la planta de aguas servidas
Fase Operación
La planta de aguas servidas se mantendrá con retiro de lodos por empresa autorizada."""

PAG2 = """7. Que, la forma de cumplimiento de la normativa es la siguiente:
Norma: D.S. N° 54/94 MTT vehículos medianos
Forma de cumplimiento Se usarán camiones con revisión técnica al día y certificado de gases.
Indicador que acredita su cumplimiento contratos
Forma de control y seguimiento Contratos de transporte.
Norma: D.S. N° 4/94 MTT vehículos motorizados
Forma de cumplimiento Se usarán camiones con revisión técnica al día y certificado de gases.
Indicador que acredita su cumplimiento contratos
Forma de control y seguimiento Contratos de transporte.
Norma: Plan Regulador Comunal
Forma de cumplimiento El proyecto se ubica en zona compatible con el uso de suelo.
Indicador que acredita su cumplimiento plano
Forma de control y seguimiento No aplica."""

PAG3 = """8. Que, para ejecutar el Proyecto deben cumplirse las siguientes condiciones o exigencias:
8.1. Estación adicional de muestreo
Incluir una estación de muestreo al norte del emisario en el programa de vigilancia.
9. Que, el Titular propuso los siguientes compromisos ambientales voluntarios:
CAV 1. Luminarias orientadas al suelo
Mantener una cantidad mínima de luminarias orientadas hacia el suelo durante la noche.
10. Que, las medidas relevantes del plan de contingencias son las siguientes
Riesgo o contingencia Terremoto
Verificar anualmente la hermeticidad de estanques y tuberías.
11. Que, otras consideraciones generales."""


def _comp(i, pag, cita):
    return {
        "id": f"A{i}", "titulo": "t", "descripcion": "d", "tipo": "otro", "componente": "otro",
        "fase": "operacion", "frecuencia": None, "plazo": None, "responsable": None,
        "medio_verificacion": None, "indicador_cumplimiento": None, "normativa_asociada": None,
        "seccion_rca": "", "pagina_inicio": pag, "pagina_fin": pag, "cita_textual": cita,
        "cita_verificada": True, "similitud_cita": 100.0, "pagina_cita_encontrada": pag,
    }


@pytest.fixture
def paginas():
    return [Pagina(1, PAG1), Pagina(2, PAG2), Pagina(3, PAG3)]


@pytest.fixture
def auto():
    return ResultadoRCA.model_validate({
        "metadatos": {"archivo": "sintetica.pdf", "sha256": "0", "paginas": 3, "modelo": "test",
                      "fecha_extraccion": "2026-12-17T00:00:00+00:00"},
        "compromisos": [
            _comp(1, 1, "retiro de lodos por empresa autorizada"),
            _comp(2, 2, "Se usarán camiones con revisión técnica al día y certificado de gases"),
            _comp(3, 3, "luminarias orientadas hacia el suelo durante la noche"),
            _comp(4, 3, "Verificar anualmente la hermeticidad de estanques y tuberías"),
        ],
    })


def test_segmentar(paginas):
    unidades, _ = rf.segmentar(paginas)
    assert [u.id_ref for u in unidades] == ["C6-01", "C7-01", "C7-02", "C7-03", "C8-01", "C9-01", "C10-01"]
    assert [u.pagina_inicio for u in unidades] == [1, 2, 2, 2, 3, 3, 3]
    assert [u.control_no_aplica for u in unidades] == [False, False, False, True, False, False, False]


def test_recall_a_mano(paginas, auto):
    unidades, texto = rf.segmentar(paginas)
    rf.cubrir(unidades, auto, texto)
    rf.marcar_misma_obligacion(unidades)
    por_id = {u.id_ref: u for u in unidades}
    # La cita de A2 está en las dos primeras normas; gana la primera (empate, misma página).
    assert por_id["C7-01"].cubierta and por_id["C7-01"].compromisos == "A2"
    assert not por_id["C7-02"].cubierta and por_id["C7-02"].misma_obligacion_que == "C7-01"
    assert not por_id["C8-01"].cubierta and por_id["C8-01"].misma_obligacion_que == ""
    s = rf.resumir(unidades, "sintetica")
    assert (s.n_cubiertas, s.n_unidades) == (4, 7)
    assert s.recall == pytest.approx(4 / 7, abs=1e-3)
    assert s.recall_con_control == pytest.approx(4 / 6, abs=1e-3)
    assert s.recall_ajustado == pytest.approx(5 / 6, abs=1e-3)
    assert s.no_cubiertas == ["C7-02", "C7-03", "C8-01"]


def test_rca_sin_plantilla():
    with pytest.raises(ValueError, match="normativa aplicable"):
        rf.segmentar([Pagina(1, "Texto sin considerandos numerados.")])


def test_dia_con_cav_en_8_y_contingencias_en_9():
    """En una DIA el tema se reconoce por la frase, no por el número: CAV en el 8,
    contingencias en el 9 (con "9º", ordinal masculino) y fichas "9.1." sin la
    fórmula "Riesgo o contingencia"."""
    texto = """7°. Que, la forma de cumplimiento de la normativa es la siguiente:
Norma D.S. N° 594/1999
Forma de cumplimiento Se mantendrán baños químicos.
8°. Que, el Titular del Proyecto propuso los siguientes compromisos voluntarios:
8.1. CAV "Monitoreo de aguas"
Realizar monitoreo semestral.
9º. Que, las medidas relevantes del Plan de Prevención de Contingencias son las siguientes:
9.1. Sismos
Fase del proyecto Construcción y operación
Acciones o medidas Contar con un procedimiento de evacuación.
Forma de control Registros de capacitación.
9.2. Desborde de cauces
Instalar barreras."""
    unidades, _ = rf.segmentar([Pagina(1, texto)])
    assert [(u.id_ref, u.seccion) for u in unidades] == [
        ("C7-01", "Normativa aplicable"),
        ("C8-01", "Compromisos ambientales voluntarios"),
        ("C9-01", "Plan de contingencias"),
        ("C9-02", "Plan de contingencias"),
    ]
