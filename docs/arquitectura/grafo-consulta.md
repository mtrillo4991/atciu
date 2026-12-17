# Grafo LangGraph de consulta — ATCIU

Fuente: `backend/app/graph/consulta.py` (`construir_grafo()`), `backend/app/graph/prompts.py`, `backend/app/llm.py`.

## 1. Los 12 nodos del grafo

```mermaid
flowchart TD
    S((START)) --> G["guard_input<br/><i>determinístico</i><br/>validar_sesion → validar_texto → validar_cuota"]
    G -->|"ruta_guard:<br/>estado == 'failed'"| F
    G -->|"ruta_guard:<br/>si no"| C["clasificar 🤖 A1<br/>Clasificacion · OpenAI: effort=none"]
    C -->|"ruta_intencion:<br/>intencion ∈ {precio, fuera_de_alcance}"| RF["respuesta_fija<br/><i>determinístico</i><br/>RESPUESTA_PRECIO / RESPUESTA_FUERA"]
    C -->|"ruta_intencion:<br/>si no"| R["recuperar<br/><i>determinístico + embeddings</i><br/>buscar(k=10) híbrida + RBAC"]
    RF --> F
    R -->|consulta general| E["evaluar_evidencia 🤖 A2<br/>EvaluacionEvidencia · effort=none<br/>(sin evidencias ⇒ no llama al LLM)"]
    R -->|integración| A4["extraer_parametros 🤖 A4"]
    A4 --> DB["resolver_robot"]
    DB --> COMP["compat_engine"]
    COMP --> RD
    E -->|"ruta_evidencia:<br/>ids_relevantes vacío"| SE["sin_evidencia<br/><i>determinístico</i><br/>estado = data_insufficient"]
    E -->|"ruta_evidencia:<br/>ids_relevantes no vacío"| RD["redactar 🤖 A5<br/>Redaccion · effort=low<br/>intentos_redaccion += 1"]
    SE --> F
    RD --> V["verificar_citas<br/><i>determinístico</i><br/>regex [c:ID] ⊆ evidencias y ≥ 1 cita"]
    V -->|"ruta_citas:<br/>error_citas y queda un intento<br/>(reintento con el error en el prompt)"| RD
    V -->|"ruta_citas:<br/>citas válidas ⇒ completed<br/>consulta general agotada ⇒ needs_evidence<br/>integración ⇒ pending_review"| F["finalizar<br/><i>determinístico</i><br/>insert tareas · chequeos de integración · auditoría<br/>log consulta_finalizada"]
    F --> X((END))

    classDef llm fill:#fde68a,stroke:#b45309,color:#000;
    classDef det fill:#dbeafe,stroke:#1d4ed8,color:#000;
    class C,E,RD,A4 llm;
    class G,RF,R,SE,V,F,DB,COMP det;
```

🤖 / amarillo = nodo con LLM. OpenAI Responses usa `gpt-5.4-mini` por defecto y devuelve salida estructurada. Los esfuerzos indicados son los valores por defecto de OpenAI. Azul = código determinístico. `recuperar` usa embeddings con caché en proceso.

**Proveedor de A1.** Con `CLASIFICADOR_PROVEEDOR=ollama`, `_clasificar_local` intenta `llm_local.py` con el esquema `Clasificacion`. Un timeout, error HTTP, configuración o respuesta inválida activa el respaldo de OpenAI. En ese modo, `_hay_senal_precio` examina el texto original normalizado y, ante señales explícitas como «cuánto cuesta» o «stock», fuerza la intención `precio` si la clasificación devolvió otra. Se aplica también al resultado de OpenAI usado como respaldo. `ruta_intencion` envía `precio` a la respuesta fija existente.

