-- 001 — Esquema inicial de ATCIU
-- Basado en las entidades de la Entrega 1 (sección 02), recortado al MVP.
-- Se usa el esquema "atciu" (no "public") para que la API REST automática
-- de Supabase (PostgREST) no exponga las tablas.

create schema if not exists atciu;
create extension if not exists vector;

set search_path to atciu, public;

-- ---------------------------------------------------------------- tipos
-- Niveles de acceso de la información. El mapeo rol → niveles vive en código
-- (backend/app/security/rbac.py), nunca en instrucciones al LLM.
create type nivel_acceso as enum ('publico', 'interno_comercial', 'interno_tecnico', 'restringido');
create type origen_dato  as enum ('publico', 'sintetico');
create type rol_usuario  as enum ('comercial', 'ingenieria', 'admin');
create type estado_tarea as enum (
    'pending', 'processing', 'completed', 'data_insufficient',
    'needs_evidence', 'pending_review', 'approved', 'rejected', 'failed'
);
create type resultado_compat as enum ('compatible', 'incompatible', 'data_insufficient');

-- ---------------------------------------------------------------- usuarios
create table usuarios (
    id            bigint generated always as identity primary key,
    username      text not null unique,
    nombre        text not null,
    rol           rol_usuario not null,
    password_hash text not null,           -- scrypt, nunca texto plano
    activo        boolean not null default true,
    creado_en     timestamptz not null default now()
);

-- ---------------------------------------------------------------- catálogo técnico
create table robot_modelos (
    id      bigint generated always as identity primary key,
    familia text not null,                 -- Go2, B2, G1
    nombre  text not null unique
);

create table robot_variantes (
    id        bigint generated always as identity primary key,
    modelo_id bigint not null references robot_modelos(id),
    codigo    text not null unique,         -- GO2-X, B2 ...
    nombre    text not null,
    revision  text,
    -- Regla de la Entrega 1: no se infiere equivalencia entre variantes.
    unique (modelo_id, nombre)
);

-- ---------------------------------------------------------------- documentos
create table documentos (
    id            bigint generated always as identity primary key,
    fuente_id     text not null unique,     -- F01..F11 (inventario) o S01.. (sintéticos)
    titulo        text not null,
    url           text,
    tipo          text not null,            -- pagina_web | pdf | readme | interno
    origen        origen_dato not null,
    nivel_acceso  nivel_acceso not null default 'publico',
    es_secundaria boolean not null default false,   -- p. ej. integradores (Weston Robot)
    licencia      text,
    creado_en     timestamptz not null default now()
);

create table documento_versiones (
    id             bigint generated always as identity primary key,
    documento_id   bigint not null references documentos(id),
    etiqueta       text not null,           -- revisión del fabricante o fecha de captura
    sha256         text not null,
    aprobado       boolean not null default false,
    aprobado_por   bigint references usuarios(id),
    aprobado_en    timestamptz,
    vigente        boolean not null default false,
    creado_en      timestamptz not null default now(),
    unique (documento_id, sha256),
    -- Solo se publica (vigente) lo que fue aprobado.
    check (not vigente or aprobado)
);
-- Una sola versión vigente por documento.
create unique index uq_version_vigente on documento_versiones(documento_id) where vigente;

create table documento_chunks (
    id           bigint generated always as identity primary key,
    version_id   bigint not null references documento_versiones(id) on delete cascade,
    orden        int not null,
    seccion      text,                      -- página o encabezado
    contenido    text not null,
    -- Denormalizados para filtrar en la misma consulta de similitud:
    nivel_acceso nivel_acceso not null,
    variantes    text[] not null default '{}',   -- códigos de variante mencionados
    embedding    vector(1536),              -- text-embedding-3-small
    tsv          tsvector generated always as (to_tsvector('simple', contenido)) stored,
    unique (version_id, orden)
);
create index ix_chunks_tsv on documento_chunks using gin (tsv);
create index ix_chunks_embedding on documento_chunks using hnsw (embedding vector_cosine_ops);

