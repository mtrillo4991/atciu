# Evidencia de producción — ATCIU

App: https://atciu-cygnus.streamlit.app · Hosting: Streamlit Community Cloud · DB: Supabase (us-east-1) · LLM: OpenAI gpt-5.4-mini.

## Capturas (`capturas/`)

| Archivo | Qué muestra |
|---|---|
| `00_login.png` | Pantalla de acceso (ventana de incógnito, URL de producción visible) |
| `01a_consulta_tecnica_g1.png` | Consulta técnica (rol comercial): respuesta con citas numeradas |
| `01b_consulta_tecnica_g1_fuentes_sin_precio.png` | Fuentes citadas con su contenido; la fila de precio ya no aparece (filtro del 3/12). Pie: 7,5 s · 4102 tokens · USD 0,0049 |
| `02_consulta_precio_derivada.png` | Consulta de precio: derivada al responsable comercial sin búsqueda ni redacción (3,0 s · 589 tokens) |
| `03_integracion_patlite_b2.png` | Informe de integración: tabla de chequeos determinísticos, faltantes y "Pendiente de revisión de ingeniería" |
| `04_revisiones_pendientes_antes.png` / `05_revision_registrada_despues.png` | Rol ingeniería: lista de informes y revisión registrada (HITL) |
| `06a_ollama_prompt_sin_descripciones.png` | Ollama (qwen2.5:3b) en terminal con prompt abreviado: clasifica mal (`precio`). Ver análisis de IA local |
| `06b_ollama_prompt_completo.png` | Ollama con el prompt completo: clasifica bien (`tecnica`, `B2`) |
| `07a_panel_uso_costos.png` | Producción, 9/12: panel "Uso y costos" (solo admin): 139 consultas finalizadas en 14 días, USD 0,8443 en total (incluye ingesta), USD 0,0060 de promedio por consulta |
| `07b_panel_costo_latencia.png` | Costo por día y latencia de punta a punta (p50/p95) por tipo e intención. Incluye consultas anteriores a las mejoras de latencia del 6/12 |
| `07c_panel_nodos_bloqueos.png` | Latencia y tokens promedio por nodo del grafo y bloqueos del guard por motivo (1 inyección bloqueada) |

## Traza de la consulta `CON-20261203-2984B1` (tabla `atciu.uso_llm` + `tareas.resultado`)

| Nodo | Modelo | Tokens in | Tokens out | USD | ms (llamada) |
|---|---|---|---|---|---|
| reserva (cuota) | — | 0 | 0 | 0 | 0 |
| clasificar | gpt-5.4-mini | 526 | 108 | 0,000881 | 1540 |
| recuperar (embedding) | text-embedding-3-small | 26 | 0 | 0,000001 | — |
| evaluar_evidencia | gpt-5.4-mini | 2220 | 87 | 0,002057 | 1216 |
| redactar | gpt-5.4-mini | 842 | 293 | 0,001950 | 2256 |

Duración total: **7345 ms** · pasos (ms): guard_input 327 · clasificar 1797 · recuperar 973 · evaluar_evidencia 1476 · redactar 2512 · verificar_citas 0 · finalizar 196. Estado: `completed`.

## Logs (`logs/`)
`log_produccion_httpx.txt`: traza completa de `CON-20261203-2984B1` en producción, con 4 llamadas a OpenAI (3 a `/v1/responses` y 1 a `/v1/embeddings`), todas con `"HTTP/1.1 200 OK"`, intercaladas con los eventos JSON de tokens, costo y ms.

`log_produccion_2026-12-03.txt`: líneas JSON de Streamlit Cloud con request_id, nodo, tokens, costo y ms por llamada y por consulta. Desde el commit `5efb2c6` cada llamada a OpenAI agrega una línea del logger `httpx2` con `"HTTP/1.1 200 OK"`.

## Latencia (consultas técnicas con duración registrada, 3/12)
Primeras 4 muestras: p50 ≈ 10,6 s · p95 ≈ 12,7 s (incluye mediciones desde Argentina; en producción la última fue 7,3 s). Objetivo de la Entrega 1: p95 ≤ 12 s. Se recalcula con más muestras tras la prueba de usuario.
