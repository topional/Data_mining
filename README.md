<div align="center">

---

![Logo de la UPC](https://raw.githubusercontent.com/topional/Data_mining/main/docs/images/upc_logo.png "Universidad Peruana de Ciencias Aplicadas")

Universidad Peruana de Ciencias Aplicadas

Carrera de Ciencias de la Computación

### 1ACC0209

### Data Mining Tools

### NRC

17496

### Informe del Trabajo Final

### Docente

Montoya Cubas, Carlos Fernando

### Proyecto

Predicción del resultado de capacitaciones de servidores civiles en el Perú

### Integrantes

| Código     | Alumno                               |
| :--------: | :----------------------------------: |
| u202413604 | Cueto Ninaja, Ronal Sebastian        |
| u20241e121 | Yparraguirre Aquino Sebastián Alonso |

### Período 202620

### Noviembre 2026

---

</div>

## Problema y alcance del proyecto

Anticipar el riesgo de **desaprobar o retirarse** de una capacitación de SERVIR/ENAP y analizar
qué características se asocian con ese resultado. Una fila representa una participación,
no necesariamente una persona única. `y=0` corresponde a APROBADO y `y=1` a
DESAPROBADO/RETIRADO. Las participaciones acreditadas solo por asistencia se excluyen.

El TP1 inició el análisis con el reporte de **83 930 filas × 20 columnas** y una población de
modelamiento de **36 681 participaciones de 198 ediciones con evaluación**. Esta rama incorpora
históricos, evaluación temporal, perfiles K-Means y una aplicación con API. La evaluación
mensual se limita a **10 323 participaciones con afiliación pública declarada SI**, iniciadas
entre enero y mayo de 2026, con 644 riesgos. SI es una proxy administrativa, no una condición
jurídica confirmada de servidor civil.

El modelo registrado combina al 50 % regresión logística y regresión logística con distancias
a cuatro perfiles K-Means, con corte 0,10 y cinco versiones mensuales. La fecha real de
inscripción no está disponible; el inicio del curso y la disponibilidad de etiquetas son
aproximaciones retrospectivas. La aplicación demuestra el uso del modelo fuera de Jupyter;
no constituye validación institucional ni prospectiva de alertas.

## Documentación

| Documento | Contenido |
|---|---|
| [Definición del problema](docs/definicion-problema.md) | Preguntas, unidad de análisis, objetivo y alcance |
| [Dataset y procedencia](docs/dataset-y-procedencia.md) | Fuentes, variables, calidad, licencia y limitaciones |
| [Metodología](docs/metodologia.md) | Preparación, modelos, particiones y criterio de selección |
| [Resultados e interpretación](docs/resultados.md) | Comparaciones, errores, importancia de variables y conclusiones |
| [Arquitectura y API](docs/arquitectura.md) | Flujo de datos, aplicación, entradas, salidas y rutas HTTP |

## Estructura y orden de ejecución

```text
Data_mining/
├── data/
│   ├── fuentes.json                  # versiones, URL y hashes de los tres reportes
│   ├── ejemplo.csv                   # tres entradas sin etiquetas ni identificadores
│   ├── raw/                          # CSV originales, fuera de Git
│   └── processed/                    # limpieza y predicciones regenerables, fuera de Git
├── notebooks/
│   ├── 01_eda.ipynb                  # preguntas, gráficos y calidad
│   ├── 02_preprocesamiento.ipynb      # limpieza y población inicial
│   ├── 03_separacion_datos.ipynb      # train/test y cinco folds por edición
│   ├── 04_modelamiento.ipynb          # baseline, modelos y evaluación inicial
│   └── 05_evaluacion_temporal.ipynb   # modelo registrado y evaluación mensual
├── src/
│   ├── datos.py                      # esquema, preparación y separación temporal
│   ├── descargar_datos.py            # descarga y verificación SHA-256
│   ├── modelos.py                    # logística, perfiles y combinación mensual
│   ├── entrenar.py                   # reproducción de la configuración fijada
│   ├── evaluar.py                    # métricas sobre la cohorte temporal
│   ├── predecir.py                   # inferencia desde CSV
│   ├── app.py                        # API e interfaz local
│   ├── interfaz.html                 # formulario, CSV y resultados
│   └── utilidades.py                 # integridad de artefactos
├── models/                           # modelo registrado y metadatos incluidos
├── reports/figures/                  # gráficos del análisis y evaluación
├── reports/metrics/                  # métricas iniciales y evidencia temporal consolidada
├── docs/
├── tests/
└── requirements.txt
```

Los notebooks **01 → 02 → 03 → 04** conservan el flujo inicial. Para ejecutar solo el notebook
04 deben existir los archivos de train, test y roles generados por 02 y 03. El notebook **05**
explica el modelo temporal y no necesita ejecutar los anteriores ni reentrenar al abrirlo.
Las poblaciones inicial y temporal son diferentes: sus conteos no se comparan directamente.

## Ejecutar en Windows / Linux

Entorno verificado con **Python 3.14.7**, scikit-learn 1.9.1 y pandas 3.0.6. Los notebooks
originales se desarrollaron con Python 3.13. Se necesita internet para instalar dependencias
y descargar los reportes; la inferencia posterior funciona localmente con el artefacto incluido.

Abrir una terminal en la raíz del repositorio `Data_mining`. Para obtener esta rama:

```bash
git clone --branch feat/tp1-modelamiento-evaluacion https://github.com/topional/Data_mining.git
cd Data_mining
```

### Linux (Bash)

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python src/descargar_datos.py
jupyter notebook notebooks/
```

### Windows (Símbolo del sistema / CMD)

```bat
py -m venv .venv
.venv\Scripts\activate.bat
python -m pip install -r requirements.txt
python src/descargar_datos.py
jupyter notebook notebooks/
```

En Jupyter, reiniciar el kernel y ejecutar las celdas en orden. Guardar el notebook al finalizar
para conservar tablas y gráficos. Para trabajar solo con el análisis inicial, basta descargar
el reporte actual mediante `python src/descargar_datos.py --actual`.

### Aplicación y API

Con el entorno activado:

```bash
python src/app.py --port 8501
```

Abrir **http://127.0.0.1:8501**, cargar los ejemplos o subir un CSV y calcular las alertas.
No requiere descargar los reportes originales ni reentrenar. La API admite JSON mediante
`POST /api/predecir` y CSV mediante `POST /api/csv`; el esquema está en `GET /api/esquema`.

Las nueve entradas son `DEPARTAMENTO`, `NIVEL_GOBIERNO`, `TRABAJA_ENTIDAD_PUBLICA`,
`TIPO_CAPACITACION`, `MODALIDAD`, `TIPO_CONVOCATORIA`, `NOMBRE_CAPACITACION`,
`HORAS_ACADEMICAS` e `INICIO`. Las fechas aceptan `YYYY-MM-DD` o `YYYYMMDD`.
No incluir etiquetas, nombres de personas ni documentos de identidad. El sistema admite
solo SI y enero–mayo de 2026; rechaza meses sin versión registrada.

También se puede predecir desde la terminal:

```bash
python src/predecir.py --entrada data/ejemplo.csv --salida data/processed/predicciones_ejemplo.csv
```

Comprobaciones del proyecto:

```bash
python -m unittest discover -s tests -q
```

Las **18 pruebas** verifican particiones temporales, exclusión de etiquetas, estabilidad de
perfiles, validación de entradas, artefacto persistido y rutas HTTP. Se ejecutaron también en
una copia limpia sin CSV originales ni scripts de rondas retiradas. Las rutas se comprueban
en memoria; el arranque TCP y el navegador deben verificarse en el equipo de ejecución.

## Descarga y trazabilidad de datos

Fuente: [Reporte de Servidores Civiles Capacitados — SERVIR](https://www.datosabiertos.gob.pe/dataset/reporte-de-servidores-civiles-capacitados).

| Archivo | Filas originales | Período descrito |
|---|---:|---|
| `Dataset_ENAP_2025.csv` | 56 873 | Mayo 2024–mayo 2025 |
| `BD_Junio_Noviembre_2025.csv` | 142 441 | Junio–noviembre 2025 |
| `Dataset_ENAP_RSCC_Dic_2025_May_2026.csv` | 83 930 | Diciembre 2025–mayo 2026 |

[data/fuentes.json](data/fuentes.json) registra URL, ruta, filas, fecha de catálogo y SHA-256
de cada versión. El script verifica los archivos existentes y descarga los que faltan.
Si el proveedor cambia los bytes, detiene el proceso; no sustituye silenciosamente la versión
utilizada. No usa muestras parciales ni respaldo automático en Google Drive.

Los originales y derivados por participación se excluyen de Git. El modelo registrado
`models/modelo.joblib` sí está incluido, junto con su hash y decisión en
[models/metadata.json](models/metadata.json). Los ejemplos contienen únicamente predictoras.

## Evaluación reproducible

### Análisis inicial

Train tiene 29 336 filas / 158 ediciones y test 7345 / 40. Se conservan cinco folds mediante
`PredefinedSplit` de `FOLD`, sin ediciones compartidas entre particiones. Se comparan
**DummyClassifier, regresión logística, árbol de decisión y random forest**, utilizando
`ColumnTransformer` y `Pipeline`. Imputación, escalado y categorías se ajustan solo con train.

La selección inicial usa AP media y el umbral se fija por máximo F1 OOF de train. Esa F1 tiene
sesgo de selección. El test inicial ya fue observado y no constituye una nueva prueba externa.
AP resume precision–recall y no se confunde con integración trapezoidal ni accuracy.

### Evaluación temporal del modelo registrado

Se usan cinco orígenes mensuales. Train contiene cursos iniciados antes de los dos meses
reservados y etiquetas disponibles según la proxy antes del origen. No comparte ediciones
con calibración ni evaluación. El corte registrado es fijo 0,10, sin recalibración durante
inferencia. El entrenamiento usa la población disponible amplia y la evaluación se limita a SI.

Para reproducir la configuración fijada sin sustituir el modelo registrado:

```bash
python src/entrenar.py --salida models/reentrenado.joblib
python src/evaluar.py --modelo models/reentrenado.joblib --salida reports/metrics/evaluacion_reentrenado.json
```

Para evaluar el artefacto incluido:

```bash
python src/evaluar.py
```

La evaluación reconstruye la cohorte desde los CSV verificados y guarda métricas y predicciones.
El reentrenamiento reprodujo los **10 323 scores y las mismas alertas**, con tolerancia absoluta
1e-12. Evidencia en [reproducibilidad.json](reports/metrics/reproducibilidad.json).
Estos comandos reproducen el modelo fijado, no todas las búsquedas históricas descartadas.

## Resultados de esta rama

Comparación sobre las mismas 10 323 participaciones SI y 644 riesgos:

| Alternativa | Riesgos detectados | Falsas alertas | Precisión | Recall | F1 |
|---|---:|---:|---:|---:|---:|
| Referencia temporal anterior | 366 | 2203 | 14,25 % | 56,83 % | 0,22782 |
| Logística de control | 367 | 1884 | 16,30 % | 56,99 % | 0,25354 |
| **Logística + perfiles registrada** | **366** | **1775** | **17,09 %** | **56,83 %** | **0,26284** |

La combinación reduce 428 falsas alertas (19,43 %) frente a la referencia anterior manteniendo
el número agregado de detecciones. Frente al control actual conserva 357 TP, añade 9 y pierde
10: reduce 109 FP y una detección neta. No detecta exactamente los mismos casos.

Se eligió como mínimo FP conservando al menos 366 TP entre 181 combinaciones registradas,
incluidas repeticiones y alias. El criterio se fijó después de examinar 2026 y no había superado
la regla original de promoción con 2025: **no demuestra superioridad estadística o futura**.
Si se requieren 367 detecciones, el control es el mínimo FP observado.

De 2141 alertas, 366 corresponden a riesgos observados; se omiten 278 riesgos. Se detectan
360 de 631 desaprobaciones y 6 de 13 retiros. AP es 0,17691. Las tablas consolidadas,
el análisis de errores y las precauciones de interpretación están en
[Resultados](docs/resultados.md) y [reports/metrics/](reports/metrics/).

## Estado del proyecto

- [x] Problema, fuentes, EDA, calidad y preparación documentados.
- [x] Separación por edición, baseline y modelos iniciales ejecutados.
- [x] Incorporación de históricos y evaluación temporal mensual.
- [x] Logística y perfiles K-Means integrados en el modelo registrado.
- [x] Métricas, diagnósticos de errores e interpretación global documentados.
- [x] Modelo, transformaciones, API e interfaz local incluidos.
- [x] README, dependencias y pruebas de reproducción actualizados.
- [ ] Consolidar tabla explícita de evolución TP1 → TF1 y matriz de decisiones de herramientas.
- [ ] Completar la trazabilidad reproducible de las comparaciones principales y la interpretación.
- [ ] Profundizar ejemplos concretos de errores para la sustentación.
- [ ] Verificar la demostración en navegador y la aceptación de Tornado como alternativa académica.
- [ ] Preparar la presentación final y la sustentación de 12 minutos.

## Limitaciones principales

Disponibilidad de resultados aproximada por fin/catálogo; fecha real de inscripción desconocida;
versiones públicas históricas no reconstruidas; participaciones sin identificador estable;
selección repetida sobre 2026 conocido; pocos retiros y scores sin calibración prospectiva.
El 82,92 % de los riesgos comparte entradas idénticas con algún aprobado. La precisión observada
sigue siendo baja. Las asociaciones e importancias no son causas ni prueban que una intervención
evitaría el desenlace. La validación en un período independiente queda como trabajo futuro.

## Uso de IA generativa

Se utilizó Codex como apoyo para código, experimentación, pruebas y documentación. El equipo
es responsable de revisar, explicar y sustentar las decisiones, resultados y limitaciones.

## Licencia y atribución

Datos: © Autoridad Nacional del Servicio Civil (SERVIR), Plataforma Nacional de Datos Abiertos,
bajo [Open Data Commons Attribution License (ODC-By)](https://opendatacommons.org/licenses/by/1-0/).
