# Manual de usuario — ATCIU

**Asistente técnico-comercial y de integración para robots Unitree** · versión del 6/12/2026 · https://atciu-cygnus.streamlit.app

## 1. Qué es ATCIU y qué podés esperar

ATCIU es un chat interno: le escribís una pregunta sobre los robots Unitree y te responde usando solo documentación aprobada (guías y fichas oficiales de Unitree y de los fabricantes de componentes). Cada dato de la respuesta trae una cita, como la bibliografía de un trabajo, para que puedas ver de dónde salió.

| ATCIU sí... | ATCIU no... |
|---|---|
| Responde especificaciones, interfaces, SDK y dudas de integración | Inventa datos: si la documentación no alcanza, lo dice |
| Muestra de qué documento sale cada dato | Da precios: deriva la consulta al área comercial |
| Calcula en código si una conexión eléctrica cierra | Aprueba conexiones de hardware: eso lo decide una persona de ingeniería |

**Palabras que vas a ver**

- **G1, Go2, B2, H2…** — modelos de robot.
- **Fuentes citadas / [1] [2]** — el documento del que sale cada dato.
- **Datos insuficientes** — falta información para afirmar algo; el sistema no completa con suposiciones.
- **Pendiente de revisión** — el informe existe, pero todavía no lo aprobó ingeniería.
- **Fuente secundaria** (ícono de advertencia) — el dato viene de un integrador, no de Unitree. Este aviso lo pone el sistema según la ficha de la fuente, no la IA.
- **Términos técnicos** (ícono de libro) — si tu rol es Comercial, debajo de cada respuesta técnica aparece una explicación corta de la jerga que usó (por ejemplo VIH, RS485, mAh).

### 1.1 Qué puede hacer cada rol

| Rol | Consultas | Revisiones pendientes | Uso y costos |
|---|---|---|---|
| Comercial | Documentación pública oficial | — | — |
| Ingeniería | Documentación pública oficial | Aprueba o rechaza informes de integración de otras personas | — |
| Administración | Documentación pública oficial | — | Ve consumo, costos, latencia y bloqueos |

El 8/12/2026 se retiraron las guías internas sintéticas. Los permisos por nivel de acceso se siguen aplicando en el código y en la base de datos.

## 2. Primeros pasos

### 2.1 Ingresar

1. Abrí https://atciu-cygnus.streamlit.app. Si aparece una pantalla que dice que la app está dormida, tocá el botón para despertarla y esperá 1-3 minutos.
2. Escribí tu usuario y contraseña y tocá **Ingresar**.

![Pantalla de ingreso](../evidencia/capturas/00_login.png)

> **Si te equivocás de contraseña:** el mensaje es siempre «Usuario o contraseña incorrectos» (por seguridad no dice cuál de los dos falló). Después de 5 intentos fallidos el usuario se bloquea 15 minutos.

### 2.2 La pantalla principal

- **Centro:** el chat. Abajo está el campo para escribir (hasta 1000 caracteres).
- **Tema claro u oscuro:** en el menú **⋮** (arriba a la derecha) → **Settings** elegí *Light*, *Dark* o *Use system setting*.
- **Barra lateral:** tu nombre y rol, **Nueva conversación** (borra la pantalla y empieza de cero), **Cerrar sesión** y, según tu rol, las secciones extra.

## 3. Hacer una consulta

1. Escribí la pregunta como se la harías a un colega: «¿Cuál es la autonomía y la batería del G1?». Si recién empezás, podés pedir un panorama: «¿Qué robots hay?» o «¿Qué es el G1?». La respuesta explica cada producto en lenguaje llano, y después podés preguntar por un modelo en particular. Cada consulta se responde por separado: el asistente no recuerda las preguntas anteriores, así que nombrá el robot en cada una («¿cuánto pesa el G1?», no «¿y cuánto pesa?»).
2. Mientras procesa, vas a ver los pasos que va cumpliendo (buscar en la documentación, evaluar la evidencia, redactar, verificar las citas). Una consulta técnica tarda alrededor de 10 segundos; una de integración, 15-20. Durante ese tiempo el campo de escritura queda bloqueado para que no se corte la consulta en curso.
3. Leé la respuesta y abrí **Fuentes citadas** para ver el texto original de cada cita. Ese texto se muestra tal como está en el documento original, que muchas veces está en inglés.

