"""Fixtures: una RCA sintética de 3 páginas y un cliente falso de la API.

La RCA sintética imita la redacción típica de un considerando de RCA para
probar el pipeline sin gastar tokens ni depender de la red.
"""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

import pytest
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas

from rca_extractor.schema import ResultadoFragmento

PAGINAS_SINTETICAS = [
    [
        "RESOLUCIÓN EXENTA N° 999/2099",
        "CALIFICA AMBIENTALMENTE EL PROYECTO PLANTA DE TRATAMIENTO DE RILES EJEMPLO",
        "VISTOS: lo dispuesto en la Ley N° 19.300 y su Reglamento.",
    ],
    [
        "CONSIDERANDO 7. Medidas de mitigación.",
        "7.1 Emisiones atmosféricas: el titular humectará los caminos internos no",
        "pavimentados tres veces al día durante la fase de construcción, lo que se",
        "registrará en un libro de obra disponible para la Superintendencia.",
        "7.2 Ruido: se instalarán pantallas acústicas de 3 metros de altura en el",
        "deslinde norte antes del inicio de las obras.",
    ],
    [
        "CONSIDERANDO 9. Plan de seguimiento.",
        "9.1 Efluente: el titular realizará un monitoreo mensual de DBO5, sólidos",
        "suspendidos y coliformes fecales mediante un laboratorio ETFA, y remitirá",
        "los resultados a la Superintendencia del Medio Ambiente en forma trimestral.",
    ],
]


@pytest.fixture
def rca_pdf(tmp_path: Path) -> Path:
    path = tmp_path / "RCA_sintetica.pdf"
    c = canvas.Canvas(str(path), pagesize=letter)
    for lineas in PAGINAS_SINTETICAS:
        y = 720
        for linea in lineas:
            c.drawString(50, y, linea)
            y -= 18
        c.showPage()
    c.save()
    return path


def _compromiso(**kw):
    base = dict(
        tipo="medida_mitigacion", componente="aire", fase="construccion", plazo=None,
        indicador_cumplimiento=None, normativa_asociada=None, seccion_rca=None,
    )
    base.update(kw)
    return base


RESPUESTA_FALSA = {
    "compromisos": [
        _compromiso(
            titulo="Humectación de caminos internos",
            descripcion="Humectar caminos internos no pavimentados tres veces al día en construcción.",
            frecuencia="tres veces al día", responsable="titular",
            medio_verificacion="libro de obra", seccion_rca="Considerando 7.1",
            pagina_inicio=2, pagina_fin=2,
            cita_textual="el titular humectará los caminos internos no pavimentados tres veces al día",
        ),
        _compromiso(
            titulo="Pantallas acústicas deslinde norte",
            descripcion="Instalar pantallas acústicas de 3 m en el deslinde norte antes de las obras.",
            componente="ruido_vibraciones", frecuencia="una vez, antes del inicio de las obras",
            responsable=None, medio_verificacion=None, seccion_rca="Considerando 7.2",
            pagina_inicio=2, pagina_fin=2,
            cita_textual="se instalarán pantallas acústicas de 3 metros de altura en el deslinde norte",
        ),
        _compromiso(
            titulo="Monitoreo mensual del efluente",
            descripcion="Monitorear DBO5, SST y coliformes fecales cada mes con laboratorio ETFA.",
            tipo="plan_seguimiento", componente="efluentes_riles", fase="operacion",
            frecuencia="mensual", plazo="reporte trimestral a la SMA",
            responsable="titular, mediante laboratorio ETFA",
            medio_verificacion="informes de laboratorio remitidos a la SMA",
            seccion_rca="Considerando 9.1", pagina_inicio=3, pagina_fin=3,
            cita_textual="realizará un monitoreo mensual de DBO5, sólidos suspendidos y coliformes fecales",
        ),
        # Cita inventada: debe quedar NO verificada.
        _compromiso(
            titulo="Reforestación compensatoria",
            descripcion="Reforestar 5 hectáreas con especies nativas.",
            tipo="medida_compensacion", componente="flora_vegetacion", fase="operacion",
            frecuencia=None, responsable=None, medio_verificacion=None,
            pagina_inicio=3, pagina_fin=3,
            cita_textual="el titular reforestará cinco hectáreas con especies nativas del sector",
        ),
    ]
}


class _StreamFalso:
    def __init__(self, parsed):
        self._parsed = parsed

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def get_final_message(self):
        return SimpleNamespace(
            stop_reason="end_turn",
            parsed_output=self._parsed,
            usage=SimpleNamespace(input_tokens=1000, output_tokens=500),
        )


class ClienteFalso:
    """Imita client.beta.messages.stream(...) y guarda los argumentos."""

    def __init__(self, respuesta=RESPUESTA_FALSA):
        self.llamadas = []
        parsed = ResultadoFragmento.model_validate(respuesta)
        outer = self

        class _Messages:
            def stream(self, **kw):
                outer.llamadas.append(kw)
                return _StreamFalso(parsed)

        self.beta = SimpleNamespace(messages=_Messages())


@pytest.fixture
def cliente_falso():
    return ClienteFalso()
