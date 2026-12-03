# ATCIU — Asistente técnico-comercial y de integración Unitree

Plataforma interna (caso académico) para el Área de Robótica de Cygnus Electronics: consultas técnico-comerciales con RAG y citas verificables, y evaluación preliminar de integraciones de hardware con reglas determinísticas y aprobación humana.

> Trabajo de fin de ciclo — UTN FRBA, Inteligencia Artificial para Programadores, Entrega 2 (Nivel 2: Co-Work).
> Este repositorio usa **solo documentación pública y datos sintéticos (mocks)**: no contiene información confidencial de Cygnus Electronics.

| Recurso | Enlace |
|---|---|
| Aplicación en vivo | https://atciu-cygnus.streamlit.app (requiere usuario; credenciales de prueba en la entrega) |
| Repositorio | https://github.com/mtrillo4991/atciu |
| Arquitectura y UML | [docs/arquitectura/](docs/arquitectura/) |
| Revisión de seguridad (OWASP) | [docs/seguridad/revision-pre-deploy.md](docs/seguridad/revision-pre-deploy.md) |
| Trazas / logs | [docs/evidencia/logs/](docs/evidencia/logs/) · capturas en [docs/evidencia/capturas/](docs/evidencia/capturas/) |
| Documentación API | No aplica: monolito Streamlit sin API REST pública (ver [ADR 0001](docs/adr/0001-monolito-streamlit.md)) |

## Principio de diseño

La IA interpreta, busca y redacta. Los cálculos de compatibilidad, los permisos y las aprobaciones son código determinístico o decisión humana. Ningún texto generado autoriza una conexión de hardware.

## Estructura

```
backend/app/   FastAPI + LangGraph (api, graph, rules, rag, tools, security, db, observability)
backend/tests/ tests (LLM simulado, sin gastar tokens)
frontend/      interfaz web
data/seed/     catálogo sintético y documentos públicos
docs/          plan, arquitectura, ADRs, registro de co-work, evidencia, UX, seguridad, IA local
```

Ver [docs/PLAN.md](docs/PLAN.md).

## Configuración local

```bash
cp .env.example .env   # completar claves; .env nunca se commitea
```
