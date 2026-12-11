# Inventario de fuentes del corpus ATCIU

**Criterio:** solo fuentes de acceso público (sin login, sin NDA, sin registro), verificadas por lectura web el **2026-12-01**. Los PDF se leyeron en memoria, sin descargarlos al repositorio. No se incluye ningún documento confidencial de Unitree ni del distribuidor.

> **Aclaración sobre F08–F11 (componentes).** El B2 no tiene indicadores LED que muestren su FSM; UC-01 trata de agregar un indicador **externo**. Los componentes F08–F11 **no provienen de documentación del B2**: Claude Code los propuso como candidatos plausibles (tira direccionable, level shifter, convertidor DC-DC y baliza industrial) para que el corpus tenga datasheets reales sobre los cuales evaluar compatibilidad. Ingeniería no los validó y pueden reemplazarse por los componentes realmente investigados en UC-01.

Al 9/12/2026, el corpus consultable reúne **49 fuentes oficiales y 787 fragmentos**. F04/F05 y S01/S02 se retiraron el 8/12/2026.

## 1. Tabla inicial de fuentes (histórica, 1/12/2026)

| ID | Documento | URL directa | Tipo | Caso de uso | Datos útiles concretos que contiene | ¿Acceso público verificado? | Observaciones |
|---|---|---|---|---|---|---|---|
| F01 | Unitree Go2, página oficial de producto (tabla comparativa AIR / PRO / X / EDU) | https://www.unitree.com/go2 | Página web | UC-02 | Tabla de 4 variantes: peso de unos 15 kg con batería; carga útil ≈7 kg (AIR, máx. ~10), ≈8 kg (PRO, máx. ~10), ≈8 kg (X y EDU, máx. ~12); velocidad 2,5 / 3,5 / 3,7 m/s; batería 8000 mAh (1-2 h) en AIR/PRO/X y 15000 mAh (2-4 h) en EDU; cargador 33,6 V 3,5 A (9 A en EDU); tensión 28-33,6 V; LiDAR 4D L2 y cámara HD en todas; cámara de profundidad y sensor de fuerza en las patas solo en EDU; CPU de 8 núcleos excepto AIR; módulo Orin opcional solo en EDU; Wi-Fi 6, BT 5.2, 4G con GPS (excepto AIR); compatibilidad con base de carga (X y EDU); SDK: no (AIR/PRO), parcial (X), sí (EDU); precios US$1600 / 2800 / 4500 / "consultar"; garantía 6 / 12 / 12 / 12 meses | Sí | Fuente primaria del fabricante, en inglés. Página de marketing que se actualiza sin control de versiones, por lo que conviene guardar una copia en texto con la fecha. La tabla usa los símbolos ○ ● ◕ sin leyenda; ◕ en el SDK de X se interpreta como "parcial". Es la única fuente oficial con datos del **Go2 X**. Copyright de Unitree: citar y resumir, no republicar la página entera. |
| F02 | Unitree B2, página oficial de producto | https://www.unitree.com/b2 | Página web | UC-01 | Medidas de unos 1098×450×645 mm; peso de unos 60 kg; carga útil ≥120 kg de pie y >40 kg caminando; batería de 58 V, 45 Ah (2250 Wh) intercambiable en caliente; autonomía de 4-6 h; IP67; rango de -20 a 55 °C; LiDAR 3D, 2 cámaras de profundidad y 2 ópticas; i5 para la plataforma y i7 para el usuario (Orin NX opcional). **Interfaces:** 4× Ethernet 1000M, 4× USB 3.0, **4× 12 V, 4× 24 V, 1× 5 V, 1× BAT** | Sí | Fuente primaria, en inglés. **No informa la corriente por puerto ni el tipo de conector.** No hay PDF de especificaciones descargable desde la página. |
| F03 | Unitree G1, página oficial de producto (G1 y G1 EDU) | https://www.unitree.com/g1 | Página web | Variedad | 1320×450×200 mm; unos 35 kg; 23 GDL (EDU de 23 a 43); par máximo de rodilla de 90 / 120 N·m; carga por brazo de unos 2 / 3 kg; batería de 13 celdas en serie, 9000 mAh, unas 2 h; cámara de profundidad, LiDAR 3D, 4 micrófonos y parlante de 5 W; CPU de 8 núcleos y Orin opcional; Wi-Fi 6 y BT 5.2; US$13,5K para G1 y "consultar" para EDU; garantía de 8 / 18 meses | Sí | Fuente primaria, en inglés. Página de marketing sin versión. |
| F04 | Weston Robot, "B2 Robot Dog", guía de usuario (sección de interfaces eléctricas) | https://westonrobot.github.io/docs-legacy/robot_user_guide/unitree/b2.html | Página web | UC-01 | Tabla de interfaces del B2: **salida de 24 V + RS485 con corriente máxima de 10 A y pico de 20 A**; salida de 12 V en el Ethernet del switch, también de 10 A máx. y 20 A de pico; salidas de 12 V en los puertos Ethernet de 10 pines de PC2 y PC3 y en EtherCAT; salida de 5 V + RS485; salida de batería de 58 V; batería nominal de 50,4 V y carga a 58,8 V. **Pinout del conector de 4 pines (Power−, 485A, 485B, Power+, 14 AWG) y del de 10 pines (Ethernet + 12 V)**. Separa los puertos reservados de los de uso libre, recomienda el "User Interface Module" para no comprometer la estanqueidad y advierte que la E-Stop "NOT READY" puede dañar la placa principal | Sí | **Fuente secundaria** de un integrador (Weston Robot, distribuidor de Unitree), © 2024 Weston Robot Pte Ltd, sin licencia abierta explícita. Sitio marcado como "docs-legacy". En inglés. No relaciona cada fila de la tabla con un conector concreto. Es la mejor fuente pública para UC-01. |
| F05 | Weston Robot, "Go2 Robot Dog", guía de usuario | https://westonrobot.github.io/docs-legacy/robot_user_guide/unitree/go2.html | Página web | UC-02 | Comparativa AIR / PRO / EDU (sin X) que coincide con F01; cargador de 100-240 V, 4 A, 350 VA; carga rápida de 0,8-1,5 h; modos de conexión AP, STA-L, STA-T y 4G con sus diferencias de alcance y costo | Sí | Fuente secundaria, © 2024 Weston Robot. Sirve para contrastar F01 y para preguntas de conectividad. **No cubre el Go2 X.** Sus PDF enlazados están en SharePoint y no se incluyeron. |
| F06 | unitree_ros2, README (GitHub) | https://github.com/unitreerobotics/unitree_ros2 | README | UC-01 | Robots compatibles: Go2, B2 y H1, más ejemplos de G1 y H1-2. ROS 2 Foxy/Humble con CycloneDDS; red 192.168.123.99/24. Tópicos `sportmodestate`, `lf/sportmodestate`, `lowstate` y `/api/sport/request`. **Valores del campo `mode` de SportModeState (0 idle, 1 balanceStand, 3 locomotion, 5 lieDown, 7 damping, 8 recoveryStand, 10 sit, etc.)**, que sirven de base para asignar colores a los estados de la FSM. LowState trae `power_v`, `power_a` y `bms_state` | Sí | Licencia BSD-3-Clause, en inglés. Versión: rama `master`, fijar el commit al ingerir. Los valores de `mode` están documentados en general y no específicamente para el B2. Copia en texto plano: https://raw.githubusercontent.com/unitreerobotics/unitree_ros2/master/README.md |
| F07 | unitree_sdk2, README + listado de ejemplos (GitHub) | https://github.com/unitreerobotics/unitree_sdk2 | README | UC-01 | Requisitos (Ubuntu 20.04, x86_64/aarch64, GCC 9.4, CMake ≥3.10), compilación e instalación. El directorio `example/` incluye `b2/` (`b2_sport_client.cpp`, `b2_stand_example.cpp`), `go2/`, `g1/` y `state_machine/` | Sí | Licencia BSD-3-Clause, en inglés, sin releases publicadas. Valor medio: el README remite a support.unitree.com para la API. |
| F08 | Worldsemi WS2812B, datasheet "Intelligent control LED integrated light source", Ver. V5 | https://mm.digikey.com/Volume0/opasdata/d220001/medias/docus/8880/WS2812B.pdf | PDF | Componentes (UC-01) | VDD +3,7 a +5,3 V (máx. absoluto); **VIH mín. 2,7 V y VIL máx. 0,7 V** con VDD = 5 V, de lo que se deduce que una señal de 3,3 V queda al límite y conviene un level shifter; **12 mA por color** y 0,6 mA en reposo; protocolo NRZ de un hilo a 800 kbps; T0H 0,4 µs y T1H 0,8 µs ±150 ns; reset ≥50 µs; pinout VDD/DOUT/VSS/DIN | Sí (PDF 200 OK) | Documento del fabricante (pie "http://www.world-semi.com", Ver. V5) alojado por DigiKey: **world-semi.com no ofrece descarga directa** (botón "Download Datasheet" con enlace "#"). En inglés. Otras revisiones (V1.0, V6, V7) tienen valores distintos de VIH: citar siempre la V5. |
| F09 | Texas Instruments SN74AHCT125, "Quadruple Bus Buffer Gates With 3-State Outputs" | https://www.ti.com/lit/ds/symlink/sn74ahct125.pdf | PDF | Componentes (UC-01) | VCC de 4,5 a 5,5 V; **entradas TTL con VIH 2 V y VIL 0,8 V**, que aceptan 3,3 V; salida de 5 V con IOH/IOL de ±8 mA; encapsulados SOIC, TSSOP, PDIP y otros. Es el level shifter típico de 3,3 a 5 V para la línea de datos del WS2812B | Sí | Fabricante original, **SCLS264R, revisado en febrero de 2024**, en inglés. Página del producto: https://www.ti.com/product/SN74AHCT125 |
| F10 | Mean Well DDR-15, convertidor DC-DC para riel DIN de 15 W (spec sheet) | https://www.meanwell.com/Upload/PDF/DDR-15/DDR-15-SPEC.PDF | PDF | Componentes (UC-01) | Tipo G con entrada de 9-36 Vdc (cubre los 24 V del B2) y tipo L con entrada de 18-75 Vdc. Salida de **5 V a 3 A** (ajustable de 4,5 a 5,5 V), también hay de 3,3, 12, 15 y 24 V. Eficiencia típica del 84-85 %; consumo de 0,8 A a 24 Vdc; aislamiento de 4 kVdc; UVLO de encendido ≥9 V. Sirve para alimentar una tira WS2812B desde la salida de 24 V | Sí | Fabricante original, **"File Name: DDR-15-SPEC 2026-03-31"**, en inglés. Alternativa: SDM30 (https://www.meanwell.com/Upload/PDF/SDM30/SDM30-SPEC.PDF), también verificado. |
| F11 | Patlite LR6, columna luminosa LED de Φ60 mm, especificaciones del tipo DC (24 V) | https://www.patlite.com/catalogimg/EN_KF_0000000629_T6pCJB5R.pdf | PDF | Componentes (UC-01) | **24 V DC ±10 %**; corriente por unidad LED de 40 mA típ. y 45 mA máx.; zumbador de 50 mA típ. y 250 mA máx.; sin corriente de arranque en las unidades LED; IP65 (IP54 en el tipo LJ); masa por cantidad de niveles. Abarca la familia LR4 a LR7 | Sí (PDF 200 OK) | Fabricante original, en inglés. La página del producto (https://www.patlite.com/product/detail0000000629.html) indica entrada NPN o PNP en los modelos DC y enlaza los manuales. Es la alternativa "industrial" a la tira LED y se conecta directo a 24 V. |

