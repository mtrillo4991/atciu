"""Fuentes públicas del corpus (ver docs/fuentes/inventario.md).

Las URL también están en la tabla atciu.documentos; aquí se agrega cómo descargarlas.
README de GitHub: se usa la versión raw en Markdown (más limpia que el HTML).
"""
FUENTES = {
    "F01": ("https://www.unitree.com/go2", "html"),
    "F02": ("https://www.unitree.com/b2", "html"),
    "F03": ("https://www.unitree.com/g1", "html"),
    "F04": ("https://westonrobot.github.io/docs-legacy/robot_user_guide/unitree/b2.html", "html"),
    "F05": ("https://westonrobot.github.io/docs-legacy/robot_user_guide/unitree/go2.html", "html"),
    "F06": ("https://raw.githubusercontent.com/unitreerobotics/unitree_ros2/master/README.md", "md"),
    "F07": ("https://raw.githubusercontent.com/unitreerobotics/unitree_sdk2/main/README.md", "md"),
    "F08": ("https://mm.digikey.com/Volume0/opasdata/d220001/medias/docus/8880/WS2812B.pdf", "pdf"),
    "F09": ("https://www.ti.com/lit/ds/symlink/sn74ahct125.pdf", "pdf"),
    "F10": ("https://www.meanwell.com/Upload/PDF/DDR-15/DDR-15-SPEC.PDF", "pdf"),
    "F11": ("https://www.patlite.com/catalogimg/EN_KF_0000000629_T6pCJB5R.pdf", "pdf"),
}

# Repositorios de Unitree (BSD-3-Clause), fijados a un commit para que la versión sea trazable.
SHA_SDK2_PY = "814556d15970dd2ecf1c9984e845ca02ab07e206"
SHA_SDK2 = "b7fec6020eb93d4c059a6edf19905e12a75a8d3d"
SHA_MUJOCO = "1eb6642e3f3fdfb7fb13a9794fd6a2dd93ea0e7d"
# Ampliación oficial (006). Licencias según la API de GitHub: todas BSD-3-Clause.
SHA_ROS = "de7f712acbe0b9dde77ca4e1c35183396c2a9b82"
SHA_RL_GYM = "276801e46c5d433564f24658bac64f254b7d2d4b"
SHA_UNILIDAR = "0e3c51f512e6b8ff60b8c32f160b412cb48445c2"
SHA_ROS2 = "668d1ec5a05d1c38d3306bdca7d59f2ba3581a88"
_RAW = "https://raw.githubusercontent.com/unitreerobotics"
ARCHIVOS_GITHUB = {
    "G01": ("unitree_sdk2_python", SHA_SDK2_PY, "README.md", "md"),
    "G02": ("unitree_sdk2_python", SHA_SDK2_PY, "example/b2/high_level/b2_sport_client.py", "py"),
    "G03": ("unitree_sdk2_python", SHA_SDK2_PY, "example/go2/high_level/go2_sport_client.py", "py"),
    "G04": ("unitree_sdk2_python", SHA_SDK2_PY, "example/g1/high_level/g1_loco_client_example.py", "py"),
    "G05": ("unitree_sdk2_python", SHA_SDK2_PY, "example/g1/readme.md", "md"),
    "G06": ("unitree_sdk2_python", SHA_SDK2_PY, "unitree_sdk2py/b2/sport/sport_client.py", "py"),
    "G07": ("unitree_sdk2_python", SHA_SDK2_PY, "unitree_sdk2py/go2/sport/sport_client.py", "py"),
    "G08": ("unitree_sdk2_python", SHA_SDK2_PY, "unitree_sdk2py/g1/loco/g1_loco_client.py", "py"),
    "G09": ("unitree_sdk2", SHA_SDK2, "example/b2/b2_sport_client.cpp", "cpp"),
    "G10": ("unitree_sdk2", SHA_SDK2, "example/g1/high_level/g1_loco_client_example.cpp", "cpp"),
    "G11": ("unitree_sdk2", SHA_SDK2, "include/unitree/robot/b2/sport/sport_client.hpp", "cpp"),
    "G12": ("unitree_sdk2", SHA_SDK2, "include/unitree/robot/go2/sport/sport_client.hpp", "cpp"),
    "G13": ("unitree_sdk2", SHA_SDK2, "include/unitree/robot/g1/loco/g1_loco_client.hpp", "cpp"),
    "G14": ("unitree_mujoco", SHA_MUJOCO, "readme.md", "md"),
    "G15": ("unitree_rl_gym", SHA_RL_GYM, "deploy/deploy_real/README.md", "md"),
    "G16": ("unitree_rl_gym", SHA_RL_GYM, "README.md", "md"),
    "G17": ("unitree_ros", SHA_ROS, "robots/README.md", "md"),
    "G18": ("unitree_ros", SHA_ROS, "robots/g1_description/README.md", "md"),
    "G19": ("unilidar_sdk2", SHA_UNILIDAR, "README.md", "md"),
    "G20": ("unitree_ros2", SHA_ROS2, "CHANGELOG.md", "md"),
}
for _fid, (_repo, _sha, _ruta, _tipo) in ARCHIVOS_GITHUB.items():
    FUENTES[_fid] = (f"{_RAW}/{_repo}/{_sha}/{_ruta}", _tipo)


def url_github(fid: str) -> str:
    repo, sha, ruta, _ = ARCHIVOS_GITHUB[fid]
    return f"https://github.com/unitreerobotics/{repo}/blob/{sha}/{ruta}"
