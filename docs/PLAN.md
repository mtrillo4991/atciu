# Plan de implementación — ATCIU (Entrega 2)

Base: especificación de la Entrega 1 (9/11/2026). Este plan traduce esa especificación en un MVP desplegable.

## 0. Decisiones tomadas (1/12/2026)

| Tema | Decisión | Consecuencia |
|---|---|---|
| Plazo | Entrega el **7/12/2026 a las 23:59**; 1–2 h/día (~10–14 h) | Alcance recortado al núcleo + integración simplificada |
| LLM | **OpenAI** (GPT-5.4 mini + embeddings) | Clave protegida según la sección 6 |
| Frontend | **Streamlit** | Monolito Python; ver ADR 0001 |
| Prueba UX | Un compañero de trabajo | Guion de tareas en la fase del día 6 |
| Fuentes | Inventario por agente `investigador-fuentes` | `docs/fuentes/inventario.md` |
| Región DB | Supabase en **us-east-1** (no São Paulo) | Misma región que Streamlit Community Cloud: menor latencia app↔DB |
| Esquema DB | Tablas en esquema `atciu`, no `public` | La API REST automática de Supabase no las expone (seguridad) |
| Precios | **ATCIU no maneja precios, stock ni márgenes** (2/12) | La Entrega 1 no los especifica; las consultas de precio se clasifican como fuera de alcance y se derivan al responsable comercial |
| Alimentación B2 | Límites por **grupo compartido** (24 V: 10 A total; 12 V: 10 A total compartido con el procesador; USB: 3 A total, 1,5 A/puerto) | Fuente oficial M01: los puertos están en paralelo; la evaluación de integración suma los consumos contra el total del grupo |
| Revisión humana de datos | Martín revisó los 6 puntos (2/12): fuentes secundarias como complemento (opción a), componentes candidatos confirmados, permisos por rol confirmados | Cumple el principio de la Entrega 1: nada se publica sin revisión de ingeniería |

## 1. Alcance del MVP

| Nivel | Caso | Contenido |
|---|---|---|
| Obligatorio | UC-02 | Consulta técnico-comercial con RAG, citas verificadas, login con roles |
| Obligatorio | UC-01 | Evaluación de integración: extracción de parámetros + `compat_engine` + aprobación humana |
| Fuera por plazo | UC-03 / externo | Pliegos e investigador externo: se documentan como trabajo futuro |

## 2. Agentes del producto (LangGraph)

| # | Agente | Función | En el MVP |
|---|---|---|---|
| A1 | Clasificador | Intención + entidades | Sí (candidato a Ollama) |
| A2 | Evaluador de evidencia | ¿Alcanzan los chunks? | Sí |
| A4 | Extractor de parámetros | V/I/niveles con cita | Sí |
| A5 | Redactor | Respuesta citando solo la evidencia | Sí |
| A3 | Investigador externo | ReAct de solo lectura | No (futuro) |
| A6 | Analista de pliegos | Matriz de cumplimiento | No (futuro) |

Nodos determinísticos: `guard_input` · `resolve_entities` · `retrieve_hybrid` · `compat_engine` · `verify_citations` · `budget_guard` · `human_review` · `audit`.

```
START → guard_input ─(bloqueado)→ END
      → classify_intent (A1) → resolve_entities
      → router:
         comercial/técnica: retrieve_hybrid → grade_evidence (A2) → draft_answer (A5)
                            → verify_citations ─(falla, 1 reintento)→ draft_answer
         integración:       retrieve specs → extract_params (A4) → compat_engine
                            → draft (A5) → human_review (aprobación en la UI, rol ingeniería)
         fuera de alcance:  respuesta fija
      → audit → END
```

## 3. Stack

| Componente | Elección | Motivo |
|---|---|---|
| Frontend + app | Streamlit (Community Cloud) | Plazo de una semana; todo en Python; despliegue directo desde GitHub |
| Orquestación | LangGraph como paquete `backend/app` importado por Streamlit | Monolito modular (ADR 0001) |
| DB + vectores | Supabase Postgres + pgvector | ACID + embeddings en una base, como en la Entrega 1 |
| LLM | OpenAI GPT-5.4 mini; embeddings OpenAI | Costo de referencia de la Entrega 1 |
| Observabilidad | Logs JSON (ms, tokens, costo) + LangSmith | Sección 3.2 |
| Local | Ollama para A1 | Sección 7 |

## 4. Cronograma (1/12 → 7/12 23:59)

| Día | Fecha | Objetivo | Agente de apoyo |
|---|---|---|---|
| 1 | 1/12 | Decisiones, fuentes, cuentas (OpenAI, Supabase, Streamlit Cloud), esquema SQL + seed | investigador-fuentes, arquitecto |
| 2 | 2/12 | Ingesta de documentos + búsqueda híbrida + tests | arquitecto |
| 3 | 3/12 | Grafo de consulta + UI Streamlit con login + **primer despliegue** | evidencia-produccion |
| 4 | 4/12 | Integración: A4 + `compat_engine` + aprobación humana | arquitecto |
| 5 | 5/12 | OWASP (rate limit, injection, PII, presupuesto) + logs | auditor-seguridad |
| 6 | 6/12 | Prueba con compañero + Nielsen + Ollama benchmark + capturas | auditor-ux, ia-local |
| 7 | 7/12 | Documento final + revisión contra la matriz; **entrega antes de las 23:59** | revisor-entrega |

Cada día cierra con commits y push (agente `git-cowork`).

## 5. Protección de la API key (pública en internet)

1. La clave vive solo en los *secrets* del hosting (Streamlit Cloud) y en `.env` local; nunca en el repo ni en el navegador.
2. Clave dedicada en un **proyecto propio de OpenAI** para ATCIU, con **presupuesto mensual** bajo y permisos restringidos a los modelos usados.
3. Crédito **prepago** sin recarga automática: el gasto máximo es el saldo cargado.
4. La app exige **login**: solo usuarios invitados llegan al LLM.
5. Límites en código: consultas por usuario/minuto, tokens por consulta y presupuesto diario (`budget_guard`).
6. Después de la corrección: **revocar la clave** (la app queda con respuesta degradada o se apaga).
