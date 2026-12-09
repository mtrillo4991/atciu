-- 008 — Solo fuentes oficiales: se desactiva Weston Robot (F04/F05), fuente secundaria de un integrador.
-- Reversible: las versiones dejan de estar vigentes (el buscador solo ve versiones vigentes),
-- pero documentos, versiones y fragmentos se conservan para la trazabilidad.
-- Motivo: las guías oficiales M01–M03 y M04 cubren sus datos y los contradicen en algún caso
-- (velocidad máxima del B2: Weston 3,5 m/s; guía oficial > 6 m/s limitada por seguridad).
set search_path to atciu, public;

update documento_versiones set vigente = false
where documento_id in (select id from documentos where fuente_id in ('F04', 'F05'));

-- La salida de batería del B2 pasa a la guía oficial (M03: 50,4 V nominal, 58,8 V de carga, BAT×1).
update interfaces set fuente_id = 'M03',
       notas = 'Nominal 50,4 V; 58,8 V en carga (M03). Corriente no publicada.'
where nombre = 'Salida batería (BAT)' and fuente_id = 'F04';

-- El pinout del conector de 24 V ya está en la fuente oficial M02.
update interfaces set notas = replace(notas, 'Pinout del conector 4 pines: F04 (secundaria). ', '')
where notas like '%F04 (secundaria)%';
