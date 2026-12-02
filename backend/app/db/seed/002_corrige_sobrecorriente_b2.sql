-- 002 — Corrección: en F04 "Surge current protection: 20A" es el umbral de la
-- protección contra sobrecorriente, no una corriente de pico disponible.
-- Detectado al revisar el texto original durante la ingesta (2/12/2026).
set search_path to atciu, public;

update interfaces
set corriente_pico_a = null,
    notas = notas || ' Protección contra sobrecorriente: 20 A (F04); no es corriente disponible.'
where fuente_id = 'F04' and corriente_pico_a = 20;
