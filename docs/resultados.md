# Resultados e interpretación

Evidencia: `notebooks/06_experimentacion_tf.ipynb`, `notebooks/07_interpretabilidad_errores.ipynb` y
`reports/metrics/` (`experimentos_tf.csv`, `seleccion_tf.json`, `comparacion_tf.csv`, `holdout_tf.json`).

## 1. Selección en desarrollo (ago–dic 2025)

Cinco orígenes, 8729 participaciones SI y 574 riesgos. Optuna ejecutó 40 trials: 23 completos y 17 podados.

| Candidato | AP media | Umbral (F1 dev) | TP | FP |
|---|---:|---:|---:|---:|
| Dummy (prevalencia) | 0,0703 | 0,227 | 532 | 7476 |
| Logística control | 0,0966 | 0,296 | 129 | 1188 |
| Configuración intermedia (k=4) | 0,1005 | 0,363 | 129 | 1105 |
| Logística + territorio (C=1) | 0,0970 | 0,222 | 186 | 2083 |
| **Seleccionado: trial 23** | **0,1094** | **0,312** | **196** | **1586** |

Los diez mejores trials son logísticas **con contexto territorial**. HGB no superó 0,0972. `C` explica
el 64 % de la variación de AP; el mejor valor (9,98) quedó en el borde del rango definido y no se amplió
para no cambiar el protocolo después de ver resultados.

## 2. Holdout ene–may 2026 (evaluación única)

10 323 participaciones SI y 644 riesgos (631 desaprobaciones y 13 retiros).

| Candidato | Umbral | AP agrupada | TP | FP | FN | Precisión | Recall |
|---|---:|---:|---:|---:|---:|---:|---:|
| Dummy | 0,227 | 0,0628 | 0 | 0 | 644 | — | 0,0 % |
| Logística control | 0,296 | 0,1739 | 35 | 112 | 609 | 23,8 % | 5,4 % |
| Configuración intermedia | 0,363 | 0,1771 | 22 | 64 | 622 | 25,6 % | 3,4 % |
| Logística + territorio | 0,222 | 0,1705 | 64 | 194 | 580 | 24,8 % | 9,9 % |
| **Seleccionado (modelo TF)** | **0,312** | **0,1762** | **40** | **112** | **604** | **26,3 %** | **6,2 %** |
| Intermedia con corte 0,10 (fijado tras ver 2026) | 0,100 | 0,1771 | 364 | 1772 | 280 | 17,0 % | 56,5 % |

**Interpretación.**

- **Ranking.** Todos los modelos superan al Dummy (AP 0,063 → ~0,175), pero entre ellos no hay diferencia
  material. La mejora de desarrollo del seleccionado no se trasladó a 2026.
- **Corte.** El umbral F1 de 2025 produce pocas alertas en 2026. Con la misma cantidad de alertas, el
  modelo TF y el intermedio detectan casi lo mismo (`holdout_presupuesto_alertas.csv`):

  | Alertas | TP modelo TF | TP modelo intermedio |
  |---:|---:|---:|
  | 152 | 40 | 38 |
  | 500 | 122 | 116 |
  | 1000 | 196 | 198 |
  | 2141 | 351 | 366 |

- **Fila "corte 0,10".** Se reentrenó en Windows y da 364/1772 en lugar de 366/1775 (Linux): K-Means y
  lbfgs dependen de BLAS. Se conserva solo como referencia histórica, porque su corte se eligió viendo 2026.

## 3. Contexto territorial (nueva fuente)

- El 99,7 % de las participaciones previas a 2026 se une a algún nivel territorial; el 77 % al distrito exacto.
- Antes de 2026, los quintiles de menor IDH tienen ~14–17 % de riesgo y los de mayor IDH ~8 %. La
  modalidad confunde la relación: B-learning (≈55–63 % de riesgo) solo aparece en distritos de IDH bajo y
  medio. En MOOC el riesgo baja de 12,2 % (Q1) a 7,0 % (Q5).
- En el modelo, el SHAP de ubicación decrece con el IDH (+0,014 en Q1 a −0,007 en Q5), con peso pequeño
  frente a modalidad y curso.
- Con provincia y distrito, los riesgos con un aprobado de entradas idénticas bajan de 82,9 % a 63,7 %.
  Parte de esa caída es mecánica, porque las claves más finas forman grupos más pequeños.

