# Fuentes de datos

Las RCA son actos administrativos públicos publicados por el Servicio de Evaluación Ambiental en el
SEIA (https://seia.sea.gob.cl). Se usan las copias guardadas por Internet Archive porque el sitio del
SEIA no respondía al momento de la descarga. Se baja el archivo tal como fue capturado (modo `id_`
de Wayback, sin modificaciones de Internet Archive) y su SHA-256 queda registrado en
`data/raw/fuentes.json` y en los metadatos de cada resultado.

| source_id | Proyecto | RCA | URL original (SEIA) | Copia usada | Fecha de consulta |
| --- | --- | --- | --- | --- | --- |
| S01 | Modificación de instalaciones en Planta Osorno (Envases Impresos SpA), DIA, Los Lagos | 20231000118 | [seia.sea.gob.cl](https://seia.sea.gob.cl/archivos/2023/03/06/RCA_N__20231000118__Planta_Osorno_.pdf) | [archive.org 2024-08-07](https://web.archive.org/web/20240807164325/https://seia.sea.gob.cl/archivos/2023/03/06/RCA_N__20231000118__Planta_Osorno_.pdf) | 2026-11-25 |
| S03 | Optimización Operacional Planta de Harina y Aceite de Pescado (Camanchaca S.A.), DIA, Tarapacá | 20230100158 | [seia.sea.gob.cl](https://seia.sea.gob.cl/archivos/2023/12/15/Camanchaca_SA._RCA_20230100158__14.12.2023__firmaDPR.pdf) | [archive.org 2025-07-23](https://web.archive.org/web/20250723180711/https://seia.sea.gob.cl/archivos/2023/12/15/Camanchaca_SA._RCA_20230100158__14.12.2023__firmaDPR.pdf) | 2026-11-25 |
| S04 | Aumento productivo de bodega y Modificación de PTR de RILes de Viña MontGras (Agrícola San José de Peralillo S.A.), DIA, O'Higgins | expediente 2159859806 (la copia firmada no muestra el número de resolución) | [seia.sea.gob.cl](https://seia.sea.gob.cl/archivos/2024/11/20/2159859806_1717_0_RCA_DIA_APB_Y_MOD_PTR_VINA_MONTGRAS_V_FIRMADA.pdf) | [archive.org 2024-12-10](https://web.archive.org/web/20241210163756/https://seia.sea.gob.cl/archivos/2024/11/20/2159859806_1717_0_RCA_DIA_APB_Y_MOD_PTR_VINA_MONTGRAS_V_FIRMADA.pdf) | 2026-11-25 |

Descartadas (el extractor las rechaza, que es el comportamiento esperado):

- RCA del proyecto GLP Gasco (2023): sus 146 páginas son imágenes escaneadas sin texto; el extractor pide aplicar OCR.
- RCA 202310001103, Planta Gasificadora WTE y Valorización de Residuos (Rexin SpA): el RESUELVO **califica
  desfavorablemente** el proyecto, así que no genera compromisos exigibles. Se detectó leyendo el documento y
  desde entonces el extractor revisa la calificación antes de extraer.

Reglas:

- Los PDF no se versionan; `python -m rca_extractor descargar` los baja y comprueba el SHA-256.
- Los resultados en `data/processed/` son derivados (extracción automática) y llevan el SHA-256 del
  PDF de origen en sus metadatos.
- `data/reference/fichas_<RCA>.csv` también es derivado: las fichas de los considerandos 6 a 10 cortadas
  del texto de cada RCA por `python -m rca_extractor referencia` (página y primeros 160 caracteres como cita).
- No se usan documentos internos de ninguna empresa.
