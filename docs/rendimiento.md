# Latencia de la consulta técnica

Objetivo de Entrega 1: p95 ≤ 12 s extremo a extremo.

**Medición del 6/12/2026.** 5 consultas técnicas idénticas en cada condición, grafo completo contra Supabase (us-east-1) y OpenAI, ejecutado desde Argentina (producción en Streamlit Cloud está más cerca de la base, así que allí los tramos de base de datos son menores). Promedios en ms.

| Tramo | Antes (main) | Con los cambios (esfuerzo `low`) | Final (esfuerzo `none` en A1 y A2) |
| --- | --- | --- | --- |
| Cuota (`guard_input`) | 2.064 | 1.140 | 942 |
| Clasificación | 2.279 | 2.134 | 1.880 |
| Recuperación | 2.626 | 2.548 | 2.291 (1.030 con acierto de caché) |
| Evaluación de evidencia | 2.260 | 2.182 | 1.641 |
| Redacción | 2.390 | 2.231 | 2.330 |
| Finalización | 989 | 855 | 836 |
| **Consulta completa (promedio / máximo)** | **12.624 / 13.721** | **11.104 / 12.049** | **9.932 / 11.278** |

Con 5 consultas no se puede calcular un p95 serio; el máximo de la configuración final (11,3 s) queda por debajo del objetivo de 12 s. Calidad: en las 5 consultas las respuestas y citas fueron equivalentes, y en 3 preguntas sin respaldo en la documentación (cámara térmica del B2, firmware de fábrica del Go2 X) el asistente siguió respondiendo que el dato no figura, sin inventarlo.
Concurrencia de la cuota (función `validar_cuota`): 4 pedidos simultáneos del mismo usuario con límite 1/min → exactamente 1 permitido y 1 sola reserva persistida; los rechazados no dejan reserva.

- Responses API toma esfuerzo y verbosidad por nodo desde las variables de `.env.example`. Clasificación y evaluación usan esfuerzo `none` y verbosidad `low` (medido: −1,2 s sin cambios de calidad observados). Redacción y extracción conservan el esfuerzo `low` y la verbosidad del proveedor hasta medir calidad.
- La migración 007 mueve el bloqueo por usuario, la reserva y la decisión de cuota a PostgreSQL. La aplicación ejecuta una sentencia en autocommit. Una subtransacción revierte la reserva rechazada. La comprobación de salud del pool sigue siendo independiente.
- La búsqueda reutiliza embeddings por texto exacto y modelo durante cinco minutos, con hasta 256 entradas LRU por proceso. Un acierto devuelve cero tokens nuevos. La búsqueda SQL aplica los filtros de acceso en cada consulta.

## Validación con servicios reales

1. Aplicar la migración 007 en una base descartable y correr `backend/tests/integracion/test_cuota_db.py` con permiso para insertar usuarios de prueba. La prueba revierte sus datos y cubre el conteo de la reserva propia, IDs repetidos, igualdad del presupuesto y precedencia del límite por minuto.
2. Con el rol de la aplicación, disparar dos solicitudes simultáneas con IDs distintos para un usuario de prueba sin uso y límite de una por minuto. Verificar un permiso, un rechazo `rate_limit` y una sola reserva persistida. Repetir tras precargar costo diario igual al presupuesto para verificar el rechazo y la ausencia de reserva bajo el rol real.
3. Medir desde el mismo entorno y con las mismas consultas la latencia por nodo y el p95 extremo a extremo antes y después, incluyendo UC-01. Medir aciertos y fallos de caché por separado con el mismo texto de búsqueda. Comparar clasificación, selección de evidencia, citas y extracción estructurada antes de ajustar esfuerzo o verbosidad de redacción y extracción.
