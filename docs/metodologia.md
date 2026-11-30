# Metodología

## Análisis inicial

Los notebooks 01–04 realizan EDA, limpieza, partición por edición y comparación de
DummyClassifier, regresión logística, árbol y random forest. Train tiene 29 336 filas y
158 ediciones; test tiene 7345 filas y 40 ediciones. Ninguna edición cruza particiones.
Se utilizan cinco folds predefinidos de entrenamiento, AP para elegir modelo y F1 OOF para
fijar umbral. El test inicial ya fue observado: no constituye una nueva prueba externa.

La población inicial y su criterio administrativo difieren de la cohorte temporal SI.
Sus métricas se conservan como antecedentes, sin comparar directamente los conteos.

## Modelo registrado

Se evaluaron históricos, descomposición de desenlaces, calibración, recencia, texto,
MLP, perfiles K-Means y contexto temático público. La tabla consolidada
`reports/metrics/comparacion_modelos.csv` conserva 181 combinaciones comparables de
método y umbral, incluidas repeticiones del control y alias de reproducción.
Es evidencia histórica de las rondas realizadas, no 181 modelos independientes ni un comando
para regenerar todas las búsquedas descartadas. El código activo reproduce el modelo fijado.

Cada versión mensual combina dos regresiones logísticas multiclase sin balanceo, C=1 y
máximo 2000 iteraciones. Ambas usan horas, mes, año y siete variables categóricas. La segunda
añade distancias a cuatro perfiles K-Means (semilla 42, diez inicializaciones). La geometría
de los perfiles excluye nombre del curso, año y desenlaces. La imputación, escala, categorías,
centros y coeficientes se aprenden solamente con entrenamiento.

Los scores de las dos regresiones se promedian al 50 %. El score de riesgo suma desaprobación
y retiro. La alerta usa corte fijo 0,10. No se ajustan pesos o umbrales durante la inferencia.

## Evaluación mensual

Se usan cinco orígenes: enero–mayo de 2026. Para cada origen:

1. Train incluye cursos iniciados antes de los dos meses reservados y con resultados
   disponibles según la proxy antes del origen. Puede incluir etiquetas conocidas durante
   esos dos meses; no se simula que ya fueran conocidas al comenzar el período reservado.
2. Se reservan los dos meses previos para calibración; ninguna edición se comparte con train
   o evaluación. El modelo registrado usa corte fijo, sin recalibración con ese conjunto.
3. Se evalúan participaciones SI iniciadas en el mes correspondiente. El entrenamiento usa
   la población disponible amplia; la guarda SI limita la inferencia y la evaluación declarada.
4. Se reportan TP, FP, FN, TN, precisión, recall, F1 y AP. Las versiones mensuales se almacenan
   juntas; no se atribuyen los cinco resultados a un único modelo estático.

## Selección y límites

Al cierre se adoptó minimizar FP conservando al menos las 366 detecciones de la referencia
anterior. El mínimo registrado es 1775 FP. La regla se fijó tras examinar 2026: la mezcla no
había superado la regla original de promoción con 2025. Por ello, el resultado es retrospectivo
y no demuestra superioridad estadística o futura después de toda la búsqueda.

La fecha de inscripción real y versiones públicas históricas no están disponibles. No hay
validación prospectiva independiente ni identificadores fiables para antecedentes individuales.
La confirmación requiere un período independiente y una política de alertas fijada antes de
observar sus etiquetas.
