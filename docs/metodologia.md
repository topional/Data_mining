# Metodología

## Análisis inicial (TP1)

Los notebooks 01–04 cubren EDA, limpieza y partición por edición, y comparan DummyClassifier, regresión
logística, árbol y random forest. Train tiene 29 336 filas (158 ediciones) y test 7345 (40 ediciones),
sin ediciones compartidas. Se usan cinco folds predefinidos, AP para elegir modelo y F1 OOF para el umbral.
Esa población difiere de la cohorte temporal SI, así que sus conteos no se comparan directamente.

## Preparación de datos del TF

1. `descargar_datos.py` verifica por SHA-256 los tres reportes SERVIR y la tabla distrital externa.
2. `leer_fuentes()` armoniza nombres de columnas, normaliza texto (mayúsculas, sin tildes ni espacios
   dobles) y filtra estados sin evaluación, fechas incoherentes, horas inválidas y fines posteriores al
   catálogo.
3. Las ediciones del reporte actual se excluyen de los históricos, y se conserva una versión por edición.
4. Disponibilidad de la etiqueta: fin del curso en el reporte actual y máximo entre fin y fecha de
   catálogo en los históricos. Es una aproximación retrospectiva.
5. `ContextoTerritorial` une (departamento, provincia, distrito) de la **entidad** con la tabla distrital.
   Si no hay coincidencia exacta usa el distrito capital de la provincia y luego el del departamento, con
   alias (`LIMA METROPOLITANA/LIMA PROVINCIAS → LIMA`, `CUZCO → CUSCO`). La tabla viaja dentro del
   artefacto, no usa desenlaces y deja `NINGUNO` cuando no hay ubicación (extranjero o "NO INDICA" en
   departamento).

## Protocolo de selección (pre-registrado)

`reports/metrics/protocolo_tf.json` se escribió antes de correr la búsqueda. Fija:

- **Desarrollo:** orígenes 2025-08 a 2025-12. Train: inicio antes de origen − 2 meses y etiqueta
  disponible antes del origen. Evaluación: participaciones SI que inician en el mes del origen, de
  cualquier reporte (`particionar_desarrollo`). Sin ediciones compartidas.
- **Objetivo Optuna:** AP media entre orígenes. Sampler TPE con semilla 42, 40 trials y poda por mediana.
- **Espacio:** familia (logística | HGB), territorio sí/no; en logística C, class_weight, k ∈ {0, 2…8} y
  peso de perfiles; en HGB learning_rate, max_leaf_nodes y min_samples_leaf.
- **Referencias** evaluadas con el mismo protocolo: Dummy, logística control, configuración intermedia y
  logística con territorio.
- **Umbral:** máximo F1 sobre las predicciones agrupadas de desarrollo.
- **Holdout:** orígenes 2026-01 a 2026-05 con `particionar()`, evaluados una sola vez. `experimentar.py
  holdout` se niega a repetirlo y comprueba que el protocolo no cambió (hash).

## Modelo registrado

Cada versión mensual promedia dos regresiones logísticas multiclase (aprobado, desaprobado, retirado)
con C=9,98:

- La primera usa horas, mes, año, siete categóricas y el contexto territorial.
- La segunda añade distancias a 7 perfiles K-Means. Los perfiles se calculan sin nombre del curso, año
  ni desenlaces.

El peso es 0,37 para la primera y 0,63 para la segunda. El score de riesgo suma desaprobación y retiro, y
la alerta usa el corte 0,312. Imputación, escala, codificación, centros y coeficientes se ajustan solo
con el train de cada ventana.

## Seguimiento

MLflow (`mlflow.db`, `mlruns/`, fuera de Git) registra cada trial con sus parámetros, la AP por origen,
el commit y los hashes de las fuentes. `experimentos_tf.csv` es la copia versionada; el notebook 06
comprueba que coincide con MLflow. Para explorarlo: `mlflow ui --backend-store-uri sqlite:///mlflow.db`.

## Límites metodológicos

- 2026 ya había sido observado por el modelo intermedio. El protocolo evita que vuelva a influir en la
  selección, pero no lo convierte en una muestra virgen.
- La fecha real de inscripción no existe en los datos.
- Los indicadores territoriales son de 2018–2020 y describen el distrito de la entidad.
- La reproducción exacta se garantiza en la misma plataforma; entre sistemas operativos los scores
  varían hasta ~0,004.
