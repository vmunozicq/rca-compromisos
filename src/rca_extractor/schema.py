"""Modelo de datos de un compromiso ambiental extraído de una RCA.

Los campos replican lo que un encargado de cumplimiento necesita para armar
una matriz de seguimiento: qué hay que hacer, cada cuánto, quién, cómo se
acredita y dónde está escrito (página + cita textual para auditar).
"""

from __future__ import annotations

from enum import StrEnum

from pydantic import BaseModel, Field


class TipoCompromiso(StrEnum):
    MEDIDA_MITIGACION = "medida_mitigacion"
    MEDIDA_REPARACION = "medida_reparacion"
    MEDIDA_COMPENSACION = "medida_compensacion"
    PLAN_SEGUIMIENTO = "plan_seguimiento"
    COMPROMISO_VOLUNTARIO = "compromiso_voluntario"
    CONDICION_EXIGENCIA = "condicion_exigencia"
    PERMISO_SECTORIAL = "permiso_sectorial"
    NORMATIVA_APLICABLE = "normativa_aplicable"
    PLAN_CONTINGENCIA = "plan_contingencia"
    OTRO = "otro"


class Fase(StrEnum):
    CONSTRUCCION = "construccion"
    OPERACION = "operacion"
    CIERRE = "cierre"
    TODAS = "todas"
    NO_ESPECIFICADA = "no_especificada"


class Componente(StrEnum):
    AIRE = "aire"
    RUIDO_VIBRACIONES = "ruido_vibraciones"
    AGUA_SUPERFICIAL = "agua_superficial"
    AGUA_SUBTERRANEA = "agua_subterranea"
    EFLUENTES_RILES = "efluentes_riles"
    SUELO = "suelo"
    RESIDUOS = "residuos"
    SUSTANCIAS_PELIGROSAS = "sustancias_peligrosas"
    FLORA_VEGETACION = "flora_vegetacion"
    FAUNA = "fauna"
    MEDIO_HUMANO = "medio_humano"
    PATRIMONIO_CULTURAL = "patrimonio_cultural"
    PAISAJE = "paisaje"
    VIALIDAD_TRANSPORTE = "vialidad_transporte"
    OLORES = "olores"
    ENERGIA = "energia"
    GENERAL = "general"
    OTRO = "otro"


class Compromiso(BaseModel):
    """Una obligación verificable del titular."""

    titulo: str = Field(description="Nombre corto de la obligación, máximo 12 palabras.")
    descripcion: str = Field(
        description="Qué debe hacer el titular, en una o dos frases, fiel al texto de la RCA."
    )
    tipo: TipoCompromiso
    componente: Componente
    fase: Fase
    frecuencia: str | None = Field(
        description=(
            "Periodicidad o momento de ejecución tal como lo indica la RCA "
            "(p. ej. 'mensual', 'una vez antes del inicio de la construcción', "
            "'permanente'). null si la RCA no la indica."
        )
    )
    plazo: str | None = Field(
        description="Plazo o hito de entrega de reportes si la RCA lo indica; null si no."
    )
    responsable: str | None = Field(
        description=(
            "Quién ejecuta o reporta (titular, contratista, laboratorio ETFA, etc.). "
            "null si la RCA no lo indica; no asumir 'el titular' salvo que se desprenda del texto."
        )
    )
    medio_verificacion: str | None = Field(
        description=(
            "Cómo se acredita el cumplimiento (informe a la SMA, registro, fotografías, "
            "análisis de laboratorio...). null si la RCA no lo indica."
        )
    )
    indicador_cumplimiento: str | None = Field(
        description="Indicador o criterio de éxito si la RCA lo define; null si no."
    )
    normativa_asociada: str | None = Field(
        description="Norma, decreto o PAS citado junto a la obligación (p. ej. 'DS 90/2000'); null si no."
    )
    seccion_rca: str | None = Field(
        description="Considerando, numeral o tabla de la RCA donde aparece (p. ej. 'Considerando 7.1, Tabla 7')."
    )
    pagina_inicio: int = Field(description="Número de página del PDF (marcador PÁGINA) donde empieza.")
    pagina_fin: int = Field(description="Número de página del PDF donde termina; igual a pagina_inicio si cabe en una.")
    cita_textual: str = Field(
        description=(
            "Fragmento copiado literalmente del texto de la RCA, de 10 a 40 palabras, "
            "que respalda la obligación. Debe estar en pagina_inicio."
        )
    )


class ResultadoFragmento(BaseModel):
    """Respuesta del modelo para un bloque de páginas."""

    compromisos: list[Compromiso]


class Metadatos(BaseModel):
    archivo: str
    sha256: str
    paginas: int
    modelo: str
    metodo: str = "api"  # "api" (pipeline) o "sesion_claude_code" (extracción hecha en una sesión de Claude Code)
    fecha_extraccion: str
    fuente_url: str | None = None
    proyecto: str | None = None
    numero_rca: str | None = None
    tokens_entrada: int = 0
    tokens_salida: int = 0
    costo_usd_estimado: float = 0.0
    paginas_sin_texto: list[int] = []


class CompromisoVerificado(Compromiso):
    id: str
    cita_verificada: bool = Field(description="True si la cita se encontró en la página citada (±1).")
    similitud_cita: float = Field(description="Similitud 0-100 entre la cita y el mejor tramo de la página.")
    pagina_cita_encontrada: int | None = None


class ResultadoRCA(BaseModel):
    metadatos: Metadatos
    compromisos: list[CompromisoVerificado]
