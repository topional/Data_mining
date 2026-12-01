# Arquitectura y API

```mermaid
flowchart LR
    A[Reportes SERVIR verificados] --> B[datos.py: calidad, ediciones y particiones]
    T[Indicadores distritales PNUD/INEI/CEPLAN] --> C
    B --> X[experimentar.py: Optuna + MLflow sobre 2025]
    X --> S[seleccion_tf.json]
    S --> C[entrenar.py: contexto territorial, perfiles K-Means y logística por mes]
    C --> D[modelo.joblib y metadata.json]
    D --> E[evaluar.py: holdout ene–may 2026]
    D --> F[app.py: FastAPI + interfaz HTML]
    D --> G[predecir.py: CSV]
    F --> U[Usuario: score, alerta y versión]
```

| Módulo | Función |
|---|---|
| `datos.py` | Esquema de entradas, normalización, lectura verificada de fuentes y particiones temporales |
| `modelos.py` | `ContextoTerritorial`, `Perfiles` (K-Means), logística y HGB, mezcla ponderada, sistema mensual |
| `experimentar.py` | Búsqueda pre-registrada y holdout único |
| `entrenar.py` / `evaluar.py` | Artefacto final y verificación de sus métricas |
| `app.py` | FastAPI: valida entradas, carga el artefacto comprobando su hash y predice sin servicios externos |

## Ejecución

```bash
python src/app.py --port 8501          # http://127.0.0.1:8501 y documentación en /docs
docker build -t riesgo-servir . && docker run -p 8501:8501 riesgo-servir   # contingencia sin Python local
```

El Dockerfile solo empaqueta la inferencia (`requirements-app.txt`): no necesita los reportes originales.

## Rutas

| Método | Ruta | Función |
|---|---|---|
| GET | `/` | Interfaz HTML autocontenida (sin recursos externos): pestañas JSON/CSV, filtro de alertas, descarga CSV/JSON, modo oscuro y navegación por teclado |
| GET | `/docs` | Documentación interactiva de FastAPI |
| GET | `/health` | Estado del modelo cargado |
| GET | `/api/esquema` | Entradas, meses admitidos y umbral |
| GET | `/api/ejemplo` | Cuatro ejemplos públicos (uno genera alerta) |
| GET | `/api/modelo` | Modelo, protocolo, métricas del holdout, cobertura territorial y límites |
| POST | `/api/predecir` | JSON `{"registros": [ ... ]}` |
| POST | `/api/csv` | CSV UTF-8 separado por comas con las mismas columnas |

Las once columnas son las de `data/ejemplo.csv`. PROVINCIA y DISTRITO son los de la entidad, y "NO INDICA"
es un valor válido. Las fechas aceptan `YYYY-MM-DD` o `YYYYMMDD`. Se rechazan:

- etiquetas y columnas inesperadas;
- valores vacíos y horas no positivas;
- afiliación distinta de SI;
- meses sin versión registrada.

`POST /api/csv` también acepta el **reporte de SERVIR tal como se descarga** (separado por `;`, con
encabezados actuales o históricos). En ese caso no rechaza el archivo completo: evalúa solo las filas
SI con mes registrado. La respuesta añade `total_archivo` y `excluidas` (cuántas filas se descartaron
por datos inválidos, por afiliación distinta de SI o por mes sin versión), y `fila` indica la
posición en el archivo. Un reporte sin filas evaluables, como los de 2024–2025, devuelve 400 con ese
desglose.

Errores: 400 para entradas inválidas y 413 para peticiones de más de 50 MB (el reporte más grande pesa
~35 MB); el máximo es 100 000 filas evaluables.
Las respuestas incluyen `Cache-Control: no-store` y no se guardan los datos enviados.

```bash
curl http://127.0.0.1:8501/api/esquema
curl -H 'Content-Type: text/csv' --data-binary @data/ejemplo.csv http://127.0.0.1:8501/api/csv
```

`tests/test_api.py` recorre todas las rutas con `fastapi.testclient`. Además, se verificó el servidor
uvicorn real por TCP (salud, CSV de ejemplo con una alerta, error 400 y `/docs`).
