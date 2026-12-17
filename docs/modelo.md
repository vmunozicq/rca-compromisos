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
5. PAS con exigencias concretas, **incluidas las condiciones descritas en su contenido técnico** (capacidad,
   ubicación o forma de almacenamiento, recirculación, destino de residuos), aunque estén redactadas como
   descripción ("serán almacenados en un estanque de 2 m³"). Decisión de Vicente, 2026-12-17: lo que el PAS
   aprueba obliga al titular y la SMA lo fiscaliza.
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

## Segunda pasada (aprobada por Vicente, 2026-12-16)

Motivo: en la muestra de Osorno quedaron 6 omisiones reales de 31. Dos estaban en fichas de normativa que
quedaron sin ningún compromiso (7.3.22 y 7.3.29); cuatro, en páginas con varias medidas en prosa o en tablas
de medidas preventivas (págs. 39 y 45), donde se tomaron unas y se dejaron otras.

Después de la primera extracción, `python -m rca_extractor revisar` lista las páginas a releer:

1. **Fichas sin cubrir.** Toda ficha de PAS, normativa, condiciones, CAV o contingencias sin compromiso
   asociado, salvo las de control "No aplica" o con la misma forma de cumplimiento que una ficha cubierta.
   El tema de cada considerando se reconoce por su primera frase, así sirve para EIA y DIA.
2. **Páginas densas.** Se cuentan las expresiones de obligación de la página (verbos en futuro: "deberá",
   "se + verbo en futuro", "contará", "mantendrá", "dispondrá", "realizará", "implementará", "efectuará",
   "ejecutará", "instalará", "retirará", "informará"; pasiva y presente de forma: "será(n) + participio",
   "es/son + participio" y "se + verbo en presente" dentro de las fichas de PAS; y "prohibido", "no se podrá"). La página se relee si
   esas expresiones superan en 3 o más al doble de los compromisos que la citan.

La relectura aplica el mismo criterio de compromiso de arriba; la lista solo dice dónde mirar. Las
expresiones y la regla son una heurística: en Osorno marcan 39 de 79 páginas, incluidas las 4 donde
estaban las omisiones, pero también páginas descriptivas de los considerandos 1 a 4.

3. **Una fila por riesgo en contingencias.** Cada ficha de riesgo del plan de contingencias se registra por
   separado, citada en su ficha y con su número en `seccion_rca`, aunque repita medidas de otro riesgo
   (cada riesgo se fiscaliza por separado). La deduplicación no fusiona filas de contingencia de fichas
   distintas. Antes se agrupaban y 5 compromisos de la muestra quedaron citados en otra página.

Validación de la segunda pasada: la segunda pasada se hace y se guarda **antes** de sortear una muestra **nueva** de 15 páginas de Osorno, sorteada entre las del tramo
25 a 78 que no estaban en la primera muestra, leída a mano antes de ver la salida. Mismo criterio de
aceptación. Las 15 páginas originales ya no sirven para medir la mejora, porque la regla se diseñó mirándolas.

Resultado (muestra 2, semilla 2027, leída a mano por un colega: 23 compromisos): v2 recall 78,3 %,
precisión 86,4 %, página correcta 88,9 %. No cumple el criterio de aceptación en recall ni en página;
la herramienta sigue siendo un borrador con revisión humana. Las 5 omisiones de v2 eran condiciones
descritas en PAS; tras la decisión de contarlas (criterio 5), v3 las encuentra, pero eso se midió en
la misma muestra y no es independiente: medir v3 requiere una muestra nueva (idealmente de otra RCA).

## Fuera de alcance

- Interpretar si un compromiso se está cumpliendo (eso requiere evidencia del titular).
- Anexos de la RCA, adendas e ICE: solo se procesa la resolución.
- RCA escaneadas sin OCR.
