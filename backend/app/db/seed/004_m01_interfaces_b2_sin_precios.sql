-- 004 — Datos oficiales de alimentación del B2 (M01) y retiro de documentos con precios.
set search_path to atciu, public;

-- Fuente primaria capturada a mano (el sitio bloquea el acceso automatizado).
insert into documentos (fuente_id, titulo, url, tipo, origen, nivel_acceso, es_secundaria, licencia) values
    ('M01', 'Unitree B2 SDK Development Guide — User Interface Module Power Parameters',
     'https://support.unitree.com/home/en/B2_developer', 'captura_manual', 'publico', 'publico', false,
     '© Unitree — captura manual 2026-12-02');

-- Grupos de alimentación (todos con fuente M01).
insert into grupos_alimentacion (variante_id, nombre, tension_v, corriente_total_a, compartido_con, proteccion, fuente_id, origen)
select v.id, g.nombre, g.tension::numeric, g.total::numeric, g.compartido, g.proteccion, 'M01', 'publico'
from (values
    ('24 V (2+2 PIN)', 24, 10, null,
     'Fusible lento 15 A (una sola vez); protección de sobrecorriente: dispara a 24 A, restablece a 16 A (hiccup)'),
    ('12 V red (2+8 PIN)', 12, 10, 'Procesador abdominal del B2 (los 10 A son el total interno)',
     'Fusible lento 15 A (una sola vez); protección de sobrecorriente: dispara a 24 A, restablece a 16 A (hiccup)'),
    ('USB Type-C (módulo de usuario)', null, 3, 'Puerto Type-C del procesador abdominal del B2',
     'Límite por puerto: 1,5 A')
) as g(nombre, tension, total, compartido, proteccion)
cross join robot_variantes v where v.codigo = 'B2';

-- Interfaces: sin corriente propia por puerto (salvo USB, que tiene límite de 1,5 A por puerto).
update interfaces i set grupo_id = g.id, corriente_max_a = null, fuente_id = 'M01',
       notas = 'Sin asignación de corriente por puerto: comparte el total del grupo (M01). Pinout del conector 4 pines: F04 (secundaria).'
from grupos_alimentacion g
where g.nombre = '24 V (2+2 PIN)' and i.nombre = 'Salida 24 V + RS485';

update interfaces i set grupo_id = g.id, corriente_max_a = null, fuente_id = 'M01',
       notas = 'Sin asignación de corriente por puerto: comparte el total del grupo, que además alimenta al procesador abdominal (M01).'
from grupos_alimentacion g
where g.nombre = '12 V red (2+8 PIN)' and i.nombre = 'Salida 12 V switch Ethernet';

-- El valor sintético de 3 A por puerto contradice la fuente oficial: se elimina.
delete from interfaces where nombre = 'Salida 12 V puertos de expansión' and origen = 'sintetico';

insert into interfaces (variante_id, nombre, tipo, corriente_max_a, conector, fuente_id, origen, nivel_acceso, notas, grupo_id)
select v.id, 'Puerto USB Type-C (módulo de usuario)', 'mixta', 1.5, 'USB Type-C', 'M01', 'publico', 'publico',
       'Límite por puerto 1,5 A; total del grupo 3 A compartido con el Type-C del procesador abdominal. Tensión no indicada en M01.', g.id
from robot_variantes v join grupos_alimentacion g on g.variante_id = v.id and g.nombre = 'USB Type-C (módulo de usuario)'
where v.codigo = 'B2';

-- Retiro del documento sintético de costos y márgenes (S03): ATCIU no maneja precios.
delete from documento_chunks where version_id in (
    select v.id from documento_versiones v join documentos d on d.id = v.documento_id where d.fuente_id = 'S03');
delete from documento_versiones where documento_id = (select id from documentos where fuente_id = 'S03');
delete from documentos where fuente_id = 'S03';
update documentos set titulo = '[DATO FICTICIO] Guía técnica para el área comercial — robots Unitree'
where fuente_id = 'S01';

insert into eventos_auditoria (accion, entidad, entidad_id, detalle) values
    ('retirar_documento', 'documento', 'S03', '{"motivo": "ATCIU no maneja precios ni márgenes (decisión 2/12/2026)"}'),
    ('corregir_interfaces', 'interfaces', 'B2', '{"motivo": "M01: puertos de 24 V y 12 V sin corriente por puerto; límite compartido por grupo"}');
