from unittest.mock import Mock

import pytest
from pydantic import BaseModel

from app import llm


class Salida(BaseModel):
    valor: str


@pytest.mark.parametrize("nodo,verbosidad_default,esfuerzo_default", [
    ("clasificar", "low", "none"), ("evaluar_evidencia", "low", "none"),
    ("redactar", None, "low"), ("extraer_parametros", None, "low"),
])
@pytest.mark.parametrize("configurado", [False, True])
def test_estructurado_configura_responses_por_nodo(monkeypatch, nodo, verbosidad_default, esfuerzo_default,
                                                 configurado):
    cliente = Mock()
    salida = Salida(valor="prueba")
    cliente.responses.parse.return_value = Mock(
        output_parsed=salida, usage=Mock(input_tokens=20, output_tokens=5),
    )
    monkeypatch.setattr(llm, "cliente", lambda: cliente)
    monkeypatch.setattr(llm, "log_evento", Mock())
    prefijo = f"LLM_{nodo.upper()}"
    monkeypatch.setenv(f"{prefijo}_REASONING_EFFORT", "medium" if configurado else "")
    monkeypatch.setenv(f"{prefijo}_VERBOSITY", "high" if configurado else "")

    resultado, _ = llm.estructurado(nodo, "sistema", "usuario", Salida, "CON-prueba")

    assert resultado == salida
    cliente.responses.parse.assert_called_once()
    kwargs = cliente.responses.parse.call_args.kwargs
    assert kwargs["reasoning"] == {"effort": "medium" if configurado else esfuerzo_default}
    verbosidad = "high" if configurado else verbosidad_default
    assert kwargs.get("text") == ({"verbosity": verbosidad} if verbosidad else None)
    assert kwargs["text_format"] is Salida


@pytest.mark.parametrize("opcion,esperado", [(None, False), ("false", False), ("true", True), ("error", False)])
def test_estructurado_configura_almacenamiento(monkeypatch, opcion, esperado):
    if opcion is None:
        monkeypatch.delenv("OPENAI_STORE", raising=False)
    else:
        monkeypatch.setenv("OPENAI_STORE", opcion)
    cliente = Mock()
    cliente.responses.parse.return_value = Mock(
        output_parsed=Salida(valor="prueba"), usage=Mock(input_tokens=20, output_tokens=5),
    )
    monkeypatch.setattr(llm, "cliente", lambda: cliente)
    monkeypatch.setattr(llm, "log_evento", Mock())

    llm.estructurado("clasificar", "sistema", "usuario", Salida, "CON-prueba")

    cliente.responses.parse.assert_called_once()
    assert cliente.responses.parse.call_args.kwargs["store"] is esperado
