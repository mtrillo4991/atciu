from dataclasses import replace
from decimal import Decimal

import pytest

from app.rules.compat_engine import Alimentacion, Carga, Dato, evaluar, resultado_global


def d(valor):
    return Dato(valor, "ficha")


GRUPO = Alimentacion(tension=d(24), corriente_total=d(10))
CARGA = Carga(tension_min=d(20), tension_max=d(28), corriente_max=d(5), usa_logica=False)


def chequeo(interfaz, cargas, regla, margen=0.8):
    return next(c for c in evaluar(interfaz, cargas, margen) if c["regla"] == regla)


def test_cargas_24v_se_suman_con_margen():
    assert resultado_global(evaluar(GRUPO, [CARGA])) == "compatible"
    assert resultado_global(evaluar(GRUPO, [CARGA, CARGA])) == "incompatible"
    assert resultado_global(evaluar(GRUPO, [CARGA, CARGA], 1)) == "compatible"
    assert resultado_global(evaluar(GRUPO, [replace(CARGA, corriente_max=d(8))])) == "compatible"


def test_usb_limites_independientes_por_puerto_y_grupo():
    usb = Alimentacion(tension=d(5), corriente_total=d(3), corriente_por_puerto=d(1.5),
                       compartido_con="otro puerto", corriente_asignada=d(0))
    una = replace(CARGA, corriente_max=d(1.6), tension_min=d(4), tension_max=d(6))
    assert chequeo(usb, [una], "corriente_grupo")["resultado"] == "compatible"
    assert chequeo(usb, [una], "corriente_puerto")["resultado"] == "incompatible"
    dos = replace(una, corriente_max=d(1.5))
    usb = replace(usb, corriente_asignada=d(1.1), corriente_asignada_puerto=d(0))
    assert chequeo(usb, [dos], "corriente_grupo")["resultado"] == "incompatible"
    assert chequeo(usb, [dos], "corriente_puerto")["resultado"] == "compatible"
    usb = replace(usb, corriente_asignada=d(0.1), corriente_asignada_puerto=d(0.1))
    assert chequeo(usb, [dos], "corriente_puerto")["resultado"] == "incompatible"


def test_maxima_prevalece_y_tipica_queda_identificada():
    carga = replace(CARGA, corriente_max=d(9), corriente_tip=d(1))
    assert chequeo(GRUPO, [carga], "corriente_grupo")["resultado"] == "incompatible"
    control = chequeo(GRUPO, [replace(carga, corriente_max=None)], "corriente_grupo")
    assert control["resultado"] == "data_insufficient"
    assert control["faltantes"] == ["corriente máxima del componente"]
    assert control["parametros"]["carga_1_tipica"] == {"valor": 1, "unidad": "A", "fuente": "ficha"}


def test_grupo_compartido_no_presupone_consumo_interno():
    grupo = replace(GRUPO, compartido_con="procesador")
    control = chequeo(grupo, [CARGA], "corriente_grupo")
    assert control["resultado"] == "data_insufficient"
    assert control["faltantes"] == ["corriente_asignada_grupo"]
    assert resultado_global(evaluar(replace(grupo, corriente_asignada=d(4)), [CARGA])) == "incompatible"


@pytest.mark.parametrize("campo,campo_faltante", [
    ("tension_min", "componente_min"), ("tension_max", "componente_max"),
    ("corriente_max", "carga_1_sin_dato"),
])
def test_falta_dato_del_componente(campo, campo_faltante):
    chequeos = evaluar(GRUPO, [replace(CARGA, **{campo: None})])
    assert resultado_global(chequeos) == "data_insufficient"
    assert any(campo_faltante in c["faltantes"] for c in chequeos)


@pytest.mark.parametrize("campo,valor,faltante", [
    ("tension", None, "interfaz_min"),
    ("tension_max", d(24), "interfaz_min"),
    ("corriente_total", None, "corriente_total"),
    ("limite_por_puerto", True, "corriente_por_puerto"),
])
def test_falta_dato_del_robot(campo, valor, faltante):
    chequeos = evaluar(replace(GRUPO, **{campo: valor}), [CARGA])
    assert resultado_global(chequeos) == "data_insufficient"
    assert any(faltante in c["faltantes"] for c in chequeos)


def test_tension_evalua_todo_el_rango_y_prioriza_incompatibilidad():
    grupo = replace(GRUPO, tension_min=d(20), tension_max=d(29), corriente_total=None)
    assert resultado_global(evaluar(grupo, [CARGA])) == "incompatible"


@pytest.mark.parametrize("voh,vol,resultado", [(2, 0.8, "compatible"), (1.9, 0.8, "incompatible"),
                                                (2, 0.9, "incompatible"), (None, 0.8, "data_insufficient")])
def test_niveles_logicos(voh, vol, resultado):
    grupo = replace(GRUPO, voh_min=d(voh) if voh is not None else None, vol_max=d(vol))
    carga = replace(CARGA, vih_min=d(2), vil_max=d(0.8), usa_logica=True)
    assert chequeo(grupo, [carga], "nivel_logico")["resultado"] == resultado


def test_no_hay_evaluacion_positiva_sin_cargas_o_con_logica_indefinida():
    assert resultado_global([]) == "data_insufficient"
    assert resultado_global(evaluar(GRUPO, [])) == "data_insufficient"
    assert resultado_global(evaluar(GRUPO, [replace(CARGA, usa_logica=None)])) == "data_insufficient"


@pytest.mark.parametrize("margen", [0, 1.1, -0.5, float("nan")])
def test_margen_invalido(margen):
    with pytest.raises(ValueError):
        evaluar(GRUPO, [CARGA], margen)


@pytest.mark.parametrize("valor", [-1, float("inf"), float("nan")])
def test_valor_electrico_invalido_no_genera_compatibilidad(valor):
    assert resultado_global(evaluar(GRUPO, [replace(CARGA, corriente_max=d(valor))])) == "data_insufficient"


def test_limite_decimal_inclusivo():
    grupo = replace(GRUPO, corriente_total=d(Decimal("0.375")))
    cargas = [replace(CARGA, corriente_max=d(0.1)), replace(CARGA, corriente_max=d(0.2))]
    assert resultado_global(evaluar(grupo, cargas)) == "compatible"


def test_usb_consumo_del_puerto_es_indeterminado_si_solo_hay_total_asignado():
    interfaz = replace(GRUPO, corriente_por_puerto=d(1.5), corriente_asignada=d(1))
    carga = replace(CARGA, corriente_max=d(1))
    control = chequeo(interfaz, [carga], "corriente_puerto")
    assert control["resultado"] == "data_insufficient"
    assert control["faltantes"] == ["corriente_asignada_puerto"]


@pytest.mark.parametrize("tipica,grupo,puerto", [
    (1.0, "data_insufficient", "data_insufficient"),
    (1.5, "data_insufficient", "data_insufficient"),
    (2.0, "data_insufficient", "incompatible"),
    (9.0, "incompatible", "incompatible"),
])
def test_tipica_sin_maxima_solo_permite_descartar(tipica, grupo, puerto):
    alimentacion = replace(GRUPO, corriente_por_puerto=d(1.5), compartido_con="procesador")
    carga = replace(CARGA, corriente_max=None, corriente_tip=d(tipica))
    for regla, esperado in (("corriente_grupo", grupo), ("corriente_puerto", puerto)):
        control = chequeo(alimentacion, [carga], regla)
        assert control["resultado"] == esperado
        assert ("corriente máxima del componente" in control["faltantes"]) == (esperado == "data_insufficient")
