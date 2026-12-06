# Arquitectura técnica definitiva — ATCIU (Entrega 2)

Diagrama de componentes generado a partir del código real (`streamlit_app.py`, `backend/app/**`, `scripts/**`). Si este diagrama y el código difieren, gana el código.

## 1. Diagrama de componentes

```mermaid
flowchart LR
    U(["Usuario interno<br/>(comercial · ingeniería · admin)"])

    subgraph SCC["Streamlit Community Cloud · un solo proceso Python (ADR 0001)"]
        direction TB
        UI["streamlit_app.py<br/>login · chat · estado por pasos · fuentes citadas<br/>st.session_state: usuario, historial<br/>Uso y costos · solo admin"]
        subgraph PKG["paquete backend/app (importado, no es un servicio aparte)"]
            direction TB
            SEC["security/<br/>guard.py (longitud, inyección, cuota)<br/>rbac.py (rol → niveles)<br/>autenticacion.py (login y sesión)<br/>hashing.py (scrypt) · markdown_seguro.py"]
            subgraph LG["graph/consulta.py · LangGraph StateGraph(Estado)"]
                direction LR
                N1["guard_input"] --> N2["clasificar 🤖"] --> N4["recuperar"] --> N5["evaluar_evidencia 🤖"] --> N7["redactar 🤖"] --> N8["verificar_citas"] --> N9["finalizar"]
                N1 -. bloqueo .-> N9
                N2 -.-> N3["respuesta_fija"] -.-> N9
                N5 -.-> N6["sin_evidencia"] -.-> N9
                N4 --> A4["extraer_parametros 🤖"] --> ROBOT["resolver_robot"] --> COMP["compat_engine"] --> N7
                N8 -. reintento .-> N7
            end
            REV["graph/aprobacion.py<br/>revisión humana de ingeniería"]
            LLM["llm.py · OpenAI Responses<br/>Pydantic · esfuerzo y verbosidad por nodo"]
            LOCAL["llm_local.py · solo A1<br/>Ollama opcional · respaldo a OpenAI"]
            RAG["rag/busqueda.py<br/>híbrida pgvector + tsvector<br/>fusión RRF (constante 60) · top 10"]
            EMB["rag/embeddings.py<br/>embeddings de consulta · LRU 256 · TTL 300 s"]
            DB["db/conexion.py<br/>psycopg · search_path=atciu<br/>pool local: 1–5 conexiones"]
            OBS["observability/<br/>registro.py · logs JSON<br/>panel.py · métricas con rol admin revalidado"]
        end
    end

    subgraph OAI["OpenAI API (proveedor externo)"]
        RESP["Responses API<br/>gpt-5.4-mini (LLM_MODEL)<br/>salida estructurada"]
        EMBAPI["Embeddings API<br/>text-embedding-3-small (1536 d)"]
    end

    OLL["Servidor Ollama opcional<br/>API de chat"]

    subgraph SUPA["Supabase PostgreSQL (us-east-1) · esquema atciu"]
        T_DOC[("documentos · documento_versiones<br/>documento_chunks<br/>embedding vector(1536) HNSW coseno<br/>tsv tsvector GIN")]
        T_CAT[("robot_modelos · robot_variantes<br/>interfaces · grupos_alimentacion · componentes")]
        T_OPS[("usuarios · tareas<br/>chequeos_compatibilidad · aprobaciones")]
        T_OBS[("uso_llm · eventos_auditoria<br/>validar_cuota() · reserva y decisión")]
        META[("atciu_meta.aplicados<br/>(control de migraciones)")]
    end

    subgraph OFF["Pipeline offline (scripts/, ejecutado a mano por el desarrollador)"]
        direction TB
        D1["ingesta_descargar.py<br/>httpx → data/raw/ (fuera de git)<br/>+ capturas manuales data/raw/manual/M01–M02<br/>+ sintéticos data/seed/docs/S01–S02"]
        D2["rag/extraccion.py<br/>HTML · Markdown · PDF · código py/cpp → Bloques"]
        D3["rag/chunking.py<br/>≤1200 chars, 1 línea de solapamiento,<br/>encabezado de contexto + etiquetas de variante"]
        D4["rag/embeddings.py<br/>lotes de 64"]
        D5["ingesta_cargar.py<br/>sha256 del texto → versión nueva solo si cambió<br/>--aprobar-como (rol ingeniería) ⇒ aprobado + vigente<br/>sin aprobador ⇒ guardada NO vigente"]
        D1 --> D2 --> D3 --> D4 --> D5
        MIG["db_aplicar.py<br/>migrations/ + seed/ en orden numérico,<br/>una transacción por archivo, sha256 inmutable"]
    end

    LOGS[/"stdout del contenedor<br/>(logs JSON: llm, recuperacion, bloqueo,<br/>citas_invalidas, consulta_finalizada, httpx)"/]

    U -- HTTPS / WebSocket de Streamlit --> UI
    UI -- "grafo().stream(estado, stream_mode='updates')" --> LG
    UI -- login, revalidación y renderizado seguro --> SEC
    UI -- bandeja y decisión --> REV --> DB
    ROBOT --> DB
    N1 --> SEC
    N2 & N5 & A4 & N7 --> LLM --> RESP
    N2 -. proveedor opcional .-> LOCAL --> OLL
    N4 --> RAG --> EMB --> EMBAPI
    RAG -- "filtro vigente + nivel_acceso del rol (SQL)" --> DB
    SEC -- login y cuota SQL en autocommit --> DB
    N9 -- "tareas · chequeos · auditoría" --> DB
    DB --> T_DOC & T_CAT & T_OPS & T_OBS
    UI -- Uso y costos --> OBS --> DB
    LG & LLM --> OBS --> LOGS
    D4 --> EMBAPI
    D5 -- "documento_versiones · documento_chunks · uso_llm(nodo='ingesta') · eventos_auditoria" --> T_DOC
    MIG --> META
    MIG --> T_CAT
```