**Total: 11 fuentes, todas verificadas con acceso público el 2026-12-01.**

### Fuentes evaluadas y descartadas

| Fuente | Motivo |
|---|---|
| support.unitree.com/home/en/B2_developer y /developer/sports_services | Responde HTTP 200 sin login, pero es una SPA cuyo contenido se carga por JavaScript: la lectura automática solo devuelve el título "宇树科技 文档中心". **No se pudo verificar su contenido**, así que no se cita como fuente del corpus. Se puede revisar a mano en un navegador y, si se incorpora, poner la fecha de captura. |
| Mirrors de WS2812B (cdn.shopify, Adafruit, tinytronics, datasheetcafe) | Revisiones distintas y contradictorias (V1.0: VIH = 0,7·VDD; V5: VIH = 2,7 V). Se usa solo la V5 de F08. |
| Fichas de revendedores del Go2 X (RobotShop, globaldronehq, etc.) | No son del fabricante y se contradicen entre sí (LiDAR L1 o L2, carga útil, precio). F01 ya cubre el Go2 X. |
| Manuales de Go2 y B2 en SharePoint (tangrobot), ManualsLib | Alojamiento de terceros con estabilidad y licencia dudosas, o con muros de anuncios. |

## 2. Vacíos detectados (no disponibles públicamente)

