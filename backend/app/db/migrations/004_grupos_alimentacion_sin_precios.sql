-- 004 — Grupos de alimentación con límite compartido y retiro de precios.
--
-- 1) La guía oficial del B2 (M01) indica que los puertos de 24 V y de 12 V están en paralelo
--    y comparten una sola fuente: no existe corriente por puerto. El límite real es del GRUPO,
--    y los consumos de varios accesorios deben sumarse contra ese total.
-- 2) Decisión del 2/12/2026: ATCIU responde consultas técnicas; no maneja precios, stock ni
--    márgenes (la Entrega 1 no los especifica). Se eliminan las tablas de catálogo comercial.
set search_path to atciu, public;

create table grupos_alimentacion (
    id                bigint generated always as identity primary key,
    variante_id       bigint not null references robot_variantes(id),
    nombre            text not null,
    tension_v         numeric,                 -- NULL si la fuente no la indica
    corriente_total_a numeric,                 -- límite del grupo completo
    compartido_con    text,                    -- otras cargas internas que usan la misma fuente
    proteccion        text,                    -- umbrales de protección: NO son corriente disponible
    fuente_id         text references documentos(fuente_id),
    origen            origen_dato not null,
    unique (variante_id, nombre)
);

alter table interfaces add column grupo_id bigint references grupos_alimentacion(id);

drop table catalogo_costos;
drop table catalogo_items;
