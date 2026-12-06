import json
from contextlib import nullcontext
from unittest.mock import Mock, mock_open

import httpx
import pytest

from scripts import evaluar_embeddings_locales as benchmark


@pytest.mark.parametrize("numpy", [False, True])
def test_coseno_ranking_y_filtro(monkeypatch, numpy):
    if numpy and benchmark.np is None:
        pytest.skip("NumPy no está instalado")
    if not numpy:
        monkeypatch.setattr(benchmark, "np", None)
    indice = benchmark.IndiceCoseno({4: [9, 0], 3: [1, 0], 2: [1, 1], 1: [-2, 0]})
    assert list(indice.ranking([2, 0], {1, 2, 3, 4})) == [3, 4, 2, 1]
    assert indice.ranking([2, 0], {1, 2, 4}) == pytest.approx({4: 1, 2: 2 ** -0.5, 1: -1})
    with pytest.raises(ValueError, match="dimensión"):
        indice.ranking([1], {1})
    with pytest.raises(ValueError, match="norma"):
        indice.ranking([0, 0], {1})
    monkeypatch.setattr(benchmark, "K_CANDIDATOS", 2)
    assert list(indice.ranking([2, 0], {1, 2, 3, 4})) == [3, 4]


@pytest.mark.parametrize(("modelo", "consulta", "prefijo"), [
    ("nomic-embed-text", False, "search_document: "),
    ("nomic-embed-text:latest", True, "search_query: "),
    ("bge-m3", False, ""),
    ("bge-m3", True, ""),
])
def test_lotes_y_prefijos(monkeypatch, modelo, consulta, prefijo):
    monkeypatch.setattr(benchmark, "LOTE", 2)
    entradas = []

    def responder(request):
        assert request.url.path == "/api/embed"
        datos = json.loads(request.content)
        assert datos["model"] == modelo
        assert datos["truncate"] is False
        entradas.append(datos["input"])
        return httpx.Response(200, json={"embeddings": [[1, 2]] * len(datos["input"])})

    with httpx.Client(base_url="http://localhost", transport=httpx.MockTransport(responder)) as cliente:
        assert benchmark.embeber_local(cliente, modelo, ["a", "b", "c"], consulta=consulta) == [[1, 2]] * 3
    assert entradas == [[prefijo + "a", prefijo + "b"], [prefijo + "c"]]


