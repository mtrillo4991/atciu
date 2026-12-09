-- 009 — Se retiran las guías sintéticas S01 y S02: el corpus usa solo documentación oficial
-- (Unitree y fichas de fabricantes de componentes). Reversible, igual que el retiro de Weston (008):
-- las versiones dejan de estar vigentes y se conservan para la trazabilidad.
-- El control de acceso por nivel se sigue probando con datos internos temporales en
-- backend/tests/integracion/test_busqueda_db.py.
set search_path to atciu, public;

update documento_versiones set vigente = false
where documento_id in (select id from documentos where fuente_id in ('S01', 'S02'));
