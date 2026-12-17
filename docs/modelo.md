# Modelo (una página)

> Aquí el "modelo" es el criterio de ingeniería ambiental que decide qué es un compromiso. Redactado con
> Claude Code a partir del plan del portafolio; revisado y aprobado por Vicente Muñoz (2026-12-16).

## Pregunta de ingeniería

¿Qué obligaciones fiscalizables impone una RCA al titular y cómo se acredita cada una? La respuesta es
la matriz de cumplimiento que un encargado ambiental arma a mano al iniciar la fase de construcción u
operación, y que la SMA usa como base de fiscalización.

## Entradas y salidas

| Variable | Tipo | Unidad | Rango válido |
| --- | --- | --- | --- |
| RCA en PDF con capa de texto | entrada | páginas | 1 a ~600 (más largo: se trocea) |
| Compromiso (título, descripción, tipo, componente, fase) | salida | texto / categoría | categorías en `schema.py` |
| Frecuencia, plazo, responsable, medio de verificación, indicador | salida | texto literal o vacío | vacío si la RCA no lo dice |
| Página inicio/fin y cita textual | salida | n.º de página del PDF | 1 a N |
| Cita verificada | salida | sí/no + similitud 0-100 | umbral 85 |

## Criterio: qué cuenta como compromiso

1. Medidas de mitigación, reparación y compensación.
2. Planes de seguimiento de variables ambientales (parámetro, frecuencia, punto, método).
3. Condiciones o exigencias que agrega la Comisión de Evaluación.
4. Compromisos ambientales voluntarios.
5. PAS con exigencias concretas.
6. Normativa aplicable **solo** si la RCA dice cómo se cumplirá (no la lista de normas).
7. Planes de contingencia con acciones concretas y obligaciones de informar a la SMA.

No cuentan: descripción del proyecto, vistos, respuestas a observaciones ciudadanas sin obligación
nueva, resuelvos administrativos genéricos. Una fila por obligación con frecuencia propia; un
compromiso repetido en el texto y en una tabla resumen se cuenta una vez.

## Supuestos

1. La RCA tiene capa de texto. Las RCA del SEIA posteriores a ~2014 la tienen; las escaneadas se
   detectan (más de 50 % de páginas sin texto) y se rechazan con aviso de aplicar OCR.
2. El número de página relevante es el del PDF (visor), no el impreso, porque es el que permite
   ubicar la cita sin ambigüedad.
3. Una cita es "verificada" si su texto normalizado (minúsculas, sin tildes, sin puntuación salvo
   `% / . ,`) aparece en la página citada o en una vecina con similitud parcial ≥ 85/100.
   Ese margen absorbe saltos de línea y guiones de corte, no paráfrasis.

## Caso de validación

Validación por muestra sobre la RCA de Planta Osorno: se sortean 15 páginas del tramo con obligaciones
(25 a 78, semilla 2026) y se extraen **a mano** con `validacion/manual_<rca>.xlsx` antes de mirar la salida
del modelo. Se emparejan manual y automático (misma página ±1, similitud de texto ≥ 55) y se calculan:

- Recall = manuales encontrados / total manual.
- Precisión = automáticos correctos / automáticos en las páginas sorteadas (más los emparejados).
  Los automáticos sin pareja se revisan a mano: si son compromisos reales que la extracción manual
  omitió, cuentan como correctos.
- Exactitud por campo (página, frecuencia, responsable, medio de verificación) en los pares.

Criterio de aceptación: recall ≥ 85 % y precisión ≥ 85 %,
página correcta ≥ 95 %. Bajo eso, la herramienta solo sirve como borrador y el README lo dirá así.

## Validación complementaria: fichas de la propia RCA

Referencia independiente del modelo: cada ficha numerada de los considerandos 6 a 10 (PAS, normas,
condiciones, compromisos voluntarios, contingencias). Una ficha está cubierta si contiene la cita de algún
compromiso extraído (umbral 85, el mismo de las citas). Una ficha no cubierta cuya "Forma de cumplimiento"
es casi idéntica (≥ 88, el umbral de duplicados) a la de una ficha cubierta se cuenta aparte como "misma
obligación". Mide recall a nivel de ficha, no precisión. Código: `src/rca_extractor/referencia.py`.
Las fichas con "Forma de control y seguimiento: No aplica" se informan aparte y se excluyen del
denominador ajustado, porque no imponen una acción fiscalizable.

## Fuera de alcance

- Interpretar si un compromiso se está cumpliendo (eso requiere evidencia del titular).
- Anexos de la RCA, adendas e ICE: solo se procesa la resolución.
- RCA escaneadas sin OCR.