def test_evaluacion_reutiliza_fts_y_mapea_fragmentos(monkeypatch):
    fragmentos = [
        dict(id=1, fuente_id="S01", contenido="frase", variantes=[], nivel_acceso="publico", embedding="[0,1]"),
        dict(id=2, fuente_id="S02", contenido="otro", variantes=["B2"], nivel_acceso="publico", embedding="[1,0]"),
        dict(id=3, fuente_id="S03", contenido="ajeno", variantes=["G1"], nivel_acceso="publico", embedding="[1,0]"),
    ]
    consulta = dict(id="Q1", tipo="codigo_exacto", documento_esperado="S01", frase_esperada="frase",
                    variantes=["B2"], consulta_busqueda="B2", consulta="¿Dónde?")
    consultas = [consulta, {**consulta, "id": "Q2", "frase_esperada": "ausente"},
                 {**consulta, "id": "Q3", "tipo": "sin_respuesta", "documento_esperado": None,
                  "frase_esperada": None}]
    conn = Mock()
    conn.execute.return_value.fetchall.return_value = fragmentos
    conn.execute.return_value.fetchone.return_value = {"textual": [1, 2]}
    monkeypatch.setattr(benchmark, "conectar", lambda: nullcontext(conn))
    nube = Mock(return_value=([[1, 0]], 7))
    monkeypatch.setattr(benchmark, "embeber", nube)
    local = Mock(side_effect=[[[1, 0], [0, 1], [1, 0]], [[1, 0]]])
    monkeypatch.setattr(benchmark, "embeber_local", local)
    monkeypatch.setattr(benchmark, "tamanos_modelos", lambda _: {"nomic-embed-text:latest": 100})
    resultados, modelos = benchmark.evaluar(consultas, ["nomic-embed-text"], Mock())
    assert conn.execute.call_count == 4
    assert conn.execute.call_args_list[0].args[0].endswith("READ ONLY")
    corpus_sql, corpus_params = conn.execute.call_args_list[1].args
    assert "v.vigente" in corpus_sql and "c.embedding::text" in corpus_sql
    assert corpus_params == {"niveles": ["publico", "interno_comercial", "interno_tecnico"], "variantes": None}
    fts_sql, fts_params = conn.execute.call_args_list[2].args
    assert "c.variantes &&" in fts_sql and "to_tsquery('simple'" in fts_sql
    assert fts_params["variantes"] == ["B2"] and fts_params["lim"] == 30
    nube.assert_called_once_with(["B2 ¿Dónde?"])
    assert local.call_args_list[0].args[2] == ["frase", "otro", "ajeno"]
    assert local.call_args_list[1].args[2] == ["B2 ¿Dónde?"]
    assert local.call_args_list[1].kwargs == {"consulta": True}
    assert len(resultados) == 12
    por_modo = {r["modo"]: r for r in resultados if r["id"] == "Q1"}
    assert por_modo["solo_vector_openai"]["primer_acierto"] == 2
    assert por_modo["solo_vector_local"]["primer_acierto"] == 1
    assert por_modo["hibrida_local"]["fragmentos"][0] == {
        "chunk_id": 1, "fuente_id": "S01", "puntaje": pytest.approx(2 / 61),
    }
    assert {f["chunk_id"] for r in resultados for f in r["fragmentos"]} == {1, 2}
    assert {r["id"] for r in resultados if r["dataset_invalido"]} == {"Q2"}
    assert all(r["primer_acierto"] is None for r in resultados if r["id"] == "Q3")
    assert modelos[0]["tokens"] == 7
    assert modelos[1]["dimension"] == 2 and modelos[1]["tamano_bytes"] == 100
    informe = benchmark.resumen(resultados, modelos, "fecha")
    assert "| solo_vector_openai | Código exacto | 1 | 0.0000 | 1.0000 | 1.0000 | 0.5000 |" in informe
    assert "Etiquetas inválidas · Q2." in informe


def test_tags_opcional():
    def responder(request):
        assert request.url.path == "/api/tags"
        return httpx.Response(404)

    with httpx.Client(base_url="http://localhost", transport=httpx.MockTransport(responder)) as cliente:
        assert benchmark.tamanos_modelos(cliente) == {}


def test_cli_escribe_jsonl_e_informe(monkeypatch):
    entrada = mock_open(read_data='{"id": "Q1"}\n')
    salida = mock_open()
    informe = Mock()

    def abrir(ruta, modo="r", **kwargs):
        if modo == "r":
            assert ruta.name == "consultas.jsonl"
            return entrada()
        assert modo == "x"
        assert ruta.parent == benchmark.SALIDA / "benchmark"
        assert ruta.name.startswith("resultados_embeddings_") and ruta.suffix == ".jsonl"
        return salida()

    monkeypatch.setattr(benchmark.Path, "open", abrir)
    monkeypatch.setattr(benchmark.Path, "write_text", informe)
    monkeypatch.setattr(benchmark.sys, "argv", ["evaluar_embeddings_locales.py"])
    monkeypatch.setenv("OLLAMA_URL", "http://localhost:11434")
    monkeypatch.setenv("OLLAMA_TIMEOUT_S", "20")
    monkeypatch.setattr(benchmark.httpx, "Client", lambda **_: nullcontext("ollama"))
    evaluar = Mock(return_value=([{"id": "Q1", "dataset_invalido": False}], []))
    monkeypatch.setattr(benchmark, "evaluar", evaluar)

    benchmark.main()

    evaluar.assert_called_once_with([{"id": "Q1"}], ["nomic-embed-text", "bge-m3"], "ollama")
    cabecera, consulta = [json.loads(c.args[0]) for c in salida().write.call_args_list]
    assert cabecera["registro"] == "metadatos" and cabecera["rol"] == "ingenieria"
    assert consulta["id"] == "Q1"
    assert "[MEDIR]" in informe.call_args.args[0]
