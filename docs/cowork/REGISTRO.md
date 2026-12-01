# Registro de Co-Work (insumo para la Sección 6)

Se completa durante el desarrollo, no al final. Cada entrada: fecha, herramienta, tarea, aporte, error detectado y corrección humana, commit relacionado.

| Fecha | Herramienta | Tarea | Aporte | Error / corrección humana | Commit |
|---|---|---|---|---|---|
| 2026-11-29 | Claude Code (Opus 5.5) | Análisis de la consigna de la Entrega 2 frente a la Entrega 1; plan de MVP, grafo LangGraph y estructura del repo | Recorte del alcance en niveles; separación de nodos LLM y determinísticos | Pendiente de revisión humana del plan | — |
| 2026-12-01 | Claude Code (Opus 5.5) | Recorte del plan a una semana; ADR de monolito Streamlit; política de protección de la API key; agente de búsqueda de fuentes públicas | Cronograma diario y medidas de contención de gasto | Decisión humana: Streamlit por plazo, OpenAI como proveedor, preocupación por exponer la clave → se agregó la sección 5 del plan | — |
| 2026-12-01 | Claude Code — subagente investigador-fuentes | Inventario de 11 fuentes públicas (Unitree, Weston Robot, datasheets WS2812B, SN74AHCT125, DDR-15, Patlite LR6) y propuesta de datos sintéticos | Encontró corrientes y pinouts del B2 en una fuente secundaria; detectó revisiones contradictorias del WS2812B | No pudo leer support.unitree.com (SPA): queda descartada hasta revisión manual. Enlaces verificados de nuevo (HTTP 200) antes del commit | — |
| 2026-12-01 | Claude Code (Opus 5.5) | Esquema SQL inicial (esquema `atciu`, pgvector, HNSW + tsvector), seed con datos públicos y sintéticos, script de migraciones idempotente | Traducción directa de las entidades de la Entrega 1; restricciones en DB (una versión vigente, idempotency_key única, vigente ⇒ aprobado) | Error de la IA: el seed falló por tipos (columnas todo-NULL en VALUES inferidas como text). La transacción por archivo evitó datos a medias; se corrigió con casts explícitos. Humano: diagnosticó junto a Claude la falla de contraseña de Supabase | — |

## Notas para la reflexión final
- ¿Qué hubiera demorado el triple sin IA?
- ¿Qué fallo grave tuvo que corregir el programador?
