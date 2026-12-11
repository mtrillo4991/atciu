# Cómo desarrollamos ATCIU con IA — proceso de co-work

**Martín Trillo** · Curso de IA para Programadores · UTN FRBA · Entrega 2, Nivel 2 · diciembre de 2026
Repositorio: https://github.com/mtrillo4991/atciu · App: https://atciu-cygnus.streamlit.app

Este documento muestra **cómo** se construyó ATCIU: quién hizo qué, cómo se controló lo que producía la IA y dónde hizo falta una persona. Complementa la sección 6 del documento de entrega y el [registro cronológico](REGISTRO.md), que tiene cada paso con su commit.

## 1. El equipo: una persona y dos agentes de IA

| Participante | Rol | Qué hizo |
|---|---|---|
| **Autor** (programador, PM de robótica) | Decide | Fijó el alcance, aportó el conocimiento de los robots Unitree, aprobó cada plan y tomó las decisiones de seguridad, despliegue y datos. Probó la app en producción |
| **Claude Code** (Opus 5.5, en VS Code) | Agente principal | Analizó la consigna, planificó, escribió buena parte del código, probó todo contra el LLM y la base reales, midió, integró, commiteó y documentó. Orquestó a Codex |
| **Codex** (OpenAI, plugin oficial) | Agente secundario | Implementó módulos grandes con sus tests (motor de compatibilidad, mitigaciones OWASP, panel, evaluaciones) y revisó el proyecto en modo solo lectura |
| **Subagentes de Claude Code** | Especialistas | Investigador de fuentes, arquitecto (diagramas desde el código), auditor de seguridad, auditor de UX |
| **Ollama** (modelos locales) | Banco de pruebas | Evaluación de IA local para el clasificador y los embeddings |

La regla de fondo: **la IA propone y produce; el código y las personas deciden.** Ningún agente aprobaba su propio trabajo: lo que hacía Codex lo probaba Claude con servicios reales, y lo que afirmaba Claude se contrastaba con el conocimiento del dominio del autor.

## 2. El ciclo de trabajo

<!-- diagrama: ../cowork/flujo-trabajo.md 1 -->

[Ver el diagrama en GitHub](flujo-trabajo.md)

1. **Pedido y plan.** Se plantea el objetivo; Claude Code analiza el código y la consigna y propone un plan, que se aprueba o se corrige antes de tocar código.
2. **Delegación acotada.** Claude le pasa a Codex una tarea concreta, con las reglas comunes (sin secretos, sin commits, tests offline) y el contexto mínimo. Desde el 6/12, cada tarea de Codex corre en su propia rama y copia de trabajo, en paralelo.
3. **Verificación real.** Claude no acepta un "los tests pasan": prueba con el LLM y la base de producción, mide latencia y costo y revisa el diff. Si algo falla, devuelve la tarea a Codex con un máximo de 2 rondas de corrección.
4. **Integración y registro.** Merge a `main`, CI (tests y detección de secretos con gitleaks), despliegue automático y una fila en el [REGISTRO](REGISTRO.md).
5. **Uso real.** La app publicada se usa de verdad; lo que aparece vuelve al paso 1.

**Desacuerdos.** Cuando Codex y Claude discrepaban, se buscaba consenso con evidencia del código; si no se lograba, decidía Claude, y las decisiones de negocio o de seguridad siempre fueron humanas. Ejemplo: Codex cuestionó una decisión pedida por Claude (borrar citas inválidas sin reintentar) y Claude le dio la razón.

## 3. Cronología

| Fecha | Etapa | Hitos |
|---|---|---|
| 29/11 | Análisis | Consigna de la Entrega 2 frente a la Entrega 1; plan del MVP y estructura del repo |
| 1/12 | Diseño | Recorte a una semana; ADR del monolito Streamlit; política de protección de la API key; inventario de 11 fuentes públicas; esquema SQL con pgvector |
| 2/12 | Construcción | Corpus y búsqueda híbrida; grafo LangGraph; protección de entrada; interfaz; auditoría de seguridad (18 hallazgos); Codex implementa el caso de integración (UC-01) y se corrigen sus 4 errores; despliegue |
| 3/12 | Producción | Primer uso real; mitigaciones OWASP; revisión integral de Codex contra la consigna (6 errores reales); benchmark de IA local |
| 4/12 | Replanificación | Prórroga al 22/12 y plan de mejoras |
| 6/12 | Mejoras en paralelo | 9 ramas de Codex: clasificador local con Ollama, latencia (12,6 s → 9,9 s), evaluación del RAG, panel de uso y costos, diagramas, concurrencia, embeddings locales, privacidad; documento de entrega en PDF |

