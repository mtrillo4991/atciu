# Flujo de trabajo de co-work

Ciclo seguido en cada tarea. Lo usa [PROCESO_COWORK.md](PROCESO_COWORK.md).

```mermaid
flowchart LR
    M["Martín<br/>define el alcance y decide"] -->|pedido| C["Claude Code<br/>analiza y planifica"]
    C -->|plan| M
    M -->|aprueba o corrige| C
    C -->|tarea acotada + reglas| X["Codex<br/>implementa en su rama"]
    X -->|código + tests offline| C
    C --> P{"¿Funciona con el LLM<br/>y la base reales?"}
    P -->|no, máximo 2 rondas| X
    P -->|sí| G["merge a main<br/>+ CI con tests y gitleaks"]
    G --> R["fila en REGISTRO.md"]
    G -->|despliegue automático| S["App en producción"]
    S -->|uso real y conocimiento del dominio| M
```