Leyenda: 🤖 = nodo que llama al LLM. Línea punteada = ruta condicional alternativa (detalle en [grafo-consulta.md](grafo-consulta.md)).

## 2. Responsabilidades por componente

| Componente | Archivo(s) | Responsabilidad | IA / determinístico |
|---|---|---|---|
| Interfaz web | `streamlit_app.py` | Login con contador persistente y revalidación de sesión, chat, validación previa de longitud, muestra de pasos del grafo, renumeración de citas `[c:ID]` → `[n]`, renderizado con `markdown_seguro`, errores sin traza persistidos en historial y sección «Uso y costos» para admin | Determinístico |
| Guard de entrada | `security/guard.py` | Longitud 3–1000 caracteres, patrones de inyección (regex), límite por minuto (`RATE_LIMIT_PER_MIN`, 10) y presupuesto diario por usuario (`DAILY_BUDGET_USD_PER_USER`, 0,50 USD) sobre `uso_llm`. Una sentencia en autocommit llama a `atciu.validar_cuota` para bloquear por usuario, reservar, contar y decidir. El rechazo revierte la reserva | Determinístico |
| RBAC | `security/rbac.py` | Rol → niveles de acceso; rol desconocido ⇒ solo `publico` (falla cerrada); `restringido` no lo lee ningún rol | Determinístico |
| Contraseñas | `security/hashing.py` | scrypt (N=2^14, r=8, p=1) con sal, comparación en tiempo constante | Determinístico |
| Autenticación | `security/autenticacion.py` | Registra intentos en `eventos_auditoria`; bloquea tras 5 fallos en 15 minutos por nombre de usuario. Revalida en DB que la cuenta siga activa y conserve el mismo rol | Determinístico |
| Revisión humana | `graph/aprobacion.py` | Ingeniería revisa informes persistidos desde la UI. Valida sesión, rol, versión y separación de solicitante y revisor. Persiste la decisión, el estado y la auditoría en una transacción | Determinístico |
| Orquestación | `graph/consulta.py` | StateGraph de 12 nodos, rutas condicionales, reintento único de redacción, persistencia final | Mixto (4 nodos LLM) |
| Prompts | `graph/prompts.py` | Instrucciones de A1/A2/A4/A5; contenido recuperado delimitado como `<documento>` no confiable; respuestas fijas (precio / fuera de alcance) | Texto |
| Cliente OpenAI | `llm.py` | `responses.parse` con esquema Pydantic, esfuerzo y verbosidad configurables por nodo, `MAX_OUTPUT_TOKENS` (4000 por defecto), timeout de 30 s y un reintento del SDK. Registra tokens y costo | Frontera con la IA |
| Clasificador local opcional | `llm_local.py`, `graph/consulta.py` | Con `CLASIFICADOR_PROVEEDOR=ollama`, A1 intenta Ollama y recurre a OpenAI ante errores previstos o salida inválida. La barrera de precio se aplica en ese modo a la clasificación resultante | Mixto |
| Búsqueda | `rag/busqueda.py` | `texto_busqueda` combina las palabras clave de A1 y la consulta original, tanto en producción como en la evaluación RAG. Top 30 vectorial por coseno y top 30 de texto completo (`simple`), fusionados con RRF y recortados a `K_PRODUCCION = 10`. Filtros de vigencia, rol y variante en SQL. Si falla el embedding, busca solo por texto | Determinístico (usa embeddings) |
| Embeddings de consulta | `rag/embeddings.py` | `embeber_consulta` reutiliza vectores con una caché LRU en el proceso. En un acierto devuelve cero tokens | API de embeddings |
| Ingesta | `rag/extraccion.py`, `rag/chunking.py`, `rag/embeddings.py`, `scripts/ingesta_*.py` | Extracción por formato, chunking con variante, embeddings, versión por sha256, publicación solo con aprobador de ingeniería | Determinístico (usa embeddings) |
| Persistencia | `db/conexion.py`, `db/migrations`, `db/seed`, `scripts/db_aplicar.py` | Préstamo por operación del pool local de psycopg (1–5 conexiones, espera de hasta 10 s, `prepare_threshold=None`), esquema `atciu` fuera de PostgREST | Determinístico |
| Observabilidad | `observability/registro.py`, tablas `uso_llm`, `eventos_auditoria`, `tareas` | Logs JSON en stdout por llamada y por consulta (ms, tokens, costo, pasos); persistencia por consulta | Determinístico |
| Panel de uso y costos | `observability/panel.py`, `streamlit_app.py` | Panel de solo lectura para administración con agregados SQL de consultas, consumo, latencias y bloqueos del guard de los últimos 14 días calendario. Cada lectura comprueba en la base que la cuenta siga activa y tenga rol admin | Determinístico |
| Costos | `precios.py` | Tarifa de referencia por modelo → `costo_usd` | Determinístico |

