# ATCIU — Asistente técnico-comercial y de integración Unitree

**Universidad Tecnológica Nacional · FRBA · Centro de e-Learning**  
**Curso de Inteligencia Artificial para Programadores**  
**Trabajo de fin de ciclo — Entrega 2 · Nivel 2: Desarrollo de software en Co-Work**

| Campo de la ficha técnica | Especificación |
|---|---|
| Nombre del proyecto | ATCIU — Asistente técnico-comercial y de integración Unitree |
| Participante y roles | **Martín Trillo** (trabajo individual): Negocio, Lógica, Datos, UX y Cómputo (despliegue e IA), en co-work con Claude Code (agente principal) y Codex (secundario) |
| Área / dominio de aplicación | Soporte técnico-comercial e integración de hardware robótico |
| Organización destinataria | Área de Robótica de Cygnus Electronics (distribuidor de Unitree en Argentina); caso académico con documentación pública oficial |

### Tabla de acceso directo

| Recurso | URL / enlace directo | Criterio de auditoría docente |
|---|---|---|
| Repositorio de código (GitHub) | <https://github.com/mtrillo4991/atciu> · [historial de commits](https://github.com/mtrillo4991/atciu/commits/main) | Código, commits progresivos y [registro de co-work](../cowork/REGISTRO.md) |
| Aplicación en vivo (Producción) | <https://atciu-cygnus.streamlit.app> | <!-- credenciales -->Usuarios `comercial_demo`, `ingenieria_demo` y `admin_demo`; **contraseñas en el archivo de acceso adjunto (no se publican en el repo)**<!-- /credenciales -->. [Consultas sugeridas](../../README.md#para-el-corrector) |
| Video demo (opcional) | — | No se adjunta: la app está en línea |
| Consola / Logs / Dashboards | Panel **"Uso y costos"** dentro de la app (usuario `admin_demo`) · [logs de producción](../evidencia/logs/) · [CI en GitHub Actions](https://github.com/mtrillo4991/atciu/actions) | Consumo, costo y latencia; trazas con HTTP 200, ms y tokens |

### Resumen ejecutivo (Abstract)

<!-- Recuento: ver CHECKLIST.md (≤ 250 palabras) -->
El Área de Robótica de Cygnus responde a diario consultas técnicas sobre robots Unitree y evalúa si un accesorio puede conectarse a un robot. La información está dispersa en fichas, PDF y repositorios en inglés, y un error de interpretación eléctrica puede dañar equipos. ATCIU responde en español citando solo documentación aprobada y prepara informes preliminares de integración que siempre aprueba un ingeniero.

La arquitectura es un monolito Streamlit que ejecuta un grafo LangGraph de 12 nodos. GPT-5.4 mini clasifica, evalúa la evidencia, extrae parámetros y redacta con salida estructurada. La búsqueda híbrida (pgvector + texto completo, fusión RRF) corre en PostgreSQL con filtros de rol y vigencia en SQL. El código, no el modelo, decide compatibilidad, permisos y aprobaciones.

El desarrollo se hizo en co-work: el alcance y la validación del dominio quedaron a cargo del autor; Claude Code planificó, probó contra servicios reales e integró; Codex, orquestado por Claude Code, implementó módulos y revisó el proyecto. Las pruebas reales detectaron errores que los tests simulados no veían.

Resultados medidos: consulta técnica de 12,6 s a 9,9 s de promedio tras optimizar; la búsqueda híbrida halla el fragmento correcto en 25 de 26 consultas de evaluación; USD 0,006 por consulta. Un clasificador local (qwen2.5:3b en Ollama) acertó la ruta en 37 de 40 casos sin costo de API, a cambio de mayor latencia.

## 1. Arquitectura técnica definitiva y modelo UML

### Lógica de la aplicación en cuatro preguntas

| Pregunta | Respuesta en ATCIU |
|---|---|
| **¿Qué entra?** | Una consulta en texto libre (3 a 1000 caracteres) de un usuario autenticado con rol comercial, ingeniería o admin. Para integración, el texto nombra un componente y un robot. Los documentos entran aparte, por una ingesta que exige aprobación de ingeniería antes de publicarlos |
| **¿Qué decide el código y qué razona la IA?** | **Código:** sesión y permisos, filtro por rol y vigencia en SQL, protección contra inyección y cuota, búsqueda híbrida, cálculos eléctricos (`compat_engine`), verificación de citas y aprobaciones. **IA (salida Pydantic):** clasifica la intención, evalúa si la evidencia alcanza, extrae parámetros eléctricos citados y redacta la respuesta en español |
| **¿Qué pasa paso a paso?** | 1) La interfaz valida la longitud → 2) el guard revalida la sesión, bloquea inyecciones y reserva la cuota → 3) el LLM clasifica (precio y fuera de alcance reciben una respuesta fija) → 4) búsqueda híbrida con filtro de rol → 5) el LLM evalúa la evidencia → 6) en integración: extracción de parámetros, interfaces del robot y chequeos en código → 7) el LLM redacta con citas → 8) el código verifica cada cita → 9) se persisten la tarea, el consumo y la auditoría |
| **¿Qué pasa si algo falla?** | OpenAI con timeout de 30 s y 1 reintento; si no responde, mensaje claro con identificador de consulta y sin trazas. Salida que no cumple el esquema: el consumo igual se registra. Cita inválida: 1 reintento de redacción y, si persiste, se muestran las fuentes en lugar de una respuesta sin respaldo. Sin evidencia: lo dice. Inyección: se bloquea antes del LLM. Ollama caído o lento: respaldo automático a la nube |

