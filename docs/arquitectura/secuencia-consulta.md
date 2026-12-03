# UML de secuencia — login y consulta técnico-comercial

Fuente: `streamlit_app.py`, `backend/app/graph/consulta.py`, `backend/app/llm.py`, `backend/app/rag/busqueda.py`, `backend/app/security/*.py`.

## 1. Login

```mermaid
sequenceDiagram
    autonumber
    actor U as Usuario
    participant ST as Streamlit (streamlit_app.py)
    participant H as security/hashing.py
    participant PG as Postgres (atciu)

    U->>ST: abre la app
    ST->>ST: "usuario" ∉ session_state ⇒ login()
    alt intentos_login ≥ 5
        ST-->>U: "Demasiados intentos fallidos…" (no muestra el formulario)
    else
        U->>ST: usuario + contraseña (form, max_chars 50/100)
        ST->>PG: select id, username, nombre, rol, password_hash<br/>from usuarios where username=%s and activo
        alt la base no responde
            PG--xST: excepción
            ST-->>U: "No se pudo conectar con la base de datos…" (sin traza)
        else fila encontrada
            PG-->>ST: fila
            ST->>H: verificar(clave, password_hash)
            H-->>ST: scrypt + hmac.compare_digest
        end
        alt credenciales válidas
            ST->>ST: session_state.usuario = {id, username, nombre, rol}<br/>historial = [] · intentos_login = 0 · rerun
            ST-->>U: pantalla de chat
        else usuario inexistente o clave incorrecta
            ST->>ST: intentos_login += 1 · sleep(1 s)
            ST-->>U: "Usuario o contraseña incorrectos." (mismo mensaje en ambos casos)
        end
    end
```

El contador de intentos vive en `st.session_state`: se reinicia al abrir una sesión nueva del navegador.

## 2. Consulta comercial-técnica exitosa (con caminos de error)

Ejemplo: "¿Cuál es la autonomía y la batería del G1?" (intención `comercial_tecnica`).

```mermaid
sequenceDiagram
    autonumber
    actor U as Usuario
    participant ST as Streamlit
    participant LG as LangGraph (grafo())
    participant GD as guard (security)
    participant OA as OpenAI
    participant PG as Postgres (atciu)

    U->>ST: chat_input(consulta)
    ST->>GD: validar_texto(consulta) (prevención local)
    alt vacía o > 1000 caracteres
        GD-->>ST: permitido=False
        ST-->>U: aviso, sin invocar el grafo ni gastar tokens
    end
    ST->>LG: grafo().stream(estado_inicial(consulta, usuario), stream_mode="updates")

    Note over LG,GD: guard_input
    LG->>GD: validar_texto (longitud + patrones de inyección)
    LG->>GD: validar_cuota(usuario.id)
    GD->>PG: count(distinct request_id) último minuto,<br/>sum(costo_usd) del día from uso_llm
    PG-->>GD: ultimo_minuto, costo_hoy
    GD-->>LG: permitido
    LG-->>ST: update guard_input ⇒ "✓ Validando la consulta y la cuota"

    Note over LG,OA: clasificar (A1)
    LG->>OA: responses.parse(model=gpt-5.4-mini, input=[system CLASIFICADOR, user <consulta>],<br/>text_format=Clasificacion, reasoning.effort=low, timeout 30 s, 1 reintento)
    OA-->>LG: JSON según el schema ⇒ output_parsed: Clasificacion
    LG->>LG: model_dump() → estado.clasificacion · Uso(tokens, costo, ms) · log "llm"
    LG->>LG: ruta_intencion ⇒ "recuperar"

    Note over LG,PG: recuperar (búsqueda híbrida)
    LG->>OA: embeddings.create(text-embedding-3-small, consulta_busqueda + consulta)
    alt embeddings OK
        OA-->>LG: vector 1536 d
        LG->>PG: top 30 por embedding <=> q (HNSW)<br/>WHERE versión vigente AND nivel_acceso ∈ niveles(rol) AND variantes
    else OpenAI falla en embeddings
        OA--xLG: excepción capturada en buscar()
        Note over LG: degradación: solo texto completo, 0 tokens de embedding
    end
    LG->>PG: top 30 por tsv @@ to_tsquery('simple', …) con los mismos filtros
    PG-->>LG: rankings de chunk_id
    LG->>LG: fusión RRF (k=60) → top 10
    LG->>PG: select contenido + metadatos de documentos (re-filtra nivel_acceso)
    PG-->>LG: list[Evidencia] · log "recuperacion"

    Note over LG,OA: evaluar_evidencia (A2)
    LG->>OA: responses.parse(text_format=EvaluacionEvidencia, fragmentos como <documento id=…>)
    OA-->>LG: EvaluacionEvidencia
    LG->>LG: ids_relevantes ∩ chunk_ids recuperados
    alt ids_relevantes vacío
        LG->>LG: sin_evidencia ⇒ estado=data_insufficient (luego finalizar)
    end

    Note over LG,OA: redactar (A5) + verificar_citas
    LG->>OA: responses.parse(text_format=Redaccion, effort=medium, solo fragmentos relevantes)
    OA-->>LG: Redaccion{respuesta con [c:ID], advertencias}
    LG->>LG: verificar_citas: regex [c:(\d+)] ⊆ evidencias y ≥ 1 cita
    alt citas inválidas o ausentes (intento 1)
        LG->>LG: log "citas_invalidas" · error_citas
        LG->>OA: redactar de nuevo con el error del verificador en el prompt
        OA-->>LG: Redaccion
        LG->>LG: verificar_citas
        opt vuelve a fallar (intentos ≥ 2)
            LG->>LG: estado=needs_evidence · citas=[] · respuesta fija + fuentes encontradas
        end
    end
    LG->>LG: estado=completed · citas validadas

    Note over LG,PG: finalizar
    LG->>PG: insert tareas(id=request_id, tipo='consulta', estado, entrada, resultado jsonb)
    LG->>PG: insert uso_llm (una fila por Uso)
    LG->>PG: insert eventos_auditoria(accion='consulta', entidad='tarea')
    PG-->>LG: commit (al cerrar la conexión)
    LG->>LG: log "consulta_finalizada" (tokens, costo, pasos con ms)
    LG-->>ST: updates de cada nodo (uso y pasos se acumulan)
    ST->>ST: historial.append(respuesta, citas, evidencias, meta)
    ST-->>U: respuesta con [1], [2]…, advertencias, "Fuentes citadas", intención · s · tokens · USD · id

    rect rgb(254, 226, 226)
    Note over ST,PG: Proveedor o base caídos en cualquier nodo (timeout 30 s + 1 reintento agotados,<br/>error HTTP, output_parsed=None ⇒ ValueError, Postgres inaccesible)
    LG--xST: la excepción se propaga fuera de grafo().stream()
    ST-->>U: status "No se pudo completar la consulta" + "El servicio de IA o la base de datos<br/>no respondieron… avisá al administrador indicando el id CON-…" (sin traza)
    Note over LG,PG: finalizar no se ejecuta: no queda fila en tareas/uso_llm; solo los logs JSON ya emitidos
    end
```