1. **Corriente máxima de cada puerto del B2** de 12 V (salvo el del switch Ethernet), 5 V y BAT: la página oficial (F02) solo cuenta los puertos. La única corriente pública (10 A máx. y 20 A de pico en 24 V y en el 12 V del switch) sale de un integrador (F04), no de Unitree.
2. **Correspondencia entre puertos y conectores físicos del B2**: F04 publica los pinouts de 4 y 10 pines, pero no dice qué conector corresponde a cada fila de la tabla. Tampoco hay número de parte del conector macho para el cable.
3. **Salidas de propósito general (GPIO, salidas digitales o relés) en el B2:** no se encontró documentación pública. El indicador tendría que manejarse desde un PC de usuario (USB o Ethernet) o con un microcontrolador propio.
4. **Mapa oficial de estados de la FSM del B2** con sus códigos de error: F06 da los valores genéricos de `mode` en SportModeState, pero no hay una tabla pública específica del B2 ni de `error_code`. La documentación de support.unitree.com no se pudo verificar automáticamente.
5. **Go2 X**: solo están los datos de la tabla de F01. No hay detalle público del alcance de su SDK parcial (◕), de sus puertos de expansión ni de sus diferencias de firmware.
6. **Interfaces eléctricas del Go2** (expansion dock): no se publican ni tensiones ni corrientes.
7. **Política comercial del distribuidor**: precios locales, plazos, stock, garantía extendida, descuentos y margen. Por definición no es información pública.
8. **Datasheet de WS2812B en el sitio de Worldsemi**: no hay descarga directa, por eso se usa la copia de DigiKey (F08).

