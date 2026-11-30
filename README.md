# Predicción de riesgo en capacitaciones SERVIR/ENAP

Proyecto de minería de datos para identificar participaciones con riesgo de **desaprobar o
retirarse** de una capacitación, usando reportes públicos de SERVIR. Incluye análisis
exploratorio, preparación de datos, comparación de modelos, evaluación temporal y una
aplicación local con API. La unidad de análisis es una participación, no una persona única.

El modelo registrado combina al 50 % regresión logística y regresión logística con distancias
a cuatro perfiles K-Means. Usa un umbral de 0,10 y cinco versiones mensuales. Su evaluación
es retrospectiva: la aplicación admite afiliación pública declarada `SI` y fechas de inicio
entre enero y mayo de 2026.

## Resultado

Comparación sobre las mismas **10 323 participaciones**, con 644 casos de riesgo:

| Modelo | Riesgos detectados | Falsas alertas | Precisión | Recall |
|---|---:|---:|---:|---:|
| Referencia temporal anterior | 366 | 2203 | 14,25 % | 56,83 % |
| Logística de control | 367 | 1884 | 16,30 % | 56,99 % |
| **Logística + perfiles** | **366** | **1775** | **17,09 %** | **56,83 %** |

La combinación reduce 428 falsas alertas respecto a la referencia anterior, manteniendo
366 detecciones en total. Se eligió para minimizar falsas alertas conservando al menos ese
número de detecciones entre 181 combinaciones registradas, incluidas repeticiones. El criterio
se fijó tras examinar los resultados de 2026: **no demuestra superioridad futura**. Frente
al control actual pierde una detección neta y reduce 109 falsas alertas; cambian algunos casos.

La precisión sigue siendo baja: 366 de 2141 alertas corresponden a riesgos observados.
El score no es una probabilidad individual calibrada. [Resultados y límites](docs/resultados.md).

## Instalación

Entorno verificado con Python 3.14.7 y las versiones fijadas en `requirements.txt`.
Desde la raíz del repositorio:

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

En Windows, activar con `.venv\Scripts\activate` antes de instalar dependencias.

## Usar la aplicación

El repositorio incluye el modelo registrado y tres ejemplos sin etiquetas ni identificadores.
La inferencia funciona localmente, sin descargar datos ni reentrenar.

```bash
python src/app.py --port 8501
```

Abrir **http://127.0.0.1:8501**, cargar los ejemplos o subir un CSV y calcular las alertas.
La interfaz permite descargar la respuesta JSON. También se puede predecir desde la terminal:

```bash
python src/predecir.py --entrada data/ejemplo.csv --salida data/processed/predicciones_ejemplo.csv
```

Las nueve entradas requeridas son `DEPARTAMENTO`, `NIVEL_GOBIERNO`,
`TRABAJA_ENTIDAD_PUBLICA`, `TIPO_CAPACITACION`, `MODALIDAD`, `TIPO_CONVOCATORIA`,
`NOMBRE_CAPACITACION`, `HORAS_ACADEMICAS` e `INICIO`. Fechas: `YYYY-MM-DD` o `YYYYMMDD`.
No incluir resultados finales, nombres de personas ni documentos de identidad.
El sistema rechaza meses sin modelo registrado. [Arquitectura y API](docs/arquitectura.md).

## Reproducir el análisis

Descargar y verificar los tres archivos originales:

```bash
python src/descargar_datos.py
```

Los archivos, direcciones, períodos y hashes están en [data/fuentes.json](data/fuentes.json).
Si el proveedor cambia los bytes, el programa detiene el proceso. Los CSV originales y los
resultados por participación se generan localmente y se excluyen de Git.

El reentrenamiento reproduce la configuración fijada; no realiza otra búsqueda de modelos:

```bash
python src/entrenar.py --salida models/reentrenado.joblib
python src/evaluar.py --modelo models/reentrenado.joblib --salida reports/metrics/evaluacion_reentrenado.json
```

Para comprobar el modelo registrado:

```bash
python src/evaluar.py
```

La evaluación reconstruye la cohorte desde los CSV verificados, guarda métricas y genera
`data/processed/predicciones.csv`. No sustituye el modelo registrado.

Para explorar con Jupyter:

```bash
jupyter notebook notebooks/
```

Los notebooks **01 → 04** conservan el análisis y modelamiento inicial, con su población y
partición por ediciones. Para ejecutarlos basta descargar el reporte actual con
`python src/descargar_datos.py --actual`. El notebook **05** explica la evaluación temporal
y el modelo registrado; no necesita ejecutar los anteriores. Sus poblaciones difieren y sus
conteos no se deben comparar directamente.

## Estructura

```text
├── src/                 # Datos, modelos, entrenamiento, evaluación, CLI y aplicación
├── tests/               # Pruebas del pipeline, cortes temporales, modelos y API
├── notebooks/           # EDA, preparación, partición y evaluación
├── data/
│   ├── fuentes.json     # Procedencia y versiones de los tres reportes
│   ├── ejemplo.csv      # Entradas para probar la aplicación
│   ├── raw/             # Descargas originales, fuera de Git
│   └── processed/       # Datos y predicciones derivados, fuera de Git
├── models/              # Modelo registrado y metadatos con SHA-256
├── reports/             # Figuras, métricas iniciales y evidencia temporal consolidada
├── docs/                # Problema, datos, metodología, resultados y arquitectura
└── requirements.txt
```

## Pruebas

```bash
python -m unittest discover -s tests -q
```

Las 18 pruebas actuales comprueban la separación temporal y por edición, exclusión de etiquetas en inferencia,
estabilidad de los perfiles, validación de entradas, artefacto persistido y rutas HTTP.
Las rutas se prueban en memoria; el navegador y el puerto TCP deben comprobarse en el equipo
donde se ejecute la aplicación.

## Documentación

- [Problema y alcance](docs/definicion-problema.md).
- [Datos y procedencia](docs/dataset-y-procedencia.md).
- [Metodología](docs/metodologia.md).
- [Resultados e interpretación](docs/resultados.md).
- [Arquitectura y contrato de la API](docs/arquitectura.md).

Proyecto desarrollado para **Data Mining Tools, UPC, período 202620**, por Ronal Sebastian
Cueto Ninaja y Sebastián Alonso Yparraguirre Aquino. Se utilizó Codex como apoyo de desarrollo;
la revisión e interpretación de los resultados corresponde al equipo.

Datos: © SERVIR, Plataforma Nacional de Datos Abiertos, bajo
[Open Data Commons Attribution License](https://opendatacommons.org/licenses/by/1-0/).
