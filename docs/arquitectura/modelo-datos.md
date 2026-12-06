# Modelo de datos vigente — esquema `atciu`

Fuente: `backend/app/db/migrations/001_esquema_inicial.sql` + `004_grupos_alimentacion_sin_precios.sql` (las migraciones 002 y 003 no existen; la numeración es global con los seeds, ver `scripts/db_aplicar.py`). Las tablas `catalogo_items` y `catalogo_costos` de la 001 fueron eliminadas por la 004 y no aparecen.

## 1. Diagrama entidad-relación

```mermaid
erDiagram
    usuarios {
        bigint id PK
        text username UK
        text nombre
        rol_usuario rol "comercial | ingenieria | admin"
        text password_hash "scrypt"
        boolean activo
        timestamptz creado_en
    }
    robot_modelos {
        bigint id PK
        text familia "Go2 | B2 | G1"
        text nombre UK
    }
    robot_variantes {
        bigint id PK
        bigint modelo_id FK
        text codigo UK "GO2-X, B2, G1-EDU..."
        text nombre "UK con modelo_id"
        text revision
    }
    documentos {
        bigint id PK
        text fuente_id UK "F01.., G01.., M01.., S01.."
        text titulo
        text url
        text tipo
        origen_dato origen "publico | sintetico"
        nivel_acceso nivel_acceso
        boolean es_secundaria
        text licencia
        timestamptz creado_en
    }
    documento_versiones {
        bigint id PK
        bigint documento_id FK
        text etiqueta
        text sha256 "UK con documento_id"
        boolean aprobado
        bigint aprobado_por FK
        timestamptz aprobado_en
        boolean vigente "vigente implica aprobado"
        timestamptz creado_en
    }
    documento_chunks {
        bigint id PK
        bigint version_id FK "on delete cascade"
        int orden "UK con version_id"
        text seccion
        text contenido
        nivel_acceso nivel_acceso "denormalizado"
        text_array variantes "denormalizado"
        vector_1536 embedding "HNSW cosine"
        tsvector tsv "generated, GIN"
    }
    grupos_alimentacion {
        bigint id PK
        bigint variante_id FK
        text nombre "UK con variante_id"
        numeric tension_v
        numeric corriente_total_a "limite del grupo"
        text compartido_con
        text proteccion "no es corriente disponible"
        text fuente_id FK
        origen_dato origen
    }
    interfaces {
        bigint id PK
        bigint variante_id FK
        bigint grupo_id FK "agregado en 004"
        text nombre "UK con variante_id"
        text tipo
        numeric tension_nominal_v
        numeric tension_min_v
        numeric tension_max_v
        numeric corriente_max_a "NULL si no hay evidencia"
        numeric corriente_pico_a
        text conector
        text pinout
        text fuente_id FK
        origen_dato origen
        nivel_acceso nivel_acceso "default interno_tecnico"
        text notas
    }
    componentes {
        bigint id PK
        text fabricante "UK con part_number"
        text part_number
        text descripcion
        numeric tension_alim_min_v
        numeric tension_alim_max_v
        numeric corriente_tip_a
        numeric corriente_max_a
        numeric logica_vih_min_v
        numeric logica_vil_max_v
        text revision_doc
        text fuente_id FK
        origen_dato origen
    }
    tareas {
        text id PK "CON o INT, fecha y 32 hex"
        text tipo "consulta | integracion"
        estado_tarea estado
        bigint solicitante_id FK
        jsonb entrada
        jsonb resultado
        int version_informe
        timestamptz creado_en
        timestamptz actualizado_en
    }
    chequeos_compatibilidad {
        bigint id PK
        text tarea_id FK
        bigint interface_id FK
        bigint componente_id FK
        text regla
        jsonb parametros
        resultado_compat resultado
        text_array faltantes
        timestamptz creado_en
    }
    aprobaciones {
        bigint id PK
        text tarea_id FK "UK con version_informe"
        bigint revisor_id FK
        text decision "approve | reject"
        int version_informe
        text comentario
        text idempotency_key UK
        timestamptz creado_en
    }
    eventos_auditoria {
        bigint id PK
        bigint actor_id FK "nullable"
        text accion
        text entidad
        text entidad_id "referencia logica, sin FK"
        jsonb detalle
        timestamptz creado_en
    }
    uso_llm {
        bigint id PK
        text request_id "sin FK, CON o ingesta"
        bigint usuario_id FK "nullable"
        text nodo
        text modelo
        int tokens_in
        int tokens_out
        numeric costo_usd
        int duracion_ms
        timestamptz creado_en
    }

    robot_modelos ||--o{ robot_variantes : "tiene"
    robot_variantes ||--o{ interfaces : "expone"
    robot_variantes ||--o{ grupos_alimentacion : "tiene"
    grupos_alimentacion |o--o{ interfaces : "agrupa (limite compartido)"
    documentos ||--o{ documento_versiones : "versiona"
    documento_versiones ||--o{ documento_chunks : "se fragmenta en"
    usuarios |o--o{ documento_versiones : "aprueba"
    documentos |o--o{ interfaces : "fuente_id"
    documentos |o--o{ componentes : "fuente_id"
    documentos |o--o{ grupos_alimentacion : "fuente_id"
    usuarios ||--o{ tareas : "solicita"
    tareas ||--o{ chequeos_compatibilidad : "registra"
    interfaces |o--o{ chequeos_compatibilidad : "evaluada en"
    componentes |o--o{ chequeos_compatibilidad : "evaluado en"
    tareas ||--o{ aprobaciones : "recibe"
    usuarios ||--o{ aprobaciones : "decide"
    usuarios |o--o{ eventos_auditoria : "actua"
    usuarios |o--o{ uso_llm : "consume"
```

