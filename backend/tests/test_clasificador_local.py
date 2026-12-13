import json
from unittest.mock import Mock

import httpx
import pytest

from app.graph import consulta as gc
from app.precios import costo_usd


SALIDA = {"intencion": "tecnica", "variantes": ["B2"],
          "consulta_busqueda": "B2 specs", "panorama": False, "motivo": "Consulta técnica."}
USUARIO = {"id": 1, "username": "prueba", "rol": "comercial"}
CONSULTA = "¿Qué precisión tiene el B2?"


@pytest.fixture
def entorno(monkeypatch):
    monkeypatch.setenv("CLASIFICADOR_PROVEEDOR", "ollama")
    for variable in ("OLLAMA_URL", "OLLAMA_MODELO", "OLLAMA_TIMEOUT_S"):
        monkeypatch.delenv(variable, raising=False)

    servidor = Mock()
    servidor.return_value = httpx.Response(200, json={
        "message": {"content": json.dumps(SALIDA)}, "prompt_eval_count": 120, "eval_count": 25,
    })
    cliente = httpx.Client
    monkeypatch.setattr(gc.llm_local.httpx, "Client", lambda **kwargs: cliente(
        transport=httpx.MockTransport(servidor), **kwargs))

    consumo_nube = gc.llm.Uso("clasificar", "gpt-5.4-mini", 130, 20, 0.001, 10)
    nube = Mock(return_value=(gc.Clasificacion(**SALIDA), consumo_nube))
    registrar = Mock(side_effect=lambda e, usos: usos)
    eventos = Mock()
    monkeypatch.setattr(gc.llm, "estructurado", nube)
    monkeypatch.setattr(gc, "registrar_uso", registrar)
    monkeypatch.setattr(gc, "log_evento", eventos)
    return servidor, nube, registrar, eventos


def test_ollama_exitoso_registra_consumo(entorno):
    servidor, nube, registrar, eventos = entorno
    e = gc.estado_inicial(CONSULTA, USUARIO)
    resultado = gc.clasificar(e)

    solicitud = servidor.call_args.args[0]
    assert str(solicitud.url) == "http://localhost:11434/api/chat"
    assert solicitud.extensions["timeout"]["read"] == 20
    entrada = json.loads(solicitud.content)
    assert entrada["model"] == "qwen2.5:3b"
    assert entrada["format"] == gc.Clasificacion.model_json_schema()
    assert entrada["messages"][-1]["content"] == f"<consulta>\n{CONSULTA}\n</consulta>"
    assert resultado["clasificacion"] == SALIDA
    uso, = resultado["uso"]
    assert (uso.nodo, uso.modelo, uso.tokens_in, uso.tokens_out, uso.costo_usd) == (
        "clasificar", "ollama:qwen2.5:3b", 120, 25, 0,
    )
    assert uso.duracion_ms >= 0
    registrar.assert_called_once_with(e, [uso])
    nube.assert_not_called()
    eventos.assert_not_called()


@pytest.mark.parametrize(("fallo", "motivo", "registra_local"), [
    (httpx.ReadTimeout(CONSULTA), "timeout", False),
    (httpx.Response(503, text=CONSULTA), "error_http", False),
    (httpx.Response(200, text="{"), "respuesta_o_configuracion_invalida", False),
    ("{", "salida_invalida", True),
    (json.dumps({**SALIDA, "intencion": "otra"}), "salida_invalida", True),
])
def test_fallo_local_usa_respaldo(entorno, fallo, motivo, registra_local):
    servidor, nube, registrar, eventos = entorno
    if isinstance(fallo, Exception):
        servidor.side_effect = fallo
    elif isinstance(fallo, httpx.Response):
        servidor.return_value = fallo
    else:
        servidor.return_value = httpx.Response(200, json={
            "message": {"content": fallo}, "prompt_eval_count": 120, "eval_count": 25,
        })
    e = gc.estado_inicial(CONSULTA, USUARIO)
    resultado = gc.clasificar(e)

    assert resultado["clasificacion"] == SALIDA
    assert nube.call_args.args == (
        "clasificar", gc.prompts.CLASIFICADOR.format(codigos=", ".join(gc.CODIGOS_VARIANTE)),
        f"<consulta>\n{CONSULTA}\n</consulta>", gc.Clasificacion, e["request_id"],
    )
    assert [u.modelo for u in resultado["uso"]] == (
        ["ollama:qwen2.5:3b", "gpt-5.4-mini"] if registra_local else ["gpt-5.4-mini"]
    )
    assert registrar.call_count == len(resultado["uso"])
    eventos.assert_called_once_with(evento="clasificador_respaldo", request_id=e["request_id"], motivo=motivo)


