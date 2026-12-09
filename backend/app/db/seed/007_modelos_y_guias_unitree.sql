-- 007 — Modelos Unitree y guías oficiales capturadas el 2026-12-08.
set search_path to atciu, public;

insert into robot_modelos (familia, nombre) values
    ('H2', 'Unitree H2'),
    ('R1', 'Unitree R1'),
    ('A2', 'Unitree A2'),
    ('As2', 'Unitree As2'),
    ('Z1', 'Unitree Z1'),
    ('D2', 'Unitree D2'),
    ('R1-7A', 'Unitree R1-7A'),
    ('Dex3-1', 'Unitree Dex3-1'),
    ('Dex5-1', 'Unitree Dex5-1');

insert into robot_variantes (modelo_id, codigo, nombre)
select m.id, v.codigo, v.nombre
from (values
    ('Unitree Go2', 'GO2-W', 'Go2-W'),
    ('Unitree G1', 'G1-PLUS', 'G1+'),
    ('Unitree G1', 'G1-D', 'G1-D'),
    ('Unitree H2', 'H2', 'H2'),
    ('Unitree H2', 'H2-D', 'H2-D'),
    ('Unitree R1', 'R1', 'R1'),
    ('Unitree R1', 'R1-A', 'R1-A'),
    ('Unitree R1', 'R1-A-D', 'R1-A-D'),
    ('Unitree A2', 'A2', 'A2'),
    ('Unitree As2', 'AS2', 'As2'),
    ('Unitree Z1', 'Z1', 'Z1'),
    ('Unitree D2', 'D2', 'D2'),
    ('Unitree R1-7A', 'R1-7A', 'R1-7A'),
    ('Unitree Dex3-1', 'DEX3-1', 'Dex3-1'),
    ('Unitree Dex5-1', 'DEX5-1', 'Dex5-1')
) as v(modelo, codigo, nombre)
join robot_modelos m on m.nombre = v.modelo;

insert into documentos (fuente_id, titulo, url, tipo, origen, nivel_acceso, es_secundaria, licencia)
select d.fuente_id, d.titulo, 'https://support.unitree.com/home/en/' || d.ruta,
       'captura_manual', 'publico', 'publico', false, '© Unitree — página guardada 2026-12-08'
from (values
    ('M03', 'Unitree B2 SDK Development Guide — About B2', 'B2_developer/About%20B2'),
    ('M04', 'Unitree Go2 SDK Development Guide — About Go2', 'developer/about_Go2'),
    ('M05', 'Unitree Go2-W SDK Development Guide — About Go2-W', 'Go2-W_developer/about_Go2-W'),
    ('M06', 'Unitree G1 SDK Development Guide — About G1', 'G1_developer/about_G1'),
    ('M07', 'Unitree G1+ SDK Development Guide — About G1+', 'G1pl_developer/about_G1+'),
    ('M08', 'Unitree G1-D SDK Developer Guide — About', 'G1D_Developer/about'),
    ('M09', 'Unitree H2 SDK Development Guide — About H2', 'H2_developer/About_H2'),
    ('M10', 'Unitree H2-D SDK Development Guide — Components and Specifications', 'H2D/about'),
    ('M11', 'Unitree R1 SDK Development Guide — About R1', 'R1_developer/about_R1'),
    ('M12', 'Unitree R1-A SDK Development Guide — About R1-A', 'R1-A_developer/about_R1-A'),
    ('M13', 'Unitree R1-A-D SDK Development Guide', 'R1-A-D_SDK_Development_Guide/R1-A-D_SDK_Development_Guide'),
    ('M14', 'Unitree A2 SDK Development Guide — About A2', 'A2_SDK_Development_Guide/about_a2'),
    ('M15', 'Unitree As2 SDK Development Guide — About As2', 'AS2_SDK_Development_Guide/about_as2'),
    ('M16', 'Unitree Z1 SDK Development Guide — Z1 Robot Arm', 'Z1_developer/z1'),
    ('M17', 'Unitree D2 Arm Development Guide — About', 'D2_Arm_Development_Guide/about'),
    ('M18', 'Unitree R1-7A Development Guide — Specification', 'R1-7a/R1%20Robotic%20Arm'),
    ('M19', 'Unitree Dex3-1 Developer — About Dex3-1', 'dex3-1_hand/about_dex3-1'),
    ('M20', 'Unitree Dex5-1 SDK Development Guide — About Dex5-1 Hand', 'Dex5-1%20SDK%20Development%20Guide/About%20Dex5-1%20Hand')
) as d(fuente_id, titulo, ruta);