Tipos enumerados: `nivel_acceso` (`publico`, `interno_comercial`, `interno_tecnico`, `restringido`), `origen_dato` (`publico`, `sintetico`), `rol_usuario` (`comercial`, `ingenieria`, `admin`), `estado_tarea` (`pending`, `processing`, `completed`, `data_insufficient`, `needs_evidence`, `pending_review`, `approved`, `rejected`, `failed`), `resultado_compat` (`compatible`, `incompatible`, `data_insufficient`).

Fuera del esquema `atciu`: `atciu_meta.aplicados(archivo PK, sha256, aplicado_en)`, control de migraciones de `db_aplicar.py`.

## 2. Restricciones de integridad relevantes

| Restricción | Definición en SQL | Qué garantiza |
|---|---|---|
| Versión vigente única | `create unique index uq_version_vigente on documento_versiones(documento_id) where vigente` | A lo sumo una versión publicada por documento |
| Vigente ⇒ aprobado | `check (not vigente or aprobado)` en `documento_versiones` | Nada se publica sin aprobación (la ingesta además exige rol ingeniería en código) |
| Versión por contenido | `unique (documento_id, sha256)` | La misma captura no se carga dos veces |
| Orden de fragmentos | `unique (version_id, orden)`; `on delete cascade` desde la versión | Fragmentos ordenados y sin huérfanos |
| Idempotencia de aprobaciones | `idempotency_key text not null unique` | Una segunda decisión con la misma clave no duplica |
| Una decisión por informe | `unique (tarea_id, version_informe)` en `aprobaciones` | No se aprueba dos veces la misma versión de un informe |
| Decisión acotada | `check (decision in ('approve','reject'))` | El estado aprobado no se infiere de texto libre |
| Sin equivalencias entre variantes | `robot_variantes.codigo unique`, `unique (modelo_id, nombre)` | Cada variante es una fila distinta |
| Número de parte exacto | `unique (fabricante, part_number)` en `componentes` | No se sustituye por nombre genérico |
| Interfaz única por variante | `unique (variante_id, nombre)` en `interfaces` y en `grupos_alimentacion` | Sin duplicados de puertos/grupos |
| Trazabilidad de cada valor | `fuente_id references documentos(fuente_id)` en `interfaces`, `componentes`, `grupos_alimentacion` | Todo dato eléctrico apunta a su evidencia; sin evidencia ⇒ `NULL` |
| Usuario único | `usuarios.username unique`; `password_hash not null` | Login inequívoco, sin texto plano |
| Filtrado de acceso en SQL | `documento_chunks.nivel_acceso not null` (denormalizado) + filtro `v.vigente` en `rag/busqueda.py` | El RBAC se aplica en la misma consulta de similitud |

Índices: `ix_chunks_embedding` (HNSW, `vector_cosine_ops`), `ix_chunks_tsv` (GIN), `ix_uso_llm_usuario_fecha (usuario_id, creado_en)` para la cuota y el presupuesto de `guard.py`.

