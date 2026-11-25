# CLAUDE.md

Instrucciones para Claude Code en este repositorio. Proyecto personal de portafolio de un ingeniero civil químico.

## Reparto de trabajo

- **Vicente escribe el modelo** en `docs/modelo.md`: el criterio de qué es un compromiso, los supuestos y el protocolo de validación.
- **Claude Code escribe** el código, los tests y la interfaz a partir de ese documento.
- Si un criterio, umbral o categoría no está en `docs/modelo.md`, **no lo inventes**: pregunta o deja un `TODO(Vicente)` visible.
- Nunca completes una frecuencia, responsable o norma que la RCA no diga. El prompt ya lo exige al modelo; el código tampoco rellena.

## Estructura

- `src/rca_extractor/`: núcleo sin Streamlit. `pdf_text` (texto por página), `extractor` (API), `verificacion` (citas y duplicados), `excel` (matriz), `evaluacion` (precisión contra manual).
- `app/streamlit_app.py`: solo interfaz; lee `data/processed/*.json`. **Nunca debe llamar a la API**: la demo pública no gasta créditos.
- `tests/`: sin red ni API (cliente falso en `conftest.py`). `test_validacion.py` comprueba las métricas con un caso calculado a mano.
- `data/sesion/<rca>.jsonl`: compromisos extraídos por Claude en una sesión de Claude Code (una línea por compromiso, formato `Compromiso`). Se arman con `python -m rca_extractor sesion`.
- `data/raw/` es de solo lectura; toda RCA nueva va en `data/raw/fuentes.json` y `SOURCES.md`.

## API de Claude

- Modelo: `claude-opus-5-5`, salida estructurada con el esquema Pydantic de `schema.py`, streaming, `fallbacks="default"`.
- Si cambias el prompt o el esquema, vuelve a correr la evaluación de la RCA de validación y actualiza el README.

## Convenciones

- Python 3.11+. `ruff check .` y `pytest` en verde antes de terminar.
- Comentarios y docstrings en español.
- Commits cortos en español, en imperativo.

## Datos

Solo RCA públicas del SEIA. Nada de CMPC, LERV, Claro Vicuña Valenzuela ni COPEC, ni siquiera anonimizado.
