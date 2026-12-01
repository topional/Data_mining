# Evolución del proyecto: TP1 → TF1

El TP1 se evaluó favorablemente. El docente sugirió ampliar la investigación con otra fuente de datos
para unificar información, ampliar categorías y localizar nuevos parámetros de los servidores públicos.
Los cambios del TF1 responden a esa retroalimentación y a debilidades detectadas con evidencia propia.

| Elemento | TP1 | TF1 | Motivo del cambio |
|---|---|---|---|
| Datos | Un reporte SERVIR (dic-2025–may-2026), 36 681 participaciones evaluadas | Tres reportes SERVIR verificados por SHA-256 (may-2024–may-2026) + indicadores distritales PNUD/INEI/CEPLAN (`data/fuentes_externas.json`) | Más historia para entrenar por meses; retroalimentación docente sobre otra fuente |
| Preparación | Limpieza en notebook 02; población con ediciones evaluables | Limpieza centralizada en `src/datos.py`; armonización de columnas entre reportes; una versión por edición; disponibilidad de etiquetas aproximada por fin/catálogo; unión territorial jerárquica (distrito → capital provincial → capital departamental) | Unir reportes con nombres y categorías distintos sin fuga ni duplicar ediciones |
| Variables | 9 entradas administrativas del curso y afiliación | 11 entradas (+ PROVINCIA y DISTRITO de la entidad) que generan 6 indicadores territoriales (IDH 2019, pobreza total y extrema, densidad, altitud, vulnerabilidad alimentaria), macrorregión y nivel de unión; distancias a perfiles K-Means | El 82,9 % de los riesgos tenía entradas idénticas a un aprobado: hacía falta información nueva. El diccionario oficial indica que la ubicación es la de la entidad; no hay identificador personal |
| Separación | Train/test por edición (80/20) y 5 folds predefinidos | Cinco orígenes mensuales de desarrollo (ago–dic 2025) y cinco de holdout (ene–may 2026); sin ediciones compartidas; etiqueta disponible antes del origen | El uso real es anticipar cursos aún no terminados; la división por edición no respetaba el tiempo |
| Modelo(s) | Dummy, logística, árbol, random forest | Optuna sobre logística (C, class_weight, k perfiles, peso, territorio) y HistGradientBoosting; referencias fijas evaluadas igual | Comparación justa y trazable; el modelo intermedio se eligió con búsquedas manuales |
| Modelo final | Random forest con umbral F1 OOF | Logística C=9,98 + logística con 7 perfiles K-Means (peso 0,63) con contexto territorial; umbral 0,312 (máximo F1 de desarrollo) | Mejor AP media en 2025 (0,1094 vs 0,0966 del control) |
| Métricas | AP para elegir; F1 para el umbral; matriz de confusión en test | AP media por origen para elegir; F1 de desarrollo para el umbral; holdout con AP agrupada, TP/FP/FN, comparación con igual número de alertas | Separar calidad del ranking de la decisión de corte |
| Selección | Test observado una vez | Protocolo pre-registrado (`reports/metrics/protocolo_tf.json`); holdout 2026 ejecutado una vez y bloqueado por código | El modelo intermedio fijó su regla tras mirar 2026; había sesgo de selección |
| Experimentos | Tablas CSV de folds | MLflow (SQLite local) por trial + `reports/metrics/experimentos_tf.csv` versionado | Saber qué configuración produjo cada resultado |
| Técnica adicional | — | K-Means (perfiles de oferta) justificado con silueta/codo y PCA 2D | Resumir combinaciones de curso; la silueta baja (≈0,24) muestra que son prototipos, no grupos naturales |
| Interpretabilidad | Importancia de entradas del árbol | SHAP exacto global y local sobre el sistema final; contribución por modalidad e IDH | Explicar el modelo final en las variables originales, incluida la mezcla mensual |
| Errores | Errores por edición y segmento en test | Casos concretos (VP, FP, FN), segmentos por mes, modalidad, macrorregión, nivel de unión y sexo (auditoría), deriva por curso, tabla de hipótesis evidencia/especulación | Rúbrica TF: proponer causas y separar evidencia de especulación |
| Despliegue | — | FastAPI + uvicorn con interfaz HTML, `/docs`, validación de entradas; Dockerfile de contingencia | Herramienta del curso para servicios de inferencia (el intermedio usaba Tornado) |
| Reproducibilidad | Notebooks 01–04 | Scripts `descargar_datos.py` → `experimentar.py` → `entrenar.py` → `evaluar.py`; 21 pruebas; reentrenamiento idéntico en la misma plataforma | Reproducir sin abrir notebooks |

## Qué cambió en los resultados

- **TP1 (otra población, test por edición):** RF detectó 168 de 435 riesgos con 677 FP (AP 0,2217).
- **Modelo intermedio (cohorte SI ene–may 2026):** 366 de 644 con 1775 FP, con corte 0,10 elegido mirando 2026.
- **Modelo TF (misma cohorte, evaluación única):** 40 de 644 con 112 FP (precisión 26,3 %, recall 6,2 %), AP 0,1762.

El ranking del modelo TF es equivalente al del intermedio: con el mismo número de alertas detectan casi
los mismos riesgos (40 vs 38 con 152 alertas; 351 vs 366 con 2141). La diferencia operativa viene del
**umbral**: el de 2025 resultó conservador en 2026. El TF no "mejora la métrica": mejora la **validez**
del resultado, porque ya no depende de haber mirado el período evaluado.
