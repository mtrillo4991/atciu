# Evaluación de recuperación RAG

La evaluación mide si la búsqueda devuelve fragmentos que respaldan consultas
de ventas e ingeniería. Compara texto completo, similitud vectorial y fusión RRF.

## Dataset y criterio

`consultas.jsonl` contiene 35 consultas en español. Hay 26 respaldadas por
documentación oficial de Unitree o de fabricantes de componentes y nueve sin
respuesta en el corpus revisado. El 8/12/2026 se retiró
Weston Robot (F04/F05): Q02 y Q07 pasaron a `sin_respuesta` (modos de conexión
del Go2 y parada de emergencia del B2 no figuran en fuentes oficiales cargadas),
Q06 se reescribió contra la guía oficial del B2 (M03) y Q04 quedó solo con F01.
El mismo día se retiraron las guías sintéticas S01 y S02, y Q29 y Q30, que las
consultaban, pasaron a `sin_respuesta`. La muestra cubre Go2,
B2, G1, SDK, ROS 2, simulación y fichas técnicas de accesorios.

Cuatro consultas llevan la etiqueta `codigo_exacto` y preguntan por
identificadores del SDK. Tres llevan la etiqueta `parafraseada` y usan
formulaciones sin términos de búsqueda textual en sus fragmentos esperados.
Las variantes etiquetadas aportan el contexto de modelo en esos casos.
Las demás consultas positivas llevan `resto` y las negativas, `sin_respuesta`.

Cada modo usa el buscador de producción con rol `ingenieria`, las variantes
etiquetadas y el límite de producción (10). El evaluador y el grafo arman
el mismo texto con `texto_busqueda`, que concatena `consulta_busqueda`, un
espacio y la pregunta original. Las palabras clave en inglés y las variantes
son etiquetas preparadas para reproducir la entrada de A1.

Un fragmento acierta si pertenece a alguno de los documentos esperados y
contiene la frase esperada después de normalizar Unicode (NFKC), mayúsculas
y espacios. El evaluador verifica las etiquetas positivas en los fragmentos
vigentes de PostgreSQL antes de buscar. Si una frase falta en todos los
documentos esperados, avisa por stderr con el ID, la frase y las fuentes.
El resumen cuenta esas consultas una vez como **Dataset inválido** y el
detalle las marca con `dataset_invalido: true`. Esas filas quedan fuera de
la búsqueda y del denominador de las métricas.

El resumen presenta totales y desgloses por tipo y modo. Hit@k mide la
proporción de consultas positivas válidas con al menos un acierto en las
primeras k posiciones. MRR promedia el inverso del rango del primer acierto
en el top 10 y asigna cero cuando no hay acierto. Los grupos vacíos se
muestran con un guion.

Para las consultas sin respuesta, el informe registra el mayor puntaje RRF
de cada modo. En un modo con un solo ranking, el primer resultado siempre
puntúa 1/61 si existe. En el híbrido, el puntaje depende de las posiciones y
de los resultados compartidos por ambos rankings. Un ranking vacío se
representa con `null` en el detalle.

## Reproducción

Con el entorno habitual de ATCIU configurado para PostgreSQL con pgvector y
OpenAI, y las versiones aprobadas y vigentes cargadas, ejecutar desde la raíz:

```bash
python scripts/evaluar_rag.py --limite 3
python scripts/evaluar_rag.py
```

`--limite` toma las primeras N filas. La validación y los tres modos comparten
una transacción PostgreSQL de solo lectura con una instantánea estable.
El evaluador escribe `resultados_<timestamp>.jsonl` (una fila por consulta y
modo) y reemplaza `resumen.md` en cada corrida. Los fragmentos del detalle
aparecen en orden de recuperación con sus identificadores y puntajes.
Los tests offline usan datos de prueba y prescinden del volcado local del corpus.

El evaluador envía un lote de textos de búsqueda únicos válidos a
`text-embedding-3-small` y reutiliza los vectores entre híbrida y solo vector.
El resumen estima el costo con los tokens informados por el servicio. Si falla
la obtención de embeddings, la evaluación se interrumpe.

## Resultados contra la base real

| Modo | hit@1 | hit@3 | hit@10 | MRR |
| --- | --- | --- | --- | --- |
| **Híbrida (producción)** | 0,53 | 0,70 | **1,00 (30/30)** | 0,67 |
| Solo texto | 0,37 | 0,63 | 0,83 (25/30) | 0,53 |
| Solo vector | **0,70** | **0,87** | 0,97 (29/30) | **0,80** |

Corrida del 6/12/2026 contra la base real (rol ingeniería, 30 consultas con respuesta y 5 sin respuesta, 0 etiquetas inválidas, USD 0,00003 en embeddings). Desglose completo en [resumen.md](resumen.md).

**Lectura.**
1. **En el corte que usa producción, la híbrida es la mejor.** El nodo `recuperar` entrega los 10 primeros fragmentos al evaluador y al redactor: la híbrida trae el fragmento correcto en las 30 consultas, el vector en 29 y el texto en 25. El texto completo falla en las 3 paráfrasis (0/3) y el vector no falla en ninguna; con código exacto los tres modos aciertan. Es la justificación medida de combinar ambos.
2. **Para ordenar, la híbrida es peor que el vector solo** (hit@1 0,53 contra 0,70; MRR 0,67 contra 0,80). La consulta de texto completo es un OR de términos y la fusión RRF da el mismo peso a ambos rankings, así que fragmentos que solo comparten palabras suben a los primeros puestos. Hoy no cambia la respuesta (el redactor ve los 10), pero importaría si se redujera k para bajar tokens. Mejoras posibles, no aplicadas: RRF ponderado a favor del vector o `websearch_to_tsquery` con AND.
3. **El puntaje RRF no sirve como umbral de "sin evidencia".** Depende solo de las posiciones: las consultas sin respuesta obtienen puntajes (≈ 0,030–0,033) iguales a los de las que sí tienen respuesta. Por eso esa decisión la toma el evaluador A2 leyendo los fragmentos, no un umbral numérico.

**Límites.** 30 consultas es una muestra chica; las consultas y las palabras clave en inglés las redactó Codex (no salen del clasificador A1 real) y las frases esperadas se tomaron del texto indexado, lo que puede favorecer al texto completo en las consultas no parafraseadas.
