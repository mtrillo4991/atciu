# Plan de implementación — ATCIU (Entrega 2)

Base: especificación de la Entrega 1 (9/11/2026). Este plan traduce esa especificación en un MVP desplegable.

## 0. Decisiones tomadas (1/12/2026)

| Tema | Decisión | Consecuencia |
|---|---|---|
| Plazo | Entrega el **7/12/2026 a las 23:59**; 1–2 h/día (~10–14 h) | Alcance recortado al núcleo + integración simplificada |
| LLM | **OpenAI** (GPT-5.4 mini + embeddings) | Clave protegida según la sección 5 |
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
| A1 | Clasificador | Intención + entidades | Sí (OpenAI; Ollama se evalúa en el benchmark local) |
| A2 | Evaluador de evidencia | ¿Alcanzan los chunks? | Sí |
| A4 | Extractor de parámetros | V/I/niveles con cita | Sí |
| A5 | Redactor | Respuesta citando solo la evidencia | Sí |
| A3 | Investigador externo | ReAct de solo lectura | No (futuro) |
| A6 | Analista de pliegos | Matriz de cumplimiento | No (futuro) |

El grafo vigente tiene 12 nodos. `guard_input` incluye el control de presupuesto (`budget_guard` del plan original), cuota y revalidación de sesión. La revisión humana corre en Streamlit después de persistir el informe.

```
START → guard_input ─(bloqueado)→ finalizar
      → clasificar (A1) → respuesta_fija → finalizar
                        → recuperar
                          ├─ evaluar_evidencia (A2) → sin_evidencia → finalizar
                          │                        → redactar (A5)
                          └─ extraer_parametros (A4) → resolver_robot → compat_engine → redactar (A5)
      redactar → verificar_citas ─(falla, 1 reintento)→ redactar
                                → finalizar → END
```

## 3. Stack

| Componente | Elección | Motivo |
|---|---|---|
| Frontend + app | Streamlit (Community Cloud) | Plazo de una semana; todo en Python; despliegue directo desde GitHub |
| Orquestación | LangGraph como paquete `backend/app` importado por Streamlit | Monolito modular (ADR 0001) |
| DB + vectores | Supabase Postgres + pgvector | ACID + embeddings en una base, como en la Entrega 1 |
| LLM | OpenAI GPT-5.4 mini; embeddings OpenAI | Costo de referencia de la Entrega 1 |
| Observabilidad | Logs JSON (ms, tokens, costo); LangSmith no se usa | Métricas por llamada y consulta |
| Local | Ollama | Benchmark de IA local; fuera del flujo desplegado |

FastAPI y Next.js quedaron como alternativas futuras. `frontend/` es un directorio reservado. Ver el [borrador de justificación del stack](arquitectura/stack.md).

## 4. Cronograma original (1/12 → 7/12 23:59)

Los objetivos y agentes de apoyo son los del plan original. La última columna registra el avance al 3/12/2026 según el código y los artefactos disponibles.

| Día | Fecha | Objetivo | Agente de apoyo | Estado real al 3/12 |
|---|---|---|---|---|
| 1 | 1/12 | Decisiones, fuentes, cuentas (OpenAI, Supabase, Streamlit Cloud), esquema SQL + seed | investigador-fuentes, arquitecto | Decisiones, inventario, esquema y seed versionados. Servicios configurados para la demo según la evidencia. |
| 2 | 2/12 | Ingesta de documentos + búsqueda híbrida + tests | arquitecto | Ingesta, búsqueda híbrida y pruebas incorporadas. |
| 3 | 3/12 | Grafo de consulta + UI Streamlit con login + **primer despliegue** | evidencia-produccion | Grafo y login operativos. Primer despliegue con capturas y trazas. |
| 4 | 4/12 | Integración: A4 + `compat_engine` + aprobación humana | arquitecto | Implementado al 3/12. Hay evidencia de informe pendiente y decisión humana registrada. |
| 5 | 5/12 | OWASP (rate limit, injection, PII, presupuesto) + logs | auditor-seguridad | Controles y logs implementados. Revisión de seguridad documentada. |
| 6 | 6/12 | Prueba con compañero + Nielsen + Ollama benchmark + capturas | auditor-ux, ia-local | Guion y capturas de la app disponibles. Benchmark en curso y prueba con usuario pendiente de registro. |
| 7 | 7/12 | Documento final + revisión contra la matriz; **entrega antes de las 23:59** | revisor-entrega | Revisión final y entrega pendientes. |

## 5. Protección de la API key (pública en internet)

1. La clave vive solo en los *secrets* del hosting (Streamlit Cloud) y en `.env` local; nunca en el repo ni en el navegador.
2. Clave dedicada en un **proyecto propio de OpenAI** para ATCIU, con **presupuesto mensual** bajo y permisos restringidos a los modelos usados.
3. Crédito **prepago** sin recarga automática: el gasto máximo es el saldo cargado.
4. La app exige **login**: solo usuarios invitados llegan al LLM.
5. Límites en código: consultas por usuario/minuto, tokens por consulta y presupuesto diario dentro de `guard_input`.
6. Después de la corrección: **revocar la clave** (la app queda con respuesta degradada o se apaga).