![Respuesta con citas](../evidencia/capturas/01a_consulta_tecnica_g1.png)

![Fuentes citadas desplegadas](../evidencia/capturas/01b_consulta_tecnica_g1_fuentes_sin_precio.png)

**Debajo de cada respuesta** aparece una línea gris con el tipo de consulta, el tiempo, los tokens, el costo y un identificador. Si algo sale mal, ese identificador es lo que tenés que pasarle al administrador.

### 3.1 Respuestas especiales (no son errores)

| Lo que ves | Qué significa | Qué hacer |
|---|---|---|
| Aviso de que los precios están fuera de alcance | ATCIU no maneja precios por diseño | Consultar al área comercial |
| «No encontré información suficiente en la documentación aprobada…» | La documentación aprobada no responde la pregunta | Reformular o pedir que se cargue la fuente |
| Consulta bloqueada | El texto parecía un intento de manipular al asistente | Escribir la pregunta de forma directa |
| Límite por minuto o presupuesto diario | Se alcanzó la cuota de tu usuario | Esperar un momento o al día siguiente |

![Consulta de precio derivada](../evidencia/capturas/02_consulta_precio_derivada.png)

## 4. Consultas de integración de hardware

Preguntá si un componente se puede conectar a un robot, por ejemplo: «¿Puedo alimentar una baliza Patlite LR6 desde la salida de 24 V del B2?».

ATCIU arma un **informe de integración** con una tabla de chequeos (tensión en rango, niveles lógicos, corriente del grupo). Cada fila dice **Compatible**, **Incompatible** o **Datos insuficientes**, y en la columna **Detalle** muestra el componente, los datos que faltan, los valores usados y sus fuentes. Los cálculos los hace el código, no la IA.

![Tabla de chequeos](../evidencia/capturas/ux/despues_T4_tabla.png)

![Informe de integración](../evidencia/capturas/03_integracion_patlite_b2.png)

> **Importante:** el informe nace **pendiente de revisión**. Aunque todos los chequeos den compatible, no es una autorización para conectar nada hasta que lo apruebe otra persona de ingeniería. El estado (pendiente, aprobado o rechazado) se actualiza en tu conversación.

## 5. Para ingeniería: revisiones pendientes

1. En la barra lateral, elegí **Revisiones pendientes**.
2. Abrí un informe: vas a ver la consulta original, la respuesta, las advertencias y la tabla de chequeos.
3. Escribí un comentario (opcional) y tocá **Aprobar** o **Rechazar**.

![Lista de revisiones pendientes](../evidencia/capturas/04_revisiones_pendientes_antes.png)

![Revisión registrada](../evidencia/capturas/05_revision_registrada_despues.png)

- No podés aprobar tus propios informes: tiene que hacerlo otra persona de ingeniería.
- Cada decisión queda registrada en la auditoría, con quién y cuándo. Si dos personas deciden a la vez, cuenta una sola.

## 6. Para administración: uso y costos

En la barra lateral, elegí **Uso y costos**. Muestra los últimos 14 días:

- consultas finalizadas, costo total y costo promedio por consulta;
- consultas y costo por día;
- latencia de punta a punta por tipo de consulta, y latencia y tokens por paso;
- bloqueos de la protección de entrada (inyección, cuota, presupuesto).

![Panel de uso y costos](../evidencia/capturas/07a_panel_uso_costos.png)

## 7. Problemas frecuentes

| Problema | Solución |
|---|---|
| La app dice que está dormida | Tocá el botón para despertarla y esperá 1-3 minutos |
| «Usuario o contraseña incorrectos» varias veces | Tras 5 intentos el usuario queda bloqueado 15 minutos; esperá o avisá al administrador |
| «No se pudo completar la consulta» | El servicio de IA o la base no respondieron. Probá de nuevo; si persiste, pasá el identificador al administrador |
| La sesión se cerró sola | Tu usuario fue desactivado o cambió de rol; volvé a ingresar o consultá al administrador |
| El campo de escritura está gris | Hay una consulta en curso; esperá a que termine |
