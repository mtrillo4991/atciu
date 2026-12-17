"""Pruebas offline de etiquetas y limpieza visual."""
from app.presentacion import filas_chequeos, traducir_codigos
from app.rag.presentacion import limpiar_fragmento


def test_traducir_codigos_conserva_citas_partes_y_api():
    texto = "`pending_review`, nivel_logico, carga_2_sin_dato [c:17]. API motor.vih_min y parte LR6-02."
    assert traducir_codigos(texto) == (
        "`Pendiente de revisión de ingeniería`, Niveles lógicos, Corriente de la carga 2 (sin dato) [c:17]. "
        "API motor.vih_min y parte LR6-02."
    )


def test_filas_chequeos_muestran_etiquetas_y_conservan_datos():
    chequeo = {
        "regla": "nivel_logico",
        "resultado": "data_insufficient",
        "faltantes": ["vih_min", "vil_max", "part_number"],
        "parametros": {"componente": "LR6", "vol_max": {"valor": 0.4, "unidad": "V", "fuente": "M01"}},
    }
    assert filas_chequeos([chequeo]) == [{
        "Chequeo": "Niveles lógicos", "Componente": "LR6", "Resultado": "Datos insuficientes",
        "Faltantes": "VIH mínimo, VIL máximo, Número de parte",
        "Parámetros": "VOL máximo: 0.4 V", "Fuentes": "M01",
    }]
    assert chequeo["faltantes"] == ["vih_min", "vil_max", "part_number"]


def test_limpiar_fragmento_elimina_artefactos_sin_reordenar():
    texto = "Upright\nUpright\nJ\nP\nModel LR□-□02□□□□\nR�\n24   V DC\nRS485\nUpright"
    assert limpiar_fragmento(texto) == "Upright\n24 V DC\nRS485\nUpright"


def test_render_chequeos_muestra_tabla_legible_sin_interpretar_datos_como_html():
    from streamlit.testing.v1 import AppTest

    def pantalla():
        from streamlit_app import render_chequeos

        render_chequeos([{
            "regla": "nivel_logico", "resultado": "data_insufficient",
            "faltantes": ["vih_min"], "parametros": {"componente": "<LR6>"},
        }], "data_insufficient")

    app = AppTest.from_function(pantalla).run()
    assert not app.exception
    tabla = app.get("html")[0].proto.body
    assert "Niveles lógicos" in tabla and "VIH mínimo" in tabla
    assert "<LR6>" not in tabla and "&lt;LR6&gt;" in tabla
    assert "table-layout:fixed" in tabla


def test_glosario_en_orden_de_aparicion_sin_repetir_definiciones():
    from app.presentacion import glosario
    texto = "Por RS485 y Ethernet; faltan VIH y VIL. ROS 2 y ROS2. Texto RS4850 y CANAL no cuentan."
    assert [t for t, _ in glosario(texto)] == ["RS485", "Ethernet", "VIH", "VIL", "ROS 2"]
    assert glosario("Sin jerga.") == []
    assert glosario("batería de 9000mAh") == [("mAh", "capacidad de la batería")]


def test_glosario_cubre_terminos_del_panorama_de_productos():
    from app.presentacion import glosario
    texto = "Tiene 23 grados de libertad, carga útil de 8 kg, protección IP67 y 10 TOPS."
    assert [t for t, _ in glosario(texto)] == ["grados de libertad", "carga útil", "IP67", "TOPS"]


def test_filas_chequeos_fuentes_sin_ids_de_cita_y_fabricante_traducido():
    chequeo = {"regla": "tension_en_rango", "resultado": "data_insufficient", "faltantes": [],
               "parametros": {"componente_min": {"valor": 21.6, "unidad": "V", "fuente": "F11 [c:162]"},
                              "fabricante": {"valor": "Patlite", "fuente": "F11 [c:167]"}}}
    fila = filas_chequeos([chequeo])[0]
    assert fila["Fuentes"] == "F11"
    assert "Fabricante: Patlite" in fila["Parámetros"]


def test_agrupar_vinetas_une_encabezados_repetidos_y_respeta_el_resto():
    from app.presentacion import agrupar_vinetas
    texto = ("Hay robots. [c:1]\n- **Cuatro patas:** Go2: 15 kg. [c:1]\n- **Cuatro patas:** B2: 60 kg. [c:2];\n\n"
             "- **cuatro patas:** A2: 42 kg. [c:3]\n- **Humanoides:** G1: 35 kg. [c:4]\n- Otra viñeta\nCierre.")
    assert agrupar_vinetas(texto) == (
        "Hay robots. [c:1]\n- **Cuatro patas:** Go2: 15 kg. [c:1]; B2: 60 kg. [c:2]; A2: 42 kg. [c:3]\n"
        "- **Humanoides:** G1: 35 kg. [c:4]\n- Otra viñeta\nCierre.")
    sin_cambios = "Texto.\n\n- **A:** uno\n- **B:** dos\n\nFin."
    assert agrupar_vinetas(sin_cambios) == sin_cambios