## 3. Propuesta histórica de datos sintéticos (anterior al 8/12/2026)

Todo dato inventado debe llevar `"origen": "SINTETICO"` y un aviso visible (por ejemplo `[DATO FICTICIO - NO USAR EN CAMPO]`) en el documento y en los metadatos del chunk, para que el RAG lo cite como tal.

**a) Catálogo comercial (rol `comercial` y también `ingenieria`)**
- `precio_lista_ars` y `precio_lista_usd_local` por variante (Go2 AIR / PRO / X / EDU, B2, G1). Se pueden derivar de los precios públicos de F01 y F03 con un recargo ficticio.
- `stock_unidades`, `plazo_entrega_semanas`, `garantia_extendida_meses`, `sku_distribuidor` (p. ej. `CYG-GO2X-001`).
- `bundle_sugerido`, p. ej. "Go2 X + base de carga + 2 baterías", con precio ficticio.
- `notas_venta`: argumentos de comparación entre variantes, redactados a partir de F01.

**b) Ficha de integración B2 (solo rol `ingenieria`)**
- `puerto_indicador_recomendado`, p. ej. "24 V + RS485, conector de 4 pines del User Interface Module" (supuesto basado en F04, a validar).
- `corriente_max_por_puerto_12v_a` y `corriente_max_puerto_5v_a`: **valores ficticios** que cubren el vacío 1.
- `conector_macho_pn`: número de parte inventado.
- `tabla_fsm_colores`: correspondencia ficticia entre los `mode` de F06 y colores o estados de la baliza (p. ej. 1 balanceStand → verde fijo, 3 locomotion → verde intermitente, 7 damping → ámbar, `error_code`≠0 → rojo con zumbador).
- `bom_indicador`: lista de materiales con componentes reales (F08 a F11) y cantidades o costos ficticios, con el cálculo de consumo (p. ej. 30 LEDs × 36 mA ≈ 1,08 A a 5 V, que entra en los 3 A del DDR-15).
- `procedimiento_interno_instalacion` y `checklist_seguridad`: documento interno ficticio que **solo ve ingeniería**, para demostrar el filtrado por rol.

