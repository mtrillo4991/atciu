# UML de secuencia — login, consulta y revisión de integración

## 1. Autenticación y revalidación

```mermaid
sequenceDiagram
    actor U as Usuario
    participant ST as Streamlit
    participant A as security/autenticacion.py
    participant PG as PostgreSQL (db/conexion.py)

    U->>ST: envía usuario y contraseña
    ST->>A: autenticar(username, clave)
    A->>PG: advisory lock por nombre y conteo de fallos en 15 min
    alt 5 o más fallos
        A-->>ST: credenciales rechazadas
    else intentos disponibles
        A->>PG: busca cuenta activa
        A->>A: verifica scrypt (hash señuelo si no hay cuenta)
        A->>PG: registra login_ok o login_fallido
        A-->>ST: usuario sin hash o rechazo
    end
    alt login válido
        ST->>ST: guarda usuario e historial vacío en session_state y hace rerun
    else rechazo
        ST-->>U: mensaje genérico después de 1 s
    end
    Note over ST,PG: Cada render de app() y el guard del grafo revalidan la sesión
    ST->>A: validar_sesion(usuario)
    A->>PG: verifica cuenta activa y rol actual
    alt cuenta desactivada o rol distinto
        A-->>ST: SesionRevocada
        ST->>ST: limpia la sesión y vuelve al login con aviso
    end
```

El pool de `db/conexion.py` presta una conexión por operación. El contexto confirma o revierte la transacción y devuelve la conexión al pool. Para la cuota, el guard pide una conexión en autocommit y PostgreSQL cierra la transacción implícita al terminar la sentencia.

## 2. Consulta e informe de integración

```mermaid
sequenceDiagram
    actor U as Solicitante
    participant ST as Streamlit
    participant LG as LangGraph
    participant OL as Ollama (opcional para A1)
    participant OA as OpenAI
    participant PG as PostgreSQL

    U->>ST: envía consulta
    ST->>ST: valida localmente la longitud
    ST->>LG: stream de actualizaciones con request_id CON
    LG->>LG: guard_input revalida sesión y valida texto
    opt texto válido
        LG->>PG: atciu.validar_cuota() en autocommit: lock por usuario, reserva, conteo y decisión
        alt supera cuota o presupuesto
            PG-->>LG: la función revierte la reserva (subtransacción) y devuelve el motivo
        else cupo disponible
            PG-->>LG: permitido, reserva confirmada
        end
    end
    alt guard rechaza
        LG->>LG: failed
    else guard admite
        opt Ollama configurado
            LG->>OL: clasificar (A1) con esquema Pydantic
        end
        opt OpenAI por defecto o respaldo ante fallo de Ollama
            LG->>OA: clasificar (A1)
        end
        opt Ollama configurado y señal explícita de precio o stock
            LG->>LG: fuerza intención precio si la clasificación indicó otra
        end
        alt precio o fuera de alcance
            LG->>LG: respuesta_fija
        else consulta con recuperación
            LG->>LG: arma texto_busqueda y consulta la caché LRU
            opt embedding ausente o vencido
                LG->>OA: solicita embedding de consulta
            end
            LG->>PG: búsqueda por texto y, si hay embedding, por vector, con filtros SQL
            LG->>LG: fusión RRF y selección de hasta 10 fragmentos
            alt integración
                opt hay evidencias
                    LG->>OA: extraer_parametros (A4), hasta seis fragmentos
                end
                LG->>PG: resolver_robot consulta interfaces, grupos y componentes
                LG->>LG: compat_engine calcula chequeos y faltantes
            else consulta general
                opt hay evidencias
                    LG->>OA: evaluar_evidencia (A2)
                end
            end
            alt consulta general sin evidencia relevante
                LG->>LG: sin_evidencia
            else integración o consulta general con evidencia
                LG->>OA: redactar (A5) con los fragmentos seleccionados
                LG->>LG: verifica citas y afirmaciones de aptitud
                opt primer intento rechazado
                    LG->>OA: redactar con el error del verificador
                    LG->>LG: vuelve a verificar y usa respuesta fija si falla
                end
            end
        end
    end
    LG->>PG: finalizar persiste tarea y auditoría, integración agrega chequeos y queda pending_review
    LG-->>ST: actualizaciones por nodo
    ST->>ST: guarda resultado en historial y ejecuta rerun
    ST-->>U: respuesta con markdown_seguro, citas numeradas, fuentes y metadatos
```

El consumo se registra por llamada, antes de `finalizar`. Si OpenAI informa uso pero no devuelve una salida estructurada, el grafo registra el consumo y propaga `SalidaInvalida`. Una salida inválida de Ollama con uso informado se registra antes de recurrir a OpenAI. Un acierto de caché reutiliza el embedding sin registrar consumo adicional. Ante una excepción del proveedor o de la base, `procesar()` guarda un error con el `request_id` en el historial. `st.error` lo muestra al volver a renderizar. Una consulta que falla antes de finalizar puede conservar su reserva y consumo previo en `uso_llm`.

Cada consulta tiene un ID `CON-AAAAMMDD-<32 hex>`. La integración usa además un ID de tarea `INT-AAAAMMDD-<32 hex>`. Los sufijos tienen 128 bits aleatorios. El historial sirve para mostrar el chat. No hay caché de respuestas ni memoria conversacional en el grafo.

## 3. Revisión humana de un informe persistido

```mermaid
sequenceDiagram
    actor I as Ingeniería
    participant ST as Streamlit
    participant R as graph/aprobacion.py
    participant PG as PostgreSQL

    I->>ST: abre Revisiones pendientes
    ST->>R: pendientes(revisor)
    R->>PG: revalida sesión y consulta tareas pendientes con chequeos
    R-->>ST: informes y versión
    I->>ST: aprueba o rechaza con comentario
    ST->>R: decidir(tarea_id, revisor, decisión, comentario, clave, versión)
    R->>PG: revalida sesión, comprueba rol y bloquea la tarea
    R->>R: valida solicitante distinto, versión, estado e idempotencia
    R->>PG: inserta aprobación, actualiza estado y registra auditoría en una transacción
    R-->>ST: approved o rejected
    Note over ST,PG: La siguiente consulta de estados propios actualiza el historial del solicitante
```

La revisión corre fuera del grafo. Una repetición idéntica con la misma clave devuelve la decisión registrada. La aprobación corresponde al informe y su versión.

---
Fuente: generado a partir del código en el commit 6d249a5
