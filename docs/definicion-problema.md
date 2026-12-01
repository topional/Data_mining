# Problema y alcance

Estimar el riesgo de desaprobar o retirarse de una capacitación de SERVIR/ENAP usando
características administrativas del curso, la afiliación declarada del participante y el
contexto socioeconómico del distrito de la entidad.
El objetivo operativo explorado es detectar riesgos limitando las falsas alertas.
No existe una capacidad de seguimiento ni un costo de error institucional confirmado.

Una fila es una participación. Una persona puede aparecer en varios cursos y no existe una
clave estable que permita reconstruir antecedentes individuales fiables. No se identifica a
personas ni se atribuye una condición jurídica de servidor civil a partir del nombre del dataset.

La variable de interés es `y=1` para DESAPROBADO o RETIRADO y `y=0` para APROBADO.
ASISTIÓ se excluye: acreditación por asistencia no equivale a aprobar una evaluación.
El modelo interno distingue tres estados (`Z=0/1/2`) y suma los scores de desaprobación y retiro.

Las preguntas del análisis son:

1. ¿Cómo se distribuyen los desenlaces por tipo, modalidad, horas y convocatoria?
2. ¿Qué problemas de calidad, desequilibrio y duplicación de ediciones afectan el modelamiento?
3. ¿Qué modelos mejoran el ranking y el equilibrio entre detección y falsas alertas?
4. ¿Se mantiene el resultado al separar por edición y evaluar meses posteriores?
5. ¿Qué limitaciones impiden interpretar el resultado como predicción institucional validada?
6. (TF1) ¿El contexto socioeconómico del distrito de la entidad (IDH, pobreza, densidad) se asocia al
   riesgo y mejora la anticipación cuando la selección se hace sin mirar el período evaluado?

El análisis inicial usa una población amplia de ediciones con evaluación. La evaluación
mensual posterior se limita a `TRABAJA_ENTIDAD_PUBLICA=SI`, como proxy administrativa:
10 323 participaciones iniciadas entre enero y mayo de 2026, con 644 riesgos.
La información de inscripción y la disponibilidad histórica exacta no están acreditadas;
se usan inicio y fin del curso como aproximaciones retrospectivas.

La solución incluye una aplicación local para explorar scores. Una alerta no confirma un
resultado ni demuestra que una intervención vaya a evitarlo. Véanse
[metodología](metodologia.md) y [resultados](resultados.md).
