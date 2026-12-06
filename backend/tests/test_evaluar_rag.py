from contextlib import nullcontext
from unittest.mock import Mock

import pytest

from app.rag import busqueda
from scripts import evaluar_rag as evaluacion


def evidencia(fuente="S01", contenido="El MÓDULO\n  de cómputo", score=0.02):
    return busqueda.Evidencia(1, fuente, "", None, None, contenido, "publico", "", False, [], score)


def test_texto_de_busqueda_preserva_ambas_partes():
    assert busqueda.texto_busqueda("B2 runtime", "¿Cuánto dura?") == "B2 runtime ¿Cuánto dura?"
    assert busqueda.texto_busqueda("", "Batería") == " Batería"


def test_valida_frases_en_cualquier_fragmento_de_las_fuentes_esperadas():
    base = {"tipo": "resto", "documento_esperado": ["F01", "F05"], "frase_esperada": "mo\u0301dulo A"}
    consultas = [
        {**base, "id": "valida"},
        {**base, "id": "otra_fuente", "documento_esperado": "F02"},
        {**base, "id": "fuente_ausente", "documento_esperado": "F99"},
        {**base, "id": "frase_ausente", "frase_esperada": "módulo A módulo B"},
        {**base, "id": "vacia", "frase_esperada": " "},
        {"id": "negativa", "tipo": "sin_respuesta", "documento_esperado": None, "frase_esperada": None},
    ]
    fragmentos = [
        {"fuente_id": "F01", "contenido": "Otra sección"},
        {"fuente_id": "F05", "contenido": "MÓDULO\n  A"},
        {"fuente_id": "F05", "contenido": "Módulo B"},
        {"fuente_id": "F02", "contenido": "Sin coincidencia"},
    ]
    assert evaluacion.consultas_invalidas(consultas, iter(fragmentos)) == {
        "otra_fuente", "fuente_ausente", "frase_ausente", "vacia",
    }


@pytest.mark.parametrize(("fuentes", "frase", "esperado"), [
    ("S01", "mo\u0301dulo de cómputo", True),
    (["F01", "S01"], "módulo de cómputo", True),
    (["F01"], "módulo de cómputo", False),
    ("S01", "módulo de red", False),
    (None, None, False),
    ("S01", "  ", False),
])
def test_acierto_exige_documento_y_frase(fuentes, frase, esperado):
    assert evaluacion.es_acierto(evidencia(), fuentes, frase) is esperado


def test_rango_y_metricas():
    q = {"documento_esperado": "S01", "frase_esperada": "módulo de cómputo"}
    assert evaluacion.primer_acierto([evidencia("S02"), evidencia(), evidencia()], q) == 2
    assert evaluacion.primer_acierto([], q) is None
    assert evaluacion.metricas([1, 3, 10, 11, None]) == pytest.approx(
        {"hit@1": 1 / 5, "hit@3": 2 / 5, "hit@10": 3 / 5, "MRR": (1 + 1 / 3 + 1 / 10) / 5})
    assert set(evaluacion.metricas([]).values()) == {None}


def test_resumen_desglosa_tipos_y_excluye_etiquetas_invalidas():
    base = {"dataset_invalido": False, "primer_acierto": None, "mejor_puntaje": None}
    casos = [
        {**base, "id": "Q01", "tipo": "codigo_exacto", "primer_acierto": 1},
        {**base, "id": "Q02", "tipo": "parafraseada", "primer_acierto": 2},
        {**base, "id": "Q03", "tipo": "resto"},
        {**base, "id": "Q04", "tipo": "resto", "dataset_invalido": True},
        {**base, "id": "Q05", "tipo": "sin_respuesta", "mejor_puntaje": 0.02},
    ]
    resultados = [{**caso, "modo": modo} for modo in busqueda.MODOS_BUSQUEDA for caso in casos]
    informe = evaluacion.resumen(resultados, 7, "fecha")
    assert "Dataset inválido · 1 consultas (Q04)." in informe
    for modo in busqueda.MODOS_BUSQUEDA:
        assert f"| {modo} | Total | 3 | 0.3333 | 0.6667 | 0.6667 | 0.5000 |" in informe
        assert f"| {modo} | Código exacto | 1 | 1.0000 | 1.0000 | 1.0000 | 1.0000 |" in informe
        assert f"| {modo} | Parafraseada | 1 | 0.0000 | 1.0000 | 1.0000 | 0.5000 |" in informe
        assert f"| {modo} | Resto | 1 | 0.0000 | 0.0000 | 0.0000 | 0.0000 |" in informe
        assert f"| Q05 | {modo} | 0.020000 |" in informe
    assert "| hibrida | Total | 0 | — | — | — | — |" in evaluacion.resumen([], 0, "fecha")