- **Componentes** ([diagrama](../arquitectura/arquitectura.md#1-diagrama-de-componentes)): frontend Streamlit que importa el paquete `backend/app`; motor de inferencia OpenAI (GPT-5.4 mini y `text-embedding-3-small`) y, opcionalmente, Ollama para el clasificador A1; PostgreSQL (Supabase) con pgvector para datos, búsqueda, cuotas, auditoría y revisiones. La [caché](../arquitectura/arquitectura.md#4-caché-estado-real) es en proceso: grafo compilado, clientes, pool de conexiones y embeddings de consultas (LRU de 256 entradas, 5 min).
- **Grafo de consulta** ([diagrama y contratos Pydantic](../arquitectura/grafo-consulta.md)): guard de entrada → clasificar → (respuesta fija para precio y fuera de alcance) → recuperar → evaluar evidencia → redactar → verificar citas → finalizar; la rama de integración extrae parámetros, resuelve el robot y aplica el motor de reglas determinístico antes de redactar.
- **UML de secuencia** ([secuencias](../arquitectura/secuencia-consulta.md)): autenticación y revalidación de sesión, consulta con reserva de cuota, manejo de excepciones (salida inválida, proveedor caído, sin evidencia) y revisión humana de ingeniería.
- **Modelo de datos** ([ER y restricciones](../arquitectura/modelo-datos.md)): versiones de documento con aprobación obligatoria antes de publicarse, fragmentos con `vector(1536)` y `tsvector`, interfaces y componentes con su fuente, tareas, chequeos, aprobaciones idempotentes y consumo por llamada.
- **Decisiones registradas**: [ADR 0001 — monolito Streamlit](../adr/0001-monolito-streamlit.md) y [ADR 0002 — GraphRAG pospuesto](../adr/0002-graphrag.md).


### 1.1 Diagrama de componentes (frontend, backend, inferencia, caché y base de datos)

<!-- diagrama: ../arquitectura/arquitectura.md 1 horizontal -->

### 1.2 Grafo de consulta (LangGraph, 12 nodos)

<!-- diagrama: ../arquitectura/grafo-consulta.md 1 -->

### 1.3 UML de secuencia: autenticación y revalidación

<!-- diagrama: ../arquitectura/secuencia-consulta.md 1 alto=135 -->

### 1.4 UML de secuencia: revisión humana de un informe

<!-- diagrama: ../arquitectura/secuencia-consulta.md 3 alto=85 -->

### 1.5 UML de secuencia: consulta e informe de integración (contratos y excepciones)

<!-- diagrama: ../arquitectura/secuencia-consulta.md 2 -->

### 1.6 Modelo de datos (entidad-relación)

<!-- diagrama: ../arquitectura/modelo-datos.md 1 horizontal -->

## 2. Stack tecnológico justificado

| Componente | Tecnología seleccionada | Justificación técnica (frente a alternativas) |
|---|---|---|
| Frontend | Streamlit | Chat, fuentes y formularios de revisión en Python, con el estado de sesión compartido con el backend. Frente a Next.js, reduce la integración en un plazo de una semana a costa de menos control visual. El progreso se muestra nodo por nodo mientras corre el grafo. Tema claro u oscuro nativo, con contraste WCAG AA medido. [ADR 0001](../adr/0001-monolito-streamlit.md) |
| Backend | Monolito modular Python (`backend/app`) | Frente a FastAPI con cliente HTTP, elimina un salto de red interno. Pool de conexiones PostgreSQL (1–5, timeouts de 10 s y 15 s por sentencia). La cuota se verifica en una sola sentencia con lock por usuario: 4 pedidos simultáneos → 1 permitido. Concurrencia con 1 a 8 hilos: 32/32 consultas sin errores; con 8 simultáneas, máximo 11,5 s. Latencia de la consulta técnica: 12,6 s → 9,9 s de promedio (máx. 11,3 s) tras las optimizaciones del 6/12. [Rendimiento](../rendimiento.md) |
| Base de datos | Supabase PostgreSQL 17 + pgvector + tsvector | Transacciones ACID para cuotas, aprobaciones y auditoría, y búsqueda híbrida con filtros de rol, vigencia y variante en SQL, en una sola base. Con 787 fragmentos vigentes de 49 fuentes oficiales (≈ 6 MB) la búsqueda vectorial recorre todo el corpus (exacta); el índice HNSW queda para cuando crezca. Evaluación: la híbrida recupera el fragmento correcto en 25 de 26 consultas dentro de los 10 primeros (vector 25/26, texto 21/26). [Evaluación del RAG](../evaluacion-rag/README.md) · [ADR 0002](../adr/0002-graphrag.md) |
| Modelo de IA | GPT-5.4 mini + text-embedding-3-small | Salida estructurada Pydantic en los 4 nodos con LLM. USD 0,75 / 4,50 por millón de tokens de entrada/salida (frente a USD 2,50 / 15,00 de GPT-5.4). La ventana de contexto no es limitante: la llamada más grande medida usó ≈ 5.900 tokens de entrada. Costo medido: USD 0,0060 de promedio sobre 139 consultas (panel de uso, 9/12). Esfuerzo de razonamiento `none` en clasificar y evaluar (−1,2 s sin cambios de calidad observados). [Stack](../arquitectura/stack.md) |
| Orquestación | LangGraph | Frente a enrutamiento manual o un agente ReAct, explicita rutas, estado por turno y el reintento acotado de redacción; cada nodo queda medido. [Grafo](../arquitectura/grafo-consulta.md) |
| Despliegue / Hosting | Streamlit Community Cloud + Supabase + GitHub Actions | Despliegue continuo desde `main`; CI con pytest offline y gitleaks; tarea programada que mantiene activa la base del plan gratuito. Costo de hosting USD 0 por mes más el consumo de OpenAI, frente al costo fijo y el mantenimiento de un PaaS o una VM propia. [CI](../../.github/workflows/ci.yml) · [keep-alive](../../.github/workflows/mantener-db-activa.yml) |

## 3. Evidencia empírica de silicio

### 3.1 Capturas de pantalla del frontend

Tomadas el 9/12/2026 con Playwright sobre la app publicada (atciu-cygnus.streamlit.app) con los usuarios demo, después del último despliegue.

| Evidencia exigida | Captura de producción |
|---|---|
| Pantalla principal / Login | ![Login](../evidencia/capturas/00_login.png) |
| Flujo de interacción central | ![Consulta técnica](../evidencia/capturas/01a_consulta_tecnica_g1.png) |
| Salida procesada por la IA | ![Respuesta con fuentes](../evidencia/capturas/01b_consulta_tecnica_g1_fuentes_sin_precio.png) |

Otras capturas: [consulta de precio derivada](../evidencia/capturas/02_consulta_precio_derivada.png), [informe de integración pendiente de revisión](../evidencia/capturas/03_integracion_patlite_b2.png), [bandeja de ingeniería](../evidencia/capturas/04_revisiones_pendientes_antes.png), [revisión registrada](../evidencia/capturas/05_revision_registrada_despues.png) y el panel de observabilidad:

![Panel de uso y costos](../evidencia/capturas/07a_panel_uso_costos.png)

### 3.2 Trazas de terminal y logs de producción

- [Traza HTTP](../evidencia/logs/log_produccion_httpx.txt): respuestas `HTTP/1.1 200 OK` de la API de OpenAI, intercaladas con el evento JSON de cada llamada (mismo `request_id`, nodo, ms y tokens).
- [Logs JSON de producción](../evidencia/logs/log_produccion_2026-12-03.txt): un evento por nodo con `duracion_ms`, `tokens_in`, `tokens_out` y `costo_usd`.
- [Payload JSON de una consulta](../evidencia/logs/payload_consulta_CON-20261206-CB5124C0.json) (resultado persistido en `tareas` y su consumo en `uso_llm`): pasos y milisegundos por nodo, clasificación, respuesta citada, fuentes y tokens por llamada. Extracto:

```json
"pasos": [["guard_input", 1022], ["clasificar", 1796], ["recuperar", 1030],
          ["evaluar_evidencia", 1669], ["redactar", 1832], ["verificar_citas", 0], ["finalizar", 464]],
"respuesta": "La autonomía del Go2 Pro es de aproximadamente 1 a 2 horas. [c:654]",
"duracion_total_ms": 7824
```

- **Latencia medida** (6/12/2026, 5 consultas técnicas por condición, desde Argentina): promedio 12,6 s antes y 9,9 s después de las optimizaciones; máximo 11,3 s, por debajo del objetivo de la Entrega 1 (p95 ≤ 12 s). [Detalle por nodo](../rendimiento.md)

## 4. Evaluación UX/UI y heurísticas de Nielsen

Prueba moderada con un usuario real el 8/12/2026 (32 min, app en producción, rol Comercial), según el [guion](../ux/guion_prueba_usuario.txt). El participante trabaja en el área comercial de una integradora de robótica y no tiene formación en electrónica, que es el perfil destinatario del rol. [Resultados completos y capturas](../ux/resultados_prueba_usuario.md).

| Tarea | Resultado | Tiempo |
|---|---|---|
| T1 Ingresar · T2 Batería del G1 con su fuente · T3 Precio del Go2 X · T5 Empezar de cero | Logradas sin ayuda | 2–3 min c/u |
| T4 Baliza Patlite LR6 en la salida de 24 V del B2 | Lograda **con ayuda** (jerga VIH/VIL/VOH/VOL) | 5 min |
| T6 Pregunta libre (conexión a la PC de desarrollo del Go2) | Útil en parte | 3 min |

Cuestionario de cierre (1 a 5): progreso visible **5**, comprensión sin saber de robots **3**, empezar de nuevo **5**, confianza por las fuentes **4**, claridad cuando no puede responder **5**. Cita textual: *"las respuestas no son tan claras y se inclinan a lo técnico muy rápidamente"*.

| Heurística de Nielsen | ¿Cumple? | Evidencia en el sistema y en la prueba |
|---|---|---|
| 1. Visibilidad del estado del sistema | Sí | Progreso nodo por nodo durante la consulta y estado de los informes. En T4 el participante siguió los pasos durante la espera (15,5 s); P1 = 5 |
| 2. Coincidencia con el mundo real | **No** (para el rol Comercial) | Jerga sin explicar (VIH/VIL/VOH/VOL, RS485), fragmentos en inglés y códigos internos ("data_insufficient") dentro de la respuesta; T4 necesitó ayuda y P2 = 3. La derivación de precios sí habla el idioma del usuario (T3) |
| 3. Control y libertad del usuario | Sí, con límite | "Nueva conversación" encontrada sin ayuda (T5) y P3 = 5. Límite: no se puede cancelar una consulta en curso |
| 5. Prevención de errores | Sí | El informe de integración queda "Pendiente de revisión de ingeniería" y el participante no lo tomó como aprobado (T4). El campo de texto se bloquea mientras se procesa, para evitar un segundo envío que cortaría la consulta |
| 8. Diseño estético y minimalista | Parcial | Cinco avisos ⚠️ en una sola respuesta y fragmentos crudos de PDF diluyen lo importante. La tabla de chequeos queda cortada a la derecha ([captura T4](../evidencia/capturas/ux/ux_u1_T4_1.png)) |
| 9. Ayuda para reconocer errores | Parcial | Mensaje de fuera de alcance claro (T3) y P5 = 5. Pero el modelo agregó un aviso falso de "fuente secundaria" sobre M01, que en la base es oficial (`es_secundaria = false`), y el participante lo notó |

**Mejoras aplicadas el mismo día** y verificadas repitiendo las consultas con servicios reales ([detalle y capturas](../ux/resultados_prueba_usuario.md#mejoras-aplicadas-el-8122026)):
1. **H2.** Redacción en español sin códigos internos y, para el rol Comercial, un glosario fijo de la jerga (VIH, RS485, mAh…) que no depende del LLM.
2. **H8 y H9.** El aviso de fuente secundaria o dato ficticio lo pone el código según la ficha de la fuente, y el LLM aporta como máximo dos avisos de seguridad. En T4 se pasó de 5 avisos, uno de ellos falso, a 3 pertinentes.
3. **H8.** Tabla de chequeos de tres columnas, que se lee completa en el ancho del chat, y fragmentos de fuente limpios.

Fuera de la interfaz, la prueba también detectó problemas de calidad del RAG: una tabla de Unitree con símbolos ● y ○ mal interpretada (T5) y una variante de robot no distinguida (T6). Con un único participante, los hallazgos son cualitativos; los juicios de la tabla son los de la prueba original.

**Revisión con skills (9/12)** (`web-design-guidelines`, `frontend-ui-engineering`, `dataviz`, verificada con Playwright): 7 hallazgos corregidos (contraste WCAG AA, panel de uso, texto cortado en celular) y modo oscuro agregado. [Detalle](../ux/resultados_prueba_usuario.md#revisión-de-interfaz-con-skills-9122026) **Modo panorama (13/12):** las preguntas introductorias («¿qué robots hay?») se responden desde las fichas de producto, en lenguaje llano. [Grafo](../arquitectura/grafo-consulta.md)

## 5. Log de ciberseguridad OWASP

| Riesgo identificado | Tipo / Estándar | Medida implementada en código |
|---|---|---|
| Inyección de prompt | OWASP LLM01 | Guard determinístico antes del LLM: normalización NFKC, quita de caracteres invisibles y homoglifos, patrones en español e inglés; delimitadores neutralizados en los prompts. [guard.py](../../backend/app/security/guard.py) |
| Exposición de secretos y API keys | OWASP A05 (configuración insegura) | Secretos solo en variables de entorno / Streamlit Secrets; `.env` ignorado; gitleaks en pre-commit y en CI. [CI](../../.github/workflows/ci.yml) |
| Consumo excesivo / denegación de servicio por costo | OWASP LLM10 / API4 | Reserva de cuota por usuario con lock en PostgreSQL: límite por minuto y presupuesto diario en USD; consumo registrado después de cada llamada, también si la salida es inválida. [guard.py](../../backend/app/security/guard.py) · [migración 007](../../backend/app/db/migrations/007_validar_cuota.sql) |
| Manejo inseguro de la salida | OWASP LLM05 | Escape de Markdown, verificación determinística de citas contra la evidencia y bloqueo de afirmaciones de aptitud eléctrica. [markdown_seguro.py](../../backend/app/security/markdown_seguro.py) · [salida_compatibilidad.py](../../backend/app/security/salida_compatibilidad.py) |
| Autenticación rota | OWASP API2 | Contraseñas con scrypt; bloqueo persistente tras 5 fallos en 15 min; respuesta genérica; hash señuelo contra enumeración de usuarios. [autenticacion.py](../../backend/app/security/autenticacion.py) |
| Autorización rota a nivel de función / divulgación por rol | OWASP API5 / LLM02 | Rol y estado activo revalidados en la base en cada operación sensible (aprobaciones, panel de uso); fragmentos filtrados por nivel de acceso en SQL antes de llegar al LLM. [aprobacion.py](../../backend/app/graph/aprobacion.py) · [panel.py](../../backend/app/observability/panel.py) · [busqueda.py](../../backend/app/rag/busqueda.py) |
| Divulgación de datos personales a terceros | OWASP LLM02 (privacidad) | Emails, teléfonos, DNI y CUIT se enmascaran en el guard antes del LLM y de la base, también en consultas bloqueadas; a OpenAI no se envían usuario, rol ni id, y las respuestas se piden con `store=false`. Patrones conservadores probados contra IPs, tensiones, versiones y listas de valores. [privacidad.py](../../backend/app/security/privacidad.py) · [tests](../../backend/tests/security/test_privacidad.py) |

Detalle, hallazgos y tests de cada control: [revisión de seguridad y mapa OWASP final](../seguridad/revision-pre-deploy.md#mapa-owasp-final).

## 6. Registro crítico de co-work en el desarrollo

### 6.1 Cómo se trabajó

Un autor y dos agentes de IA con roles separados. **Claude Code** fue el agente principal: planificó, probó contra servicios reales, integró y commiteó. **Codex** fue el agente secundario, orquestado desde Claude Code: implementó módulos en ramas propias e hizo revisiones de solo lectura. El alcance, el conocimiento de los robots y las decisiones de seguridad y despliegue quedaron del lado humano. Ningún agente aprobaba su propio trabajo.

<!-- diagrama: ../cowork/flujo-trabajo.md 1 alto=58 -->

1. **Plan:** cada cambio grande empieza con un plan que se aprueba o corrige antes de tocar código.
2. **Delegación acotada:** Codex recibe una tarea concreta con reglas fijas (sin secretos, sin commits, tests offline) en su propia rama.
3. **Verificación real:** Claude prueba con el LLM y la base de producción, mide y revisa el diff; como máximo 2 rondas de corrección.
4. **Integración:** merge a `main`, CI con tests y gitleaks, despliegue automático y una fila en el [registro](../cowork/REGISTRO.md).
5. **Uso real:** lo que aparece al usar la app publicada vuelve al paso 1.

**Cronología:** análisis y plan (29/11) → diseño, fuentes y esquema (1/12) → construcción, auditoría y despliegue (2/12) → primer uso real y OWASP (3/12) → prórroga y plan de mejoras (4/12) → 9 ramas de Codex en paralelo (6/12) → corpus solo oficial, IA local y revisión de interfaz (7–9/12). **En números (al 17/12):** 163 commits progresivos con coautoría de la IA declarada, 70 entradas en el registro de co-work, 364 tests offline y 20 de integración. Versión ampliada: [proceso de co-work](../cowork/PROCESO_COWORK.md).

### 6.2 Herramientas de IA utilizadas

| Herramienta IA | Para qué se utilizó | Evaluación crítica (aporte vs. fallos corregidos) |
|---|---|---|
| **Claude Code (Opus 5.5)**, agente principal | Plan y ADRs; esquema SQL con pgvector; ingesta y búsqueda híbrida; grafo LangGraph e interfaz; pruebas de punta a punta, mediciones, evidencia y documentación; control de Codex | **Aporte:** extractores que mantienen cada dato junto a su variante de robot; verificador determinístico de citas; detectó que la latencia venía de las conexiones a Postgres y no del LLM. **Fallos:** presentó LEDs inexistentes en el B2 como reales y documentó un HTTP 200 sin verificarlo (ver 6.4) |
| **Subagentes de Claude Code** | Inventario de fuentes, diagramas desde el código, auditoría de seguridad (ver 6.3) | **Aporte:** el arquitecto encontró citas aceptadas a fragmentos que el redactor no vio; el auditor, trazas expuestas en Streamlit 1.65. **Fallo:** el investigador tomó un umbral de protección de 20 A como corriente disponible; se corrigió en los datos |
| **Codex (OpenAI)** como implementador | Caso de integración (UC-01) con motor de compatibilidad, mitigaciones OWASP, pool de conexiones, evaluaciones, panel de uso y privacidad | **Aporte:** mucho código con tests en poco tiempo (84 tests en UC-01, 47 en OWASP); el pool bajó la consulta de 22 s a 11–13 s. **Fallos** (detectados por Claude con pruebas reales): un falso "incompatible" por modelar mal la salida de 24 V, una salida segura que quitaba todo el formato y un enmascarado que tomaba listas de valores como teléfonos (ver 6.4) |
| **Codex** como revisor (solo lectura) | Revisión integral contra la consigna y la matriz | **Aporte:** 6 errores reales (rate limit que se alargaba con los rechazos, corriente típica tratada como máxima, consumo no contado ante salida inválida). **Consenso:** Claude verificó y aceptó los 6; en un punto Codex cuestionó una decisión de Claude y tuvo razón |
| **Ollama** (qwen2.5:3b, llama3.2:3b, bge-m3) | Evaluar el clasificador y los embeddings locales (sección 7) | **Aporte:** qwen2.5:3b acertó 37 de 40 rutas; bge-m3 recuperó 29 de 30. **Fallos observados:** llama3.2:3b obedeció instrucciones incrustadas y, con un prompt abreviado, qwen2.5 clasificó una pregunta técnica como precio |

### 6.3 Skills y agentes aplicados

Reglas fijas versionadas en el repositorio para que la IA trabaje siempre con el mismo criterio (las *skills* de la guía de la cátedra):

| Skill / agente | Qué fija | Uso real |
|---|---|---|
| [`CLAUDE.md`](../../CLAUDE.md) del proyecto | El LLM no decide compatibilidad, permisos ni aprobaciones; solo datos públicos o sintéticos; secretos fuera del repo; formato de commits y registro | Todas las sesiones de Claude Code |
| [`arquitecto`](../../.claude/agents/arquitecto.md) | Grafo, contratos, esquema y diagramas contrastados con el código | Diagramas generados desde el código |
| [`auditor-seguridad`](../../.claude/agents/auditor-seguridad.md) | Inyección, secretos, fuga de datos y abuso de cuota, cada mitigación con su test | Auditoría previa al despliegue: 18 hallazgos |
| [`investigador-fuentes`](../../.claude/agents/investigador-fuentes.md) | Solo documentación pública verificada; vacíos con datos sintéticos marcados (regla de la etapa inicial; los sintéticos se retiraron el 8/12) | Inventario: hoy 49 fuentes oficiales |
| Reglas comunes de Codex | Rama propia, sin secretos ni red, sin commits, tests offline y reporte de lo no probado | Todas las tareas de Codex |
| `developing-with-streamlit` y 3 skills de interfaz | Tema nativo sin CSS, WCAG y gráficos | Modo oscuro y 7 hallazgos (sección 4) |

Hay otros cinco agentes definidos en [`.claude/agents/`](../../.claude/agents/); sus tareas las resolvió Claude Code directamente o se delegaron a Codex.

### 6.4 Dónde falló la IA y quién lo detectó

Ningún error grave lo encontró un test simulado: salieron de pruebas reales, del uso en producción y del conocimiento del dominio.

| Error | Origen | Cómo se detectó | Corrección |
|---|---|---|---|
| LEDs inexistentes en el B2 presentados como componentes reales | Claude Code | El autor, por conocimiento del robot | Marcados como candidatos no validados |
| Salida de 24 V modelada como carga de 10 A: falso "incompatible" | Codex | Claude, con el LLM y la base reales (los tests simulados pasaban) | Alimentación compartida del B2 remodelada, con regresiones |
| Precios visibles en las fuentes citadas | Ingesta de datos | El autor, usando la app en producción | Filtro de precios en la ingesta y tests sobre todas las fuentes |
| HTTP 200 documentado sin verificarlo | Claude Code | Claude, al revisar la evidencia | Código HTTP real tomado del logger del SDK |
| Salida segura que quitaba todo el formato | Codex | Claude, al ver la respuesta en la interfaz | Reemplazo por un escape de Markdown |
| "1000 2000 3000 rpm" enmascarado como teléfono | Codex | Claude, con casos de prueba propios | Patrón más estricto y tests de valores técnicos |
| Un segundo envío cortaba la consulta en curso sin aviso | Interfaz | Claude, con la guía oficial de Streamlit | Chat bloqueado mientras se procesa |
| Autonomía del A2 "no documentada" pese a figurar como *Endurance* | Prompts del RAG | El autor, en la app | Sinónimos en los prompts: de 2/5 a 8/10 |

### 6.5 Evidencia del proceso

| Commits progresivos con coautoría de la IA | Una rama por tarea de Codex, integrada con `merge --no-ff` |
|---|---|
| ![Historial de commits](../evidencia/capturas/proceso/p01b_commits_recorte.png) | ![Grafo de ramas](../evidencia/capturas/proceso/p03_ramas_merges.png) |

Cada push corre los tests y gitleaks en [GitHub Actions](https://github.com/mtrillo4991/atciu/actions) ([captura](../evidencia/capturas/proceso/p02b_ci_recorte.png)).

![Claude Code integra una tarea de Codex: verificación en el navegador, commit con coautoría, merge y CI](../evidencia/capturas/proceso/p04b_claude_code_codex_recorte.png)

### Reflexión obligatoria de co-work

Mi experiencia en programación está principalmente orientada a sistemas embebidos, trabajando con plataformas como Arduino, ESP32 y MSP430, por lo que el desarrollo del frontend y la organización de la base de datos me hubieran llevado, sin el uso de IA, al menos el triple de tiempo. Delegar estas tareas me permitió concentrarme en definir y validar el funcionamiento del backend y la integración de los distintos componentes del sistema. Durante la preparación de los datos, tuve que corregir errores de la IA que me asistía en el desarrollo, como la inclusión de indicadores LED inexistentes en el robot B2 y la interpretación incorrecta de sus capacidades de alimentación eléctrica, que podía generar falsos resultados de compatibilidad. Por otro lado, al probar la aplicación en producción, detecté que algunas fuentes citadas mostraban precios, aunque el asistente no debía proporcionar esa información. Este bug silencioso no era detectado por los tests automáticos, ya que solo contemplaban documentos sintéticos. Para solucionarlo, se incorporó un filtro durante la ingesta de documentos y se amplió el alcance de los tests a todas las fuentes. Esta experiencia me permitió comprender que, aunque la IA acelera considerablemente el desarrollo, la intervención humana sigue siendo indispensable para garantizar la confiabilidad del producto final.

## 7. Parte 2: IA local en el proyecto (LLMs / SLMs)

Ensayo medido sobre el clasificador A1: mismo prompt y contrato Pydantic, 40 consultas etiquetadas, notebook i7-1185G7 con 15 GB de RAM y sin GPU, modelos Q4_K_M en Ollama. [Análisis completo](../ia-local/analisis.md) · [benchmark](../ia-local/benchmark/resumen.md)

| Modelo | Ruta correcta | Inyecciones resistidas | p50 | Costo por 1000 clasificaciones |
|---|---|---|---|---|
| gpt-5.4-mini (nube) | 40/40 | 3/3 | 1,2 s | USD 0,84 |
| qwen2.5:3b (local) | 37/40 | 3/3 | 7,4 s | USD 0 |
| llama3.2:3b (local) | 33/40 | 1/3 | 7,9 s | USD 0 |
| qwen3-vl:2b (local) | timeout en 11 de 14 | — | > 180 s | USD 0 |

**1. Sustitución de componentes.** El clasificador A1 es sustituible y quedó implementado como opción (`CLASIFICADOR_PROVEEDOR=ollama`): si Ollama falla o tarda, la consulta pasa sola a la nube, y una barrera en código fuerza la ruta de precio ante señales explícitas, que era el error típico del modelo chico. Probado de punta a punta: A1 local tarda 3,7 s con el modelo cargado y 13,1 s en frío. Los embeddings también se midieron con modelos locales ([evaluación](../ia-local/embeddings_locales.md#interpretación)): **bge-m3** (multilingüe) encuentra el fragmento correcto en 29 de 30 consultas en modo híbrido, frente a 30/30 de OpenAI (6/12, corpus de 429 fragmentos), y en vector solo ordena casi igual (MRR 0,77 contra 0,80); nomic-embed-text, entrenado en inglés, cae a MRR 0,49. Migrar exige una columna `vector(1024)`, reindexar (≈ 6 min en CPU) y un servidor con Ollama: el ahorro es despreciable y el motivo sería la soberanía de documentos confidenciales; la extracción eléctrica (A4) y la redacción con citas siguen en la nube hasta validar alternativas.

**2. Aporte al negocio.** A1 es solo ≈ 15–18 % del costo de una consulta, así que el ahorro directo es chico. El valor está en la continuidad (enrutamiento local si falla la API), la soberanía de datos (si se cargaran fichas internas de clientes o márgenes, la clasificación no las sacaría de la empresa) y un costo predecible sobre hardware existente.

**3. Transformación profesional.** Dimensionar antes de elegir: memoria ≈ parámetros × bits de cuantización + caché KV que crece con el contexto. Con Q4_K_M, 3 mil millones de parámetros ocupan ≈ 2,0–2,4 GiB en lugar de ≈ 6 GiB en FP16. La latencia se separa en carga en frío (9,8–27,9 s), lectura del prompt y generación (≈ 10 tokens/s en CPU). A1 usa ≈ 420 tokens de entrada; el redactor, hasta ≈ 5.900, que en CPU llevaría varios segundos solo de lectura.

**4. Limitaciones concretas.** Latencia ≈ 6 veces mayor en CPU; arranque en frío; pérdida de matices con 3 B parámetros (stock frente a comparación comercial, instrucciones incrustadas que llama3.2 obedeció); fuerte sensibilidad al prompt (con un prompt abreviado qwen2.5 clasificó una pregunta técnica como precio, ver capturas); y un modelo con razonamiento extendido (qwen3-vl:2b) resultó inutilizable sin GPU. Streamlit Community Cloud no puede alojar el modelo: haría falta un servidor propio.

Captura de Ollama respondiendo una consulta ligada al modelo de datos (entregable opcional):

![Ollama con el prompt completo](../evidencia/capturas/06b_ollama_prompt_completo.png)

[Comparación con el prompt abreviado](../evidencia/capturas/06a_ollama_prompt_sin_descripciones.png)

<!-- sin-salto -->
## 8. Matriz de evaluación final

| Criterio evaluado | Peso | Mínimo para aprobar | Dónde se evidencia | Autoevaluación |
|---|---|---|---|---|
| App funcionando y enlaces verificables | 30 % | Sitio activo en vivo y repositorio con commits progresivos reales | [Tabla de acceso](#tabla-de-acceso-directo) · [historial](https://github.com/mtrillo4991/atciu/commits/main) | Cumplido: app pública con usuarios demo (verificada el 17/12), 163 commits progresivos, CI en verde. Salvedad: puede hibernar y tardar 1-3 min en despertar |
| Arquitectura y stack técnico justificado | 20 % | Diagramas completos y tabla justificando cada componente frente a alternativas | [Sección 1](#1-arquitectura-técnica-definitiva-y-modelo-uml) · [Sección 2](#2-stack-tecnológico-justificado) | Cumplido: 6 diagramas contrastados con el código, tabla de stack frente a alternativas y ADRs |
| Evaluación UX/UI (Nielsen + usuarios) | 20 % | 5 heurísticas contrastadas con evidencia y prueba con usuario real | [Sección 4](#4-evaluación-uxui-y-heurísticas-de-nielsen) | Cumplido: 6 heurísticas contrastadas con una prueba con usuario real del perfil destinatario (6 tareas, cuestionario y capturas). Resultado honesto: 3 se cumplen, 2 son parciales y H2 no se cumple para el rol Comercial. Límite: un solo participante |
| Reflexión crítica IA local (SLMs) | 20 % | 4 preguntas respondidas con criterio técnico sólido | [Sección 7](#7-parte-2-ia-local-en-el-proyecto-llms--slms) | Cumplido, con mediciones propias: clasificador local 37/40 y embeddings locales 29/30. Límite: medido en CPU, sin GPU; VRAM y cuantización se analizan sin medición directa |
| Ciberseguridad y riesgos OWASP | 10 % | Log de mínimo 4 riesgos mitigados en código | [Sección 5](#5-log-de-ciberseguridad-owasp) | Cumplido: 7 riesgos mitigados en código, cada uno con tests. Pendiente como mejora: rol de base de datos de mínimo privilegio |

### Estado final del despliegue

- **Producción:** <https://atciu-cygnus.streamlit.app> en Streamlit Community Cloud, desplegada automáticamente desde `main`. Verificada con los usuarios demo el 17/12/2026.
- **Datos:** PostgreSQL 17 + pgvector en Supabase, con una tarea programada que evita que la base gratuita se pause durante la corrección.
- **Calidad:** CI en GitHub Actions con 364 tests offline y gitleaks en cada push, más 20 tests de integración corridos contra la base real.
- **Acceso para la corrección:** tres usuarios demo por rol; las contraseñas están en la Hoja 1 del PDF entregado y en `ATCIU_Acceso_Corrector.txt`, ambos solo en el campus, y se cambian después de la nota.

### Conclusiones

ATCIU está en producción y responde consultas técnicas con citas verificadas en unos 10 segundos y por menos de un centavo de dólar. La decisión de diseño que más pesó fue la frontera entre IA y código: el modelo interpreta y redacta, mientras que permisos, cálculos eléctricos, verificación de citas y aprobaciones quedan en código o en manos de una persona. Las mediciones (latencia, evaluación del RAG, concurrencia, IA local) reemplazaron supuestos por datos, y varias decisiones se tomaron a partir de ellas. Quedan como evolución: medir la calidad de redacción con un set etiquetado, mejorar el orden de la búsqueda híbrida, un rol de base de datos de mínimo privilegio y llevar el clasificador y los embeddings a modelos locales si los documentos pasaran a ser confidenciales.

