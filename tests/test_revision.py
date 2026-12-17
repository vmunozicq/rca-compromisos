"""Tests de la lista de páginas a releer (segunda pasada)."""

import pytest

from rca_extractor.pdf_text import Pagina
from rca_extractor.referencia import Unidad
from rca_extractor.revision import contar_frases_obligacion, paginas_a_revisar
from rca_extractor.schema import CompromisoVerificado, Metadatos, ResultadoRCA


def _pag(n: int, texto: str) -> Pagina:
    return Pagina(numero=n, texto=texto)


def _comp(id_: str, pag: int) -> CompromisoVerificado:
    return CompromisoVerificado(
        id=id_, titulo="t", descripcion="d", tipo="medida_mitigacion", componente="residuos",
        fase="operacion", frecuencia=None, plazo=None, responsable=None, medio_verificacion=None,
        indicador_cumplimiento=None, normativa_asociada=None, seccion_rca=None,
        pagina_inicio=pag, pagina_fin=pag, cita_textual="x", cita_verificada=True, similitud_cita=100,
    )


def _auto(comps) -> ResultadoRCA:
    meta = Metadatos(archivo="a.pdf", sha256="0", paginas=3, modelo="m", fecha_extraccion="2026-12-17")
    return ResultadoRCA(metadatos=meta, compromisos=comps)


def test_cuenta_expresiones_de_obligacion():
    texto = "El titular deberá humectar. Se instalarán barreras. Queda prohibido quemar. El río es ancho."
    assert contar_frases_obligacion(texto) == 3


def test_marca_pagina_densa_y_ficha_sin_cubrir():
    # Pág. 1: 4 frases, 0 compromisos → exceso 4 ≥ 3 → densa.
    # Pág. 2: 4 frases, 1 compromiso → exceso 2 < 3 → no densa.
    # Pág. 3: sin frases, pero tiene una ficha sin cubrir.
    frases = "Se retirará. Se instalará. Deberá informar. Se mantendrá."
    paginas = [_pag(1, frases), _pag(2, frases), _pag(3, "Norma D.S. 1")]
    ficha = Unidad("C7-01", 7, "Normativa aplicable", "Norma", 3, 3, False, "", 0, 0)
    cubierta_no_aplica = Unidad("C7-02", 7, "Normativa aplicable", "Norma", 2, 2, True, "", 0, 0)
    r = paginas_a_revisar(paginas, _auto([_comp("C001", 2)]), [ficha, cubierta_no_aplica])
    assert [(x.numero, x.motivos) for x in r] == [(1, ["densa"]), (3, ["ficha C7-01 sin cubrir"])]


def test_parametros_invalidos():
    with pytest.raises(ValueError):
        paginas_a_revisar([], _auto([]), umbral_exceso=0)
