# Datos y procedencia

## Fuente principal: SERVIR

[Reporte de Servidores Civiles Capacitados — SERVIR](https://www.datosabiertos.gob.pe/dataset/reporte-de-servidores-civiles-capacitados),
Plataforma Nacional de Datos Abiertos. Atribución: Autoridad Nacional del Servicio Civil, bajo
[ODC-By](https://opendatacommons.org/licenses/by/1-0/). Fuente original: Escuela Nacional de Administración
Pública. Actualización **semestral**; al 30-11-2026 la última versión publicada cubre dic-2025–may-2026.

| Reporte | Filas originales | Período descrito |
|---|---:|---|
| `Dataset_ENAP_2025.csv` | 56 873 | Mayo 2024–mayo 2025 |
| `BD_Junio_Noviembre_2025.csv` | 142 441 | Junio–noviembre 2025 |
| `Dataset_ENAP_RSCC_Dic_2025_May_2026.csv` | 83 930 | Diciembre 2025–mayo 2026 |

[data/fuentes.json](../data/fuentes.json) conserva URL, destino, filas, fecha del catálogo y SHA-256.
El portal responde 418 al agente HTTP por defecto de `requests`, por eso el script envía un User-Agent
genérico.

## Fuente complementaria: indicadores distritales

`ubigeo_distrito.csv` del repositorio [jmcastagnetto/ubigeo-peru-aumentado](https://github.com/jmcastagnetto/ubigeo-peru-aumentado)
(licencia MIT de la compilación, commit `a783fa6` fijado en [data/fuentes_externas.json](../data/fuentes_externas.json)
con su SHA-256). Tiene 1893 distritos con códigos INEI/RENIEC y estos indicadores:

| Variable del modelo | Columna | Fuente original |
|---|---|---|
| `TERR_IDH` | `idh_2019` | PNUD / CEPLAN, IDH 2019 |
| `TERR_POBREZA` | `pct_pobreza_total` | INEI, Mapa de Pobreza Monetaria 2018 |
| `TERR_POBREZA_EXT` | `pct_pobreza_extrema` | INEI, Mapa de Pobreza 2013 |
| `TERR_LOG_DENSIDAD` | log(1 + `pob_densidad_2020`) | Densidad poblacional 2020 (CEPLAN) |
| `TERR_ALTITUD` | `altitude` | Altitud de la capital distrital |
| `TERR_VULN_ALIM` | `indice_vulnerabilidad_alimentaria` | CEPLAN, MIDIS, WFP |
| `TERR_MACROREGION` | `macroregion_inei` | INEI |

**Por qué esta fuente.** El docente sugirió unir otra fuente para ampliar categorías y parámetros de los
servidores. El diccionario oficial (`Diccionario_ENAP_RSCC.xlsx`) define DEPARTAMENTO, PROVINCIA y
DISTRITO como el lugar "donde se encuentra ubicada la entidad", según el catálogo INEI. DNI y nombre
están enmascarados, así que no existe un puente a datos personales ni a planillas. El único enlace
válido y reproducible es territorial.

Alternativas descartadas:
- El Censo 2017 (internet en hogares por distrito) exige exportación manual desde REDATAM.
- Los padrones de entidades no se pueden unir sin el nombre de la entidad.

**Cobertura.** Antes de 2026, el 77 % de las participaciones se une al distrito exacto, el 23 % por
respaldo a la capital provincial o departamental, y el 0,3 % no se une. En la cohorte SI de 2026, el
69 % se une al distrito y el 4,6 % no se une. El reporte de jun–nov 2025 trae texto libre en la ubicación
(p. ej. "CHACHAPOPYAS", "QUITO", "LIMA METROPOLITANA") que el respaldo jerárquico absorbe.

**Limitaciones.**
- Los indicadores son de 2013–2020 y anteriores al período analizado, así que no hay fuga temporal,
  pero pueden estar desactualizados.
- Describen el distrito de la entidad, no al participante, que puede trabajar o vivir en otro lugar.
- El respaldo a la capital supone que las entidades se concentran en capitales.

## Variables de SERVIR

| Campo | Uso |
|---|---|
| Departamento, provincia, distrito | Ubicación de la entidad; contexto territorial (los tres) y categoría (departamento) |
| Nivel de gobierno | Categórica |
| Trabaja en entidad pública | Afiliación; SI define la cohorte |
| Tipo, modalidad y convocatoria | Características de la capacitación |
| Nombre de capacitación | Categoría del curso; limita la generalización a cursos nuevos |
| Horas académicas | Numérica positiva |
| Inicio | Versión mensual del modelo; mes y año |
| Fin y fecha de catálogo | Filtros de calidad y disponibilidad aproximada de etiquetas |
| Estado de capacitación | Etiqueta; nunca entrada |
| Sexo | No es entrada; solo para auditar los errores |
| Documento, nombres, área | Excluidos |

## Preparación

Ver [metodología](metodologia.md). `data/ejemplo.csv` contiene once predictoras de cuatro registros
públicos, sin etiquetas ni identificadores. Los derivados de `data/processed/` se regeneran desde las
fuentes verificadas y no deben editarse.