**Modo panorama (13/12/2026).** `Clasificacion.panorama` marca las consultas introductorias («¿qué robots hay?», «¿qué es el G1?»). Si además la intención es `comercial_tecnica` o `tecnica` (`es_panorama`):
- `recuperar` usa `buscar_panorama`: los dos fragmentos más afines entre los tres primeros de cada documento de producto (páginas oficiales y secciones «About» de las guías, tipos `pagina_web` y `captura_manual`), hasta 25 documentos. Con uno solo, en varias guías salía un aviso sobre videos y no la descripción del robot. Mismos filtros SQL de vigencia y rol; el filtro por variante se aplica solo si el clasificador devolvió hasta 8 variantes (`MAX_VARIANTES_PANORAMA`), porque para «todos los robots» a veces listaba muchas y dejaba productos afuera.
- `evaluar_evidencia` no llama al LLM: cada fragmento es la presentación de un producto distinto y todos se marcan relevantes.
- `redactar` agrega `REDACTOR_PANORAMA`: lenguaje para quien no conoce los robots, una viñeta por tipo (cuatro patas, humanoides, brazos, manos) con una frase por producto, sin siglas ni jerga de desarrollo y hasta 250 palabras. `agrupar_vinetas` (código) une las viñetas con el mismo encabezado si el LLM lo repite. El verificador de citas no cambia.
- Costo medido el 17/12: ≈ USD 0,014 y ≈ 15 s por consulta de panorama general (46 fragmentos), frente a ≈ USD 0,005 de una consulta puntual.

Motivo: con la búsqueda general, «¿qué versiones de robots hay?» recuperaba el catálogo de modelos 3D para simulación y la respuesta listaba archivos URDF/MJCF.

### Rutas condicionales exactas

| Función | Origen | Código | Destinos |
|---|---|---|---|
| `ruta_guard` | `guard_input` | `"finalizar" if e.get("estado") == "failed" else "clasificar"` | `clasificar`, `finalizar` |
| `ruta_intencion` | `clasificar` | `"respuesta_fija" if intencion in ("precio", "fuera_de_alcance") else "recuperar"` | `respuesta_fija`, `recuperar` |
| `ruta_recuperacion` | `recuperar` | Integración → A4 | `extraer_parametros`, `evaluar_evidencia` |
| `ruta_evidencia` | `evaluar_evidencia` | `"redactar" if e["evaluacion"]["ids_relevantes"] else "sin_evidencia"` | `redactar`, `sin_evidencia` |
| `ruta_citas` | `verificar_citas` | Reintenta si hay error y quedan intentos | `redactar`, `finalizar` |

Aristas fijas: `START → guard_input`, `respuesta_fija → finalizar`, `extraer_parametros → resolver_robot → compat_engine → redactar`, `sin_evidencia → finalizar`, `redactar → verificar_citas`, `finalizar → END`.

### Reintento de redacción

`MAX_INTENTOS_REDACCION = 2`. Si `verificar_citas` encuentra una respuesta sin citas o con IDs inexistentes, deja `error_citas` y vuelve a `redactar`, que agrega al prompt: *"Tu respuesta anterior fue rechazada por el verificador: … Corregí las citas usando únicamente IDs de los fragmentos provistos."* El filtro H07 aplica el mismo reintento a afirmaciones de aptitud en la respuesta y sus advertencias. Si se agotan los intentos se muestra un mensaje fijo y las fuentes disponibles. Una consulta general queda en `needs_evidence` y un informe de integración en `pending_review`. El grafo puede ejecutar A1, A2 o A4 y hasta dos redacciones A5. Con Ollama configurado, A1 puede invocar a ambos proveedores si necesita respaldo.

### Estados finales posibles

| Estado | Nodo que lo fija | Cuándo |
|---|---|---|
| `failed` | `guard_input` | Consulta vacía, demasiado larga, inyección, límite por minuto o presupuesto diario |
| `completed` | `respuesta_fija` | Intención `precio` o `fuera_de_alcance` |
| `completed` | `verificar_citas` | Todas las citas existen y hay al menos una |
| `data_insufficient` | `sin_evidencia` | El evaluador no marcó ningún fragmento relevante (o no se recuperó ninguno) |
| `pending_review` | `verificar_citas` | Informe de integración con chequeos persistidos, incluso si se agotó la redacción |
| `needs_evidence` | `verificar_citas` | Citas inválidas después de 2 redacciones |

