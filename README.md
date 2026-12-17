# Extractor de compromisos ambientales de RCA

> Convierte una Resolución de Calificación Ambiental (SEIA, Chile) en una matriz de cumplimiento lista
> para seguimiento: qué hacer, cada cuánto, quién y cómo se acredita, con la página y la cita textual que lo respaldan.

[![CI](https://github.com/vmunozicq/rca-compromisos/actions/workflows/ci.yml/badge.svg)](https://github.com/vmunozicq/rca-compromisos/actions/workflows/ci.yml)
[![Streamlit](https://static.streamlit.io/badges/streamlit_badge_black_white.svg)](https://rca-compromisos.streamlit.app)
[![Licencia: MIT](https://img.shields.io/badge/licencia-MIT-green.svg)](LICENSE)

<!-- TODO(Vicente): grabar docs/demo.gif con la app y descomentar -->
<!-- ![Demo](docs/demo.gif) -->

**English summary.** Chilean environmental approvals (RCA) bind the project owner to dozens of
commitments scattered across 50 to 300 pages. This tool sends the RCA, page by page, to Claude with a
strict JSON schema, then checks every extracted commitment against the actual page text: each one must
carry a verbatim quote that is found on the cited page, or it is flagged for human review. The output
is an Excel compliance matrix and a Streamlit viewer. Accuracy is measured against two independent manual
readings of page samples (on fresh pages: recall 78 %, precision 86 %), so it is a first draft for human review.

---

## 1. Problema

Al aprobarse un proyecto en el SEIA, el titular queda obligado por su RCA: medidas de mitigación,
monitoreos, condiciones y compromisos voluntarios que la SMA fiscaliza. Hoy el encargado ambiental
lee la RCA y arma a mano una planilla de seguimiento, una tarea de horas que se repite en cada proyecto
y donde una omisión se paga en un procedimiento sancionatorio. Esta herramienta hace el primer borrador
de esa planilla y deja trazado de dónde salió cada fila.

## 2. Modelo

El "modelo" es el criterio de qué cuenta como compromiso fiscalizable y el procedimiento para extraerlo
sin perder trazabilidad. Detalle en [`docs/modelo.md`](docs/modelo.md).

```
PDF ──► texto por página (pdfplumber) ──► bloques de ~90 mil caracteres con marcas "=== PÁGINA N ==="
    ──► Claude (claude-opus-5-5, salida JSON con esquema Pydantic)
    ──► verificación de la cita en la página real (±1) ──► deduplicación ──► JSON + matriz Excel
```

| Campo | Contenido |
| --- | --- |
| Tipo | mitigación, reparación, compensación, seguimiento, condición, voluntario, PAS, normativa, contingencia |
| Componente | aire, ruido, aguas, RILes, suelo, residuos, sustancias peligrosas, flora, fauna, medio humano… |
| Fase | construcción, operación, cierre, todas |
| Frecuencia, plazo, responsable, medio de verificación, indicador | texto literal de la RCA, o vacío si no lo dice |
| Página y cita textual | página del PDF y 10 a 40 palabras copiadas literalmente |
| Cita verificada | sí si la cita aparece en la página citada con similitud ≥ 85/100 |

La verificación de citas es lo que hace auditable el resultado: un modelo de lenguaje puede equivocarse
de página o parafrasear, y aquí eso no pasa en silencio.

## 3. Supuestos y límites

- La RCA debe tener capa de texto. Las escaneadas se detectan y se rechazan con aviso de aplicar OCR.
- Solo se procesa la resolución, no anexos, adendas ni el ICE.
- RCA desfavorables (el RESUELVO dice "calificar desfavorablemente") se rechazan: no generan compromisos exigibles.
- En tablas a dos columnas, pdfplumber intercala el texto de ambas columnas. Una cita copiada del PDF puede
  quedar "no verificada" aunque sea literal; esas filas se marcan para revisión, no se descartan.
- La herramienta propone; no decide si un compromiso se cumple ni reemplaza la lectura de la RCA.
- Datos: solo RCA públicas del SEIA. Fuentes y SHA-256 en [`SOURCES.md`](SOURCES.md).

## 4. Validación

Dos muestras de 15 páginas de la RCA de Planta Osorno (79 páginas), sorteadas del tramo con obligaciones
(25 a 78). Cada una la leyó a mano una persona distinta, anotando cada compromiso **antes** de ver la salida
de la herramienta, con la plantilla de [`validacion/`](validacion/README.md). Después se emparejaron ambas
listas (misma página ±1, similitud de texto ≥ 55).

- **Muestra 1** (semilla 2026): la leí yo, 31 compromisos en 95 min. Midió la versión 1 y mostró dónde fallaba.
- **Muestra 2** (semilla 2027, excluye las páginas de la muestra 1): la leyó un colega, sin IA, 23 compromisos
  en 115 min. Mide la versión 2 en páginas que no se usaron para ajustarla.

| Métrica | v1 · muestra 1 | v1 · muestra 2 | **v2 · muestra 2** |
| --- | --- | --- | --- |
| Recall (cobertura) | 61,3 % (19/31) | 69,6 % (16/23) | **78,3 % (18/23)** |
| Precisión (tras revisar los extra) | 95,7 % (22/23) | 84,2 % (16/19, extra sin revisar) | **86,4 % (19/22)** |
| F1 | 74,7 % | 76,2 % | **82,1 %** |
| Página correcta (pares) | 94,7 % | 100 % | **88,9 %** |
| Frecuencia / responsable / medio de verificación correctos (pares) | 36,8 / 73,7 / 84,2 % | 31,2 / 81,2 / 56,2 % | **27,8 / 83,3 / 50,0 %** |

**Qué cambió entre versiones** (reglas en [`docs/modelo.md`](docs/modelo.md)):

- **v2, segunda pasada.** `python -m rca_extractor revisar` marca las páginas a releer: fichas de la RCA sin
  ningún compromiso y páginas "densas" (frases de obligación que superan en 3 o más al doble de los compromisos
  extraídos). En el plan de contingencias se anota una fila por riesgo, en vez de agrupar medidas.
- **v3, condiciones de los PAS.** Los 5 compromisos que v2 todavía no encontraba en la muestra 2 eran todos
  condiciones descritas en el contenido técnico de un permiso sectorial (por ejemplo, el volumen de un estanque
  de lodos). Se decidió contarlas como compromisos. v3 las encuentra todas, pero ese 100 % **no es una medición
  independiente**: la regla salió de esas mismas páginas. Medir v3 requiere una muestra nueva.

**Lectura frente al criterio de aceptación** (recall ≥ 85 %, precisión ≥ 85 %, página correcta ≥ 95 %). En
páginas nuevas, v2 cumple en precisión (86,4 %) y no cumple en recall (78,3 %) ni en página correcta (88,9 %).
La frecuencia y el medio de verificación son los campos más débiles. Por eso la herramienta sirve como
**primer borrador de la matriz, que una persona revisa**, no como reemplazo de la lectura de la RCA: lo que
propone casi siempre es correcto y trazable a una cita, pero todavía puede omitir obligaciones.

Detalle en [`validacion/resultado_Osorno_muestra2.md`](validacion/resultado_Osorno_muestra2.md) y
[`validacion/resultado_RCA_20231000118_Planta_Osorno_sesion.md`](validacion/resultado_RCA_20231000118_Planta_Osorno_sesion.md)
(muestra 1). El protocolo cuenta como no encontrado un compromiso citado desde otra página (en la muestra 1,
5 de los 12 no emparejados estaban en la matriz con otra página) y así se informa.

Cómo se calcula cada métrica: [`validacion/README.md`](validacion/README.md). Las fórmulas se prueban
con un caso calculado a mano en [`tests/test_validacion.py`](tests/test_validacion.py).

Resultados por RCA (versión actual; la versión 1 queda en `data/processed/v1/`):

| RCA | Páginas | Método | Compromisos | Citas verificadas | Con frecuencia |
| --- | --- | --- | --- | --- | --- |
| Camanchaca, harina y aceite de pescado (20230100158) | 110 | Sesión Claude Code + segunda pasada parcial | 96 | 93 (97 %) | 89 % |
| Viña MontGras, bodega y planta de RILes (exp. 2159859806) | 300 | Sesión Claude Code + segunda pasada parcial | 84 | 84 (100 %) | 75 % |
| Planta Osorno, Envases Impresos (20231000118) | 79 | Sesión Claude Code + segunda pasada (v3) | 85 | 85 (100 %) | 64 % |

En Osorno la segunda pasada fue completa. En Camanchaca y MontGras se releyeron las fichas sin cubrir y los
permisos sectoriales, no todas las páginas densas ni la descripción del proyecto (considerando 4). En Osorno
bajó la proporción con frecuencia porque las condiciones de los PAS rara vez la indican; no se rellena.

### Recall contra las fichas de la propia RCA

Como segunda referencia, que tampoco escribió Claude, están las fichas
numeradas que la autoridad pone en los considerandos 6 a 10 de toda RCA (una por PAS, norma aplicable,
condición, compromiso voluntario y riesgo del plan de contingencias). `python -m rca_extractor referencia`
las corta con expresiones regulares fijas y marca como cubierta cada ficha que contiene la cita textual
de al menos un compromiso extraído. Detalle ficha por ficha en
[`validacion/recall_referencia.md`](validacion/recall_referencia.md) y en `data/reference/fichas_<RCA>.csv`.

| RCA | Fichas | Recall bruto | Sin fichas con "control: No aplica" | Contando la misma obligación ya extraída en otra ficha |
| --- | --- | --- | --- | --- |
| Planta Osorno | 62 | 85,5 % (53/62) | 85,5 % (53/62) | 90,3 % (56/62) |
| Camanchaca | 62 | 79,0 % (49/62) | 83,1 % (49/59) | 98,3 % (58/59) |
| Viña MontGras | 81 | 86,4 % (70/81) | 88,6 % (70/79) | 93,7 % (74/79) |

En Osorno, antes de la segunda pasada, el recall bruto era 71 % (44/62); en Camanchaca, 74,2 % (46/62).
Las fichas de permisos sectoriales, condiciones, compromisos voluntarios y contingencias quedaron todas
cubiertas (81 de 81). Lo que falta está en la normativa aplicable, donde la RCA repite la misma medida bajo
varias normas (por ejemplo, revisión técnica al día para el D.S. 54 y el D.S. 4) y el extractor la anota una vez.
Al revisar las 12 fichas que quedan sin cubrir, ninguna parece una omisión real: son obligaciones genéricas
(someterse al SEIA) o medidas que ya están en la matriz, citadas desde otra página. La única omisión real que
encontró esta medición en la versión 1 (la planta de aguas servidas de Camanchaca, PAS 138) ya está agregada.

Qué **no** mide: precisión, omisiones dentro de una ficha ya cubierta, ni los considerandos 4, 5 y 12 a 18.
Tampoco es una prueba ciega: la extracción se hizo leyendo el mismo documento ordenado por esas fichas.
Por eso complementa la validación manual de arriba, no la reemplaza.

**Citas verificadas.** Cada compromiso trae una cita literal que se busca en la página citada
(similitud ≥ 85/100): 93 de 96 en Camanchaca, 84 de 84 en MontGras y 85 de 85 en Osorno. Eso mide que el extractor no
inventa texto, no que no falte nada.

**Cómo se generaron.** Los resultados publicados se extrajeron dentro de una sesión de Claude Code
(modelo `claude-opus-5-5`), sin llamar a la API: Claude leyó el texto por página y escribió cada compromiso
en `data/sesion/<RCA>.jsonl` con el mismo esquema que usa la API. `python -m rca_extractor sesion` los pasa por
exactamente la misma validación de esquema, verificación de citas y deduplicación que el pipeline
(`metodo: "sesion_claude_code"` en los metadatos). El pipeline por API (`extraer`) está listo para
reproducirlos; cuando se corra, sus resultados quedarán al lado (`<RCA>.json`) para comparar ambos métodos.

## 5. Demo

- App en línea: https://rca-compromisos.streamlit.app
- Elige una RCA en la barra lateral, filtra por componente o fase, abre el detalle de un compromiso para
  ver su cita y descarga la matriz en Excel.
- **La demo muestra resultados ya calculados** (`data/processed/`): no llama a la API, así que las visitas no gastan créditos.

### Ejecutar en local

```bash
git clone https://github.com/vmunozicq/rca-compromisos.git
cd rca-compromisos
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt -r requirements-dev.txt && pip install -e .
pytest
streamlit run app/streamlit_app.py
```

### Procesar una RCA nueva (usa la API de Claude)

```bash
export ANTHROPIC_API_KEY=...            # https://console.anthropic.com
python -m rca_extractor descargar       # baja las RCA listadas en data/raw/fuentes.json
python -m rca_extractor extraer --todas # o: extraer data/raw/<archivo>.pdf
```

Cada RCA genera `data/processed/<archivo>.json` y `<archivo>_matriz.xlsx`, e imprime el costo estimado.
Las extracciones hechas en sesión se arman con `python -m rca_extractor sesion data/raw/<archivo>.pdf`
(genera `<archivo>_sesion.json`).

## 6. Estructura

```
src/rca_extractor/   núcleo: pdf_text, extractor, verificacion, excel, evaluacion, referencia, revision, schema, prompts
app/                 interfaz Streamlit (solo lee resultados)
tests/               pytest sin red: RCA sintética + cliente falso de la API
data/raw/            fuentes.json (los PDF se descargan, no se versionan)
data/processed/      resultados JSON y matrices Excel (sí se versionan: los lee la demo)
validacion/          plantilla manual, revisión y resultado de la validación; recall contra fichas
data/reference/      fichas de referencia de cada RCA (CSV, generadas por `referencia`)
docs/                modelo de una página
```

## 7. Hecho con Claude Code

Yo definí el criterio de qué es un compromiso fiscalizable, los campos de la matriz y el protocolo de
validación ([`docs/modelo.md`](docs/modelo.md)), e hice la extracción manual de referencia.
[Claude Code](https://claude.com/claude-code) escribió el código, los tests, la interfaz y el prompt a
partir de ese documento. Las extracciones publicadas las hizo Claude dentro de la misma sesión de
Claude Code (ver sección 4); el pipeline por API las reproduce. La validación es la forma de saber
cuánto confiar en cualquiera de las dos.

## Licencia y cita

Código bajo licencia [MIT](LICENSE). Las RCA son documentos públicos del Servicio de Evaluación Ambiental (ver [`SOURCES.md`](SOURCES.md)).
Herramienta de apoyo: no constituye asesoría de cumplimiento ambiental.

Proyecto personal de Vicente Muñoz, Ingeniero Civil Químico. [LinkedIn](https://www.linkedin.com/in/vicente-mu%C3%B1oz-748aa2230) · [Otros proyectos](https://github.com/vmunozicq)
