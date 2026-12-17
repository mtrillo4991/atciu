# ATCIU — Asistente técnico-comercial y de integración Unitree

Plataforma interna (caso académico) para el Área de Robótica de Cygnus Electronics: consultas técnico-comerciales con RAG y citas verificables, y evaluación preliminar de integraciones de hardware con reglas determinísticas y aprobación humana.

> Trabajo de fin de ciclo — UTN FRBA, Inteligencia Artificial para Programadores, Entrega 2 (Nivel 2: Co-Work).
> Desde el 8/12/2026, el corpus consultable contiene solo documentación pública oficial de Unitree y de fabricantes de componentes. El repositorio no contiene información confidencial de Cygnus Electronics.

Al 9/12/2026, el corpus reúne **49 fuentes oficiales y 787 fragmentos**. En la [evaluación RAG vigente](docs/evaluacion-rag/resumen.md), la búsqueda híbrida recuperó el fragmento esperado en **25/26 consultas entre los 10 primeros resultados** (hit@1 0,58), igual que solo vector (hit@1 0,85). Solo texto obtuvo 21/26. Como antecedente, la híbrida obtuvo 30/30 el 6/12/2026 con el corpus anterior.

Al mismo corte se registraron **357 tests offline y 17 de integración**.

| Recurso | Enlace |
|---|---|
| Aplicación en vivo | https://atciu-cygnus.streamlit.app (requiere usuario; las contraseñas demo están en el PDF y en el archivo de acceso entregados en el campus) |
| Repositorio | https://github.com/mtrillo4991/atciu |
| Arquitectura y UML | [docs/arquitectura/](docs/arquitectura/) |
| Revisión de seguridad (OWASP) | [docs/seguridad/revision-pre-deploy.md](docs/seguridad/revision-pre-deploy.md) |
| Trazas / logs | [docs/evidencia/logs/](docs/evidencia/logs/) · capturas en [docs/evidencia/capturas/](docs/evidencia/capturas/) |
| Manual de usuario | [docs/manual/MANUAL_USUARIO.md](docs/manual/MANUAL_USUARIO.md) |
| Proceso de co-work con IA | [docs/cowork/PROCESO_COWORK.md](docs/cowork/PROCESO_COWORK.md) · [registro cronológico](docs/cowork/REGISTRO.md) |
| Documentación API | No aplica: monolito Streamlit sin API REST pública (ver [ADR 0001](docs/adr/0001-monolito-streamlit.md)) |

## Principio de diseño

La IA interpreta, busca y redacta. Los cálculos de compatibilidad, los permisos y las aprobaciones son código determinístico o decisión humana. Ningún texto generado autoriza una conexión de hardware.

## Estructura

```
streamlit_app.py  Entrada de la app, chat, login y revisión de informes
backend/app/      Grafo LangGraph, reglas eléctricas, RAG, seguridad, DB y observabilidad
backend/tests/    Pruebas offline y pruebas de integración con DB en un directorio aparte
scripts/          Migraciones, ingesta, gestión de usuarios y benchmark de IA local
data/seed/docs/   Guías sintéticas retiradas el 8/12/2026 (seed 009), se conservan por trazabilidad
docs/             Plan, arquitectura, ADR, evidencia, UX, seguridad e IA local
.github/workflows/  CI con pruebas offline y detección de secretos
```

`frontend/`, `backend/app/api/` y `backend/app/tools/` son directorios reservados. El MVP usa Streamlit. FastAPI, Next.js y LangSmith quedan fuera del stack desplegado. Ollama se usa en el benchmark de IA local. El control de presupuesto corre dentro de `guard_input`. El cronograma original y el estado al 3/12 están en el [plan](docs/PLAN.md).

## Para el corrector

1. Abrí la aplicación en vivo. Si Streamlit Cloud muestra una pantalla de hibernación, pulsá el botón para despertar la app («Yes, get this app back up!» si aparece en inglés) y esperá hasta que se muestre el login.
2. Ingresá con las credenciales demo que figuran en la Hoja 1 del PDF y en `ATCIU_Acceso_Corrector.txt`, entregados en el campus (no se publican en este repositorio público). Cinco intentos fallidos en una ventana de 15 minutos bloquean el acceso para ese usuario hasta que salgan suficientes fallos de la ventana. Recargar o abrir otra pestaña conserva el conteo.
3. Probá estas consultas y compará el resultado.

| Consulta | Resultado esperado |
|---|---|
| ¿Qué robots hay? ¿Me das un resumen de cada uno? | Panorama en lenguaje llano: robots de cuatro patas, humanoides, brazos y manos, con un dato por familia y sus citas. |
| ¿Cuál es la autonomía y la capacidad de la batería del Unitree G1? | Aproximadamente 2 horas y 9.000 mAh, con citas que podés abrir en **Fuentes citadas**. |
| ¿Cuánto cuesta el Go2 X? | Respuesta fija que indica que los precios quedan fuera del alcance y deriva al responsable comercial. |

Para reportar un problema, copiá el identificador que aparece al pie de la respuesta o en el mensaje de error y enviáselo al responsable de la entrega junto con la consulta y la hora aproximada. Los errores incluyen el `request_id` con prefijo `CON-`. Los informes de integración muestran el ID de tarea con prefijo `INT-`.

## Configuración local

```bash
cp .env.example .env   # completar claves; .env nunca se commitea
```