### Serialización de contratos

1. `llm.estructurado()` envía el modelo Pydantic como `text_format`; el SDK de OpenAI lo convierte en JSON Schema estricto y parsea la respuesta a una instancia (`output_parsed`).
2. Los nodos guardan `salida.model_dump()` (dict) en el estado; las evidencias viajan como dataclasses `Evidencia` y el consumo como dataclasses `llm.Uso`.
3. `finalizar` serializa entrada y resultado con `json.dumps(..., ensure_ascii=False)` hacia columnas `jsonb`.

### Control de excepciones (resumen)

| Falla | Dónde se maneja | Resultado para el usuario | Persistencia |
|---|---|---|---|
| Consulta vacía / larga | UI (antes del grafo) | Aviso inmediato | Ninguna |
| Inyección, rate limit, presupuesto | `guard_input` → `finalizar` | Mensaje del guard, estado `failed` | `tareas` + `eventos_auditoria` |
| Embeddings caídos | `rag/busqueda.buscar` (try/except) | Respuesta normal con búsqueda solo por texto completo | Normal |
| LLM caído / timeout / salida inválida | Se propaga; `procesar()` captura `Exception` | Mensaje genérico con `request_id`, sin traza | No se persiste la tarea |
| Base caída | Igual que el anterior | Igual | No se persiste |
| Citas inválidas | `verificar_citas` → 1 reintento → `needs_evidence` | Aviso + fuentes encontradas | `tareas` con estado `needs_evidence` |

## Diferencias con la Entrega 1

- La Entrega 1 modelaba la secuencia con FastAPI, cola y Worker, respuesta HTTP 202 y consulta posterior por `GET /api/v1/tareas/{id}`. El código ejecuta el grafo de forma síncrona dentro de la sesión de Streamlit y transmite el avance por nodo con `stream_mode="updates"` (ADR 0001).
- No hay consulta externa opcional ni aprobación humana en esta secuencia: la aprobación existe solo en la ingesta (`--aprobar-como`, rol ingeniería).
- No hay circuit breaker: el control es timeout de 30 s + 1 reintento del SDK y mensaje degradado.
- Una consulta que falla por excepción no queda registrada en `tareas` (la Entrega 1 pedía trazabilidad de cada solicitud); queda solo en los logs.

---
Fuente: generado a partir del código en el commit 4f266a0