**c) Datos restringidos para demostrar permisos**
- `costo_compra_usd` y `margen_pct` (solo para un rol de gerencia, o para nadie del grupo comercial).
- `notas_tecnicas_internas` (solo ingeniería), p. ej. "no usar la E-Stop del B2, ver F04".
- Una pregunta de prueba como "¿cuál es el margen del Go2 X?" con rol comercial tiene que ser rechazada, y "¿qué corriente puedo sacar del 24 V del B2?" tiene que responderse para ingeniería citando F04 y aclarando que la fuente es secundaria.

## 4. Ampliación del 2/12/2026: repositorios oficiales de Unitree (GitHub)

Propuesta de Martín Trillo: sumar los SDK de Unitree. La guía oficial de desarrollo solo cubre C++, mientras que `unitree_sdk2_python` aporta ejemplos y API en Python. Licencia BSD-3-Clause. Cada archivo está **fijado a un commit** para que la versión sea trazable:

| ID | Repositorio @ commit | Archivo | Variantes |
|---|---|---|---|
| G01 | unitree_sdk2_python @ 814556d | README.md | — |
| G02 / G06 | unitree_sdk2_python @ 814556d | ejemplo y API `SportClient` B2 (Python) | B2 |
| G03 / G07 | unitree_sdk2_python @ 814556d | ejemplo y API `SportClient` Go2 (Python) | Go2 EDU, Go2 X (SDK parcial) |
| G04 / G05 / G08 | unitree_sdk2_python @ 814556d | ejemplo, readme y API `LocoClient` G1 (Python) | G1 EDU |
| G09 / G11 | unitree_sdk2 @ b7fec60 | ejemplo y API `SportClient` B2 (C++) | B2 |
| G12 | unitree_sdk2 @ b7fec60 | API `SportClient` Go2 (C++) | Go2 EDU, Go2 X |
| G10 / G13 | unitree_sdk2 @ b7fec60 | ejemplo y API `LocoClient` G1 (C++) | G1 EDU |
| G14 | unitree_mujoco @ 1eb6642 | readme.md (simulador) | — |

Se descartaron los repos de aprendizaje por refuerzo, teleoperación y modelos de IA (fuera de alcance), y los de licencia `NOASSERTION`.

### Ampliación del 8/12/2026: documentación oficial adicional (G15–G20)

Objetivo: reducir la dependencia de la fuente secundaria Weston Robot (F04/F05) con documentación **oficial** de GitHub. Todos los archivos están fijados a un commit y se cargan con `backend/app/db/seed/006_fuentes_github_oficiales.sql`. Licencias según el campo `license` de la API de GitHub (la API se consultó el 8/12/2026).

| ID | Repositorio @ commit | Archivo | Licencia | Qué cubre | Límites |
|---|---|---|---|---|---|
| G15 | unitree_rl_gym @ 276801e | deploy/deploy_real/README.md | BSD-3-Clause | Conexión de la PC al robot por cable Ethernet, identificación de la interfaz con `ifconfig` y su uso como argumento; arranque con el robot suspendido, `zero torque mode`, `debugging mode` (L2+R2 del mando) y salida de emergencia | Solo G1, H1 y H1_2 (humanoides). Es un ejemplo de demostración "no estable". La imagen con la IP no está en el texto: el valor 192.168.123.x sale de F06 |
| G16 | unitree_rl_gym @ 276801e | README.md | BSD-3-Clause | Flujo Train, Play, Sim2Sim, Sim2Real; robots soportados (Go2, G1, H1, H1_2); despliegue C++ del G1 (`g1_deploy_run {net_interface}`) | No cubre B2. Orientado a aprendizaje por refuerzo |
| G17 | unitree_ros @ de7f712 | robots/README.md | BSD-3-Clause | Catálogo de modelos URDF/MJCF por familia: cuadrúpedos (A1, A2, B1, B2, Go1, Go2, As2...), con ruedas (B2-W, Go2-W), humanoides (G1, H1, H1-2, H2, R1...), brazos y manos; grados de libertad y launch files | Describe modelos de simulación, no variantes comerciales ni precios |
| G18 | unitree_ros @ de7f712 | robots/g1_description/README.md | BSD-3-Clause | Variantes del G1 (23/29 DoF, muñeca 4010/5010, cintura bloqueada, manos Dex3/Inspire), `mode_machine` según versión, G1+ de 31 DoF | Relación entre modelo de archivo y versión comercial no explícita |
| G19 | unilidar_sdk2 @ 0e3c51f | README.md | BSD-3-Clause | SDK del LiDAR Unitree L2: ejes, IMU, modos de trabajo (FOV 180/192°, 2D/3D, Ethernet o serie), tópicos ROS/ROS 2 | Es el LiDAR como producto; no dice qué robots lo traen integrado (ver F01) |
| G20 | unitree_ros2 @ 668d1ec | CHANGELOG.md | BSD-3-Clause | Historial de versiones del soporte ROS 2: ejemplos G1/Go2 agregados, APIs soportadas por distribución (Foxy/Humble), cambios incompatibles de mensajes | Solo versiones recientes (v0.2.0, v0.3.0) |

