import json
from decimal import Decimal
from unittest.mock import MagicMock, Mock

import pytest

import app.graph.consulta as consulta
from app.graph import integracion
from app.rules.compat_engine import evaluar


def test_catalogo_prioriza_valor_y_procedencia_e_ignora_protecciones(monkeypatch):
    interfaz = {
        "id": 10, "nombre": "Salida 24 V + RS485", "grupo": "24 V (2+2 PIN)",
        "tension_v": Decimal("24.0"), "corriente_total_a": Decimal("10"),
        "tension_min_v": None, "tension_max_v": None, "corriente_max_a": None,
        "compartido_con": None, "fuente_id": "M01", "origen": "publico",
        "fuente_grupo": "M01", "origen_grupo": "publico", "proteccion": "15 A, hiccup 24 A",
    }
    componente = {
        **dict.fromkeys(integracion.CAMPOS_CARGA.values()), "id": 12, "fabricante": "Marca",
        "part_number": "XYZ", "fuente_id": "F10", "origen": "publico",
        "tension_alim_min_v": Decimal(20), "tension_alim_max_v": Decimal(30), "corriente_max_a": Decimal(9),
    }
    conexion = MagicMock()
    ejecutar = conexion.__enter__.return_value.execute
    ejecutar.side_effect = [Mock(fetchall=Mock(return_value=[interfaz])), Mock(fetchall=Mock(return_value=[componente]))]
    monkeypatch.setattr(integracion, "conectar", lambda: conexion)
    parametros = [{k: {"valor": v, "fuente": "F20 [c:2]"} for k, v in
                   {"fabricante": "Marca", "part_number": "XYZ", "corriente_max_a": 1, "corriente_tip_a": 2}.items()}]

    datos = integracion.resolver_datos("B2, 24 V, solo alimentación", ["B2"], parametros, "comercial")
    chequeos = evaluar(datos["interfaz"], datos["cargas"])
    corriente = next(c for c in chequeos if c["regla"] == "corriente_grupo")
    assert corriente["resultado"] == "incompatible"
    assert corriente["parametros"]["corriente_total"] == {"valor": 10, "unidad": "A", "fuente": "M01"}
    assert corriente["parametros"]["carga_1_maxima"] == {"valor": 9, "unidad": "A", "fuente": "F10"}
    assert datos["cargas"][0].corriente_tip.fuente == "F20 [c:2]"
    assert datos["catalogo"][0]["id"] == 12
    assert ejecutar.call_args.args[1][0] == "marca"
    assert all("interno_tecnico" not in niveles for niveles in ejecutar.call_args_list[0].args[1][1:])


def test_resolucion_rechaza_elegir_interfaz_entre_dos_coincidencias():
    filas = [{"nombre": nombre, "grupo": "24 V (2+2 PIN)", "tension_v": 24} for nombre in ("Puerto A", "Puerto B")]
    assert integracion._interfaz_elegida(filas, "24 V del B2") is None
    assert integracion._interfaz_elegida(filas, "Puerto B del B2") == filas[1]


def test_finalizar_persiste_informe_y_chequeos_con_int_en_una_conexion(monkeypatch):
    conexion = MagicMock()
    conectar = Mock(return_value=conexion)
    monkeypatch.setattr(consulta, "conectar", conectar)
    consulta.finalizar({
        "request_id": "CON-prueba", "tarea_id": "INT-prueba", "usuario": {"id": 1, "rol": "comercial", "username": "t"},
        "clasificacion": {"intencion": "integracion"}, "consulta": "Evaluá componente XYZ",
        "estado": "pending_review", "resultado_compat": "data_insufficient",
        "datos_integracion": {"interfaz_id": 10, "nombre_interfaz": "24 V", "catalogo": [{"id": 12}]},
        "chequeos": [{"regla": "nivel_logico", "resultado": "data_insufficient", "faltantes": ["vol_max"],
                      "parametros": {"indice_componente": 1}}],
    })
    conectar.assert_called_once()
    tarea, chequeo, auditoria = [llamada.args for llamada in conexion.__enter__.return_value.execute.call_args_list]
    assert tarea[1][:4] == ("INT-prueba", "integracion", "pending_review", 1)
    assert json.loads(tarea[1][-1])["request_id"] == "CON-prueba"
    assert chequeo[1][:4] == ("INT-prueba", 10, 12, "nivel_logico")
    assert chequeo[1][-2:] == ("data_insufficient", ["vol_max"])
    assert auditoria[1][:3] == (1, "integracion", "INT-prueba")


