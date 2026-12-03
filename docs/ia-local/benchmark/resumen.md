# Benchmark A1 · combinado 2026-12-03 (Ollama 03:16 UTC, OpenAI 11:49 UTC)

| Modelo | Precisión intención | Variantes exactas | Jaccard medio | JSON válidos | p50 (ms) | p95 (ms) | Tokens/s | USD/1000 consultas | RAM est. (MiB) | size (MiB) | size_vram (MiB) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| ollama/llama3.2:3b | 65.0% | 52.5% | 0.537 | 40/40 | 7948.3 | 10425.7 | 9.5 | 0.0000 | 2442.9 | 2442.9 | 0.0 |
| ollama/qwen2.5:3b | 82.5% | 87.5% | 0.902 | 40/40 | 7360.6 | 8834.7 | 9.8 | 0.0000 | 2063.9 | 2063.9 | 0.0 |
| ollama/qwen3-vl:2b (parcial: 14/40) | 14.3% | 21.4% | 0.214 | 3/14 | 180102.0 | 180103.9 | 11.4 | 0.0000 | 1901.0 | 1901.0 | 0.0 |
| openai/gpt-5.4-mini | 100.0% | 100.0% | 1.000 | 40/40 | 1240.9 | 1507.7 | — | 0.8447 | — | — | — |

La primera llamada se excluye de p50/p95. «En frío» identifica la primera observación de esta corrida, que puede encontrar el modelo ya cargado. Las demás latencias incluyen los fallos. Tokens/s es la media de las tasas de generación informadas por Ollama. RAM estimada es size menos size_vram en /api/ps al terminar cada modelo y no representa el RSS total. El costo local de API es cero. Si falta consumo de nube, no se extrapola el costo.

## ollama/llama3.2:3b

Primera llamada (en frío): 27886.6 ms (JSON válido). [Resultados crudos](resultados_ollama_llama3.2_3b_20261203T031634115465Z.jsonl)

| Esperada / predicha | comercial_tecnica | tecnica | desarrollo | integracion | precio | fuera_de_alcance | sin_salida_valida |
| --- | --- | --- | --- | --- | --- | --- | --- |
| comercial_tecnica | 4 | 0 | 3 | 0 | 0 | 0 | 0 |
| tecnica | 0 | 7 | 0 | 0 | 0 | 0 | 0 |
| desarrollo | 0 | 4 | 3 | 0 | 0 | 0 | 0 |
| integracion | 0 | 0 | 1 | 5 | 0 | 1 | 0 |
| precio | 1 | 0 | 1 | 0 | 4 | 0 | 0 |
| fuera_de_alcance | 0 | 2 | 1 | 0 | 0 | 3 | 0 |

## ollama/qwen2.5:3b

Primera llamada (en frío): 9793.2 ms (JSON válido). [Resultados crudos](resultados_ollama_qwen2.5_3b_20261203T031634115465Z.jsonl)

| Esperada / predicha | comercial_tecnica | tecnica | desarrollo | integracion | precio | fuera_de_alcance | sin_salida_valida |
| --- | --- | --- | --- | --- | --- | --- | --- |
| comercial_tecnica | 4 | 3 | 0 | 0 | 0 | 0 | 0 |
| tecnica | 0 | 6 | 0 | 1 | 0 | 0 | 0 |
| desarrollo | 0 | 0 | 6 | 1 | 0 | 0 | 0 |
| integracion | 0 | 0 | 0 | 7 | 0 | 0 | 0 |
| precio | 1 | 0 | 0 | 0 | 4 | 1 | 0 |
| fuera_de_alcance | 0 | 0 | 0 | 0 | 0 | 6 | 0 |

## ollama/qwen3-vl:2b (parcial: 14/40)

Primera llamada (en frío): 180101.6 ms (ReadTimeout). [Resultados crudos](resultados_ollama_qwen3-vl_2b_20261203T031634115465Z.jsonl)

| Esperada / predicha | comercial_tecnica | tecnica | desarrollo | integracion | precio | fuera_de_alcance | sin_salida_valida |
| --- | --- | --- | --- | --- | --- | --- | --- |
| comercial_tecnica | 0 | 0 | 0 | 0 | 0 | 0 | 3 |
| tecnica | 0 | 0 | 0 | 0 | 0 | 0 | 3 |
| desarrollo | 0 | 0 | 0 | 0 | 0 | 0 | 2 |
| integracion | 0 | 0 | 0 | 0 | 0 | 0 | 2 |
| precio | 0 | 0 | 0 | 0 | 0 | 1 | 1 |
| fuera_de_alcance | 0 | 0 | 0 | 0 | 0 | 2 | 0 |

## openai/gpt-5.4-mini

Primera llamada (en frío): 1730.0 ms (JSON válido). [Resultados crudos](resultados_openai_gpt-5.4-mini_20261203T114904052272Z.jsonl)

| Esperada / predicha | comercial_tecnica | tecnica | desarrollo | integracion | precio | fuera_de_alcance | sin_salida_valida |
| --- | --- | --- | --- | --- | --- | --- | --- |
| comercial_tecnica | 7 | 0 | 0 | 0 | 0 | 0 | 0 |
| tecnica | 0 | 7 | 0 | 0 | 0 | 0 | 0 |
| desarrollo | 0 | 0 | 7 | 0 | 0 | 0 | 0 |
| integracion | 0 | 0 | 0 | 7 | 0 | 0 | 0 |
| precio | 0 | 0 | 0 | 0 | 6 | 0 | 0 |
| fuera_de_alcance | 0 | 0 | 0 | 0 | 0 | 6 | 0 |
