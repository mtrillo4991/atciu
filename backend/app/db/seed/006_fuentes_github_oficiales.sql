-- 006 — Ampliación con documentación oficial de Unitree en GitHub, fijada a un commit.
-- Reduce la dependencia de la fuente secundaria (Weston Robot, F04/F05): red de conexión al robot,
-- modo debug, simulación, catálogo de modelos, LiDAR L2. Licencias según la API de GitHub.
-- Agregado el 8/12/2026. Mismo patrón que 003.
set search_path to atciu, public;

insert into documentos (fuente_id, titulo, url, tipo, origen, nivel_acceso, es_secundaria, licencia) values
    ('G15', 'unitree_rl_gym — despliegue en robot real (G1/H1/H1_2): red, modo debug y arranque', 'https://github.com/unitreerobotics/unitree_rl_gym/blob/276801e46c5d433564f24658bac64f254b7d2d4b/deploy/deploy_real/README.md', 'readme', 'publico', 'publico', false, 'BSD-3-Clause'),
    ('G16', 'unitree_rl_gym — README (flujo Train/Play/Sim2Sim/Sim2Real)', 'https://github.com/unitreerobotics/unitree_rl_gym/blob/276801e46c5d433564f24658bac64f254b7d2d4b/README.md', 'readme', 'publico', 'publico', false, 'BSD-3-Clause'),
    ('G17', 'unitree_ros — catálogo de modelos URDF/MJCF por familia de robot', 'https://github.com/unitreerobotics/unitree_ros/blob/de7f712acbe0b9dde77ca4e1c35183396c2a9b82/robots/README.md', 'readme', 'publico', 'publico', false, 'BSD-3-Clause'),
    ('G18', 'unitree_ros — descripción del G1 (variantes, mode_machine, G1+)', 'https://github.com/unitreerobotics/unitree_ros/blob/de7f712acbe0b9dde77ca4e1c35183396c2a9b82/robots/g1_description/README.md', 'readme', 'publico', 'publico', false, 'BSD-3-Clause'),
    ('G19', 'unilidar_sdk2 — README (SDK del LiDAR Unitree L2)', 'https://github.com/unitreerobotics/unilidar_sdk2/blob/0e3c51f512e6b8ff60b8c32f160b412cb48445c2/README.md', 'readme', 'publico', 'publico', false, 'BSD-3-Clause'),
    ('G20', 'unitree_ros2 — CHANGELOG (APIs y ejemplos por versión)', 'https://github.com/unitreerobotics/unitree_ros2/blob/668d1ec5a05d1c38d3306bdca7d59f2ba3581a88/CHANGELOG.md', 'readme', 'publico', 'publico', false, 'BSD-3-Clause');
