# CLAUDE.md — ATCIU

- Idioma: español en código comentado, docs y commits.
- Especificación de referencia: `../Entrega1_Martin_Trillo.pdf`. Consigna: `../Entrega_2_N2.docx`. Plan: `docs/PLAN.md`.
- Invariante central: el LLM nunca decide compatibilidad, permisos ni aprobaciones; eso es código (`backend/app/rules`, `security`) o decisión humana (`human_review`).
- Solo datos públicos o sintéticos. Nada confidencial de Cygnus en el repo.
- Secretos solo en `.env` (nunca commitear). Plantilla en `.env.example`.

## Commits
- Commits pequeños y frecuentes: el historial es evidencia evaluada (un solo commit desaprueba).
- Formato: `tipo(área): descripción` — tipos: feat, fix, docs, test, chore, refactor, sec.
- Cada cambio relevante asistido por IA → una fila en `docs/cowork/REGISTRO.md`.
- No reescribir historial publicado ni falsear fechas.

## Agentes de apoyo (.claude/agents)
git-cowork · arquitecto · investigador-fuentes · evidencia-produccion · auditor-ux · auditor-seguridad · ia-local · revisor-entrega
