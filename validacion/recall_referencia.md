# Recall parcial contra las fichas de la propia RCA

Generado con `python -m rca_extractor referencia`. Método y límites en `src/rca_extractor/referencia.py`: cada ficha numerada de los considerandos 6 a 10 (PAS, normas, condiciones, compromisos voluntarios, contingencias) es una unidad de referencia escrita por la autoridad, cortada con expresiones regulares fijas. Una ficha queda cubierta si contiene la cita textual de al menos un compromiso extraído (similitud ≥ 85). Mide si el extractor dejó fichas completas sin ningún compromiso; no mide precisión ni omisiones dentro de una ficha cubierta.

| RCA | Fichas | Cubiertas | Recall bruto | Sin fichas "control: No aplica" | + misma obligación ya extraída en otra ficha |
| --- | --- | --- | --- | --- | --- |
| RCA_20230100158_Camanchaca | 62 | 46 | 74.2 % | 78.0 % (46/59) | 91.5 % (54/59) |
| RCA_2159859806_Vina_MontGras | 81 | 70 | 86.4 % | 88.6 % (70/79) | 93.7 % (74/79) |
| RCA_20231000118_Planta_Osorno | 62 | 44 | 71.0 % | 71.0 % (44/62) | 77.4 % (48/62) |

| Considerando | RCA_20230100158_Camanchaca | RCA_2159859806_Vina_MontGras | RCA_20231000118_Planta_Osorno |
| --- | --- | --- | --- |
| Permisos ambientales sectoriales | 6/7 | 6/6 | 4/4 |
| Normativa aplicable | 23/38 | 31/42 | 31/44 |
| Condiciones o exigencias | 2/2 | 1/1 | — |
| Compromisos ambientales voluntarios | 4/4 | 5/5 | 1/2 |
| Plan de contingencias | 11/11 | 27/27 | 8/12 |

## Fichas sin compromiso · RCA_20230100158_Camanchaca

| Ficha | Pág. | Título | Situación |
| --- | --- | --- | --- |
| C6-04 | 53 | PAS 138. Permiso para la construcción, reparación, modificación y ampliación de  | **Sin cubrir** |
| C7-01 | 62 | Norma: D.S. N° 233/1981 MINVU. Plan Regulador Comunal de | Forma de control: No aplica |
| C7-04 | 65 | Norma: D.S. N° 47/92 MINVU. Ordenanza General de la Ley | Misma forma de cumplimiento que C7-02 (cubierta) |
| C7-05 | 65 | Norma: D.S. N° 55/94 MTT. Establece Normas de emisión | Misma forma de cumplimiento que C7-06 (cubierta) |
| C7-07 | 66 | Norma: D.S. N° 4/94 MTT. Establece Normas de emisión de | Misma forma de cumplimiento que C7-06 (cubierta) |
| C7-10 | 67 | Norma: D.S. Nº 158/80 MOP. Fija el Peso Máximo de los | Misma forma de cumplimiento que C7-11 (cubierta) |
| C7-16 | 71 | Norma: D.S. N° 594/99 MINSAL. Reglamento sobre condiciones | Misma forma de cumplimiento que C7-14 (cubierta) |
| C7-17 | 72 | Norma: D.S. N° 594/99 MINSAL. Reglamento sobre condiciones | **Sin cubrir** |
| C7-18 | 72 | Norma: DFL. N° 725/67, MINSAL. Código Sanitario | **Sin cubrir** |
| C7-21 | 75 | Norma D.S. N° 594/99 MINSAL. Reglamento sobre condiciones | **Sin cubrir** |
| C7-22 | 76 | Norma: D.S. N° 594/99 MINSAL. Reglamento sobre condiciones | **Sin cubrir** |
| C7-23 | 76 | Norma: DFL N° 725/67 MINSAL. Código Sanitario | Misma forma de cumplimiento que C7-20 (cubierta) |
| C7-29 | 79 | Norma: D.S. 430/1991 MINECON. Fija el texto refundido, | Misma forma de cumplimiento que C7-30 (cubierta) |
| C7-33 | 83 | Norma: D.Ex. N° 225/1995 MINECON. Establece medidas de | Forma de control: No aplica |
| C7-34 | 83 | Norma: D.Ex. N°202100004/2021 MINECON. Renueva Veda | Forma de control: No aplica |
| C7-38 | 85 | Norma: D.S. N° 484/90 MINEDUC. Reglamento de la Ley | Misma forma de cumplimiento que C7-37 (cubierta) |

## Fichas sin compromiso · RCA_2159859806_Vina_MontGras

