# Plan de implementación — ATCIU (Entrega 2)

Base: especificación de la Entrega 1 (9/11/2026). Este plan traduce esa especificación en un MVP desplegable.

## 1. Alcance del MVP

| Nivel | Caso | Contenido |
|---|---|---|
| Núcleo (obligatorio) | UC-02 | Consulta técnico-comercial con RAG, citas verificadas y login con roles |
| Diferencial (obligatorio) | UC-01 | Evaluación de integración: extracción de parámetros + `compat_engine` + HITL |
| Si sobra tiempo | UC-03 / externo | Matriz de pliegos (fan-out `Send`), investigador externo (GitHub, Mouser) |

Fuera de alcance: control de robots, compras, ERP y portal para clientes (igual que en la Entrega 1).

## 2. Agentes del producto (LangGraph)

### Nodos con LLM
| # | Agente | Función | Salida |
|---|---|---|---|
| A1 | Clasificador | Intención + entidades (modelo, variante, componente) | Pydantic; candidato a Ollama local |
| A2 | Evaluador de evidencia | Reformula la consulta y juzga si los chunks alcanzan | suficiente / insuficiente + faltantes |
| A3 | Investigador externo (opc.) | ReAct con herramientas de solo lectura | Evidencia `provisional` |
| A4 | Extractor de parámetros | V/I/niveles/pinout desde el datasheet, cada uno con su cita | Pydantic con `fuente_chunk_id` |
| A5 | Redactor | Respuesta o informe citando solo la evidencia recibida | Texto con `[c:id]` |
| A6 | Analista de pliegos (opc.) | Divide el pliego en requisitos y evalúa cada uno | cumple / no cumple / sin evidencia |

### Nodos determinísticos
`guard_input` · `resolve_entities` · `retrieve_hybrid` · `compat_engine` · `verify_citations` · `budget_guard` · `human_review` (interrupt) · `audit`

### Grafo

```
START → guard_input ─(bloqueado)→ END
      → classify_intent (A1) → resolve_entities ─(ambiguo)→ ask_clarification [interrupt]
      → router:
         comercial/técnica: retrieve_hybrid → grade_evidence (A2)
                            ─(insuficiente y externo permitido)→ external_research (A3) ↺
                            → draft_answer (A5) → verify_citations ─(falla, 1 reintento)→ draft_answer
         integración:       retrieve specs → extract_params (A4) → compat_engine
                            ─(data_insufficient)→ informe
                            → draft (A5) → human_review [interrupt]
         pliego:            split_requirements (A6) → Send ×N eval_req → aggregate → human_review
         fuera de alcance:  respuesta fija
      → audit → END
```

### Estado (`ATCIUState`)
`user{id, role, acl}`, `query`, `intent`, `entities`, `evidence[]`, `external_evidence[]`, `params`, `compat_result`, `draft`, `citations`, `status`, `usage{tokens_in, tokens_out, usd, ms_por_nodo}`, `errors[]`.

Checkpointer: `PostgresSaver`, necesario para HITL y para las tareas asíncronas (`202` + `GET /tareas/{id}`).

## 3. Stack propuesto (a confirmar)

| Componente | Propuesta | Motivo |
|---|---|---|
| Backend | FastAPI + LangGraph | Respeta la Entrega 1; async; Pydantic |
| DB / vectores / auth / archivos | Supabase (Postgres + pgvector + Auth + Storage) | Un solo servicio cubre ACID, embeddings, login y PDFs |
| Worker | Background task + checkpointer | Simplifica el worker separado de la Entrega 1 (ADR) |
| Frontend | Next.js en Vercel (alt.: Streamlit) | Estados de carga, cancelar y errores claros (Nielsen) |
| Hosting backend | Render / Railway (Docker) | CI/CD desde GitHub |
| LLM | Agnóstico; por defecto GPT-5.4 mini | Desacople de proveedor (Entrega 1) |
| Observabilidad | LangSmith + logs JSON | Trazas por nodo, ms y tokens (sección 3.2) |
| Local | Ollama para A1 | Sección 7 |

## 4. Fases

| Fase | Entregable | Estado |
|---|---|---|
| 0 | Repo, estructura, plan, agentes de Claude Code, CI, gitleaks | en curso |
| 1 | Esquema SQL, seed sintético, ingesta de documentos públicos | — |
| 2 | Grafo mínimo de consulta + tests con LLM simulado | — |
| 3 | Login + frontend mínimo + **primer despliegue** | — |
| 4 | Subgrafo de integración + `compat_engine` + HITL | — |
| 5 | Seguridad OWASP + observabilidad | — |
| 6 | (opc.) Investigador externo | — |
| 7 | (opc.) Pliegos | — |
| 8 | Ollama + benchmark, prueba con usuario, Nielsen, documento final | — |

## 5. Decisiones abiertas
- Fecha de entrega.
- Proveedor de LLM y API keys disponibles.
- Frontend: Next.js o Streamlit.
- Usuario real para la prueba de UX.
- Documentos públicos de Unitree a indexar.
