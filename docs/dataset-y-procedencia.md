# Datos y procedencia

Fuente: [Reporte de Servidores Civiles Capacitados — SERVIR](https://www.datosabiertos.gob.pe/dataset/reporte-de-servidores-civiles-capacitados),
Plataforma Nacional de Datos Abiertos. Atribución: Autoridad Nacional del Servicio Civil,
bajo [ODC-By](https://opendatacommons.org/licenses/by/1-0/).

| Reporte | Filas originales | Período descrito |
|---|---:|---|
| `Dataset_ENAP_2025.csv` | 56 873 | Mayo 2024–mayo 2025 |
| `BD_Junio_Noviembre_2025.csv` | 142 441 | Junio–noviembre 2025 |
| `Dataset_ENAP_RSCC_Dic_2025_May_2026.csv` | 83 930 | Diciembre 2025–mayo 2026 |

[data/fuentes.json](../data/fuentes.json) conserva URL, destino, filas, fecha del catálogo y
SHA-256 de cada versión utilizada. `python src/descargar_datos.py` verifica esos bytes.
Las fechas del catálogo son referencias del recurso, no prueba de disponibilidad histórica
exacta de la versión descargada. Los archivos originales se mantienen fuera de Git.

## Variables

| Campo | Uso |
|---|---|
| Departamento y nivel de gobierno | Contexto administrativo categórico |
| Trabaja en entidad pública | Afiliación declarada; SI define la cohorte de evaluación temporal |
| Tipo, modalidad y convocatoria | Características de la capacitación |
| Nombre de capacitación | Categoría del curso; puede limitar generalización a cursos nuevos |
| Horas académicas | Entrada numérica positiva |
| Inicio | Selección del modelo mensual y derivación de mes/año |
| Fin y fecha de catálogo | Filtros de calidad y aproximación a disponibilidad de etiquetas |
| Estado de capacitación | Etiqueta; nunca entrada de predicción |
| Documento, nombres, sexo, identificadores | Excluidos de las entradas del modelo registrado |

## Preparación

Se normalizan espacios, mayúsculas y acentos, se armonizan errores de nombres de columnas
(por ejemplo, NONBRE_CAPACITACION) y se conserva la distinción de tipo de formación cuando
el código resumido no distingue Curso de Curso MOOC. Se filtran estados sin evaluación,
fechas ausentes o incoherentes, horas inválidas y fines posteriores a la fecha del catálogo.

La edición se representa mediante nombre normalizado del curso e inicio. Se excluyen de los
históricos las ediciones presentes en el reporte actual y se conserva una sola versión
histórica por edición. No se deduplican participaciones indistinguibles como si fueran la
misma persona. La disponibilidad usada es fin en el reporte actual y máximo de fin/catálogo
en los históricos. Todas son decisiones retrospectivas.

`data/ejemplo.csv` contiene únicamente nueve predictoras de tres registros públicos, sin
etiquetas ni identificadores. `data/processed/cohorte_evaluacion.csv` y las predicciones se
regeneran desde las fuentes verificadas. No deben editarse como fuente de verdad.