### Uso actual de las tablas por el código

| Tabla | Escribe | Lee |
|---|---|---|
| `usuarios` | `scripts/crear_usuarios.py` | `security/autenticacion.py` (login y revalidación de sesión), `ingesta_cargar.py` |
| `documentos`, `robot_*`, `interfaces`, `grupos_alimentacion`, `componentes` | seeds SQL | `ingesta_cargar.py`, `busqueda.py` (documentos) |
| `documento_versiones`, `documento_chunks` | `ingesta_cargar.py` | `busqueda.py` |
| `tareas` | `finalizar` persiste la consulta o el informe pendiente; `aprobacion.decidir` actualiza su estado | `aprobacion.pendientes`, `decidir`, `estados_propios`, `observability/panel.py` |
| `chequeos_compatibilidad` | `finalizar` registra reglas, parámetros con fuente, resultado y faltantes | `aprobacion.pendientes` |
| `aprobaciones` | `aprobacion.decidir` guarda una decisión de ingeniería por versión de informe | `aprobacion.decidir` verifica idempotencia |
| `uso_llm` | `atciu.validar_cuota` reserva cupo. `registrar_uso` e `ingesta_cargar.py` registran consumo | `atciu.validar_cuota` cuenta solicitudes y suma el gasto diario. `observability/panel.py` agrega costos y métricas de consumo |
| `eventos_auditoria` | Autenticación, `finalizar`, `aprobacion.decidir`, ingesta y seeds | `autenticar` cuenta fallos de login de los últimos 15 minutos |

Los IDs nuevos son `CON-AAAAMMDD-<32 hex>` e `INT-AAAAMMDD-<32 hex>`, con sufijos aleatorios de 128 bits. Para un informe de integración, `tareas.resultado.request_id` enlaza el ID `INT` con el ID `CON` usado en consumo y logs. `decidir` bloquea la tarea, comprueba versión y solicitante, y confirma la aprobación, el estado `approved` o `rejected` y el evento `revisar_integracion` en la misma transacción.

Los intentos de login se serializan por nombre de usuario y quedan en auditoría aunque se cierre el navegador.

### Función de cuota

La migración `007_validar_cuota.sql` define `atciu.validar_cuota(p_usuario_id, p_request_id, p_por_minuto, p_presupuesto)`, que devuelve `permitido` y `motivo`. `security/guard.py` ejecuta un solo `SELECT` en autocommit. La función toma un advisory lock transaccional por usuario, inserta en `uso_llm` una fila `reserva` con costo cero, cuenta los `request_id` distintos del último minuto y suma el gasto desde el inicio del día de la base.

Si el conteo supera el límite devuelve `rate_limit`. Si alcanza el presupuesto diario devuelve `presupuesto`. En ambos casos revierte la reserva dentro de una subtransacción y mantiene el lock hasta el fin de la transacción implícita. Si admite la consulta, la reserva queda confirmada al terminar la sentencia.

## Diferencias con la Entrega 1

| Entrega 1 (entidades mínimas) | Esquema vigente |
|---|---|
| Nombres en inglés (`robot_models`, `documents`, `approvals`, `audit_events`…) | Nombres en español, mismas responsabilidades |
| `interfaces / pins` | `interfaces` con `pinout` en texto; no hay tabla de pines |
| Límite de corriente por interfaz | Nueva tabla `grupos_alimentacion` (004): el límite del B2 es por grupo compartido según M01; `interfaces.corriente_max_a` queda `NULL` salvo USB (1,5 A/puerto) |
| `tender_requirements` (pliegos) | No existe (UC-03 fuera del MVP) |
| Catálogo comercial (en la 001) | Eliminado por la 004: ATCIU no maneja precios, stock ni márgenes; sin ADR propio (decisión registrada en `docs/PLAN.md` §0) |
| `approvals / audit_events` con hash | `aprobaciones` sin hash del informe (usa `version_informe` + `idempotency_key`); `eventos_auditoria` sin hash |
| `document_chunks` con página | `seccion` (página "p. N" para PDF o encabezado) |
| Originales en repositorio versionado | Solo `sha256` en `documento_versiones`; los archivos quedan en `data/raw/` local |
| Consumo y costos | Tabla nueva `uso_llm` (no estaba entre las entidades mínimas) |

---
Fuente: generado a partir del código en el commit 6d249a5
