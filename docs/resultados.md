# Resultados e interpretación

## Comparación temporal sobre la misma cohorte

Las 10 323 participaciones SI contienen 644 riesgos: 631 desaprobaciones y 13 retiros.

| Alternativa | TP | FP | FN | TN | Precisión | Recall | F1 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Referencia temporal anterior | 366 | 2203 | 278 | 7476 | 14,25 % | 56,83 % | 0,22782 |
| Logística de control | 367 | 1884 | 277 | 7795 | 16,30 % | 56,99 % | 0,25354 |
| Logística + perfiles registrada | 366 | 1775 | 278 | 7904 | 17,09 % | 56,83 % | 0,26284 |

La combinación es la de menor FP entre las 181 alternativas registradas que conservan al
menos 366 TP. Respecto al control conserva 357 TP, añade 9 y pierde 10; la diferencia neta
es una detección menos y 109 falsas alertas menos. Si se exigen 367 detecciones, el control
es el de menor FP observado. No se afirma que el modelo elegido conserve todos los mismos casos.

El modelo detecta 360 desaprobaciones y 6 retiros. El soporte de retiro es demasiado pequeño
para afirmar un resultado estable. De 2141 alertas, 1775 son falsas; hay 278 riesgos omitidos.
AP es 0,17691. El resultado mejora el intercambio elegido, pero la precisión es baja.

## Qué aportaron las alternativas

La ampliación histórica produjo mejoras pequeñas en ranking. La calibración y la recencia
no mostraron una ventaja que se transfiriera de forma consistente. MLP y nuevas afinaciones
de perfiles tampoco demostraron superioridad simultánea en detección y falsas alertas.
El contexto temático público recuperó más casos con más FP. El proyecto conserva la tabla
consolidada de estas comparaciones, no todas las predicciones, modelos y reportes intermedios.

## Interpretación

Permutar cada entrada dentro del mismo mes tres veces, manteniendo fecha y versión, reduce
AP en promedio 0,0580 para nombre del curso, 0,0504 para modalidad y 0,0281 para convocatoria.
Son las asociaciones más fuertes de esta comprobación; no son causas. Nivel de gobierno
presenta caída 0,0052 y horas 0,0043. Departamento y tipo presentan pequeñas caídas negativas.
SI es constante en la cohorte y su importancia cero no significa irrelevancia en otra población.
No se permuta la fecha porque cambiaría la versión del modelo.

El 82,92 % de los riesgos comparte entradas idénticas con al menos un aprobado: estas
variables no permiten distinguir todos los desenlaces. Nuevas afinaciones no sustituyen
información individual previa que el reporte no contiene.

Las tablas `importancia_variables.csv`, `errores_por_curso.csv`, `errores_por_mes.csv` y
`desenlaces.csv`, en `reports/metrics/`, conservan diagnósticos descriptivos del modelo.
No se usaron para fijar nuevos umbrales por curso. La evaluación reproducible actual se guarda
en `evaluacion_temporal.json`; la decisión y hash están en `models/metadata.json`.

## Antecedente del análisis inicial

En el test original del TP, el RF detectó 168 de 435 riesgos con 677 FP; la logística de la
primera ampliación detectó 344 con 1474 FP. Su F1 pasó de 0,2625 a 0,3054 y AP de 0,2217 a
0,2315. Esa población es distinta: sus conteos no se comparan con la tabla temporal anterior.
Los notebooks iniciales conservan el análisis original y sus métricas en `reports/metrics/`.

El modelo registrado sirve para explorar la solución realizada. La selección posterior a
observar 2026, la disponibilidad aproximada de etiquetas, la falta de información individual
y la precisión limitada impiden presentarlo como predictor institucional validado.
