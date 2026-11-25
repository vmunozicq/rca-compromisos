# Fuentes de datos

Las RCA son actos administrativos públicos publicados por el Servicio de Evaluación Ambiental en el
SEIA (https://seia.sea.gob.cl). Se usan las copias guardadas por Internet Archive porque el sitio del
SEIA no respondía al momento de la descarga. Se baja el archivo tal como fue capturado (modo `id_`
de Wayback, sin modificaciones de Internet Archive) y su SHA-256 queda registrado en
`data/raw/fuentes.json` y en los metadatos de cada resultado.

| source_id | Proyecto | RCA | URL original (SEIA) | Copia usada | Fecha de consulta |
| --- | --- | --- | --- | --- | --- |
| S01 | Modificación de instalaciones en Planta Osorno (Envases Impresos SpA), DIA, Los Lagos | 20231000118 | [seia.sea.gob.cl](https://seia.sea.gob.cl/archivos/2023/03/06/RCA_N__20231000118__Planta_Osorno_.pdf) | [archive.org 2024-08-07](https://web.archive.org/web/20240807164325/https://seia.sea.gob.cl/archivos/2023/03/06/RCA_N__20231000118__Planta_Osorno_.pdf) | 2026-11-25 |
| S02 | Planta Gasificadora WTE y Valorización de Residuos (Rexin SpA), DIA, Los Lagos | 202310001103 | [seia.sea.gob.cl](https://seia.sea.gob.cl/archivos/2023/09/29/RCA_N__202310001103__WTE_y_Valorizacion_Residuos_.pdf) | [archive.org 2024-11-05](https://web.archive.org/web/20241105062527/https://seia.sea.gob.cl/archivos/2023/09/29/RCA_N__202310001103__WTE_y_Valorizacion_Residuos_.pdf) | 2026-11-25 |
| S03 | Optimización Operacional Planta de Harina y Aceite de Pescado (Camanchaca S.A.), DIA, Tarapacá | 20230100158 | [seia.sea.gob.cl](https://seia.sea.gob.cl/archivos/2023/12/15/Camanchaca_SA._RCA_20230100158__14.12.2023__firmaDPR.pdf) | [archive.org 2025-07-23](https://web.archive.org/web/20250723180711/https://seia.sea.gob.cl/archivos/2023/12/15/Camanchaca_SA._RCA_20230100158__14.12.2023__firmaDPR.pdf) | 2026-11-25 |

Descartada: RCA del proyecto GLP Gasco (2023), porque sus 146 páginas son imágenes escaneadas sin texto.
El extractor la rechaza con aviso de aplicar OCR, que es el comportamiento esperado.

Reglas:

- Los PDF no se versionan; `python -m rca_extractor descargar` los baja y comprueba el SHA-256.
- Los resultados en `data/processed/` son derivados (extracción automática) y llevan el SHA-256 del
  PDF de origen en sus metadatos.
- No se usan documentos internos de ninguna empresa.
