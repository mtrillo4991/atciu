# Evaluación de recuperación RAG

Fecha UTC · 20261206T154109.370055Z. Rol · ingenieria.
Embeddings · 1369 tokens, USD 0.00002738 estimados.
Dataset inválido · 0 consultas.

Las métricas incluyen solo consultas con respuesta y etiqueta válida.

| Modo | Tipo | Consultas | hit@1 | hit@3 | hit@10 | MRR |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| hibrida | Total | 30 | 0.5333 | 0.7000 | 1.0000 | 0.6748 |
| hibrida | Código exacto | 4 | 1.0000 | 1.0000 | 1.0000 | 1.0000 |
| hibrida | Parafraseada | 3 | 0.3333 | 0.3333 | 1.0000 | 0.4556 |
| hibrida | Resto | 23 | 0.4783 | 0.6957 | 1.0000 | 0.6468 |
| solo_texto | Total | 30 | 0.3667 | 0.6333 | 0.8333 | 0.5337 |
| solo_texto | Código exacto | 4 | 0.7500 | 1.0000 | 1.0000 | 0.8750 |
| solo_texto | Parafraseada | 3 | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| solo_texto | Resto | 23 | 0.3478 | 0.6522 | 0.9130 | 0.5440 |
| solo_vector | Total | 30 | 0.7000 | 0.8667 | 0.9667 | 0.7992 |
| solo_vector | Código exacto | 4 | 1.0000 | 1.0000 | 1.0000 | 1.0000 |
| solo_vector | Parafraseada | 3 | 1.0000 | 1.0000 | 1.0000 | 1.0000 |
| solo_vector | Resto | 23 | 0.6087 | 0.8261 | 0.9565 | 0.7381 |

## Mejor puntaje para consultas sin respuesta

| Consulta | Modo | Mejor puntaje |
| --- | --- | ---: |
| Q31 | hibrida | 0.030018 |
| Q31 | solo_texto | 0.016393 |
| Q31 | solo_vector | 0.016393 |
| Q32 | hibrida | 0.032266 |
| Q32 | solo_texto | 0.016393 |
| Q32 | solo_vector | 0.016393 |
| Q33 | hibrida | 0.032522 |
| Q33 | solo_texto | 0.016393 |
| Q33 | solo_vector | 0.016393 |
| Q34 | hibrida | 0.031778 |
| Q34 | solo_texto | 0.016393 |
| Q34 | solo_vector | 0.016393 |
| Q35 | hibrida | 0.032787 |
| Q35 | solo_texto | 0.016393 |
| Q35 | solo_vector | 0.016393 |
