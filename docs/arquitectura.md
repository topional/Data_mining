# Arquitectura y API

```mermaid
flowchart LR
    A[Reportes públicos verificados] --> B[datos.py: calidad y particiones]
    B --> C[entrenar.py: logística y perfiles]
    C --> D[modelo.joblib y metadatos]
    D --> E[evaluar.py: métricas temporales]
    D --> F[app.py: API e interfaz local]
    D --> G[predecir.py: CSV]
```

`datos.py` centraliza el esquema, normalización, preparación de fuentes y separación temporal.
`modelos.py` contiene las clases de aprendizaje y la selección de versión mensual.
`utilidades.py` calcula hashes. La aplicación carga el artefacto registrado, comprueba su hash
y predice sin entrenar ni conectarse a servicios externos.

La API usa Tornado, disponible también en el entorno Jupyter, y una interfaz HTML con
JavaScript local. Es una alternativa técnica a herramientas como FastAPI o Streamlit;
su uso no acredita aprobación docente de una alternativa si la evaluación académica la exige.
El servidor escucha en `127.0.0.1:8501` por defecto.

## Rutas

| Método | Ruta | Función |
|---|---|---|
| GET | `/` | Interfaz HTML |
| GET | `/health` | Estado del modelo cargado |
| GET | `/api/esquema` | Entradas y meses admitidos |
| GET | `/api/ejemplo` | Tres ejemplos de entrada |
| GET | `/api/modelo` | Criterio, métricas y límites |
| POST | `/api/predecir` | JSON con una clave `registros` que contiene una lista de objetos |
| POST | `/api/csv` | CSV UTF-8 separado por comas; mismas columnas |

Las nueve columnas son las de `data/ejemplo.csv`. Las fechas aceptan `YYYY-MM-DD` o
`YYYYMMDD`, sin hora. Mes y año opcionales se recalculan desde INICIO. Se rechazan etiquetas,
columnas inesperadas, valores vacíos, horas no positivas, afiliación distinta de SI y meses
sin versión registrada. La respuesta incluye fila, curso, score conjunto, scores por desenlace,
alerta y fecha del modelo. No se guardan los datos enviados a la API.

```bash
curl http://127.0.0.1:8501/api/esquema
curl -H 'Content-Type: text/csv' --data-binary @data/ejemplo.csv http://127.0.0.1:8501/api/csv
```

La aplicación limita técnicamente las peticiones a 20 000 filas y 5 MB. Estos límites no
representan capacidad institucional de seguimiento. La evaluación es retrospectiva para SI
y enero–mayo de 2026; los scores no se presentan como probabilidades calibradas.

Los tests recorren los handlers HTTP reales mediante una conexión en memoria. El entorno
de desarrollo no permite abrir sockets: el arranque TCP y navegador deben comprobarse en
el equipo de ejecución. Se verificó que reorganizar el código conserva las 10 323 predicciones
registradas, con tolerancia absoluta de 1e-12 y las mismas alertas.