## 4. Interpretabilidad (SHAP exacto, 605 participaciones)

Media |SHAP| en puntos de score: modalidad 0,034; nombre del curso 0,025; ubicación 0,008; convocatoria
0,008; tipo 0,007; nivel de gobierno 0,005; horas 0,001. El orden coincide con la permutación del modelo
intermedio. B-learning suma +0,27 al score en promedio; MOOC y remota restan. Curso y modalidad están
correlacionados: la división del crédito entre ellos es convencional y no causal.

## 5. Análisis de errores

| Hallazgo | Evidencia |
|---|---|
| El modelo puntúa ediciones, no personas | Taller PAD Áncash: 47/47 alertados, 18 riesgos; Ley de Transparencia presencial: 64 alertas, 53 FP |
| Los MOOC no reciben alertas | 8238 participaciones, 244 riesgos (3 %), 0 alertas |
| Los FN no se concentran en cursos nuevos (hipótesis **refutada**) | Recall 8,8 % en cursos no vistos vs 4,8 % en vistos |
| Deriva en cursos remotos | IA aplicaciones 13 %→19 %; negociación colectiva 5 %→18 %; scores 0,09–0,12 < umbral 0,312 |
| Meses con pocas ediciones fallan | Enero (2 ediciones, 23 % riesgo) y mayo (2 ediciones, 36 %) con recall 0 |
| Diferencia por sexo no concluyente | Recall 7,3 % (H) vs 4,8 % (M) con 26 y 14 VP; tasa de FP 1,1 % vs 1,3 % |
| Riesgos sin señal en los datos | 63,7 % de los riesgos tienen un aprobado gemelo (especulación razonable: carga laboral, conectividad del hogar) |

## 6. Conclusiones y limitaciones

**¿Qué puede concluirse?**
- Con datos administrativos públicos se ordena el riesgo mejor que al azar (AP ~0,175 vs 0,063). Las
  señales más fuertes son la modalidad y el curso, y las asociaciones son estables entre métodos.
- El contexto territorial de la entidad se asocia al riesgo (menor IDH → algo más de riesgo, sobre todo
  en MOOC) y mejora el ranking en 2025. En 2026 esa mejora no se sostuvo.
- La validez de la evaluación depende más del protocolo que del algoritmo. Elegir mirando el período
  evaluado había producido un resultado aparentemente mejor (366 detecciones) que no era una estimación
  independiente.

**¿Qué no puede concluirse?**
- Que el modelo prediga desenlaces individuales: puntúa combinaciones de curso, modalidad y entidad.
- Que el IDH, la modalidad o el curso causen el riesgo, o que cambiarlos evite desaprobaciones.
- Que el umbral 0,312 sea adecuado para un uso futuro, ni que el contexto territorial mejore el ranking
  fuera de 2025.
- Nada sobre retiros por separado: solo hay 13 en el holdout.

**Limitaciones de datos y modelo.** No hay identificador personal ni historial individual. La fecha de
inscripción es desconocida y la disponibilidad de etiquetas es aproximada. La ubicación es la de la
entidad y los indicadores son de 2018–2020. Los reportes de jun–nov 2025 traen texto libre en ubicación.
El holdout no es una muestra virgen. Los scores no están calibrados. Reentrenar en otra plataforma
cambia levemente los scores.

**Riesgos de uso fuera de contexto.**
- Aplicarlo a meses sin versión entrenada, a afiliación NO o a cursos nuevos sin historia.
- Interpretar una alerta como juicio sobre una persona: el score es el de la edición.
- Usarlo para excluir participantes o asignar recursos sin una política validada.
- Amplificar sesgos territoriales: penalizar entidades de distritos pobres.

**Trabajo futuro.**
1. Validar con el próximo reporte semestral de SERVIR (jun–nov 2026), con un umbral definido antes como
   un presupuesto de alertas que SERVIR pueda revisar.
2. Pedir a SERVIR un identificador seudonimizado para usar el historial individual.
3. Añadir atributos de curso (evaluación, tutoría, módulos) para generalizar a cursos nuevos.
4. Recalibrar mensualmente.
5. Ampliar el rango de `C` en un protocolo nuevo.
