# Evaluación de recuperación RAG

Fecha UTC · 20261209T001117.235491Z. Rol · ingenieria.
Embeddings · 1369 tokens, USD 0.00002738 estimados.
Dataset inválido · 0 consultas.

Las métricas incluyen solo consultas con respuesta y etiqueta válida.

| Modo | Tipo | Consultas | hit@1 | hit@3 | hit@10 | MRR |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| hibrida | Total | 30 | 0.5333 | 0.7333 | 1.0000 | 0.6714 |
| hibrida | Código exacto | 4 | 1.0000 | 1.0000 | 1.0000 | 1.0000 |
| hibrida | Parafraseada | 3 | 0.3333 | 0.3333 | 1.0000 | 0.4143 |
| hibrida | Resto | 23 | 0.4783 | 0.7391 | 1.0000 | 0.6478 |
| solo_texto | Total | 30 | 0.3667 | 0.5667 | 0.8667 | 0.5179 |
| solo_texto | Código exacto | 4 | 0.7500 | 1.0000 | 1.0000 | 0.8750 |
| solo_texto | Parafraseada | 3 | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| solo_texto | Resto | 23 | 0.3478 | 0.5652 | 0.9565 | 0.5233 |
| solo_vector | Total | 30 | 0.7000 | 0.8667 | 0.9667 | 0.7992 |
| solo_vector | Código exacto | 4 | 1.0000 | 1.0000 | 1.0000 | 1.0000 |
| solo_vector | Parafraseada | 3 | 1.0000 | 1.0000 | 1.0000 | 1.0000 |
| solo_vector | Resto | 23 | 0.6087 | 0.8261 | 0.9565 | 0.7381 |

## Mejor puntaje para consultas sin respuesta

| Consulta | Modo | Mejor puntaje |
| --- | --- | ---: |
| Q31 | hibrida | 0.030310 |
| Q31 | solo_texto | 0.016393 |
| Q31 | solo_vector | 0.016393 |
| Q32 | hibrida | 0.032266 |
| Q32 | solo_texto | 0.016393 |
| Q32 | solo_vector | 0.016393 |
| Q33 | hibrida | 0.032522 |
| Q33 | solo_texto | 0.016393 |
| Q33 | solo_vector | 0.016393 |
| Q34 | hibrida | 0.032018 |
| Q34 | solo_texto | 0.016393 |
| Q34 | solo_vector | 0.016393 |
| Q35 | hibrida | 0.032787 |
| Q35 | solo_texto | 0.016393 |
| Q35 | solo_vector | 0.016393 |