@pytest.mark.parametrize(("modo", "ramas", "ids"), [
    ("hibrida", ("vectorial", "textual"), [2, 1, 3]),
    ("solo_texto", ("textual",), [2, 3]),
    ("solo_vector", ("vectorial",), [1, 2]),
])
def test_busqueda_preserva_filtros_y_orden_rrf(monkeypatch, modo, ramas, ids):
    conn = Mock()
    rankings = {"vectorial": [1, 2], "textual": [2, 3]}
    conn.execute.return_value.fetchone.return_value = {rama: rankings[rama] for rama in ramas}
    conn.execute.return_value.fetchall.return_value = [
        dict(id=i, fuente_id="S01", titulo="", url=None, seccion=None, contenido=str(i),
             nivel_acceso="publico", origen="", es_secundaria=False, variantes=[]) for i in reversed(ids)
    ]
    embeber = Mock(return_value=([1.0], 7))
    monkeypatch.setattr(busqueda, "conectar", lambda: nullcontext(conn))
    monkeypatch.setattr(busqueda, "embeber_consulta", embeber)
    kwargs = {} if modo == "hibrida" else {"modo": modo}
    evidencias, tokens = busqueda.buscar("B2 docking", "ingenieria", variantes=["B2"], **kwargs)
    assert [ev.chunk_id for ev in evidencias] == ids
    assert [ev.score for ev in evidencias] == pytest.approx(
        [sum(1 / (60 + rankings[rama].index(i) + 1) for rama in ramas if i in rankings[rama]) for i in ids])
    assert tokens == (0 if modo == "solo_texto" else 7)
    assert embeber.call_count == (0 if modo == "solo_texto" else 1)
    candidatos, detalle = conn.execute.call_args_list
    sql, params = candidatos.args
    assert sql.count("and v.vigente") == len(ramas)
    assert sql.count("c.nivel_acceso = any") == len(ramas)
    assert sql.count("c.variantes &&") == len(ramas)
    assert ("ts_rank" in sql) == ("textual" in ramas)
    assert ("<=>" in sql) == ("vectorial" in ramas)
    assert params["variantes"] == ["B2"]
    assert params["niveles"] == ["publico", "interno_comercial", "interno_tecnico"]
    assert detalle.args[1] == (ids, params["niveles"])


def test_hibrida_degrada_a_texto_si_falla_embedding(monkeypatch):
    conn = Mock()
    conn.execute.return_value.fetchone.return_value = {"textual": []}
    monkeypatch.setattr(busqueda, "conectar", lambda: nullcontext(conn))
    monkeypatch.setattr(busqueda, "embeber_consulta", Mock(side_effect=RuntimeError))
    assert busqueda.buscar("B2", "ingenieria") == ([], 0)
    assert "as textual" in conn.execute.call_args.args[0]
    assert "as vectorial" not in conn.execute.call_args.args[0]


def test_solo_vector_sin_embedding_no_ejecuta_busqueda_textual(monkeypatch):
    conectar = Mock()
    monkeypatch.setattr(busqueda, "conectar", conectar)
    assert busqueda.buscar("B2", "ingenieria", modo="solo_vector", usar_embeddings=False) == ([], 0)
    conectar.assert_not_called()
    with pytest.raises(ValueError, match="Modo de búsqueda desconocido"):
        busqueda.buscar("B2", "ingenieria", modo="otro")

