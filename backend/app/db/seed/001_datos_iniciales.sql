-- 001 — Datos iniciales de ATCIU
-- Datos públicos tomados de docs/fuentes/inventario.md (consulta 2026-12-01)
-- y datos SINTÉTICOS (origen = 'sintetico') para cubrir vacíos y demostrar permisos.
-- Ningún dato confidencial de Cygnus Electronics.

set search_path to atciu, public;

-- ---------------------------------------------------------------- robots
insert into robot_modelos (familia, nombre) values
    ('Go2', 'Unitree Go2'),
    ('B2',  'Unitree B2'),
    ('G1',  'Unitree G1');

insert into robot_variantes (modelo_id, codigo, nombre)
select m.id, v.codigo, v.nombre
from (values
    ('Unitree Go2', 'GO2-AIR', 'Go2 AIR'),
    ('Unitree Go2', 'GO2-PRO', 'Go2 PRO'),
    ('Unitree Go2', 'GO2-X',   'Go2 X'),
    ('Unitree Go2', 'GO2-EDU', 'Go2 EDU'),
    ('Unitree B2',  'B2',      'B2'),
    ('Unitree G1',  'G1',      'G1'),
    ('Unitree G1',  'G1-EDU',  'G1 EDU')
) as v(modelo, codigo, nombre)
join robot_modelos m on m.nombre = v.modelo;

-- ---------------------------------------------------------------- documentos públicos (inventario)
insert into documentos (fuente_id, titulo, url, tipo, origen, nivel_acceso, es_secundaria, licencia) values
    ('F01', 'Unitree Go2 — página oficial de producto', 'https://www.unitree.com/go2', 'pagina_web', 'publico', 'publico', false, '© Unitree'),
    ('F02', 'Unitree B2 — página oficial de producto', 'https://www.unitree.com/b2', 'pagina_web', 'publico', 'publico', false, '© Unitree'),
    ('F03', 'Unitree G1 — página oficial de producto', 'https://www.unitree.com/g1', 'pagina_web', 'publico', 'publico', false, '© Unitree'),
    ('F04', 'Weston Robot — B2 Robot Dog, guía de usuario', 'https://westonrobot.github.io/docs-legacy/robot_user_guide/unitree/b2.html', 'pagina_web', 'publico', 'publico', true, '© 2024 Weston Robot'),
    ('F05', 'Weston Robot — Go2 Robot Dog, guía de usuario', 'https://westonrobot.github.io/docs-legacy/robot_user_guide/unitree/go2.html', 'pagina_web', 'publico', 'publico', true, '© 2024 Weston Robot'),
    ('F06', 'unitree_ros2 — README', 'https://github.com/unitreerobotics/unitree_ros2', 'readme', 'publico', 'publico', false, 'BSD-3-Clause'),
    ('F07', 'unitree_sdk2 — README', 'https://github.com/unitreerobotics/unitree_sdk2', 'readme', 'publico', 'publico', false, 'BSD-3-Clause'),
    ('F08', 'Worldsemi WS2812B — datasheet V5', 'https://mm.digikey.com/Volume0/opasdata/d220001/medias/docus/8880/WS2812B.pdf', 'pdf', 'publico', 'publico', false, '© Worldsemi'),
    ('F09', 'Texas Instruments SN74AHCT125 — datasheet SCLS264R', 'https://www.ti.com/lit/ds/symlink/sn74ahct125.pdf', 'pdf', 'publico', 'publico', false, '© Texas Instruments'),
    ('F10', 'Mean Well DDR-15 — spec sheet', 'https://www.meanwell.com/Upload/PDF/DDR-15/DDR-15-SPEC.PDF', 'pdf', 'publico', 'publico', false, '© Mean Well'),
    ('F11', 'Patlite LR6 — especificaciones tipo DC 24 V', 'https://www.patlite.com/catalogimg/EN_KF_0000000629_T6pCJB5R.pdf', 'pdf', 'publico', 'publico', false, '© Patlite');

-- ---------------------------------------------------------------- documentos sintéticos
insert into documentos (fuente_id, titulo, url, tipo, origen, nivel_acceso, es_secundaria, licencia) values
    ('S01', '[DATO FICTICIO] Catálogo comercial Cygnus — robots Unitree', null, 'interno', 'sintetico', 'interno_comercial', false, 'Sintético'),
    ('S02', '[DATO FICTICIO] Ficha interna de integración B2', null, 'interno', 'sintetico', 'interno_tecnico', false, 'Sintético'),
    ('S03', '[DATO FICTICIO] Costos y márgenes', null, 'interno', 'sintetico', 'restringido', false, 'Sintético');

-- ---------------------------------------------------------------- interfaces del B2
-- Públicas (F02 lista los puertos; F04 aporta corrientes y pinout como fuente secundaria).
-- Donde no hay evidencia pública, la corriente queda NULL → data_insufficient.
insert into interfaces (variante_id, nombre, tipo, tension_nominal_v, tension_min_v, tension_max_v,
                        corriente_max_a, corriente_pico_a, conector, pinout, fuente_id, origen, nivel_acceso, notas)
