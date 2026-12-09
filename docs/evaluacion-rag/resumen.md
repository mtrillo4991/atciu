# Evaluación de recuperación RAG

Fecha UTC · 20261209T003819.256068Z. Rol · ingenieria.
Embeddings · 1363 tokens, USD 0.00002726 estimados.
Dataset inválido · 0 consultas.

Las métricas incluyen solo consultas con respuesta y etiqueta válida.

| Modo | Tipo | Consultas | hit@1 | hit@3 | hit@10 | MRR |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| hibrida | Total | 28 | 0.5714 | 0.6786 | 0.9643 | 0.6801 |
| hibrida | Código exacto | 4 | 1.0000 | 1.0000 | 1.0000 | 1.0000 |
| hibrida | Parafraseada | 3 | 0.3333 | 0.3333 | 0.6667 | 0.3810 |
| hibrida | Resto | 21 | 0.5238 | 0.6667 | 1.0000 | 0.6619 |
| solo_texto | Total | 28 | 0.3929 | 0.5714 | 0.8214 | 0.5183 |
| solo_texto | Código exacto | 4 | 0.7500 | 1.0000 | 1.0000 | 0.8750 |
| solo_texto | Parafraseada | 3 | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| solo_texto | Resto | 21 | 0.3810 | 0.5714 | 0.9048 | 0.5244 |
| solo_vector | Total | 28 | 0.7500 | 0.8929 | 0.9643 | 0.8363 |
| solo_vector | Código exacto | 4 | 1.0000 | 1.0000 | 1.0000 | 1.0000 |
| solo_vector | Parafraseada | 3 | 1.0000 | 1.0000 | 1.0000 | 1.0000 |
| solo_vector | Resto | 21 | 0.6667 | 0.8571 | 0.9524 | 0.7817 |

## Mejor puntaje para consultas sin respuesta

| Consulta | Modo | Mejor puntaje |
| --- | --- | ---: |
| Q02 | hibrida | 0.031498 |
| Q02 | solo_texto | 0.016393 |
| Q02 | solo_vector | 0.016393 |
| Q07 | hibrida | 0.032522 |
| Q07 | solo_texto | 0.016393 |
| Q07 | solo_vector | 0.016393 |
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
