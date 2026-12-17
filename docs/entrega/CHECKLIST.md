# Checklist de la entrega de ATCIU

Los estados corresponden a la evidencia disponible en este worktree. Las comprobaciones en servicios externos y la entrega al campus quedan abiertas.

| Requisito de la consigna | Estado | Evidencia o trabajo faltante |
|---|---|---|
| Aplicación desplegada en producción | cumplido | URL declarada, capturas y logs históricos de Streamlit Community Cloud. [Evidencia de producción](../evidencia/README.md) |
| Aplicación activa y funcional al momento de la corrección, con ingreso para docentes | a cargo de Martín | Verificar en incógnito, despertar la app si hibernó, comprobar el flujo y entregar el acceso por canal privado. [Accesos](ENTREGA.md#tabla-de-acceso-directo) · [Guía de corrección](../../README.md#para-el-corrector) |
| Todo el código en repositorio público de GitHub o GitLab | cumplido | [github.com/mtrillo4991/atciu](https://github.com/mtrillo4991/atciu) responde sin sesión (verificado el 6/12/2026); `main` contiene la versión entregada y el CI está en verde. Revisar de nuevo el día de la entrega. |
| Historial progresivo de commits reales de co-work | cumplido | Historial local con commits sucesivos y [registro cronológico](../cowork/REGISTRO.md). Confirmar que el historial sea visible en el repositorio publicado. |
| Entrega al campus sin archivos comprimidos | a cargo de Martín | Usar el acceso al repositorio de la [tabla](ENTREGA.md#tabla-de-acceso-directo) al realizar la entrega. |
| Código modular sanitizado con mocks si hay confidencialidad o patente | cumplido | El caso académico usa solo documentación pública oficial (Unitree y fabricantes de componentes). [README](../../README.md) · [Datos de ejemplo](../../data/seed/docs/) |
| Portada institucional y ficha con nombre, integrante, rol técnico, dominio y destinatario | cumplido | [Portada y ficha](ENTREGA.md) |
| Tabla obligatoria de accesos en la primera página | cumplido | La [tabla](ENTREGA.md#tabla-de-acceso-directo) figura en el bloque inicial de la portada. Si se exporta, comprobar la paginación del formato final. |
| Enlaces verificables al repositorio, producción y consola, logs, Swagger o dashboard | cumplido | Verificado el 6/12/2026: todos los enlaces de la [tabla](ENTREGA.md#tabla-de-acceso-directo) responden sin sesión, y la app abre el login de ATCIU desde un celular en incógnito sin cuenta de Streamlit. |
| Resumen ejecutivo de hasta 250 palabras con necesidad, arquitectura de co-work y valor medible | cumplido | [Resumen](ENTREGA.md#resumen-ejecutivo-abstract) con recuento en comentario HTML y fuentes de las mediciones. |
| Sección 1 · Diagrama de frontend, backend, motor de inferencia, caché y base de datos | cumplido | [Componentes y caché](../arquitectura/arquitectura.md). El backend se invoca dentro del monolito. |
| Sección 1 · UML con métodos, contratos serializados y excepciones | cumplido | [Secuencias](../arquitectura/secuencia-consulta.md) · [Contratos del grafo](../arquitectura/grafo-consulta.md#3-contratos-pydantic-de-salida-del-llm) · [Modelo de datos](../arquitectura/modelo-datos.md) |
| Sección 2 · Tabla obligatoria con seis componentes y alternativas | cumplido | [Tabla en la entrega](ENTREGA.md#2-stack-tecnológico-justificado) · [Justificación completa](../arquitectura/stack.md) |
| Sección 2 · Frontend: perfil, interactividad y tiempos de renderizado | parcial | Perfil, interactividad y progreso por nodo documentados. No se midió el renderizado por separado de la consulta |
| Sección 2 · Backend: rendimiento asíncrono, concurrencia y latencia a LLM | cumplido | Latencia medida por nodo antes y después (12,6 s → 9,9 s) y prueba de concurrencia de la cuota (4 pedidos simultáneos → 1 permitido). [Rendimiento](../rendimiento.md). Prueba de concurrencia con 1, 3, 5 y 8 consultas simultáneas: 32/32 sin errores, p95 11,3 s. No se probó con decenas de usuarios |
| Sección 2 · Base de datos: ACID y almacenamiento vectorial | cumplido | [Stack](../arquitectura/stack.md) · [Modelo de datos](../arquitectura/modelo-datos.md) |
| Sección 2 · IA: ventana de contexto, costo por millón y calidad de razonamiento | cumplido | Tarifas, entrada máxima medida (≈ 5.900 tokens), costo por consulta (panel) y evaluación de recuperación. No se midió la calidad de redacción con un set etiquetado. [Stack](../arquitectura/stack.md) · [Evaluación del RAG](../evaluacion-rag/README.md) |
| Sección 2 · Orquestación: estado, memoria y dependencias | cumplido | [Stack](../arquitectura/stack.md) · [Grafo](../arquitectura/grafo-consulta.md) |
| Sección 2 · Hosting: disponibilidad, costo mensual y CI/CD | cumplido | [Stack](../arquitectura/stack.md) · [ADR](../adr/0001-monolito-streamlit.md) · [CI](../../.github/workflows/ci.yml) |
| Sección 3.1 · Mínimo tres capturas: login, flujo central y salida de IA | cumplido | [Login](../evidencia/capturas/00_login.png) · [Consulta](../evidencia/capturas/01a_consulta_tecnica_g1.png) · [Respuesta con fuentes](../evidencia/capturas/01b_consulta_tecnica_g1_fuentes_sin_precio.png) |
| Sección 3.2 · Logs reales con HTTP 200, tiempos en ms y tokens consumidos | cumplido | [Traza HTTP y eventos JSON](../evidencia/logs/log_produccion_httpx.txt) · [Logs por nodo](../evidencia/logs/log_produccion_2026-12-03.txt) |
| Sección 3.2 · Payloads JSON recibidos | cumplido | [Payload persistido de una consulta real con su consumo](../evidencia/logs/payload_consulta_CON-20261206-CB5124C0.json), con extracto en la sección 3.2 |
| Sección 4 · Prueba con usuario real y resultados | cumplido | Prueba del 8/12/2026 con un usuario del perfil Comercial: [resultados, tiempos, cuestionario y capturas](../ux/resultados_prueba_usuario.md). |
| Sección 4 · Evaluar y respaldar al menos cinco heurísticas de Nielsen | cumplido | [Seis heurísticas](ENTREGA.md#4-evaluación-uxui-y-heurísticas-de-nielsen) juzgadas con evidencia de la prueba: 3 Sí, 2 Parcial y H2 No para el rol Comercial; hallazgos priorizados. |
| Sección 5 · Log con mínimo cuatro riesgos mitigados en código, tipo y medida | cumplido | 7 riesgos con medida en código (incluida la privacidad) y enlace al archivo. [Log](ENTREGA.md#5-log-de-ciberseguridad-owasp) · [Mapa y tests](../seguridad/revision-pre-deploy.md#mapa-owasp-final). La cuota es por usuario autenticado (no por IP); emails, teléfonos y documentos se enmascaran antes de llamar a OpenAI y de persistir y el corpus vigente es solo documentación oficial pública (desde el 8/12) |
| Sección 6 · Tabla de herramientas realmente usadas, uso y evaluación crítica | cumplido | [Tabla](ENTREGA.md#6-registro-crítico-de-co-work-en-el-desarrollo) · [Equipos, aportes y fallos](../cowork/seccion6_herramientas.md) · [Registro](../cowork/REGISTRO.md) |
| Sección 6 · Un párrafo personal sobre qué parte habría demorado el triple y en qué fallo grave tuvo que intervenir el programador | cumplido | [Reflexión de Martín](ENTREGA.md#reflexión-obligatoria-de-co-work) (206 palabras), contrastada con el [registro](../cowork/REGISTRO.md) |
| Sección 7 · Sustitución de llamadas en nube por IA local y costo por token | cumplido | [Análisis de A1 y embeddings](../ia-local/analisis.md#1-qué-componentes-de-la-nube-se-pueden-sustituir); embeddings locales medidos (bge-m3: 29/30 frente a 30/30 de OpenAI, corpus del 7/12) en la [evaluación](../ia-local/embeddings_locales.md) |
| Sección 7 · Viabilidad comercial offline y datos dentro de la organización | cumplido | [Análisis de negocio](../ia-local/analisis.md#2-qué-aporta-al-negocio) |
| Sección 7 · Aprendizaje profesional sobre VRAM, cuantización y longitud de contexto | cumplido | [Análisis de hardware](../ia-local/analisis.md#3-qué-cambia-en-la-práctica-profesional) |
| Sección 7 · Límites de latencia, memoria y razonamiento complejo | cumplido | [Análisis de límites](../ia-local/analisis.md#4-qué-limitaciones-concretas-tiene) · [Benchmark](../ia-local/benchmark/resumen.md) |
| Sección 8 · Matriz con criterios, pesos, mínimos y columna de evidencia, sin autocalificación | cumplido | [Matriz de evaluación](ENTREGA.md#8-matriz-de-evaluación-final) |
| Guía visual · Identidad profesional y estética sobria en portada, presentación o anexos | cumplido | [Portada tipográfica](ENTREGA.md) y [capturas de la aplicación](../evidencia/capturas/). Si se incorpora una imagen de identidad, seguir el perfil profesional y la escena de revisión de telemetría de la guía. |

## Opcionales de la consigna

| Requisito opcional | Estado | Evidencia o condición |
|---|---|---|
| Video demo de hasta tres minutos ante restricciones insalvables de conectividad | pendiente | Sin video adjunto. Aplica únicamente bajo la condición de la consigna. [Tabla de acceso](ENTREGA.md#tabla-de-acceso-directo) |
| Captura de Ollama con una consulta ligada al modelo de datos | cumplido | [Clasificación de consulta sobre el B2](../evidencia/capturas/06b_ollama_prompt_completo.png) · [Contexto del ensayo](../ia-local/captura_ollama.md) |

## Mejoras integradas el 6/12

| Mejora | Estado | Evidencia |
|---|---|---|
| Latencia | cumplido | 12,6 s → 9,9 s promedio, máximo 11,3 s. [Rendimiento](../rendimiento.md) |
| Evaluación del RAG | cumplido | Híbrida 25/26 en top-10; peor orden que el vector solo, documentado. [Evaluación](../evaluacion-rag/README.md) |
| A1 local con Ollama | cumplido | Opción con respaldo y barrera de precio, probada de punta a punta. [Análisis](../ia-local/analisis.md) |
| Panel de uso | cumplido | Capturas 07a–07c en producción. [Evidencia](../evidencia/README.md) |

## Pendientes para la entrega

| Tarea | Responsable | Estado |
|---|---|---|
| Prueba con usuario real y tabla de Nielsen (sección 4) | Martín + Claude | cumplido (8/12) |
| Exportar a PDF con enlaces absolutos a GitHub y verificarlos | Claude | cumplido (11/12): 0 enlaces rotos |
| Rotar las contraseñas demo (una sola vez; fijas hasta después de la nota) y probar los 3 roles en producción | Martín + Claude | cumplido (13/12): login de los 3 roles verificado con Playwright |
| Contraseñas demo definitivas (palabra-palabra-NN, fijas hasta la nota) en la Hoja 1 y en `ATCIU_Acceso_Corrector.txt`, fuera del repo | Claude | cumplido (13/12): 3 logins verificados con el .txt |
| Export final con `--indice --credenciales` y cifras al 17/12 | Claude | cumplido (17/12): 20 páginas, enlaces verificados |
| Congelar el código y taggear el commit entregado | Claude | cumplido (17/12): tag `v-entrega2` |
| Despertar la app y hacer una consulta de humo en producción | Claude | cumplido (17/12): 3 logins, consulta panorama y consulta puntual |
| Subir al campus el PDF y `ATCIU_Acceso_Corrector.txt` (sin .zip) | Martín | pendiente |