En OpenAI, `clasificar` y `evaluar_evidencia` usan por defecto esfuerzo `none` y verbosidad `low`. `extraer_parametros` y `redactar` usan esfuerzo `low` y dejan la verbosidad al proveedor. Se pueden configurar con `LLM_<NODO>_REASONING_EFFORT` y `LLM_<NODO>_VERBOSITY`.

Con los 429 fragmentos vigentes medidos el 6/12/2026, PostgreSQL eligió búsqueda vectorial exacta (`Seq Scan + Sort` en `EXPLAIN`). El índice HNSW queda disponible a medida que crezca el corpus. [Stack](stack.md)

## 3. Frontera IA vs. determinístico

| La IA hace | El código hace (nunca la IA) |
|---|---|
| Clasificar intención, detectar variantes (limitadas a un `Literal` de 7 códigos) y reescribir la consulta en inglés para la búsqueda (A1) | Validar longitud, detectar inyección, aplicar cuota y presupuesto (`guard_input`) |
| Elegir qué fragmentos son relevantes y qué falta (A2) | Filtrar por rol, vigencia y variante **en SQL**, antes de que el LLM vea nada |
| Redactar la respuesta en español con citas `[c:ID]` y advertencias (A5) | Descartar IDs del evaluador que no fueron recuperados; verificar que cada cita exista y que haya al menos una (`verificar_citas`) |
| Extraer parámetros de componentes con cita (A4) | Resolver la interfaz y contrastar con el catálogo; calcular chequeos de tensión, corriente y niveles lógicos |
| — | Decidir la ruta del grafo (funciones `ruta_*`), responder precio / fuera de alcance con texto fijo, agregar el aviso de integración |
| — | Publicar versiones documentales (solo rol ingeniería), autenticar, registrar consumo y auditoría |

El informe de integración queda en `pending_review`. Otro usuario activo de ingeniería puede aprobarlo o rechazarlo desde la bandeja de revisiones. El resultado eléctrico y el estado de revisión son campos separados.

## 4. Caché: estado real