@pytest.mark.parametrize("consulta", [
    "¿Cuál es el PRECIO?", "Pedí una Cotización", "Quiero cotizar el B2",
    "¿CUÁNTO   SALE el B2?", "¿Cuánto cuesta?", "¿Hay stock?",
    "¿Hay Go2 AIR y PRO para entrega inmediata?", "¿Disponibilidad para entrega?",
    "What's the price of a B2?", "Can I get a quote?",
])
def test_barrera_precio_activa_en_modo_local(entorno, consulta):
    _, nube, _, eventos = entorno
    e = gc.estado_inicial(consulta, USUARIO)
    resultado = gc.clasificar(e)
    assert gc.ruta_intencion(resultado) == "respuesta_fija"
    assert resultado["clasificacion"]["intencion"] == "precio"
    eventos.assert_called_once_with(evento="clasificador_barrera_precio", request_id=e["request_id"],
                                   motivo=resultado["clasificacion"]["motivo"])
    nube.assert_not_called()


@pytest.mark.parametrize("consulta", [
    CONSULTA, "¿Cuánto pesa?", "¿Cuál es la disponibilidad de documentación?",
    "¿Cómo funciona el procesamiento de cotizacionesHistóricas?",
    "¿Cuál es la configuración de entrega del mensaje?", "¿Qué significa blockquote?",
])
def test_barrera_precio_ignora_coincidencias_parciales(entorno, consulta):
    _, _, _, eventos = entorno
    assert gc.clasificar(gc.estado_inicial(consulta, USUARIO))["clasificacion"] == SALIDA
    eventos.assert_not_called()


def test_barrera_precio_tambien_aplica_despues_del_respaldo(entorno):
    servidor, _, _, eventos = entorno
    servidor.side_effect = httpx.ReadTimeout("simulado")
    resultado = gc.clasificar(gc.estado_inicial("¿Hay stock?", USUARIO))
    assert resultado["clasificacion"]["intencion"] == "precio"
    assert [llamada.kwargs["evento"] for llamada in eventos.call_args_list] == [
        "clasificador_respaldo", "clasificador_barrera_precio",
    ]


@pytest.mark.parametrize("proveedor", [None, "openai"])
def test_openai_sin_barrera_ni_llamada_local(entorno, monkeypatch, proveedor):
    servidor, nube, _, eventos = entorno
    if proveedor is None:
        monkeypatch.delenv("CLASIFICADOR_PROVEEDOR")
    else:
        monkeypatch.setenv("CLASIFICADOR_PROVEEDOR", proveedor)
    assert gc.clasificar(gc.estado_inicial("¿Hay stock?", USUARIO))["clasificacion"] == SALIDA
    assert nube.call_count == 1
    servidor.assert_not_called()
    eventos.assert_not_called()


def test_guard_bloquea_antes_de_ollama(entorno, monkeypatch):
    servidor, nube, _, _ = entorno
    monkeypatch.setattr(gc, "validar_sesion", lambda usuario: None)
    monkeypatch.setattr(gc, "finalizar", lambda e: {})
    resultado = gc.construir_grafo().invoke(gc.estado_inicial("?", USUARIO))
    assert resultado["estado"] == "failed"
    servidor.assert_not_called()
    nube.assert_not_called()


def test_modelos_ollama_cuestan_cero():
    assert costo_usd("ollama:qwen2.5:3b", 1_000_000, 1_000_000) == 0
    assert costo_usd("desconocido", 1_000_000, 1_000_000) == 17.5
