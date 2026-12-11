# ADR 0002 — GraphRAG: considerado y pospuesto; se usa el grafo relacional existente

- Estado: aceptada (2/12/2026)
- Decisor: Martín Trillo, con análisis asistido por Claude Code

## Contexto
Se evaluó incorporar GraphRAG: un LLM extrae entidades y relaciones de los documentos, arma un grafo de conocimiento con resúmenes por comunidad y lo combina con la búsqueda vectorial (pgvector).

## Decisión
No implementar GraphRAG en el MVP. Las relaciones críticas (variante → interfaz → componente) ya están modeladas en tablas relacionales, cada valor con su fuente y cargado con revisión. La búsqueda sigue siendo híbrida (pgvector + texto completo, RRF).

## Motivos
1. **Confiabilidad.** Un grafo extraído por un LLM puede contener relaciones inventadas o mal interpretadas. Durante la ingesta, un agente ya interpretó "Surge current protection: 20A" como corriente disponible (ver registro de co-work). La Entrega 1 prohíbe que la compatibilidad dependa de inferencias del LLM.
2. **Tamaño del corpus.** Al decidir eran unos 200 fragmentos; tras sumar los SDK, el 6/12/2026 se registraron 648 fragmentos (429 vigentes, 29 documentos, ≈ 12 MB). Al 9/12/2026, el corpus consultable reúne 787 fragmentos de 49 fuentes oficiales. Sigue siendo un corpus chico con preguntas puntuales. GraphRAG rinde en corpus grandes y con preguntas globales.
3. **Infraestructura.** Apache AGE (grafos con Cypher en Postgres) no está disponible en Supabase. Usar Neo4j agregaría otro servicio, otros secretos y otro punto de falla.
4. **Plazo.** La entrega es el 7/12. El tiempo se prioriza para el despliegue y la evaluación de integración.

## Alternativas
| Alternativa | Resultado |
|---|---|
| GraphRAG completo (extracción por LLM + comunidades) | Pospuesto: costo de indexación, riesgo de relaciones alucinadas, plazo |
| Grafo en Neo4j + pgvector | Descartado: servicio adicional sin necesidad medida |
| **Enlace de entidades liviano** (`chunk_entidades`: vincular fragmentos con variantes, interfaces y componentes que ya existen en la base, sin que el LLM cree relaciones) | **Mejora opcional** si sobra tiempo. Une datos exactos con su evidencia textual |

## Consecuencias
- (+) Las relaciones usadas para compatibilidad son exactas, auditables y con fuente.
- (−) Las preguntas globales ("¿qué tienen en común todos los manuales?") se responden peor que con GraphRAG.
- Reconsiderar si el corpus crece a miles de documentos o aparecen consultas globales frecuentes.