Una excepción no controlada (OpenAI o Postgres caídos) **no** pasa por `finalizar`: se propaga a `streamlit_app.procesar()`, que muestra un mensaje sin traza (ver [secuencia-consulta.md](secuencia-consulta.md)).

## 2. Estado (`class Estado(TypedDict, total=False)`)

| Campo | Tipo | Escribe | Uso |
|---|---|---|---|
| `request_id` | `str` | `estado_inicial` | `CON-AAAAMMDD-<32 hex>`; sufijo aleatorio de 128 bits; identifica la consulta y correlaciona los logs |
| `tarea_id` | `str` | extraer_parametros | `INT-AAAAMMDD-<32 hex>`; sufijo aleatorio de 128 bits; identifica el informe |
| `usuario` | `dict` | `estado_inicial` | `{id, username, rol}` de la sesión de Streamlit |
| `consulta` | `str` | `estado_inicial` | Texto del usuario |
| `estado` | `str` | guard_input, respuesta_fija, sin_evidencia, verificar_citas | `completed` · `needs_evidence` · `data_insufficient` · `failed` · `pending_review` |
| `motivo_bloqueo` | `str` | guard_input | `vacia` · `demasiado_larga` · `inyeccion` · `rate_limit` · `presupuesto` |
| `clasificacion` | `dict` | clasificar | `Clasificacion.model_dump()` |
| `evidencias` | `list[Evidencia]` | recuperar | Dataclass: `chunk_id, fuente_id, titulo, url, seccion, contenido, nivel_acceso, origen, es_secundaria, variantes, score` |
| `evaluacion` | `dict` | evaluar_evidencia | `EvaluacionEvidencia` con `ids_relevantes` filtrados contra los recuperados |
| `parametros_extraidos`, `datos_integracion` | `list[dict]`, `dict` | extraer_parametros, resolver_robot | Componentes citados y datos visibles del catálogo y la interfaz |
| `chequeos`, `resultado_compat` | `list[dict]`, `str` | compat_engine | Tensión, corriente por grupo y puerto cuando aplica y niveles lógicos, con faltantes y fuentes |
| `respuesta` | `str` | guard_input, respuesta_fija, sin_evidencia, redactar, verificar_citas | Texto mostrado al usuario |
| `advertencias` | `list[str]` | redactar (+ `AVISO_INTEGRACION` si intención `integracion`) | Precauciones |
| `citas` | `list[int]` | verificar_citas | IDs de chunk validados, ordenados |
| `error_citas` | `str` | verificar_citas | Motivo del rechazo; dispara el reintento |
| `intentos_redaccion` | `int` | estado_inicial (0), redactar (+1) | Corte del reintento |
| `uso` | `Annotated[list, operator.add]` | clasificar, recuperar, evaluar_evidencia, extraer_parametros, redactar | `llm.Uso(nodo, modelo, tokens_in, tokens_out, costo_usd, duracion_ms)`; reductor acumulativo |
| `pasos` | `Annotated[list, operator.add]` | todos los nodos | `(nodo, ms)`; reductor acumulativo; alimenta la UI y el log final |

## 3. Contratos Pydantic de salida del LLM

En OpenAI se pasan como `text_format` a `client.responses.parse(...)`; el SDK genera el JSON Schema estricto y devuelve `output_parsed`. Si es `None`, `llm.estructurado` lanza `SalidaInvalida`. Si el proveedor informó el uso, el grafo lo persiste antes de propagar el error.