select v.id, i.nombre, i.tipo, i.vnom::numeric, i.vmin::numeric, i.vmax::numeric, i.imax::numeric, i.ipico::numeric,
       i.conector, i.pinout, i.fuente, i.origen::atciu.origen_dato,
       i.nivel::atciu.nivel_acceso, i.notas
from (values
    ('Salida 24 V + RS485', 'mixta', 24, null, null, 10, 20, 'Conector 4 pines (14 AWG)', 'Power−, 485A, 485B, Power+',
     'F04', 'publico', 'publico', 'Fuente secundaria (integrador). F02 indica 4 puertos de 24 V.'),
    ('Salida 12 V switch Ethernet', 'mixta', 12, null, null, 10, 20, 'Conector 10 pines (Ethernet + 12 V)', null,
     'F04', 'publico', 'publico', 'Fuente secundaria (integrador).'),
    ('Salida 12 V puertos de expansión', 'alimentacion', 12, null, null, 3, null, null, null,
     'S02', 'sintetico', 'interno_tecnico', '[DATO FICTICIO] Corriente por puerto no publicada por Unitree.'),
    ('Salida 5 V + RS485', 'mixta', 5, null, null, null, null, null, null,
     'F02', 'publico', 'publico', 'Corriente no publicada: sin evidencia.'),
    ('Salida batería (BAT)', 'alimentacion', 50.4, null, 58.8, null, null, null, null,
     'F04', 'publico', 'publico', 'Nominal 50,4 V; 58,8 V en carga. Corriente no publicada.')
) as i(nombre, tipo, vnom, vmin, vmax, imax, ipico, conector, pinout, fuente, origen, nivel, notas)
cross join robot_variantes v
where v.codigo = 'B2';

-- ---------------------------------------------------------------- componentes candidatos (F08–F11)
-- Candidatos propuestos para el caso ilustrativo UC-01; no validados por ingeniería.
insert into componentes (fabricante, part_number, descripcion, tension_alim_min_v, tension_alim_max_v,
                         corriente_tip_a, corriente_max_a, logica_vih_min_v, logica_vil_max_v, revision_doc, fuente_id, origen) values
    ('Worldsemi', 'WS2812B', 'LED RGB direccionable (valores por LED: 3 × 12 mA)', 3.7, 5.3, null, 0.036, 2.7, 0.7, 'V5', 'F08', 'publico'),
    ('Texas Instruments', 'SN74AHCT125', 'Buffer cuádruple, entradas TTL (level shifter 3,3 → 5 V)', 4.5, 5.5, null, null, 2.0, 0.8, 'SCLS264R', 'F09', 'publico'),
    ('Mean Well', 'DDR-15G-5', 'Convertidor DC-DC riel DIN, entrada 9–36 V, salida 5 V 3 A (corriente de entrada a 24 V)', 9, 36, 0.8, 0.8, null, null, '2026-03-31', 'F10', 'publico'),
    ('Patlite', 'LR6 (tipo DC 24 V)', 'Columna luminosa LED Φ60 mm (valores por unidad LED)', 21.6, 26.4, 0.040, 0.045, null, null, 'catálogo EN_KF_0000000629', 'F11', 'publico');

-- ---------------------------------------------------------------- catálogo comercial [DATO FICTICIO]
-- Precios derivados de los públicos de F01/F03 con un recargo ficticio.
insert into catalogo_items (variante_id, sku, precio_lista_usd, stock_unidades, plazo_entrega_semanas, garantia_meses, notas_venta)
select v.id, c.sku, c.precio, c.stock, c.plazo, c.garantia, c.notas
from (values
    ('GO2-AIR', 'CYG-GO2A-001', 2100, 3, 2, 6,  '[DATO FICTICIO] Entrada de gama; sin SDK.'),
    ('GO2-PRO', 'CYG-GO2P-001', 3600, 2, 3, 12, '[DATO FICTICIO] Incluye 4G y CPU de 8 núcleos.'),
    ('GO2-X',   'CYG-GO2X-001', 5700, 1, 6, 12, '[DATO FICTICIO] Pedido poco frecuente; SDK parcial y base de carga compatible.'),
    ('GO2-EDU', 'CYG-GO2E-001', 9800, 1, 8, 12, '[DATO FICTICIO] Para desarrollo; SDK completo y Orin opcional.'),
    ('B2',      'CYG-B2-001',  89000, 0, 12, 12, '[DATO FICTICIO] Bajo pedido.'),
    ('G1',      'CYG-G1-001',  17500, 1, 10, 8, '[DATO FICTICIO] Humanoide; demo disponible en showroom.')
) as c(codigo, sku, precio, stock, plazo, garantia, notas)
join robot_variantes v on v.codigo = c.codigo;

insert into catalogo_costos (item_id, costo_compra_usd, margen_pct)
select id, round(precio_lista_usd * 0.72), 28 from catalogo_items;
