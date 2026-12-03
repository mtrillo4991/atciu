from contextlib import nullcontext
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from streamlit.testing.v1 import AppTest

import streamlit_app
from app.security.autenticacion import MENSAJE_LOGIN, MENSAJE_SESION, SesionRevocada


@pytest.mark.parametrize("estado", ["completed", "needs_evidence", "failed"])
def test_render_respuesta_neutraliza_imagenes_y_enlaces_y_conserva_cita(monkeypatch, estado):
    st = Mock()
    st.expander.return_value = nullcontext()
    monkeypatch.setattr(streamlit_app, "st", st)
    carga = "![imagen](https://example.invalid/x.png) [clic](https://example.invalid/)"
    fuente = SimpleNamespace(chunk_id=7, fuente_id="F01", titulo="Manual", seccion="Montaje",
                             es_secundaria=False, origen="publico", nivel_acceso="publico",
                             url="https://example.invalid/manual", contenido="Ficha técnica")
    streamlit_app.render_respuesta({
        "respuesta": f"**Dato** [c:7]\n{carga}", "advertencias": [carga],
        "citas": [7], "evidencias": [fuente], "estado": estado,
        "meta": {"intencion": "técnica", "ms": 1, "tokens": 2, "costo": 0, "request_id": "prueba"},
    })
    escapada = "\\!\\[imagen\\]\\(https://example.invalid/x.png\\) \\[clic\\]\\(https://example.invalid/\\)"
    esperado = f"**Dato** **\\[1\\]**\n{escapada}"
    metodo = st.markdown if estado == "completed" else st.warning
    metodo.assert_any_call(esperado)
    if estado != "failed":
        st.caption.assert_any_call(f"⚠️ {escapada}")
        st.markdown.assert_any_call("**[1] F01** — Manual · Montaje · [abrir](https://example.invalid/manual)")


def test_markdown_seguro_no_deja_sintaxis_de_imagen_ni_enlace():
    from app.security.markdown_seguro import markdown_seguro
    import re
    salida = markdown_seguro("![x](http://a/b.png) [y](http://c) <http://d> **ok**\n- item")
    assert not re.search(r"(?<!\\)!(?<!\\)\[", salida) and "](" not in salida.replace("\\]\\(", "")
    assert "**ok**" in salida and "\n- item" in salida


def test_sesion_revocada_limpia_historial_y_avisa(monkeypatch):
    def revocar(_):
        raise SesionRevocada(MENSAJE_SESION)

    monkeypatch.setattr("app.security.autenticacion.validar_sesion", revocar)
    app = AppTest.from_file(streamlit_app.__file__)
    app.session_state["usuario"] = {"id": 7, "rol": "ingenieria"}
    app.session_state["historial"] = [{"respuesta": "Contenido de la sesión anterior"}]
    app.run()
    assert not app.exception
    assert "usuario" not in app.session_state
    assert "historial" not in app.session_state
    assert app.warning[0].value == MENSAJE_SESION


def test_login_muestra_error_generico(monkeypatch):
    monkeypatch.setattr("app.security.autenticacion.autenticar", lambda *_: None)
    monkeypatch.setattr("time.sleep", lambda _: None)
    app = AppTest.from_file(streamlit_app.__file__)
    app.run()
    app.text_input[0].set_value("demo")
    app.text_input[1].set_value("incorrecta")
    app.button[0].click().run()
    assert not app.exception
    assert app.error[0].value == MENSAJE_LOGIN


def test_error_de_consulta_sobrevive_al_rerun(monkeypatch):
    monkeypatch.setattr("app.security.autenticacion.validar_sesion", lambda _: None)
    stream = Mock(side_effect=RuntimeError("detalle privado"))
    monkeypatch.setattr("app.graph.consulta.grafo", lambda: SimpleNamespace(stream=stream))
    app = AppTest.from_file(streamlit_app.__file__)
    app.session_state["usuario"] = {"id": 7, "username": "demo", "nombre": "Demo", "rol": "comercial"}
    app.session_state["historial"] = []
    app.run()
    app.chat_input[0].set_value("¿Qué corriente da el B2?").run()

    assert not app.exception
    stream.assert_called_once()
    request_id = stream.call_args.args[0]["request_id"]
    assert app.session_state["historial"][0]["meta"]["request_id"] == request_id
    assert len(app.error) == 1
    assert request_id in app.error[0].value and "detalle privado" not in app.error[0].value
    next(boton for boton in app.button if boton.label == "Nueva conversación").click().run()
    assert not app.error
