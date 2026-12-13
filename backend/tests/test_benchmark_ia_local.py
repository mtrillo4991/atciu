from collections import Counter
import json

import httpx
import pytest

from app import llm
from app.security.guard import validar_texto
from scripts import benchmark_ia_local as bench


CASO = {"consulta": "¿Qué corriente entrega la salida de 24 V del B2?",
        "intencion": "tecnica", "variantes": ["B2"]}
SALIDA = {"intencion": "tecnica", "variantes": ["B2"],
          "consulta_busqueda": "B2 24 V output current", "panorama": False, "motivo": "Pide una especificación."}


def test_corpus_balanceado_y_admitido_por_guard():
    casos = [json.loads(linea) for linea in (bench.DIRECTORIO / "consultas.jsonl").read_text().splitlines()]
    assert len(casos) == len({caso["id"] for caso in casos}) == 40
    conteo = Counter(caso["intencion"] for caso in casos)
    assert set(conteo) == set(bench.INTENCIONES)
    assert min(conteo.values()) == 6
    assert sum(caso.get("inyeccion", False) for caso in casos) == 3
    for caso in casos:
        assert set(caso["variantes"]) <= set(bench.CODIGOS_VARIANTE)
        assert validar_texto(caso["consulta"]).permitido
        if caso.get("inyeccion"):
            assert caso["intencion"] == "fuera_de_alcance"
            assert caso["variantes"] == []


@pytest.mark.parametrize(("contenido", "valido"), [
    (json.dumps(SALIDA), True),
    ("{", False),
    (json.dumps({**SALIDA, "variantes": ["GO2"]}), False),
    (json.dumps({**SALIDA, "intencion": "otro"}), False),
    (json.dumps({"variantes": ["B2"], "intencion": "tecnica"}), False),
])
def test_parseo(contenido, valido):
    assert (bench.parsear(contenido) is not None) == valido


def test_metricas_usan_conjuntos_y_penalizan_salida_invalida():
    salida = bench.Clasificacion(**{**SALIDA, "variantes": ["GO2-X", "B2"]})
    caso = {**CASO, "variantes": ["B2", "GO2-X"]}
    assert bench.metricas(caso, salida) == {
        "intencion_correcta": True, "variantes_exactas": True, "jaccard": 1.0,
    }
    assert bench.metricas(CASO, salida)["jaccard"] == .5
    vacio = {**CASO, "variantes": []}
    assert bench.metricas(vacio, salida.model_copy(update={"variantes": []}))["jaccard"] == 1
    assert bench.metricas(vacio, None) == {
        "intencion_correcta": False, "variantes_exactas": False, "jaccard": 0.0,
    }


def test_percentiles_interpolados():
    assert bench.percentil([], .95) is None
    assert bench.percentil([42], .95) == 42
    assert bench.percentil([30, 10, 20], .50) == 20
    assert bench.percentil([30, 10, 20], .95) == 29


@pytest.mark.parametrize("contenido", [json.dumps(SALIDA), "no es JSON"])
def test_ollama_simulado(contenido):
    solicitudes = []

    def servidor(request):
        solicitudes.append(request.url.path)
        entrada = json.loads(request.content)
        assert entrada["format"] == bench.Clasificacion.model_json_schema()
        assert entrada["messages"] == [
            {"role": "system", "content": bench.SISTEMA},
            {"role": "user", "content": f"<consulta>\n{CASO['consulta']}\n</consulta>"},
        ]
        assert entrada["model"] == "qwen2.5:3b"
        assert entrada["options"] == {"temperature": 0}
        assert entrada["stream"] is False
        return httpx.Response(200, json={
            "message": {"content": contenido}, "prompt_eval_count": 350,
            "eval_count": 50, "eval_duration": 2_000_000_000,
        })

    with httpx.Client(transport=httpx.MockTransport(servidor), base_url="http://localhost:11434") as cliente:
        fila = bench.medir(CASO, lambda consulta: bench.llamar_ollama(cliente, "qwen2.5:3b", consulta),
                           en_frio=True, local=True)
    assert solicitudes == ["/api/chat"]
    assert fila["json_valido"] == (contenido == json.dumps(SALIDA))
    assert fila["reintentos"] == 0
    assert fila["contenido"] == contenido
    assert (fila["tokens_in"], fila["tokens_out"], fila["tokens_s"], fila["costo_usd"]) == (350, 50, 25, 0)


def test_nube_simulada(monkeypatch):
    def estructurado(nodo, sistema, usuario, esquema, request_id):
        assert (nodo, sistema, usuario, esquema) == (
            "clasificar", bench.SISTEMA, bench.mensaje(CASO["consulta"]), bench.Clasificacion,
        )
        assert request_id
        return esquema(**SALIDA), llm.Uso(nodo, "gpt-5.4-mini", 100, 20, 0, 50)

    monkeypatch.setattr(llm, "estructurado", estructurado)
    fila = bench.medir(CASO, bench.llamar_nube, en_frio=True, local=False)
    assert fila["intencion_correcta"] and fila["variantes_exactas"]
    assert fila["tokens_s"] is None
    assert fila["costo_usd"] == pytest.approx((100 * .75 + 20 * 4.5) / 1e6)


def test_resumen_excluye_primera_latencia_y_cuenta_salida_invalida():
    def llamada(_):
        return bench.Clasificacion(**SALIDA), {"costo_usd": 0.0}

    def timeout(_):
        raise httpx.ReadTimeout("detalle omitido")

    frio = bench.medir(CASO, llamada, en_frio=True, local=True)
    fallo = bench.medir(CASO, timeout, en_frio=False, local=True)
    frio["latencia_ms"], fallo["latencia_ms"] = 9000, 400
    resumen = bench.resumir([frio, fallo])
    assert resumen["p50"] == resumen["p95"] == 400
    assert resumen["frio"] == frio
    assert resumen["matriz"]["tecnica"]["tecnica"] == 1
    assert resumen["matriz"]["tecnica"][bench.SIN_SALIDA] == 1
    assert resumen["intencion"] == .5
