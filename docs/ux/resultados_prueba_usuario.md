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

## Mejoras aplicadas el 8/12/2026

Implementación de Codex en la rama `feat/ux-prueba1`, con revisión, ajustes y verificación de Claude Code. Se repitieron las consultas T2, T4, T5 y T6 con el usuario `comercial_demo` contra OpenAI y la base reales, y se revisó la interfaz en Chrome con Playwright.

| Hallazgo | Cambio | Verificación |
|---|---|---|
| 1. Jerga sin explicar | Instrucción de redacción solo para el rol Comercial (resumen en lenguaje llano y términos explicados) y **glosario fijo** debajo de la respuesta, que no depende del LLM (`app/presentacion.py`) | T4 mostró el glosario de VIH/VIL/VOH/VOL y T2 el de mAh ([captura](../evidencia/capturas/ux/despues_T4_glosario.png)). El LLM explicó RS485 y Ethernet en una corrida, pero no siempre: por eso el glosario es determinístico |
| 2. Inglés y códigos internos | Redacción íntegra en español, informe calculado traducido antes de llegar al LLM y red de seguridad que reemplaza códigos internos en el texto final | Sin "data_insufficient" ni nombres de reglas en las respuestas repetidas |
| 3. Aviso falso de fuente secundaria | El LLM ya no escribe avisos de fuente secundaria ni de dato ficticio. Los agrega el código a partir de `es_secundaria` y `origen` de las evidencias citadas, y se filtran los que escriba el modelo | Test de regresión con el caso M01. En T2 y T4 no apareció el aviso falso |
| 4. Exceso de avisos | Como máximo 2 avisos del LLM, solo de seguridad eléctrica o física, deduplicados; el LLM no ofrece acciones de seguimiento | T4 pasó de 5 avisos (uno falso) a 3: polaridad, rango de tensión y el aviso de integración |
| 5. Tabla cortada | Tabla de tres columnas (Chequeo, Resultado, Detalle) que ajusta el texto al ancho del chat, con etiquetas en español; se usa también en la bandeja de revisiones | [Captura](../evidencia/capturas/ux/despues_T4_tabla.png) |
| Fragmentos crudos | Limpieza solo de visualización (líneas sueltas de 1 o 2 caracteres, caracteres de reemplazo y líneas duplicadas); la base no se modifica | "Upright" duplicado y las líneas "J" y "P" ya no aparecen |

**Pendientes:**
- **Hallazgos 6 y 7 (calidad del RAG).** La tabla de Unitree con ● y ○ sigue sin leyenda en la fuente cargada, y el modelo lo aclara en lugar de inventar un significado.
- **Variabilidad de la extracción.** Al repetir T4 se observó que la extracción de parámetros con el LLM no es determinista: en una corrida el chequeo de corriente dio "Compatible" y en otra "Datos insuficientes". El motor de reglas es determinístico, pero sus entradas no. Queda registrado como riesgo: la aprobación humana del informe es la barrera.
- **Nueva prueba con usuario.** Los juicios de la tabla de Nielsen corresponden a la prueba original. Sin una segunda prueba con usuario no se pueden volver a juzgar.

## Revisión de interfaz con skills (9/12/2026)

Revisión experta posterior a la prueba, sin usuario, con tres skills instaladas: `web-design-guidelines` (guías de interfaz de Vercel, snapshot fijado por SHA-256), `frontend-ui-engineering` (accesibilidad WCAG 2.1 AA, estados y diseño responsive) y `dataviz` (panel de uso). Antes se aplicó `developing-with-streamlit` para el tema: claro y oscuro nativos en `.streamlit/config.toml`, sin CSS, e íconos Material en lugar de emojis. Todo se verificó con Playwright sobre la app real, con la base y el modelo de producción, en escritorio (1400 px) y celular (390 px).

| Prueba | Método | Resultado | Corrección |
|---|---|---|---|
| Contraste de texto | Color efectivo de cada texto visible contra su fondo (fórmula WCAG). Los textos secundarios de Streamlit usan opacidad 0,6 | Tema claro: textos secundarios a 4,1–4,3:1, debajo de 4,5:1. Incluye los avisos de seguridad y el glosario. Tema oscuro: 5,6–6,1:1 | Texto del tema claro `#0b1220`: 4,8–4,9:1 |
| Contraste del botón primario | Texto blanco sobre el color primario | Tema oscuro: 3,4:1 | Primario `#3572b5`: 5,0:1 con el texto y 3,6:1 contra el fondo (mínimo 3:1 para componentes) |
| Teclado | Recorrido con Tab y registro de cada foco | Orden lógico (barra lateral → menú → respuesta → fuentes → campo de consulta) y foco visible en todos los controles. El ancla del título era una parada sin uso | Títulos y subtítulos sin ancla |
| Celular (390 px) | Consulta de integración completa | Sin desborde horizontal: la tabla de chequeos entra en 297 px. El texto de ayuda del campo se cortaba ("…(máx. 1000") | Texto de ayuda corto; el límite lo sigue aplicando el campo |
| Panel de uso y costos | Revisión con criterios de `dataviz` | Costo total cortado ("USD 0.8150…") por 6 decimales; barras de 2 px en un eje temporal con fechas en inglés ("Thu 26", "Dec 06"); costo diario como línea | 4 decimales e indicadores con borde; días como categorías dd/mm en orden cronológico; ambas series en barras con texto alternativo |
| Consola del navegador | Errores durante el uso | Un error interno de Streamlit del grabador de audio del chat (`wavesurfer`: "Container not found"). La app no usa audio | Sin acción: no es código del proyecto y no tiene efecto visible |

**Decisión humana:** se retiraron las consultas de ejemplo de la pantalla vacía porque no aportaban.

Capturas: [tema claro](../evidencia/capturas/ux/revision_tema_claro.png), [tema oscuro con tabla de chequeos](../evidencia/capturas/ux/revision_tema_oscuro_chequeos.png), [celular](../evidencia/capturas/ux/revision_movil_390.png), [panel antes](../evidencia/capturas/ux/revision_panel_antes.png) y [panel después](../evidencia/capturas/ux/revision_panel_despues.png). Las capturas son de una vista local de la app real con una sesión de usuario demo precargada.

**Límites de esta revisión:** no se probó con lector de pantalla ni con zoom al 200 %. Las guías de Vercel asumen HTML o React, y los puntos que dependen del HTML generado por Streamlit (atributos de formularios, `color-scheme`, etc.) no se pueden cambiar desde la app.

## Límites de la prueba

- **Un solo participante.** Los hallazgos son cualitativos y no permiten generalizar. La plantilla de la hoja de respuestas admite más participantes (`respuestas_prueba_usuario_N`).
- **El participante sabe de IA.** Usa chats de IA a menudo, así que la familiaridad con el formato de chat puede ser mayor que la de otros usuarios comerciales.
- **Cobertura parcial de errores.** No se forzó una contraseña incorrecta ni una inyección, por lo que el mensaje de error de ingreso no se evaluó con usuario.
- **Tiempos aproximados.** Se registraron en minutos enteros.
