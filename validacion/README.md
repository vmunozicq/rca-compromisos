# Validación contra extracción manual

Objetivo: medir cuánto se puede confiar en la matriz automática, comparándola con una extracción hecha
a mano por un ingeniero sobre la misma RCA.

## Pasos

1. Genera la plantilla (ya está creada para la RCA de validación):

   ```bash
   python -m rca_extractor plantilla data/raw/<RCA>.pdf
   ```

2. Abre `validacion/manual_<RCA>.xlsx`, lee las instrucciones y llena la hoja **Manual** leyendo la RCA.
   **No mires la matriz del modelo hasta terminar**, o la validación queda sesgada. Anota los minutos que te tomó:
   es el dato de "tiempo ahorrado" para el README.

3. Corre la evaluación:

   ```bash
   python -m rca_extractor evaluar --manual validacion/manual_<RCA>.xlsx --auto data/processed/<RCA>.json
   ```

   La primera vez crea `revision_<RCA>.xlsx` con los compromisos del modelo que no calzaron con ninguno tuyo.

4. En `revision_<RCA>.xlsx` marca cada fila: *válido (omitido en manual)*, *falso positivo*, *duplicado* o *dudoso*.
   Vuelve a correr el paso 3. El resultado queda en `resultado_<RCA>.md` y `.json`, y la app lo muestra en la pestaña Validación.

## Cómo se calcula

- Emparejamiento 1 a 1: misma página ±1 y similitud de texto ≥ 55 (token set ratio).
- **Recall** = tus compromisos que el modelo encontró / total tuyo.
- **Precisión** = compromisos del modelo emparejados o validados en la revisión / total del modelo.
  También se informa la *precisión estricta* (sin revisión), que es una cota inferior.
- **Exactitud por campo** en los pares: página dentro del rango del modelo; frecuencia, responsable y
  medio de verificación coinciden si ambos están vacíos o tienen similitud ≥ 70.

El test `tests/test_validacion.py` comprueba estas fórmulas con un caso pequeño calculado a mano.