| Contrato | Nodo | Campos | Validación adicional en código |
|---|---|---|---|
| `Clasificacion` | clasificar (A1) | `intencion: Literal["comercial_tecnica","tecnica","desarrollo","integracion","precio","fuera_de_alcance"]` · `variantes: list[Literal["GO2-AIR","GO2-PRO","GO2-X","GO2-EDU","B2","G1","G1-EDU"]]` · `consulta_busqueda: str` (palabras clave en inglés) · `motivo: str` | El `Literal` impide variantes inventadas; la ruta la decide `ruta_intencion` |
| `EvaluacionEvidencia` | evaluar_evidencia (A2) | `ids_relevantes: list[int]` · `suficiente: bool` · `faltante: str` | `ids_relevantes` se intersecta con los `chunk_id` recuperados ("nunca confiar en IDs del LLM") |
| `Extraccion` | extraer_parametros (A4) | Lista de componentes con fabricante, número de parte y parámetros eléctricos opcionales con ID de fragmento | Se filtran citas ajenas al contexto, datos del robot y cargas que no corresponden a la consulta |
| `Redaccion` | redactar (A5) | `respuesta: str` (con `[c:ID]`) · `advertencias: list[str]` | `verificar_citas` exige ≥ 1 cita y que todas existan entre las evidencias |

Comportamientos del grafo
- `ruta_evidencia` usa solo `ids_relevantes`; el campo `suficiente` se guarda pero no cambia la ruta. Con evidencia parcial se redacta igual y el redactor debe declarar lo faltante.
- En consultas generales se valida contra los fragmentos entregados a A5. En integración A4 recibe hasta 6 fragmentos y A5 usa todos los recuperados. Se verifican citas en la respuesta y en las advertencias. Una integración sin evidencias puede quedar pendiente sin citas.
- La cuota se reserva antes de contar bajo `pg_advisory_xact_lock(usuario_id)`. La función SQL `atciu.validar_cuota` revierte la reserva mediante una subtransacción cuando rechaza la solicitud. El consumo de llamadas se registra a medida que ocurre.
- Si faltan cargas solicitadas, los chequeos de corriente quedan en `data_insufficient`. Con solo corriente típica se puede detectar un exceso, pero para confirmar compatibilidad hace falta la máxima.
- La aprobación se registra desde la UI con `graph/aprobacion.py` sobre el informe persistido. El grafo no conserva memoria conversacional ni reutiliza respuestas.

## Diferencias con la Entrega 1

| Entrega 1 / PLAN | Código |
|---|---|
| Nodos `classify_intent` → `resolve_entities` → router | Un solo nodo `clasificar` resuelve intención y variantes (lista cerrada) |
| `retrieve_hybrid`, `grade_evidence`, `draft_answer`, `verify_citations`, `audit` | `recuperar`, `evaluar_evidencia`, `redactar`, `verificar_citas`, `finalizar` (mismos roles, nombres en español) |
| `budget_guard` como nodo propio | Integrado en `guard_input` (`validar_cuota`), antes de cualquier llamada al LLM |
| Rama de integración: `extract_params` (A4) → `compat_engine` → `human_review` | El grafo finaliza el informe pendiente. Ingeniería registra la decisión fuera del grafo mediante `aprobacion.decidir`. |
| Respuesta fija solo para fuera de alcance | También para `precio` (decisión del 2/12: ATCIU no maneja precios) |
| Investigador externo (A3) cuando falta evidencia | No existe; sin evidencia ⇒ `data_insufficient` |

## Informe de integración

A4 extrae valores en V y A y cita fragmentos por campo. El código descarta referencias ajenas al conjunto recuperado. El catálogo técnico prevalece para los campos informados. El motor evalúa la alimentación y, cuando corresponde, los niveles lógicos. Usa el 80 % del total del grupo por defecto, aplica el límite por puerto si existe y registra el uso de corriente típica cuando la máxima falta. Un consumo interno compartido sin cuantificar deja el chequeo del grupo en `data_insufficient`.

El informe conserva un id `INT-…` y vincula el id de la consulta utilizado para cuota y consumo. La tarea, sus chequeos y el evento de creación se escriben juntos. La decisión posterior usa el rol vigente, bloquea la fila de la tarea durante la transacción y admite una decisión por versión. El estado de la revisión y el resultado eléctrico se muestran por separado.
