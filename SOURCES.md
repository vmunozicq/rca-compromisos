# Fuentes de datos

Las RCA son actos administrativos públicos publicados por el Servicio de Evaluación Ambiental en el
SEIA (https://seia.sea.gob.cl). Se usan las copias guardadas por Internet Archive porque el sitio del
SEIA no respondía al momento de la descarga. Se baja el archivo tal como fue capturado (modo `id_`
de Wayback, sin modificaciones de Internet Archive) y su SHA-256 queda registrado en
`data/raw/fuentes.json` y en los metadatos de cada resultado.

| source_id | Proyecto | RCA | URL original (SEIA) | Copia usada | Fecha de consulta |
| --- | --- | --- | --- | --- | --- |
| S01 | Planta Osorno | 20231000118 | [seia.sea.gob.cl](https://seia.sea.gob.cl/archivos/2023/03/06/RCA_N__20231000118__Planta_Osorno_.pdf) | [archive.org 2024-08-07](https://web.archive.org/web/20240807164325/https://seia.sea.gob.cl/archivos/2023/03/06/RCA_N__20231000118__Planta_Osorno_.pdf) | 2026-11-25 |
| S02 | WTE y Valorización de Residuos | 202310001103 | [seia.sea.gob.cl](https://seia.sea.gob.cl/archivos/2023/09/29/RCA_N__202310001103__WTE_y_Valorizacion_Residuos_.pdf) | [archive.org 2024-11-05](https://web.archive.org/web/20241105062527/https://seia.sea.gob.cl/archivos/2023/09/29/RCA_N__202310001103__WTE_y_Valorizacion_Residuos_.pdf) | 2026-11-25 |
| S03 | GLP Gasco | — | [seia.sea.gob.cl](https://seia.sea.gob.cl/archivos/2023/04/10/2b2_RCA_GLP_GASCO.pdf) | [archive.org 2024-08-08](https://web.archive.org/web/20240808143229/https://seia.sea.gob.cl/archivos/2023/04/10/2b2_RCA_GLP_GASCO.pdf) | 2026-11-25 |

Reglas:

- Los PDF no se versionan; `python -m rca_extractor descargar` los baja y comprueba el SHA-256.
- Los resultados en `data/processed/` son derivados (extracción automática) y llevan el SHA-256 del
  PDF de origen en sus metadatos.
- No se usan documentos internos de ninguna empresa.