**En números (al 6/12/2026):** 115 commits progresivos, todos los que no son merge con coautoría declarada de Claude (105) · 9 ramas de Codex integradas · 49 entradas en el registro de co-work · 300 tests offline y 18 de integración · más de 20 ejecuciones de CI.

**Al 9/12/2026:** 150 commits, 63 entradas en el registro, 357 tests offline y 17 de integración.

## 4. Evidencia del proceso

### 4.1 Historial de commits

Commits pequeños con el formato `tipo(área): descripción`; cada uno declara la coautoría de la IA.

![Historial de commits en GitHub](../evidencia/capturas/proceso/p01_historial_commits.png)

### 4.2 Una rama por tarea de Codex

El 6/12 se lanzaron varias tareas de Codex en paralelo, cada una en su rama; Claude las probó e integró de a una con `merge --no-ff`, así el historial muestra qué entró de cada agente.

![Grafo de ramas y merges](../evidencia/capturas/proceso/p03_ramas_merges.png)

### 4.3 Integración continua

Cada push corre los tests offline y gitleaks; una tarea programada evita que la base gratuita de Supabase se pause durante la corrección.

![Ejecuciones de CI en GitHub Actions](../evidencia/capturas/proceso/p02_ci_actions.png)

### 4.4 Trabajo con los agentes

[COMPLETAR captura: Claude Code en VS Code mostrando un plan para aprobar (por ejemplo, el plan de mejoras del 6/12)]

[COMPLETAR captura: Claude Code lanzando o integrando tareas de Codex (mensajes con `codex-cc task` o el resultado de una tarea)]

[COMPLETAR captura: Claude Code probando contra servicios reales (por ejemplo, la corrida de concurrencia o los tests de integración en verde)]

## 5. Dónde falló la IA y quién lo detectó

Ningún error grave lo encontró un test simulado. Salieron de tres fuentes: pruebas reales, uso en producción y conocimiento del dominio.

| Error | Quién lo cometió | Cómo se detectó | Corrección |
|---|---|---|---|
| Presentó LEDs inexistentes en el B2 como componentes reales | Claude Code | **El autor**, por conocimiento del robot | Se marcaron como candidatos no validados y el caso pasó a ser ilustrativo |
| Tomó la salida de 24 V del robot como una carga de 10 A y dio un falso "incompatible" | Codex | **Claude**, probando con el LLM y la base reales (los tests simulados pasaban) | Remodelado de la alimentación compartida del B2, con regresiones |
| Aparecían precios en las fuentes citadas | Ingesta de datos | **El autor**, usando la app en producción | Se eliminaron las filas de precio en la ingesta |
| Documentó que los logs mostraban HTTP 200 sin verificarlo | Claude Code | **Claude**, al revisar la evidencia | Se registró el código real desde el logger del SDK |
| La mitigación de salida segura quitaba todo el formato | Codex | **Claude**, al ver la respuesta en la interfaz | Se reemplazó por un escape de Markdown |
| Afirmó un límite de conexiones de Supabase sin respaldo | Claude Code | **Claude**, al releer antes de integrar | Se matizó: verificar el límite del plan antes de cambiar el pool |
| Un segundo envío en el chat cortaba la consulta en curso sin aviso | Diseño de la interfaz | **Claude**, revisando el frontend con la guía oficial de Streamlit | Campo de chat bloqueado mientras se procesa |

## 6. Reglas que nos pusimos

- **Secretos fuera del alcance de la IA:** las claves viven solo en `.env` y en los secretos de Streamlit; nunca se pegan en el chat ni se pasan a Codex. Gitleaks lo controla en cada push.
- **Solo lectura por defecto:** las revisiones de Codex son de solo lectura; para escribir necesita una tarea autorizada y acotada.
- **Planes aprobados:** los cambios grandes empiezan con un plan aprobado antes de tocar código.
- **Acciones visibles:** cada push se anuncia y antes de borrar algo se muestra la lista.
- **Datos limpios:** desde el 8/12/2026, el corpus consultable contiene solo documentación pública oficial. Los datos sintéticos de la etapa inicial se retiraron en esa fecha. El repositorio público no contiene información confidencial de Cygnus.
- **Límite de iteraciones:** como máximo 2 rondas automáticas de revisión y corrección por tarea; sin delegación recursiva entre agentes.

## 7. La relación con la IA

Según el registro, la IA aportó sobre todo volumen: código con tests, extractores, diagramas, documentación y mediciones repetibles. El criterio quedó del lado humano: qué construir, qué datos son ciertos para un robot real y qué riesgos son aceptables. El patrón que más se repitió es que la IA produce algo que parece correcto y pasa sus propios tests, y el error aparece recién al probarlo de verdad o al mirarlo con conocimiento del dominio.

[COMPLETAR: 2-3 líneas propias sobre cómo cambió la forma de trabajar (sin repetir la reflexión de la sección 6)]
