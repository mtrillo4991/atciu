# Evaluación de recuperación RAG

La evaluación mide si la búsqueda devuelve fragmentos que respaldan consultas
de ventas e ingeniería. Compara texto completo, similitud vectorial y fusión RRF.

## Dataset y criterio

`consultas.jsonl` contiene 35 consultas en español. Hay 28 respaldadas por
documentación de Unitree, Weston o fabricantes de componentes, dos por guías
sintéticas y cinco sin respuesta en el corpus revisado. La muestra cubre Go2,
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
| Híbrida | [MEDIR] | [MEDIR] | [MEDIR] | [MEDIR] |
| Solo texto | [MEDIR] | [MEDIR] | [MEDIR] | [MEDIR] |
| Solo vector | [MEDIR] | [MEDIR] | [MEDIR] | [MEDIR] |

Desglose por tipo y modo y puntajes de consultas sin respuesta · [MEDIR].
