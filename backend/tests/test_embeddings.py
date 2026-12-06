from collections import OrderedDict
from unittest.mock import Mock

import pytest

from app.rag import embeddings


@pytest.fixture
def proveedor(monkeypatch):
    embeber = Mock(side_effect=lambda textos: ([[1.0, 2.0]], 5))
    monkeypatch.setattr(embeddings, "embeber", embeber)
    monkeypatch.setattr(embeddings, "_cache_consultas", OrderedDict())
    monkeypatch.setattr(embeddings, "_CACHE_MAX", 2)
    return embeber


def test_acierto_devuelve_cero_tokens_y_expira(monkeypatch, proveedor):
    reloj = Mock(return_value=100.0)
    monkeypatch.setattr(embeddings, "monotonic", reloj)

    vector, tokens = embeddings.embeber_consulta("Go2")
    assert tokens == 5
    vector[0] = 0
    assert embeddings.embeber_consulta("Go2") == ([1.0, 2.0], 0)
    proveedor.assert_called_once_with(["Go2"])

    reloj.return_value += embeddings._CACHE_TTL_S
    assert embeddings.embeber_consulta("Go2") == ([1.0, 2.0], 5)
    assert proveedor.call_count == 2


def test_cache_desaloja_la_consulta_menos_reciente(proveedor):
    for consulta in ("Go2", "B2", "Go2", "G1"):
        embeddings.embeber_consulta(consulta)

    assert embeddings.embeber_consulta("Go2")[1] == 0
    assert embeddings.embeber_consulta("B2")[1] == 5
    assert proveedor.call_count == 4


def test_cache_no_guarda_fallos(proveedor):
    proveedor.side_effect = [ValueError("fallo"), ([[1.0]], 5)]
    with pytest.raises(ValueError, match="fallo"):
        embeddings.embeber_consulta("B2")
    assert embeddings.embeber_consulta("B2") == ([1.0], 5)