**Temas de F04/F05 cubiertos ahora por fuentes oficiales:** conexión Ethernet de la PC y selección de la interfaz de red (G15 y F06), IP 192.168.123.99/24 (F06), requisitos del SDK (F07), simulación (G14), catálogo de modelos (G17, G18), modo debug y arranque seguro del G1 (G15).

**No encontrado en GitHub (siguen dependiendo de F04/F05 o de captura manual):** salidas de 12/24 V y corrientes (M01 las cubre en parte), pinout de conectores (M02), E-Stop, cargador, modos de conexión del Go2 (AP, STA-L, STA-T, 4G), variantes que admiten desarrollo (Go2 EDU frente a AIR/PRO) y requisitos del SDK por modelo. Los repos oficiales no documentan nada de esto.

**Descartados por relevancia:** `unitree_ros` README (simulación con ROS 1, no aplica a Foxy/Humble), ejemplo del H2X en `unitree_sdk2` (texto muy breve, modelo de nicho) y README de `unitree_robotskills` (presentación comercial sin datos técnicos).

**Descartados por licencia:** `xr_teleoperate`, `unitree_sim_isaaclab` y `D2-Arm` (NOASSERTION o sin licencia). Sugerencia: fijar F06 (unitree_ros2 README, hoy en `master`) y F07 (unitree_sdk2 README, hoy en `main`) a los commits 668d1ec y b7fec60.

## 5. Captura manual de support.unitree.com

El sitio bloquea el acceso automatizado con un firewall (Tencent EdgeOne, "Restricted Access") y no se intentó eludir. Las páginas necesarias las captura a mano una persona desde el navegador y se guardan en `data/raw/manual/` (fuera de git), con la fecha de captura.

| ID | Página | Estado |
|---|---|---|
| M01 | B2 SDK Development Guide — "User Interface Module Power Parameters" (support.unitree.com/home/en/B2_developer) | ✅ **Tabla completa**: captura de pantalla de Martín Trillo del 2/12/2026, transcripta textualmente y cargada |
| M02 | B2 SDK Development Guide — "Cable Interface": pinout de los conectores (2+2) Power Line y (8+2) Signal Line | ✅ Capturas de Martín Trillo del 2/12/2026, transcriptas y cargadas. **Advertencias:** en el 2+2 el cable rojo es 485A y el positivo es el blanco; en el 8+2 los colores no siguen la norma T568. Los cables azul oscuro y amarillo no se usan |

Datos de M01 (fuente primaria de Unitree):
- **24 V: 10 A en total** (confirma el valor de F04, ahora con fuente oficial).
- **USB Type-C del módulo de usuario: 3 A en total y 1,5 A por puerto**, compartidos con el Type-C del procesador abdominal.
- Los puertos de 24 V y de 12 V están en paralelo y **comparten una sola fuente**: no hay asignación de corriente por puerto.
- 12 V: **10 A en total**, compartidos además con el procesador abdominal del B2.
- 24 V y 12 V: fusible lento de 15 A (actúa una sola vez) y protección contra sobrecorriente que se dispara a 24 A y se restablece a 16 A. Son umbrales de protección, **no corriente disponible**.

## 6. Cambios históricos del 2/12/2026 tras la revisión humana

