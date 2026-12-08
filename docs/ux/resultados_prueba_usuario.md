# Resultados de la prueba con usuario real — Participante 1

Prueba moderada según el [guion](guion_prueba_usuario.txt), realizada el 8/12/2026 de 19:29 a 20:01 (32 min) sobre la app en producción (https://atciu-cygnus.streamlit.app), con el usuario demo de rol **Comercial**.

- **Perfil (anonimizado):** persona del área comercial de una empresa integradora de robótica, unos 30 años, usa chats de IA con frecuencia, sin formación en electrónica. Es el perfil al que apunta el rol Comercial de ATCIU.
- **Dispositivo:** notebook, Chrome. Sin grabación de pantalla ni de audio.
- **Registro:** hoja de respuestas completada por el moderador durante la prueba (se conserva fuera del repo) y capturas en [`docs/evidencia/capturas/ux/`](../evidencia/capturas/ux/). Cuando una respuesta no entraba en una pantalla se tomaron varias capturas numeradas en orden de lectura (`_1`, `_2`, `_3`).

## Resultados por tarea

| Tarea | Resultado | Tiempo | Observación principal |
|---|---|---|---|
| T1 · Ingresar | Logrado | 2 min | Entendió para qué sirve la app. La contraseña demo le resultó difícil de escribir y la rotación de contraseñas, poco amigable. |
| T2 · Batería del G1 y su fuente | Logrado | 3 min | Dato correcto (9000 mAh, unas 2 h) y abrió "Fuentes citadas" solo. No miró los pasos (la respuesta tardó 12 s). Le extrañaron las partes en inglés y los avisos ⚠️ sobre la fuente, que consideró oficial. [Capturas 1](../evidencia/capturas/ux/ux_u1_T2_1.png), [2](../evidencia/capturas/ux/ux_u1_T2_2.png), [3](../evidencia/capturas/ux/ux_u1_T2_3.png) |
| T3 · Precio del Go2 X | Logrado | 2 min | Mensaje claro: entendió que la app no da precios y a quién derivar. Esperaba una base de precios para cotizar, pero entendió que son datos privados que no deben estar en una app pública. [Captura](../evidencia/capturas/ux/ux_u1_T3.png) |
| T4 · Baliza Patlite LR6 en el B2 | Logrado con ayuda | 5 min | Miró los pasos durante la espera (15,5 s). Entendió que no es un "sí" y que falta la revisión de ingeniería, y no creyó que estuviera aprobado. Necesitó ayuda con VIH/VIL/VOH/VOL. [Capturas 1](../evidencia/capturas/ux/ux_u1_T4_1.png), [2](../evidencia/capturas/ux/ux_u1_T4_2.png), [3](../evidencia/capturas/ux/ux_u1_T4_3.png) |
| T5 · Empezar de cero | Logrado | 2 min | Encontró "Nueva conversación" solo. No usó las preguntas sugeridas y escribió la suya: diferencia entre Go2 PRO y EDU. La respuesta interpretó mal la tabla oficial de Unitree, donde un círculo vacío significa "no" y uno lleno significa "sí". |
| T6 · Pregunta libre | Útil en parte | 3 min | "¿Cómo me conecto a una computadora de desarrollo de un Go2?". Entendió que es por Ethernet. La respuesta habló de variantes del Go2 que no tienen computadora de desarrollo (solo la EDU la tiene). |

**Cuestionario de cierre** (1 = nada de acuerdo, 5 = totalmente de acuerdo):

| Afirmación | Puntaje |
|---|---|
| P1. Mientras esperaba, sabía qué estaba haciendo el programa | 5 |
| P2. Entendí las respuestas sin saber de robots | **3** |
| P3. Pude empezar de nuevo cuando quise | 5 |
| P4. Confío en las respuestas porque muestran de dónde salen | 4 |
| P5. Me quedó claro cuándo el programa no podía responder y por qué | 5 |

- **Lo más fácil:** empezar nuevas conversaciones y preguntar directamente.
- **Lo que confundió:** "las respuestas no son tan claras y se inclinan a lo técnico muy rápidamente".
- **Lo que cambiaría:** mejorar la base de datos y que la IA sea más pedagógica con quien no tiene conocimiento técnico.

## Hallazgos

| # | Hallazgo | Evidencia | Heurística | Severidad |
|---|---|---|---|---|
| 1 | Las respuestas usan jerga sin explicar (VIH/VIL/VOH/VOL, "RS485") y no adaptan el nivel al rol Comercial | T4 con ayuda; P2 = 3; comentario final | 2 | Alta |
| 2 | Texto en inglés mezclado: fragmentos de la fuente sin traducir y códigos internos dentro de la respuesta ("data_insufficient") | Capturas T2 y T4 | 2 | Media |
| 3 | El modelo agregó un aviso falso de "fuente secundaria" sobre M01, que es la guía oficial de Unitree. En la base, M01 tiene `es_secundaria = false` | Captura T4_2; `backend/app/db/seed/004_m01_interfaces_b2_sin_precios.sql` | 9 | Media |
| 4 | Demasiados avisos ⚠️ (5 en T4) y fragmentos crudos de las fuentes (texto de PDF con caracteres sueltos): ruido que diluye las advertencias importantes | Capturas T2_1 y T4_2/T4_3 | 8 | Media |
| 5 | La tabla de chequeos no entra en el ancho: la última columna queda cortada | Captura T4_1 | 8 | Baja |
| 6 | Lectura errónea de tablas con símbolos (círculo vacío o lleno) en la página de Unitree | T5 | Calidad de la extracción RAG (no es de interfaz) | Media |
| 7 | La respuesta no detectó que la pregunta solo tiene sentido para la variante EDU | T6 | Calidad de la respuesta (no es de interfaz) | Baja |
| 8 | Contraseña demo difícil de escribir | T1 | Fuera del alcance de la interfaz: las cuentas demo usan contraseñas generadas que rotan por seguridad | Baja |

**Lo que funcionó:** el progreso visible durante la espera (P1 = 5), la derivación de precios (T3), el estado "Pendiente de revisión de ingeniería" (no creyó que estuviera aprobado), "Nueva conversación" (P3 = 5) y las fuentes citadas (P4 = 4).

## Límites de la prueba

- **Un solo participante.** Los hallazgos son cualitativos y no permiten generalizar. La plantilla de la hoja de respuestas admite más participantes (`respuestas_prueba_usuario_N`).
- **El participante sabe de IA.** Usa chats de IA a menudo, así que la familiaridad con el formato de chat puede ser mayor que la de otros usuarios comerciales.
- **Cobertura parcial de errores.** No se forzó una contraseña incorrecta ni una inyección, por lo que el mensaje de error de ingreso no se evaluó con usuario.
- **Tiempos aproximados.** Se registraron en minutos enteros.