def test_patlite_b2_descarta_salida_y_resuelve_rango_del_catalogo(monkeypatch):
    from types import SimpleNamespace

    pregunta = "¿Puedo alimentar una baliza Patlite LR6 de 24 V desde la salida de 24 V del B2?"
    vacio = dict.fromkeys(integracion.ComponenteExtraido.model_fields)

    def extraido(fragmento, **valores):
        return {**vacio, **{k: {"valor": v, "fragmento_id": fragmento} for k, v in valores.items()}}

    baliza = extraido(85, fabricante="Patlite", part_number="LR6", corriente_max_a=0.045)
    salida = extraido(33, fabricante="Weston Robot", part_number="24V Output - RS485", corriente_max_a=10)
    extraccion = integracion.Extraccion(componentes=[
        salida, extraido(33, part_number="RS485", corriente_max_a=10),
        extraido(85, fabricante="Unitree Robotics", part_number="RS485"),
        baliza, baliza,
    ])
    evidencias = [SimpleNamespace(chunk_id=33, fuente_id="F04"), SimpleNamespace(chunk_id=85, fuente_id="F11")]
    parametros = integracion.filtrar_extraccion(extraccion, evidencias, pregunta)
    assert len(parametros) == 1 and parametros[0]["part_number"]["valor"] == "LR6"
    dos_balizas = pregunta.replace("una baliza", "dos balizas")
    assert len(integracion.filtrar_extraccion(extraccion, evidencias, dos_balizas)) == 2
    dos_con_una_extraccion = integracion.Extraccion(componentes=[baliza])
    assert integracion.filtrar_extraccion(dos_con_una_extraccion, evidencias, dos_balizas) == [parametros[0]]

    interfaz = {
        "id": 10, "nombre": "Salida 24 V + RS485", "grupo": "24 V (2+2 PIN)",
        "tension_v": Decimal("24"), "corriente_total_a": Decimal("10"),
        "tension_min_v": None, "tension_max_v": None, "corriente_max_a": None,
        "compartido_con": None, "fuente_id": "M01", "origen": "publico",
        "fuente_grupo": "M01", "origen_grupo": "publico",
    }
    fila = {
        **dict.fromkeys(integracion.CAMPOS_CARGA.values()), "id": 12, "fabricante": "Patlite",
        "part_number": "LR6 (tipo DC 24 V)", "fuente_id": "F11", "origen": "publico",
        "tension_alim_min_v": Decimal("21.6"), "tension_alim_max_v": Decimal("26.4"),
        "corriente_tip_a": Decimal("0.040"), "corriente_max_a": Decimal("0.045"),
    }
    conexion = MagicMock()
    ejecutar = conexion.__enter__.return_value.execute
    monkeypatch.setattr(integracion, "conectar", lambda: conexion)

    def informe(candidatos):
        ejecutar.side_effect = [Mock(fetchall=Mock(return_value=[interfaz])),
                                Mock(fetchall=Mock(return_value=candidatos))]
        datos = integracion.resolver_datos(pregunta, ["B2"], parametros, "comercial")
        resultado = consulta.compat_engine({"datos_integracion": datos})
        return datos, resultado, {c["regla"]: c for c in resultado["chequeos"]}

    datos, _, chequeos = informe([fila, {**fila, "part_number": "LR60"}])
    assert datos["catalogo"][0]["id"] == 12
    assert chequeos["tension_en_rango"]["resultado"] == "compatible"
    corriente = chequeos["corriente_grupo"]
    assert corriente["resultado"] == "compatible"
    assert corriente["parametros"]["carga_1_maxima"]["valor"] == 0.045
    assert "carga_2_maxima" not in corriente["parametros"]
    assert "identificar_componente" not in chequeos

    datos, resultado, chequeos = informe([fila, {**fila, "id": 13, "part_number": "LR6-AC"}])
    assert datos["catalogo"][0]["id"] is None
    assert resultado["resultado_compat"] == "data_insufficient"
    assert "modelo exacto" in chequeos["tension_en_rango"]["faltantes"]


def test_modelo_tolerante_en_ambas_direcciones():
    assert integracion._coincide_modelo(" lr6–dc ", "LR6 DC (24 V)")
    assert integracion._coincide_modelo("LR6 (tipo DC 24 V)", "lr6")
    assert integracion._coincide_modelo("LR-6", "LR6 (tipo DC 24 V)")
    assert not integracion._coincide_modelo("LR6", "LR60")


@pytest.mark.parametrize("pregunta,identidades", [
    ("¿Puedo alimentar dos balizas del B2 por USB?", 0),
    ("¿Puedo alimentar dos Marca X1 del B2 por USB?", 1),
    ("¿Puedo alimentar una baliza y un sensor del B2 por USB?", 1),
])
def test_corriente_insuficiente_si_a4_no_identifica_todas_las_cargas(monkeypatch, pregunta, identidades):
    interfaz = {
        "id": 10, "nombre": "USB", "grupo": "USB", "tension_v": 5,
        "corriente_total_a": 3, "corriente_max_a": 1.5,
        "tension_min_v": None, "tension_max_v": None, "compartido_con": None,
        "fuente_id": "M01", "origen": "publico", "fuente_grupo": "M01", "origen_grupo": "publico",
    }
    conexion = MagicMock()
    conexion.__enter__.return_value.execute.side_effect = [
        Mock(fetchall=Mock(return_value=[interfaz])), Mock(fetchall=Mock(return_value=[])),
    ]
    monkeypatch.setattr(integracion, "conectar", lambda: conexion)
    parametros = [{"fabricante": {"valor": "Marca", "fuente": "F11 [c:1]"},
                   "part_number": {"valor": "X1", "fuente": "F11 [c:1]"},
                   "corriente_max_a": {"valor": 4, "fuente": "F11 [c:1]"}}] if identidades else []
    datos = integracion.resolver_datos(pregunta, ["B2"], parametros, "comercial")
    assert len(datos["cargas"]) == identidades
    informe = consulta.compat_engine({"datos_integracion": datos})
    chequeos = {c["regla"]: c for c in informe["chequeos"]}
    for regla in ("corriente_grupo", "corriente_puerto"):
        assert chequeos[regla]["resultado"] == "data_insufficient"
        assert "consumo de todas las cargas solicitadas" in chequeos[regla]["faltantes"]