| Elemento | ¿Existe? | Detalle |
|---|---|---|
| Grafo compilado | Sí | `_GRAFO` global en `graph/consulta.py`, se compila una vez por proceso |
| Clientes OpenAI | Sí | `_cliente` global en `llm.py` y en `rag/embeddings.py` |
| Pool de conexiones | Sí | `conectar()` devuelve la conexión al pool al cerrar el contexto y confirma o revierte la transacción |
| Embeddings de consulta | Sí | LRU en memoria por proceso, hasta 256 entradas, con TTL de 300 s desde la inserción. La clave combina modelo y texto exacto de búsqueda. Un acierto devuelve una copia del vector y cero tokens |
| Respuestas y resultados de búsqueda | No | Cada recuperación ejecuta los filtros SQL y vuelve a buscar. El historial de Streamlit sirve para renderizar el chat |
| Re-embebido en la ingesta | Evitado | Si el sha256 del texto extraído ya existe para el documento, no se crea versión ni se gastan tokens (idempotencia, no caché) |

## 5. Observabilidad

- **Logs JSON en stdout** (`logger` `atciu` y `httpx`): eventos `llm` (nodo, modelo, tokens, costo, ms), `recuperacion` (cantidad de fragmentos, fuentes), `bloqueo` (motivo), `citas_invalidas`, `consulta_finalizada` (estado, intención, tokens, costo, duración total, pasos con ms) y cada request HTTP al proveedor con su código.
- **Tablas**: `uso_llm` (una fila por llamada LLM o embedding, incluida la ingesta con `nodo='ingesta'`, más reservas admitidas), `tareas` (entrada y resultado JSON de cada consulta), `eventos_auditoria` (consulta, publicación de versión, correcciones de datos).
- **UI**: cada respuesta muestra intención, segundos, tokens, costo en USD y el ID visible (`CON-AAAAMMDD-<32 hex>` para consultas e `INT-AAAAMMDD-<32 hex>` para informes). El sufijo tiene 128 bits aleatorios. Los errores de procesamiento muestran el `request_id` de consulta.
- **Uso y costos** (`observability/panel.py` y `streamlit_app.py`): sección de solo lectura para admin. Streamlit revalida la sesión al renderizar y cada lectura del panel verifica en `usuarios` que la cuenta siga activa y tenga rol `admin`. Los agregados abarcan hoy y los 13 días anteriores según PostgreSQL. Muestra consultas finalizadas sin bloqueo, costo diario y total, promedio por consulta, latencia p50 y p95 por tipo e intención, latencia de paso y métricas de llamada y tokens por nodo, y bloqueos por inyección, cuota o presupuesto. El total incluye ingesta, el promedio la excluye y ambos excluyen reservas.
- **Clasificador opcional**: los eventos `clasificador_respaldo` y `clasificador_barrera_precio` registran el motivo y el `request_id`.
- No hay LangSmith ni trazas distribuidas.

## Diferencias con la Entrega 1

| Entrega 1 | Código actual | Referencia |
|---|---|---|
| FastAPI + Worker con cola + frontend separado | Monolito Streamlit que importa `backend/app`; ejecución síncrona dentro de la sesión | ADR 0001 |
| API REST `/api/v1/consultas`, `/integraciones/evaluar` (HTTP 202), `/tareas/{id}`, `/revisiones/{id}/decision` | No hay API REST; el contrato es `estado_inicial()` + `grafo().stream()` | ADR 0001 |
| Redis opcional para caché/colas | No hay Redis ni caché de respuestas | — |
| Repositorio versionado de originales (PDF) | Originales en `data/raw/` local, fuera de git; en la base solo `sha256` y texto fragmentado | Sin ADR |
| LLM remoto: timeout 30 s, circuit breaker, fallback documental | Timeout 30 s y 1 reintento del SDK; Ollama tiene respaldo en OpenAI para A1 y la recuperación usa solo texto si fallan los embeddings | Sin ADR |
| LangSmith y Ollama para A1 (plan) | Logs JSON sin LangSmith; Ollama está disponible como proveedor opcional de A1 y se usa en el benchmark de IA local | PLAN §3 |
| Investigador externo (A3) y pliegos (A6) | Fuera del MVP | PLAN §1 |
| `compat_engine` + `human_review` para UC-01 | Motor determinístico en el grafo y revisión humana desde Streamlit | `graph/aprobacion.py` |
| GraphRAG evaluado | Pospuesto; grafo relacional | ADR 0002 |
| Catálogo comercial con precios | Eliminado (migración 004); `precio` → respuesta fija | PLAN §0; sin ADR propio |

---
Fuente: generado a partir del código en el commit 6d249a5
