# Evaluación de embeddings locales

Fecha UTC · 20261206T192928.525195Z. Rol · ingenieria.

| Modelo | Modo | Tipo | Consultas | hit@1 | hit@3 | hit@10 | MRR | Media (ms) |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| text-embedding-3-small | solo_vector_openai | Total | 30 | 0.7000 | 0.8667 | 0.9667 | 0.7992 | 45.691 |
| text-embedding-3-small | solo_vector_openai | Código exacto | 4 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 45.409 |
| text-embedding-3-small | solo_vector_openai | Parafraseada | 3 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 45.969 |
| text-embedding-3-small | solo_vector_openai | Resto | 23 | 0.6087 | 0.8261 | 0.9565 | 0.7381 | 45.730 |
| text-embedding-3-small | hibrida_openai | Total | 30 | 0.5333 | 0.7000 | 1.0000 | 0.6748 | 224.451 |
| text-embedding-3-small | hibrida_openai | Código exacto | 4 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 199.637 |
| text-embedding-3-small | hibrida_openai | Parafraseada | 3 | 0.3333 | 0.3333 | 1.0000 | 0.4556 | 253.470 |
| text-embedding-3-small | hibrida_openai | Resto | 23 | 0.4783 | 0.6957 | 1.0000 | 0.6468 | 223.484 |
| nomic-embed-text | solo_vector_local | Total | 30 | 0.3333 | 0.6000 | 0.8667 | 0.4935 | 100.745 |
| nomic-embed-text | solo_vector_local | Código exacto | 4 | 0.2500 | 0.7500 | 1.0000 | 0.5250 | 99.992 |
| nomic-embed-text | solo_vector_local | Parafraseada | 3 | 0.3333 | 0.6667 | 0.6667 | 0.4444 | 99.715 |
| nomic-embed-text | solo_vector_local | Resto | 23 | 0.3478 | 0.5652 | 0.8696 | 0.4944 | 101.243 |
| nomic-embed-text | hibrida_local | Total | 30 | 0.4667 | 0.6000 | 0.9333 | 0.5889 | 279.505 |
| nomic-embed-text | hibrida_local | Código exacto | 4 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 254.223 |
| nomic-embed-text | hibrida_local | Parafraseada | 3 | 0.0000 | 0.0000 | 0.6667 | 0.1500 | 307.213 |
| nomic-embed-text | hibrida_local | Resto | 23 | 0.4348 | 0.6087 | 0.9565 | 0.5747 | 278.996 |
| bge-m3 | solo_vector_local | Total | 30 | 0.6333 | 0.9000 | 0.9333 | 0.7667 | 176.862 |
| bge-m3 | solo_vector_local | Código exacto | 4 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 176.844 |
| bge-m3 | solo_vector_local | Parafraseada | 3 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 176.859 |
| bge-m3 | solo_vector_local | Resto | 23 | 0.5217 | 0.8696 | 0.9130 | 0.6957 | 176.873 |
| bge-m3 | hibrida_local | Total | 30 | 0.4667 | 0.7333 | 0.9667 | 0.6389 | 355.620 |
| bge-m3 | hibrida_local | Código exacto | 4 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 331.071 |
| bge-m3 | hibrida_local | Parafraseada | 3 | 0.0000 | 0.3333 | 1.0000 | 0.3000 | 384.358 |
| bge-m3 | hibrida_local | Resto | 23 | 0.4348 | 0.7391 | 0.9565 | 0.6203 | 354.624 |

| Modelo | Fragmentos vectorizados | Dimensión | Indexación (s) | Tamaño (bytes) |
| --- | ---: | ---: | ---: | ---: |
| text-embedding-3-small | 429 | 1536 | — | — |
| nomic-embed-text | 429 | 768 | 136.624 | 274302450 |
| bge-m3 | 429 | 1024 | 361.908 | 1157672605 |

Etiquetas inválidas · ninguna.
Tokens de OpenAI · 1369.

El benchmark del 6/12/2026 usó el corpus que entonces estaba vigente y era visible para ingeniería y el filtro de
variantes de producción. Combina hasta 30 candidatos vectoriales y 30 de
texto completo con RRF (k=60) y evalúa los primeros 10. El coseno se calcula
sobre todo el corpus elegible, con NumPy si está disponible o con Python puro.
La referencia usa los vectores de OpenAI almacenados y omite los fragmentos que
carecen de ellos en la rama vectorial. Los mismos candidatos de texto completo
se reutilizan para todos los modelos.

