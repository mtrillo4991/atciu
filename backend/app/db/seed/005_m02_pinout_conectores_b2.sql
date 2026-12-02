-- 005 — Pinout oficial de los conectores del B2 (M02, captura manual 2/12/2026).
set search_path to atciu, public;

insert into documentos (fuente_id, titulo, url, tipo, origen, nivel_acceso, es_secundaria, licencia) values
    ('M02', 'Unitree B2 SDK Development Guide — Cable Interface (pinout de conectores)',
     'https://support.unitree.com/home/en/B2_developer', 'captura_manual', 'publico', 'publico', false,
     '© Unitree — captura manual 2026-12-02');

update interfaces set
    conector = '(2+2) Power Line Interface',
    pinout = '1 Power- (negro 14AWG); 2 485A (rojo 24AWG); 3 485B (negro 24AWG); 4 Power+ (blanco 14AWG)',
    notas = notas || ' Pinout oficial: M02. ATENCIÓN: el cable rojo es 485A, el positivo es el blanco.'
where nombre = 'Salida 24 V + RS485';

update interfaces set
    conector = '(8+2) Signal Line Interface',
    pinout = '1 Power- (negro); 10 Power+ 12V (rojo); 2-9 pares Ethernet (ver M02, colores distintos de T568); azul oscuro y amarillo sin uso',
    notas = notas || ' Pinout oficial: M02. ATENCIÓN: los colores no siguen la norma T568.'
where nombre = 'Salida 12 V switch Ethernet';