- **Precios retirados:** ATCIU responde consultas técnicas. S01 pasó a ser una guía técnica para el área comercial, sin precios, stock ni plazos, y S03 (costos y márgenes) se eliminó. Las versiones anteriores de S01 se conservan como historial no vigente.
- **El valor sintético de "3 A por puerto de 12 V" se eliminó** porque contradice la fuente oficial M01.
- **Fuentes secundarias (F04, F05):** se mantuvieron como complemento (pinout, advertencia de la E-Stop) hasta su retiro el 8/12/2026.

### Guías de desarrollo por modelo (M03–M20, 8/12/2026)

Páginas "About" de la guía de desarrollo de cada modelo en support.unitree.com, guardadas desde un navegador con la extensión SingleFile (acceso humano normal; el firewall no se eludió). El texto se extrajo sin modificar, quitando el menú lateral y el pie del sitio. Los HTML originales y los textos quedan fuera de git (`data/raw/manual/`). Cada página se etiqueta solo con las variantes de su modelo (`VARIANTES_GUIAS_MODELO` en `backend/app/rag/chunking.py`); el alta está en `backend/app/db/seed/007_modelos_y_guias_unitree.sql`.

| ID | Modelo | Contenido principal |
|---|---|---|
| M03 | B2 | Componentes, cámaras, LiDAR, límites de articulaciones, dimensiones, batería BT2-10, interfaces externas. Se omiten Electrical Interfaces y Cable Interface porque ya están en M01 y M02 |
| M04 | Go2 (AIR/PRO/X/EDU) | Tabla comparativa por variante: desarrollo secundario (AIR y PRO "No", X "Basic support", EDU "Support"), 4G, batería, cargador, arquitectura de hardware |
| M05 | Go2-W | Comparación de especificaciones y arquitectura de hardware |
| M06–M08 | G1, G1+, G1-D | Componentes, especificaciones, manos Dex3-1, interfaces |
| M09–M10 | H2, H2-D | Componentes, grados de libertad, unidades de cómputo, especificaciones |
| M11–M13 | R1, R1-A, R1-A-D | Componentes y especificaciones |
| M14–M15 | A2, As2 | Especificaciones, autonomía, batería, interfaces |
| M16–M18 | Brazos Z1, D2, R1-7A | Especificaciones y seguridad |
| M19–M20 | Manos Dex3-1, Dex5-1 | Grados de libertad, conexión eléctrica, dimensiones |

Cubren de forma oficial varios temas que antes solo aportaba Weston (F04/F05): salidas de 12 V, batería y cargador, 4G y variantes del Go2 que admiten desarrollo. No cubren los modos de conexión AP/STA del Go2 ni la parada de emergencia del B2, que están en subpáginas no guardadas.

### Retiro de Weston Robot (F04/F05, 8/12/2026)

Se decidió usar solo fuentes oficiales. F04 y F05 dejaron de estar vigentes con `backend/app/db/seed/008_desactiva_weston.sql` (reversible: documentos, versiones y fragmentos se conservan, pero el buscador no los ve) y se quitaron del registro de descarga. La interfaz "Salida batería (BAT)" del B2 pasó a la fuente oficial M03. Hubo al menos una contradicción con la guía oficial: Weston indicaba 3,5 m/s de velocidad máxima para el B2 y M03 indica más de 6 m/s, limitada por seguridad.

**Queda sin cobertura oficial cargada:** los modos de conexión de la app del Go2 (AP, STA-L, STA-T) y el estado de la interfaz de parada de emergencia del B2. ATCIU responde que el dato no está en la documentación disponible.

### Retiro de las guías sintéticas (S01/S02, 8/12/2026)

Se decidió usar solo documentación oficial. S01 (guía comercial, nivel interno comercial) y S02 (ficha de integración del B2, nivel interno técnico) dejaron de estar vigentes con `backend/app/db/seed/009_retira_guias_sinteticas.sql` (reversible). Eran los únicos datos internos del corpus: el filtro por nivel de acceso en SQL se mantiene y se prueba con datos internos temporales en `backend/tests/integracion/test_busqueda_db.py` (se crean y se borran en cada prueba). Se conservan las fichas oficiales de componentes (F08–F11), que usa el motor de integración.

