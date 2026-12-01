# ADR 0001 — Monolito modular con Streamlit en lugar de FastAPI + frontend separado

- Estado: aceptada (1/12/2026)
- Relación con la Entrega 1: modifica la arquitectura (FastAPI + worker + frontend separado).

## Contexto
La Entrega 2 exige una aplicación en producción en una semana, con 1–2 h de trabajo diario. Dos servicios desplegados (API + frontend) duplican la configuración, los secretos, la autenticación entre servicios y los puntos de falla.

## Decisión
Una sola aplicación Streamlit que importa el paquete `backend/app` (LangGraph, RAG, reglas, seguridad). La lógica queda separada de la interfaz por módulos, de modo que un FastAPI pueda envolverla más adelante sin reescribirla.

## Alternativas
- FastAPI + Next.js: mejor control de UX y API pública documentada (Swagger); descartada por plazo.
- FastAPI + Streamlit como cliente HTTP: dos despliegues; descartada por plazo.

## Consecuencias
- (+) Un despliegue, un conjunto de secretos, menos latencia interna.
- (−) No hay API REST pública ni Swagger; las tareas largas corren dentro de la sesión de Streamlit.
- (−) Cancelar una consulta en curso es limitado (heurística 3 de Nielsen: parcial).
- Los contratos de la Entrega 1 (`/api/v1/...`) se conservan como funciones Python con los mismos esquemas Pydantic.