| Ficha | Pág. | Título | Situación |
| --- | --- | --- | --- |
| C7-01 | 228 | Norma Constituye el marco legal básico de toda la normativa ambiental del país, | **Sin cubrir** |
| C7-02 | 229 | Norma | **Sin cubrir** |
| C7-05 | 231 | Norma Oficio C.R. N° 0153, de fecha 20.10.2008, adjunta expediente tramitado que | Forma de control: No aplica |
| C7-08 | 234 | Norma D.S. N°55/1994, del Ministerio de Transporte y Telecomunicaciones, que | Misma forma de cumplimiento que C7-09 (cubierta) |
| C7-11 | 236 | Norma D.S. N°4/1994 Ministerio de Transporte y Telecomunicaciones. Establece | **Sin cubrir** |
| C7-13 | 237 | Norma D.S. N°1/2021, del MMA, que establece el Plan de Descontaminación | Forma de control: No aplica |
| C7-17 | 243 | Norma NCH 1333, Oficializada Mediante D.S. N°867/1978 del Ministerio de Obras | Misma forma de cumplimiento que C7-15 (cubierta) |
| C7-29 | 251 | Norma Ley N° 19.473 Ministerio de Agricultura. Sustituye texto de la Ley N° 4601 | **Sin cubrir** |
| C7-32 | 255 | Norma D.S. N° 484/1991, del Ministerio de Educación, Reglamento Sobre | Misma forma de cumplimiento que C7-31 (cubierta) |
| C7-33 | 256 | Norma D.F.L. N° 725/1968 Ministerio de Salud. | Misma forma de cumplimiento que C7-34 (cubierta) |
| C7-40 | 261 | Norma D.S. N°116/2002, del Ministerio de Transportes y Telecomunicaciones. | **Sin cubrir** |

## Fichas sin compromiso · RCA_20231000118_Planta_Osorno

| Ficha | Pág. | Título | Situación |
| --- | --- | --- | --- |
| C7-01 | 46 | Norma Ley Nº19.300/1994 (modificada por la Ley 20.417) | **Sin cubrir** |
| C7-02 | 46 | Norma D.S. N°40 de 2010. Reglamento del SEIA | **Sin cubrir** |
| C7-03 | 47 | Norma D. S. N°30/2012, del Ministerio del Medio Ambiente. Aprueba Reglamento sob | **Sin cubrir** |
| C7-20 | 54 | Norma D.S. N°47/2015. Establece Plan de Descontaminación Atmosférica para la | Misma forma de cumplimiento que C7-24 (cubierta) |
| C7-22 | 55 | Norma D.F.L. N°725/1967. Código Sanitario | Misma forma de cumplimiento que C7-23 (cubierta) |
| C7-26 | 58 | Norma D.S. N°43/2015. Reglamento de Almacenamiento de Sustancias Peligrosas | **Sin cubrir** |
| C7-27 | 58 | Norma Chilena N° 382:2013, Mercancías Peligrosas - Clasificación (NCh | Misma forma de cumplimiento que C7-25 (cubierta) |
| C7-31 | 60 | Norma D.F.L. N°725/1967. Código Sanitario | **Sin cubrir** |
| C7-32 | 60 | Norma D.F.L. N°725/1967. Código Sanitario | **Sin cubrir** |
| C7-35 | 62 | Norma D.S. N°1/2013. Aprueba Reglamento del Registro de Emisiones y Transferenci | Misma forma de cumplimiento que C7-19 (cubierta) |
| C7-39 | 64 | Norma Decreto Exento (MINECON) N°461/1995. Establece los requisitos que deben | **Sin cubrir** |
| C7-42 | 65 | Norma D.S. N°5/1998. Aprueb a Reglamento de la Ley de Caza | **Sin cubrir** |
| C7-44 | 66 | Norma D.S. N°484/1991. Reglamento de la Ley N°17288. Sobre Monumentos | **Sin cubrir** |
| C8-02 | 69 | 8.2. CAV “Monitoreo biota acuática y fauna íctica” | **Sin cubrir** |
| C9-03 | 72 | 9.3. Desborde de cauces cercanos al Proyecto | **Sin cubrir** |
| C9-10 | 76 | 9.10. Rotura de estanques y/o tuberías de la Planta de Tratamiento de RILes | **Sin cubrir** |
| C9-11 | 77 | 9.11. Falla de equipos críticos de la Planta de Tratamiento de RILes | **Sin cubrir** |
| C9-12 | 77 | 9.12. Rebalse y/o contaminación del efluente a tratar | **Sin cubrir** |
