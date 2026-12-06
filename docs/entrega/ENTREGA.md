# ATCIU — Asistente técnico-comercial y de integración Unitree

**Universidad Tecnológica Nacional · FRBA · Centro de e-Learning**  
**Curso de Inteligencia Artificial para Programadores**  
**Trabajo de fin de ciclo — Entrega 2 · Nivel 2: Desarrollo de software en Co-Work**

| Campo de la ficha técnica | Especificación |
|---|---|
| Nombre del proyecto | ATCIU — Asistente técnico-comercial y de integración Unitree |
| Integrante y rol | Martín Trillo, programador y responsable del alcance, las decisiones técnicas y de seguridad, y la validación de dominio. [Decisión de arquitectura](../adr/0002-graphrag.md) · [Registro de co-work](../cowork/seccion6_herramientas.md) |
| Área / dominio de aplicación | Soporte técnico-comercial e integración de hardware robótico Unitree |
| Organización destinataria | Área de Robótica de Cygnus Electronics. Caso académico con documentación pública y datos sintéticos. [README](../../README.md) |

### Tabla de acceso directo

| Recurso | URL / enlace directo | Criterio de auditoría docente |
|---|---|---|
| Repositorio de código (GitHub) | [Repositorio ATCIU](https://github.com/mtrillo4991/atciu) · [Historial](https://github.com/mtrillo4991/atciu/commits) | Código e historial progresivo de co-work. El repositorio usa documentación pública y datos sintéticos. |
| Aplicación en vivo (Producción) | [ATCIU en Streamlit Community Cloud](https://atciu-cygnus.streamlit.app) | Comprobar el acceso y ejecutar las consultas de ejemplo del [README](../../README.md). Las credenciales se entregan por canal privado. |
| Video demo demostrativo (opcional) | — | Admitido solo ante restricciones insalvables de firewall o conectividad en la defensa. |
| Consola / Logs / Swagger / Dashboards | [Traza HTTP de producción](../evidencia/logs/log_produccion_httpx.txt) · [Logs JSON](../evidencia/logs/log_produccion_2026-12-03.txt) | Consultar resultados, latencia y consumo. El monolito usa llamadas Python internas. [ADR de despliegue](../adr/0001-monolito-streamlit.md) |

### Resumen ejecutivo (Abstract)

<!-- Recuento: 155 palabras (separadas por espacios, sin encabezado ni referencias) -->
ATCIU ayuda al Área de Robótica de Cygnus Electronics a contestar consultas técnico-comerciales con fuentes trazables y a preparar informes preliminares de integración de hardware. Streamlit presenta las consultas y los informes. LangGraph organiza la clasificación, la recuperación híbrida en PostgreSQL y la redacción con citas. El código verifica las citas, aplica permisos y calcula los chequeos eléctricos. Ingeniería decide las aprobaciones.

Martín definió el alcance y validó el dominio. Claude Code planificó, integró y probó el sistema con los servicios reales. Codex implementó módulos y revisó el código y la documentación. Las pruebas reales permitieron corregir una falsa incompatibilidad y detectar problemas de latencia.

Una consulta técnica de producción quedó registrada como completada en 7345 ms. El clasificador local con Ollama acertó la ruta en 37 de 40 consultas del benchmark. Estas mediciones permiten contrastar el rendimiento del despliegue con el costo y la latencia de llevar parte de la inferencia a hardware propio.

Fuentes del resumen · [Co-work](../cowork/seccion6_herramientas.md) · [Producción](../evidencia/README.md) · [Benchmark](../ia-local/benchmark/resumen.md)

## 1. Arquitectura técnica definitiva y modelo UML

- [Diagrama de componentes](../arquitectura/arquitectura.md#1-diagrama-de-componentes) y [capas de caché](../arquitectura/arquitectura.md#4-caché-estado-real). El frontend Streamlit llama directamente a los módulos Python del backend. OpenAI aporta inferencia y embeddings. Supabase PostgreSQL persiste las operaciones y sirve la búsqueda híbrida. El proceso reutiliza el grafo compilado, los clientes y el pool de conexiones. Las búsquedas y respuestas de cada turno se generan bajo demanda.
- [UML de secuencia](../arquitectura/secuencia-consulta.md) y [contratos Pydantic](../arquitectura/grafo-consulta.md#3-contratos-pydantic-de-salida-del-llm). Las secuencias muestran autenticación y revalidación, procesamiento y persistencia de la consulta, manejo de excepciones y revisión humana. El grafo especifica las rutas, los contratos de salida y el reintento de redacción.
- [Modelo de datos y restricciones](../arquitectura/modelo-datos.md). El LLM clasifica, extrae y redacta. El código determinístico gobierna compatibilidad y permisos. Ingeniería decide la aprobación o el rechazo del informe pendiente.

[ACTUALIZAR tras integrar: proveedor local del clasificador A1, flujo de latencia y panel de uso en los diagramas y contratos que correspondan.]

## 2. Stack tecnológico justificado

| Componente | Tecnología seleccionada | Justificación técnica |
|---|---|---|
| Frontend | Streamlit | Chat, fuentes y formularios para los perfiles comercial e ingeniería. Frente a Next.js, comparte el estado de sesión en Python y reduce el trabajo de integración, con menor control visual y cancelación limitada. [ADR](../adr/0001-monolito-streamlit.md) |
| Backend | Monolito modular Python | Frente a FastAPI con cliente HTTP o worker, elimina un salto interno. El flujo corre por sesión y reutiliza conexiones a PostgreSQL. [COMPLETAR: prueba de carga concurrente y medición del renderizado.] [Tabla técnica](../arquitectura/stack.md) |
| Base de datos | Supabase PostgreSQL, pgvector y tsvector | Mantiene transacciones ACID para cuotas y revisión, y permite búsqueda híbrida con filtros de acceso en SQL. Frente a un índice vectorial externo, concentra datos y búsqueda en una base. [ADR](../adr/0002-graphrag.md) |
| Modelo de IA | GPT-5.4 mini y text-embedding-3-small | GPT-5.4 mini cuesta USD 0,75 de entrada y USD 4,50 de salida por millón de tokens según las tarifas de referencia del proyecto. Frente a GPT-5.4, reduce el costo. Las salidas estructuradas y con citas se observan en las trazas. La entrada máxima medida fue de aproximadamente 5900 tokens. [COMPLETAR: ventana nominal documentada y comparación de calidad para el flujo RAG completo.] [Tabla técnica](../arquitectura/stack.md) |
| Orquestación | LangGraph | Frente al enrutamiento manual o ReAct, explicita rutas, estado por turno y reintento de redacción. Streamlit conserva el historial de la sesión y Postgres los informes de revisión. [Grafo](../arquitectura/grafo-consulta.md) |
| Despliegue / Hosting | Streamlit Community Cloud, Supabase y GitHub Actions | Frente a un contenedor en PaaS o una VM propia, simplifica el despliegue desde GitHub. Los planes documentados suman USD 0 mensuales de hosting más el consumo de OpenAI. La app puede hibernar. CI ejecuta pruebas offline y escaneo de secretos. [Tabla técnica](../arquitectura/stack.md) · [CI](../../.github/workflows/ci.yml) |

[ACTUALIZAR tras integrar: mediciones de latencia y comparación del clasificador A1 local con la configuración de producción.]

## 3. Evidencia empírica de silicio

### 3.1 Capturas de pantalla del frontend

| Evidencia exigida | Captura de producción |
|---|---|
| Pantalla principal / Login | [Pantalla de acceso](../evidencia/capturas/00_login.png) |
| Flujo de interacción central | [Consulta técnica sobre el G1 en el chat](../evidencia/capturas/01a_consulta_tecnica_g1.png) |
| Salida procesada por la IA | [Respuesta técnica con fuentes abiertas](../evidencia/capturas/01b_consulta_tecnica_g1_fuentes_sin_precio.png) |

La evidencia incluye la [derivación de precios](../evidencia/capturas/02_consulta_precio_derivada.png), un [informe con revisión pendiente](../evidencia/capturas/03_integracion_patlite_b2.png), la [bandeja de ingeniería](../evidencia/capturas/04_revisiones_pendientes_antes.png) y la [revisión registrada](../evidencia/capturas/05_revision_registrada_despues.png).

### 3.2 Trazas de terminal y logs de producción

La [traza HTTP](../evidencia/logs/log_produccion_httpx.txt) registra cuatro llamadas al proveedor con HTTP 200 y eventos JSON con tiempos y consumo. Por ejemplo, la clasificación registró 526 tokens de entrada, 108 de salida y 1540 ms. La consulta completa registró 7345 ms. Los [logs de producción por nodo y consulta](../evidencia/logs/log_produccion_2026-12-03.txt) y el [resumen de evidencia](../evidencia/README.md) permiten seguir la ejecución.

Los archivos publicados contienen la telemetría en JSON. [COMPLETAR: adjuntar muestra sanitizada del payload JSON recibido, correlacionada con la traza.]

La muestra histórica de cuatro consultas técnicas dio p50 ≈ 10,6 s y p95 ≈ 12,7 s frente al objetivo p95 ≤ 12 s. [Resumen de latencia](../evidencia/README.md#latencia-consultas-técnicas-con-duración-registrada-312)

[ACTUALIZAR tras integrar: mediciones de latencia, resultados de evaluación del RAG y evidencia del panel de uso.]

## 4. Evaluación UX/UI y heurísticas de Nielsen

[COMPLETAR: resultados de la prueba con usuario y tabla de heurísticas]

El [guion de la prueba](../ux/guion_prueba_usuario.txt) incluye tareas, criterios de éxito, planilla de observación y cuestionario de cierre. Las referencias de la tabla sirven para contrastar lo observado durante la sesión.

| Heurística de Nielsen | ¿Cumple? (Sí / Parcial / No) | Evidencia en el sistema |
|---|---|---|
| 1. Visibilidad del estado del sistema | [COMPLETAR: evaluación] | Contrastar el indicador de procesamiento y los pasos durante las consultas técnicas y de integración. [Interfaz](../../streamlit_app.py) |
| 2. Coincidencia con el mundo real | [COMPLETAR: evaluación] | Contrastar si el vocabulario técnico y la derivación comercial resultan claros. [Consulta técnica](../evidencia/capturas/01a_consulta_tecnica_g1.png) · [Derivación](../evidencia/capturas/02_consulta_precio_derivada.png) |
| 3. Control y libertad del usuario | [COMPLETAR: evaluación] | Comprobar si el usuario encuentra «Nueva conversación» y documentar el alcance de la cancelación en curso. [Interfaz](../../streamlit_app.py) |
| 5. Prevención de errores | [COMPLETAR: evaluación] | Comprobar el límite de entrada antes del envío y si se entiende que el informe queda pendiente de revisión. [Interfaz](../../streamlit_app.py) · [Informe](../evidencia/capturas/03_integracion_patlite_b2.png) |
| 9. Ayuda para reconocer errores | [COMPLETAR: evaluación] | Evaluar si los mensajes por fallos del proveedor o límites excedidos aclaran qué ocurrió y cómo continuar. [Interfaz](../../streamlit_app.py) · [Guard de entrada](../../backend/app/security/guard.py) |

## 5. Log de ciberseguridad OWASP

| Riesgo identificado | Tipo / Estándar | Medida implementada en código |
|---|---|---|
| Inyección de prompt | OWASP LLM01 | Normalización y detección de patrones antes de llamar al LLM. [Guard](../../backend/app/security/guard.py) |
| Exposición de secretos y API keys | Configuración de seguridad según la revisión del proyecto | Configuración por entorno y escaneo con gitleaks en CI. [Revisión](../seguridad/revision-pre-deploy.md#2-mitigaciones-ya-presentes-mapeo-owasp) · [CI](../../.github/workflows/ci.yml) |
| Fuga de privacidad de datos | Privacidad / GDPR | Uso de datos sintéticos y documentación pública para el caso académico. El SQL restringe los fragmentos por rol antes de enviar contexto al proveedor. [README](../../README.md) · [Búsqueda](../../backend/app/rag/busqueda.py) · [COMPLETAR: evidencia de anonimización de entradas sensibles antes del envío.] |
| Denegación de servicio por cuota | OWASP API4 / LLM10 | Reserva de cuota transaccional por usuario autenticado con umbrales por minuto y gasto diario. [Guard](../../backend/app/security/guard.py) |
| Manejo inseguro de salidas generadas | OWASP LLM05 | Escape de Markdown, verificación de citas y filtro de afirmaciones de aptitud. [Salida segura](../../backend/app/security/markdown_seguro.py) · [Grafo](../../backend/app/graph/consulta.py) |
| Autenticación rota | OWASP API2 | Bloqueo persistente por usuario, auditoría y respuesta genérica ante fallo de login. [Autenticación](../../backend/app/security/autenticacion.py) |
| Autorización rota a nivel de función | OWASP API5 | Revalidación de rol y estado activo antes de listar o decidir sobre informes. [Aprobación](../../backend/app/graph/aprobacion.py) |

La [revisión de seguridad y el mapa OWASP final](../seguridad/revision-pre-deploy.md#mapa-owasp-final) detallan el estado de las correcciones y los tests de cada control.

## 6. Registro crítico de co-work en el desarrollo

| Herramienta IA | Para qué se utilizó | Evaluación crítica (aporte vs. fallos corregidos) |
|---|---|---|
| Claude Code | Plan, decisiones de arquitectura, ingesta, grafo, UI, integración y pruebas con servicios reales | Detectó la latencia de las conexiones a Postgres. Martín corrigió componentes del robot que Claude había presentado como reales. |
| Subagentes de Claude Code | Inventario de fuentes, diagramas y auditoría | Detectaron una limitación del verificador de citas y riesgos en el registro de consumo. Se corrigió la interpretación de un umbral de protección eléctrica. |
| Codex | Integración, reglas, revisión de ingeniería, seguridad, pool, benchmark y revisión documental | Separó los chequeos determinísticos de la redacción. Las pruebas reales detectaron una falsa incompatibilidad y un filtro de salida que bloqueaba una consulta legítima. |
| Ollama | Ensayo del clasificador local | Permitió comparar rutas y latencia. Un prompt abreviado indujo una clasificación incorrecta y otra corrida se interrumpió por timeouts. |

[Tabla completa de herramientas](../cowork/seccion6_herramientas.md) · [Registro cronológico y commits](../cowork/REGISTRO.md)

### Reflexión obligatoria de co-work

[COMPLETAR MARTÍN: reflexión en primera persona]

## 7. Parte 2: IA local en el proyecto (LLMs / SLMs)

### 1. Sustitución de componentes

A1 puede ejecutar la clasificación de intención, variantes y términos de búsqueda en Ollama con el contrato Pydantic actual. En el ensayo qwen2.5:3b acertó 37 de 40 rutas y devolvió 40 salidas JSON válidas. Esto elimina el cargo de API de esa etapa. Sustituir los embeddings requeriría generar un índice nuevo con el mismo modelo para documentos y consultas, y medir la recuperación con ese índice. [Análisis y propuesta híbrida](../ia-local/analisis.md)

### 2. Aporte al negocio

Clasificar en equipos propios permite iniciar el enrutamiento durante una caída de Internet y mantener la entrada en la empresa para esa etapa. Para operar completamente offline con datos internos también se necesitan catálogo, búsqueda y redacción locales. El ahorro directo para A1 es USD 0,84 por cada 1000 clasificaciones frente al modelo en nube según el ensayo. El costo local incluye hardware, electricidad y mantenimiento. [Análisis de negocio](../ia-local/analisis.md#2-qué-aporta-al-negocio)

### 3. Transformación profesional

Operar la inferencia exige medir la memoria y separar los tiempos de carga, lectura y generación. En la prueba sobre CPU con 15 GB de RAM, qwen2.5:3b cuantizado ocupó aproximadamente 2,0 GiB una vez cargado. En una GPU, la VRAM disponible debe cubrir pesos cuantizados y estado de inferencia. Ampliar la ventana efectiva eleva el uso de la caché de atención y el costo de procesar el prompt. [Análisis de hardware](../ia-local/analisis.md#3-qué-cambia-en-la-práctica-profesional)

### 4. Limitaciones concretas

En CPU, la latencia p50 de A1 pasó de 1241 ms en nube a 7361 ms con qwen2.5:3b. La memoria y el arranque en frío condicionan la concurrencia, que el benchmark secuencial deja pendiente. El JSON del modelo local cumplió el contrato aun cuando confundió rutas de disponibilidad e integración. Esa degradación semántica obliga a medir la recuperación y a evaluar por separado la extracción de magnitudes y la redacción con citas. Compatibilidad, permisos y aprobaciones siguen bajo control determinístico y humano. [Benchmark](../ia-local/benchmark/resumen.md) · [Análisis de límites](../ia-local/analisis.md#4-qué-limitaciones-concretas-tiene)

[Captura de Ollama con una consulta sobre el B2](../evidencia/capturas/06b_ollama_prompt_completo.png) · [Comparación con el prompt abreviado](../evidencia/capturas/06a_ollama_prompt_sin_descripciones.png) · [Contexto de la prueba](../ia-local/captura_ollama.md)

[ACTUALIZAR tras integrar: ejecución de A1 local en el flujo de la app y resultados de evaluación del RAG.]

## 8. Matriz de evaluación final

| Criterio Evaluado | Peso | Mínimo para Aprobar | Dónde se evidencia |
|---|---|---|---|
| App Funcionando y Enlaces Verificables | 30% | Sitio activo en vivo y repositorio con commits progresivos reales. | [Accesos](#tabla-de-acceso-directo) · [Registro de co-work](../cowork/REGISTRO.md) |
| Arquitectura y Stack Técnico Justificado | 20% | Diagramas completos y tabla justificando cada componente frente a alternativas. | [Arquitectura y UML](#1-arquitectura-técnica-definitiva-y-modelo-uml) · [Tabla del stack](#2-stack-tecnológico-justificado) |
| Evaluación UX/UI (Nielsen + Usuarios) | 20% | 5 heurísticas contrastadas con evidencia y prueba con usuario real. | [Tabla y resultados pendientes](#4-evaluación-uxui-y-heurísticas-de-nielsen) · [Guion](../ux/guion_prueba_usuario.txt) |
| Reflexión Crítica IA Local (SLMs) | 20% | 4 preguntas respondidas con criterio técnico sólido. | [Análisis de IA local](#7-parte-2-ia-local-en-el-proyecto-llms--slms) · [Benchmark](../ia-local/benchmark/resumen.md) |
| Ciberseguridad y Riesgos OWASP | 10% | Log de mínimo 4 riesgos mitigados en código. | [Log OWASP](#5-log-de-ciberseguridad-owasp) · [Mapa y tests](../seguridad/revision-pre-deploy.md#mapa-owasp-final) |