-- ---------------------------------------------------------------- interfaces y componentes
-- Cada valor eléctrico referencia su evidencia; si no hay evidencia es NULL
-- y el motor de compatibilidad devuelve data_insufficient.
create table interfaces (
    id              bigint generated always as identity primary key,
    variante_id     bigint not null references robot_variantes(id),
    nombre          text not null,          -- "Salida 24 V + RS485"
    tipo            text not null,          -- alimentacion | datos | mixta
    tension_nominal_v numeric,
    tension_min_v   numeric,
    tension_max_v   numeric,
    corriente_max_a numeric,
    corriente_pico_a numeric,
    conector        text,
    pinout          text,
    fuente_id       text references documentos(fuente_id),
    origen          origen_dato not null,
    nivel_acceso    nivel_acceso not null default 'interno_tecnico',
    notas           text,
    unique (variante_id, nombre)
);

create table componentes (
    id                bigint generated always as identity primary key,
    fabricante        text not null,
    part_number       text not null,
    descripcion       text not null,
    tension_alim_min_v numeric,
    tension_alim_max_v numeric,
    corriente_tip_a   numeric,
    corriente_max_a   numeric,
    logica_vih_min_v  numeric,
    logica_vil_max_v  numeric,
    revision_doc      text,
    fuente_id         text references documentos(fuente_id),
    origen            origen_dato not null,
    -- Número de parte y revisión no se sustituyen por nombre genérico.
    unique (fabricante, part_number)
);

-- ---------------------------------------------------------------- catálogo comercial (sintético)
create table catalogo_items (
    id                     bigint generated always as identity primary key,
    variante_id            bigint not null unique references robot_variantes(id),
    sku                    text not null unique,
    precio_lista_usd       numeric not null,
    stock_unidades         int not null,
    plazo_entrega_semanas  int not null,
    garantia_meses         int not null,
    notas_venta            text,
    origen                 origen_dato not null default 'sintetico'
);

-- Datos restringidos: separados en otra tabla para que ningún rol del MVP los lea.
create table catalogo_costos (
    item_id         bigint primary key references catalogo_items(id),
    costo_compra_usd numeric not null,
    margen_pct      numeric not null,
    origen          origen_dato not null default 'sintetico'
);

-- ---------------------------------------------------------------- tareas, compatibilidad y aprobaciones
create table tareas (
    id            text primary key,         -- INT-0001, CON-0001
    tipo          text not null,            -- consulta | integracion
    estado        estado_tarea not null default 'pending',
    solicitante_id bigint not null references usuarios(id),
    entrada       jsonb not null,
    resultado     jsonb,
    version_informe int not null default 1,
    creado_en     timestamptz not null default now(),
    actualizado_en timestamptz not null default now()
);

create table chequeos_compatibilidad (
    id           bigint generated always as identity primary key,
    tarea_id     text not null references tareas(id),
    interface_id bigint references interfaces(id),
    componente_id bigint references componentes(id),
    regla        text not null,             -- p. ej. "tension_en_rango"
    parametros   jsonb not null,            -- valores, unidades y fuente de cada uno
    resultado    resultado_compat not null,
    faltantes    text[] not null default '{}',
    creado_en    timestamptz not null default now()
);

create table aprobaciones (
    id              bigint generated always as identity primary key,
    tarea_id        text not null references tareas(id),
    revisor_id      bigint not null references usuarios(id),
    decision        text not null check (decision in ('approve', 'reject')),
    version_informe int not null,
    comentario      text,
    idempotency_key text not null unique,   -- una segunda decisión con la misma clave no duplica
    creado_en       timestamptz not null default now(),
    unique (tarea_id, version_informe)      -- una sola decisión por versión de informe
);

-- ---------------------------------------------------------------- auditoría y consumo
create table eventos_auditoria (
    id        bigint generated always as identity primary key,
    actor_id  bigint references usuarios(id),
    accion    text not null,
    entidad   text,
    entidad_id text,
    detalle   jsonb,
    creado_en timestamptz not null default now()
);

create table uso_llm (
    id           bigint generated always as identity primary key,
    request_id   text not null,
    usuario_id   bigint references usuarios(id),
    nodo         text not null,             -- classify_intent, draft_answer ...
    modelo       text not null,
    tokens_in    int not null,
    tokens_out   int not null,
    costo_usd    numeric(12, 6) not null,
    duracion_ms  int not null,
    creado_en    timestamptz not null default now()
);
create index ix_uso_llm_usuario_fecha on uso_llm (usuario_id, creado_en);
