# Evaluación de recuperación RAG

Fecha UTC · 20261209T005025.687849Z. Rol · ingenieria.
Embeddings · 1363 tokens, USD 0.00002726 estimados.
Dataset inválido · 0 consultas.

Las métricas incluyen solo consultas con respuesta y etiqueta válida.

| Modo | Tipo | Consultas | hit@1 | hit@3 | hit@10 | MRR |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| hibrida | Total | 26 | 0.5769 | 0.7308 | 0.9615 | 0.6952 |
| hibrida | Código exacto | 4 | 1.0000 | 1.0000 | 1.0000 | 1.0000 |
| hibrida | Parafraseada | 3 | 0.3333 | 0.3333 | 0.6667 | 0.4000 |
| hibrida | Resto | 19 | 0.5263 | 0.7368 | 1.0000 | 0.6777 |
| solo_texto | Total | 26 | 0.4231 | 0.5385 | 0.8077 | 0.5250 |
| solo_texto | Código exacto | 4 | 0.7500 | 1.0000 | 1.0000 | 0.8750 |
| solo_texto | Parafraseada | 3 | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| solo_texto | Resto | 19 | 0.4211 | 0.5263 | 0.8947 | 0.5342 |
| solo_vector | Total | 26 | 0.8462 | 0.9231 | 0.9615 | 0.8846 |
| solo_vector | Código exacto | 4 | 1.0000 | 1.0000 | 1.0000 | 1.0000 |
| solo_vector | Parafraseada | 3 | 1.0000 | 1.0000 | 1.0000 | 1.0000 |
| solo_vector | Resto | 19 | 0.7895 | 0.8947 | 0.9474 | 0.8421 |

## Mejor puntaje para consultas sin respuesta

| Consulta | Modo | Mejor puntaje |
| --- | --- | ---: |
| Q02 | hibrida | 0.031746 |
| Q02 | solo_texto | 0.016393 |
| Q02 | solo_vector | 0.016393 |
| Q07 | hibrida | 0.031545 |
| Q07 | solo_texto | 0.016393 |
| Q07 | solo_vector | 0.016393 |
| Q29 | hibrida | 0.031754 |
| Q29 | solo_texto | 0.016393 |
| Q29 | solo_vector | 0.016393 |
| Q30 | hibrida | 0.029727 |
| Q30 | solo_texto | 0.016393 |
| Q30 | solo_vector | 0.016393 |
| Q31 | hibrida | 0.032522 |
| Q31 | solo_texto | 0.016393 |
| Q31 | solo_vector | 0.016393 |
| Q32 | hibrida | 0.032018 |
| Q32 | solo_texto | 0.016393 |
| Q32 | solo_vector | 0.016393 |
| Q33 | hibrida | 0.032018 |
| Q33 | solo_texto | 0.016393 |
| Q33 | solo_vector | 0.016393 |
| Q34 | hibrida | 0.032522 |
| Q34 | solo_texto | 0.016393 |
| Q34 | solo_vector | 0.016393 |
| Q35 | hibrida | 0.032522 |
| Q35 | solo_texto | 0.016393 |
| Q35 | solo_vector | 0.016393 |
