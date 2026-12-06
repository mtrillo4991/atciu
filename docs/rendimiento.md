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

## Concurrencia

Desde la raíz, con la configuración de PostgreSQL y del proveedor de IA ya
exportada en el entorno, ejecutar `python scripts/prueba_concurrencia.py`.
Para verificar el circuito con una sola consulta, usar
`python scripts/prueba_concurrencia.py --solo-nivel 1 --limite 1`.

Por defecto se ejecutan las mismas ocho preguntas en cada nivel (1, 3, 5 y 8
hilos). Para niveles mayores que ocho se repite el conjunto en orden hasta
alcanzar la cantidad de hilos. `--limite` fija un máximo de consultas por nivel
y, si es menor que el nivel, reduce también la cantidad efectiva de hilos.
El costo estimado es de ≈ USD 0,005 por consulta (≈ USD 0,16 para las 32
consultas predeterminadas). El grafo persiste tareas, consumo y auditoría.

Los usuarios activos se leen por ID y se asignan en rotación continua entre
niveles para repartir las reservas por usuario. Se conservan sus roles, que
pueden afectar la evidencia accesible. Entre niveles se esperan 65 s desde
que finaliza el anterior (`--pausa`), para dejar vencer la ventana móvil de
60 s. El uso externo, una cuota menor o un presupuesto diario agotado pueden
provocar rechazos. Se cuentan por separado como `rate_limit` o `presupuesto`.

El JSONL en `docs/rendimiento/concurrencia_<timestamp>.jsonl` registra cada
invocación y un resumen por nivel. La duración incluye la creación del estado
y la invocación en el hilo, incluida la persistencia final. Excluye la espera
de una consulta en la cola del ejecutor. Los percentiles se interpolan
linealmente sobre las invocaciones completadas. En ese grupo también se
incluyen las respuestas por evidencia insuficiente. El promedio por nodo
usa cada ejecución observada de ese nodo en consultas completadas, incluidos
los reintentos. El costo suma el uso devuelto por el grafo. Si una invocación
lanza una excepción, puede haber gasto parcial persistido en `atciu.uso_llm`
que se puede recuperar por el `request_id` crudo.

Corrida del 6/12/2026 (16:21–16:27, hora de Argentina), desde la misma notebook, contra Supabase y OpenAI de producción. Resultados crudos: [concurrencia_20261206T192055_090196Z.jsonl](rendimiento/concurrencia_20261206T192055_090196Z.jsonl).

| Hilos simultáneos | Consultas | Completadas | Errores | Rechazos de cuota | p50 (s) | p95 (s) | Máximo (s) | Cuota (`guard_input`) | Recuperación | Redacción | Costo (USD) | Conexiones del pool al terminar |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 8 | 8 | 0 | 0 | 11,6 | 13,5 | 14,0 | 1,15 s | 2,63 s | 2,73 s | 0,035 | 2 de 5 |
| 3 | 8 | 8 | 0 | 0 | 11,7 | 15,1 | 16,5 | 1,34 s | 2,48 s | 3,18 s | 0,036 | 3 de 5 |
| 5 | 8 | 8 | 0 | 0 | 10,7 | 12,9 | 12,9 | 1,59 s | 1,81 s | 2,40 s | 0,034 | 5 de 5 |
| 8 | 8 | 8 | 0 | 0 | 10,3 | 11,3 | 11,5 | 1,56 s | 1,70 s | 2,26 s | 0,034 | 5 de 5 |

**Interpretación**

- **Sin degradación con 8 consultas simultáneas:** 32 de 32 completadas, sin errores ni rechazos, y la latencia no crece con la concurrencia. El cuello de botella son las llamadas al LLM, que son de entrada/salida: los hilos esperan en paralelo y no compiten por CPU.
- **El pool alcanza su máximo (5) desde 5 hilos.** Con 8 hilos hubo 20 pedidos de conexión en cola, con una espera acumulada de ≈ 6,2 s repartida en 60 pedidos (≈ 0,1 s cada uno): se nota en la cuota, que pasa de 1,15 s a ≈ 1,6 s, pero no domina el total. Para más usuarios simultáneos habría que subir `pool_max` (el plan de Supabase admite más conexiones por el pooler de sesión).
- **Sesgo a favor de los niveles altos:** las mismas 8 preguntas se repiten en cada nivel dentro del mismo proceso, así que la caché de embeddings acierta en los niveles 3–8 (la recuperación baja de 2,6 s a 1,7 s). Sin caché, los niveles altos tardarían ≈ 1 s más por consulta, todavía sin errores.
- **Variabilidad del proveedor:** el nivel 1 de esta corrida (p50 11,6 s) es más lento que la medición secuencial de la mañana (9,9 s de promedio) con el mismo código; la diferencia está en las llamadas al LLM, no en la base. Con 8 observaciones por nivel los p95 son preliminares.
- **Alcance:** mide el backend con hilos en un solo proceso, como corre Streamlit Community Cloud; no mide el renderizado del navegador ni el límite de recursos de la plataforma.
