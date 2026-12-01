<div align="center">

---

![Logo de la UPC](docs/images/upc_logo.png "Universidad Peruana de Ciencias Aplicadas")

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

Anticipar el riesgo de **desaprobar o retirarse** de una capacitación de SERVIR/ENAP y analizar qué
características se asocian con ese resultado. Cada fila es una participación, no necesariamente una
persona única. `y=0` es APROBADO y `y=1` es DESAPROBADO o RETIRADO; las participaciones acreditadas solo
por asistencia se excluyen.

El TP1 analizó el reporte dic-2025–may-2026 (36 681 participaciones de 198 ediciones con evaluación).
El TF1 añade:

- dos reportes históricos de SERVIR;
- una **fuente externa** de indicadores distritales (IDH, pobreza, densidad, vulnerabilidad alimentaria)
  unida por la ubicación de la entidad;
- un protocolo de selección pre-registrado con Optuna y MLflow;
- SHAP;
- una API FastAPI.

La evaluación final es una **única** evaluación sobre 10 323 participaciones con afiliación pública
declarada SI, iniciadas entre enero y mayo de 2026, con 644 riesgos.

## Documentación

| Documento | Contenido |
|---|---|
| [Definición del problema](docs/definicion-problema.md) | Preguntas, unidad de análisis, objetivo y alcance |
| [Dataset y procedencia](docs/dataset-y-procedencia.md) | Fuentes SERVIR y territorial, variables, calidad, licencias |
| [Metodología](docs/metodologia.md) | Preparación, protocolo pre-registrado, modelo y límites |
| [Resultados e interpretación](docs/resultados.md) | Selección, holdout, SHAP, errores y conclusiones |
| [Evolución TP1 → TF1](docs/evolucion-tp1-tf1.md) | Tabla de cambios y motivos |
| [Decisiones de herramientas](docs/decisiones-herramientas.md) | Matriz necesidad / herramienta / alternativa / justificación |
| [Arquitectura y API](docs/arquitectura.md) | Diagrama, rutas, Docker |

## Estructura

```text
Data_mining/
├── data/
│   ├── fuentes.json              # tres reportes SERVIR: URL, filas y SHA-256
│   ├── fuentes_externas.json     # indicadores distritales: URL fijada a commit, SHA-256, fuentes originales
│   ├── ejemplo.csv               # cuatro entradas públicas sin etiquetas ni identificadores
│   ├── raw/                      # originales (fuera de Git)
│   └── processed/                # derivados regenerables (fuera de Git)
├── notebooks/
│   ├── 01_eda.ipynb … 04_modelamiento.ipynb   # TP1: EDA, preparación, partición, modelos iniciales
│   ├── 05_evaluacion_temporal.ipynb           # modelo intermedio TP → TF (histórico)
│   ├── 06_experimentacion_tf.ipynb            # protocolo, Optuna/MLflow, holdout, territorio, K-Means/PCA
│   └── 07_interpretabilidad_errores.ipynb     # SHAP global/local, errores e hipótesis
├── src/
│   ├── datos.py            # esquema, fuentes verificadas, particiones temporales, tabla territorial
│   ├── modelos.py          # ContextoTerritorial, perfiles K-Means, logística, HGB, sistema mensual
│   ├── descargar_datos.py  # descarga y verificación SHA-256
│   ├── experimentar.py     # búsqueda Optuna (2025) y holdout único (2026)
│   ├── entrenar.py         # artefacto final con la configuración seleccionada
│   ├── evaluar.py          # métricas del artefacto sobre la cohorte 2026
│   ├── predecir.py         # inferencia desde CSV
│   ├── app.py              # API FastAPI e interfaz
│   └── interfaz.html
├── models/                 # modelo.joblib y metadata.json registrados
├── reports/figures/  reports/metrics/
├── tests/                  # 22 pruebas
├── Dockerfile  requirements.txt  requirements-app.txt
└── docs/
```

## Ejecutar en Windows / Linux

Verificado en Windows 11 con **Python 3.13.7**, scikit-learn 1.9.1 y pandas 3.0.6. Se necesita internet
para instalar dependencias y descargar datos; la inferencia funciona sin conexión con el artefacto incluido.

```bash
python -m venv .venv
source .venv/bin/activate              # Windows CMD: .venv\Scripts\activate.bat
python -m pip install -r requirements.txt
python src/descargar_datos.py          # 3 reportes SERVIR + tabla distrital, verificados por SHA-256
jupyter notebook notebooks/
```

### Reproducir el flujo completo

```bash
python src/experimentar.py busqueda    # Optuna sobre ago–dic 2025 → experimentos_tf.csv, seleccion_tf.json (~5 min)
python src/experimentar.py holdout     # evaluación única ene–may 2026 (se niega a repetirse)
python src/entrenar.py --salida models/reentrenado.joblib
python src/evaluar.py --modelo models/reentrenado.joblib --salida reports/metrics/evaluacion_reentrenado.json
mlflow ui --backend-store-uri sqlite:///mlflow.db    # explorar los trials
python -m unittest discover -s tests -q
```

El reentrenamiento reproduce exactamente los 10 323 scores del artefacto registrado en la misma
plataforma ([reproducibilidad.json](reports/metrics/reproducibilidad.json)). En otro sistema operativo
pueden variar hasta ~0,004 por diferencias de BLAS.

### Aplicación y API (FastAPI)

```bash
python src/app.py --port 8501
```