Solo `nomic-embed-text` recibe el prefijo `search_document: ` para fragmentos
y `search_query: ` para consultas. La indexación local incluye la generación por
lotes y la preparación del índice en memoria. La latencia media por consulta
combina el tiempo amortizado de embedding por texto único con el filtrado y
ranking vectorial, más la búsqueda textual y la fusión para los modos híbridos.
El tamaño es el informado por `/api/tags`, en bytes.

Las métricas excluyen las consultas sin respuesta y las etiquetas inválidas.
Los JSONL incluyen los resultados de ambos grupos y los metadatos de la corrida.

## Interpretación

Corrida del 6/12/2026 en la misma notebook (CPU, sin GPU), con las 30 consultas con respuesta de la [evaluación del RAG](../evaluacion-rag/README.md).

| Configuración | Fragmento correcto en el top 10 | En el top 3 | MRR | Indexar 429 fragmentos | Modelo en disco |
| --- | --- | --- | --- | --- | --- |
| Híbrida con OpenAI (producción) | **30/30** | 21/30 | 0,67 | (ya indexado, pago) | — |
| Híbrida con **bge-m3** local | 29/30 | 22/30 | 0,64 | 6 min | 1,2 GB |
| Híbrida con nomic-embed-text local | 28/30 | 18/30 | 0,59 | 2,3 min | 0,27 GB |
| Solo vector OpenAI | 29/30 | 26/30 | 0,80 | — | — |
| Solo vector **bge-m3** local | 28/30 | **27/30** | 0,77 | 6 min | 1,2 GB |
| Solo vector nomic-embed-text local | 26/30 | 18/30 | 0,49 | 2,3 min | 0,27 GB |

1. **En la corrida del 6/12/2026, bge-m3 quedó cerca de OpenAI.** En modo híbrido encontró el fragmento correcto en 29 de 30 consultas (OpenAI: 30/30) y en modo solo vector obtuvo un MRR de 0,77 frente a 0,80 de OpenAI. Acertó todas las consultas de código exacto y todas las parafraseadas en el top 10. Es multilingüe, lo que importa porque las consultas mezclan español e inglés.
2. **nomic-embed-text no alcanza.** Es un modelo entrenado sobre todo en inglés: en vector solo cae a MRR 0,49 y pierde paráfrasis. Más liviano y rápido de indexar, pero peor.
3. **El ahorro de costo es despreciable; el valor es la soberanía.** Embeber las 35 consultas con OpenAI costó USD 0,00003 y reindexar todo el corpus cuesta centavos. Migrar solo tiene sentido si los documentos indexados fueran confidenciales (fichas internas de Cygnus) y no pudieran salir de la empresa: en ese caso bge-m3 es la opción.
4. **Costo de migrar.** Cambia la dimensión (1024 en lugar de 1536): habría que crear una columna `vector(1024)`, reindexar el corpus (≈ 6 min en esa CPU para los 429 fragmentos del 6/12/2026), cambiar el vectorizador de consultas al mismo tiempo y validar con esta misma evaluación antes del cambio. En Streamlit Community Cloud no hay Ollama: haría falta un servidor propio.
5. **Límites.** 30 consultas es una muestra chica; la latencia por consulta de esta tabla no es comparable entre proveedores (la de OpenAI está amortizada en un lote y la híbrida incluye la consulta de texto a la base desde Argentina).

## Ejecución

Con los modelos ya instalados en Ollama y la configuración de PostgreSQL y
OpenAI disponible en el entorno, ejecutar desde la raíz:

```bash
python scripts/evaluar_embeddings_locales.py --modelos nomic-embed-text bge-m3
```

El script lee PostgreSQL en una transacción de solo lectura. Ollama recibe el
corpus y las consultas por loopback. OpenAI recibe una sola vez cada texto de
búsqueda distinto para calcular los vectores de referencia. Cada ejecución
escribe un JSONL fechado en `docs/ia-local/benchmark/` y actualiza este informe.