Abrir **http://127.0.0.1:8501**. La página muestra el umbral, el resultado del holdout y la cobertura
territorial. Tiene dos pestañas: **Editar JSON** (los ejemplos se cargan solos) y **Subir CSV**
(arrastrar o elegir el archivo). Tras **Calcular alertas**, la tabla muestra el score con su desglose y
la alerta; se puede filtrar solo alertas y descargar en CSV o JSON. La documentación interactiva está en **/docs**. Rutas: `POST /api/predecir` (JSON), `POST /api/csv`,
`GET /api/esquema`, `GET /api/modelo`.

Las entradas son once: `DEPARTAMENTO`, `PROVINCIA`, `DISTRITO` (de la entidad; se admite NO INDICA),
`NIVEL_GOBIERNO`, `TRABAJA_ENTIDAD_PUBLICA`, `TIPO_CAPACITACION`, `MODALIDAD`, `TIPO_CONVOCATORIA`,
`NOMBRE_CAPACITACION`, `HORAS_ACADEMICAS` e `INICIO`. El sistema solo admite afiliación SI e inicios
entre enero y mayo de 2026.

También se puede subir el **reporte de SERVIR tal como se descarga** (hasta 50 MB, separado por `;`).
La app evalúa solo las filas dentro del alcance y dice cuántas excluyó y por qué. Con el reporte
dic-2025–may-2026 evalúa 37 033 de 83 930 filas. Los reportes de 2024–2025 no tienen filas evaluables:
cada versión mensual se entrenó con datos anteriores a su mes, y puntuar meses pasados con versiones
de 2026 usaría información posterior (fuga temporal).

Contingencia sin Python local: `docker build -t riesgo-servir .` y `docker run -p 8501:8501 riesgo-servir`.
También se puede predecir desde la terminal:

```bash
python src/predecir.py --entrada data/ejemplo.csv --salida data/processed/predicciones_ejemplo.csv
```

## Resultados del proyecto

**Selección (solo 2025).** De 40 trials de Optuna se eligió una logística (C=9,98) promediada con otra
que usa 7 perfiles K-Means (peso 0,63), ambas con contexto territorial. Su AP media en desarrollo es
0,1094, frente a 0,0966 del control y 0,0703 del Dummy. El umbral es 0,312 (máximo F1 de desarrollo).

**Holdout ene–may 2026 (evaluación única, misma cohorte SI):**

| Alternativa | AP | Riesgos detectados | Falsas alertas | Precisión | Recall |
|---|---:|---:|---:|---:|---:|
| Dummy | 0,063 | 0 | 0 | — | 0 % |
| Logística control | 0,174 | 35 | 112 | 23,8 % | 5,4 % |
| **Modelo TF** | **0,176** | **40** | **112** | **26,3 %** | **6,2 %** |
| Modelo intermedio (corte 0,10 fijado tras ver 2026) | 0,177 | 364 | 1772 | 17,0 % | 56,5 % |

Todos ordenan el riesgo mejor que el azar, pero entre ellos el ranking es equivalente. Con el mismo
número de alertas, el modelo TF y el intermedio detectan casi lo mismo. El umbral elegido en 2025 es
conservador en 2026. No se reajustó después de ver los resultados porque eso repetiría el sesgo de
selección del modelo intermedio.

Hallazgos principales:
- SHAP: modalidad y curso dominan; la ubicación decrece con el IDH, con peso pequeño.
- El modelo puntúa ediciones, no personas.
- Los MOOC no reciben alertas.
- La hipótesis "los errores vienen de cursos nuevos" quedó refutada.
- Con la ubicación fina, los riesgos indistinguibles de un aprobado bajan de 82,9 % a 63,7 %.

Detalle en [Resultados](docs/resultados.md).

## Estado del proyecto

- [x] Problema, fuentes, EDA, calidad y preparación documentados.
- [x] Fuente externa territorial integrada, versionada y con cobertura medida.
- [x] Protocolo pre-registrado, Optuna, MLflow y holdout único.
- [x] K-Means justificado (silueta, codo, PCA) e interpretabilidad SHAP global y local.
- [x] Análisis de errores con casos concretos e hipótesis.
- [x] API FastAPI, interfaz, Dockerfile y 22 pruebas.
- [x] Evolución TP1→TF1, matriz de herramientas y conclusiones.
- [ ] Validación con el próximo reporte semestral de SERVIR (jun–nov 2026).

## Limitaciones principales

- No hay identificador personal ni historial individual.
- Inscripción desconocida y disponibilidad de etiquetas aproximada.
- La ubicación es de la entidad y los indicadores son de 2013–2020.
- 2026 ya había sido observado por el modelo intermedio.
- Pocos retiros (13).
- Scores sin calibración.
- El 63,7 % de los riesgos comparte entradas con algún aprobado.

Las asociaciones y explicaciones no son causas.

## Uso de herramientas de IA generativa

Se usó un asistente de IA como apoyo técnico para:
- revisar el proyecto contra el enunciado y la rúbrica;
- depurar código (Optuna/MLflow, FastAPI, SHAP, unión territorial);
- redactar borradores de documentación.

El protocolo, las decisiones y las conclusiones fueron revisados por el equipo, que puede justificarlos
con la evidencia de los notebooks y `reports/metrics/`.

## Licencia y atribución

- Datos SERVIR: © Autoridad Nacional del Servicio Civil (SERVIR), Plataforma Nacional de Datos Abiertos,
  bajo [ODC-By](https://opendatacommons.org/licenses/by/1-0/).
- Indicadores distritales: compilación MIT de [ubigeo-peru-aumentado](https://github.com/jmcastagnetto/ubigeo-peru-aumentado),
  con datos de PNUD, INEI, CEPLAN, MIDIS y WFP.
