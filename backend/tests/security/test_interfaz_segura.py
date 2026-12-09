from contextlib import nullcontext
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from streamlit.testing.v1 import AppTest

import streamlit_app
from app.security.autenticacion import MENSAJE_LOGIN, MENSAJE_SESION, SesionRevocada


@pytest.mark.parametrize("respuesta, citas, esperado", [
    pytest.param("Dato [c:162] y otro [c:606].", [606, 162],
                 r"Dato **\[1\]** y otro **\[2\]**.", id="orden-de-citas"),
    pytest.param("Dato [c:999] y otro [c:606].", [606],
                 r"Dato y otro **\[1\]**.", id="id-desconocido"),
    pytest.param("**Dato** (nominal)\n- detalle", [],
                 r"**Dato** \(nominal\)" "\n- detalle", id="sin-citas"),
    pytest.param("![x](http://evil.invalid/a.png) [clic](http://evil.invalid/) [c:606]", [606],
                 r"\!\[x\]\(http://evil.invalid/a.png\) \[clic\]\(http://evil.invalid/\) **\[1\]**",
                 id="imagen-y-enlace"),
])
def test_numerar_citas(respuesta, citas, esperado):
    assert streamlit_app.numerar_citas(respuesta, citas) == esperado


@pytest.mark.parametrize("respuesta, citas, esperado", [
    pytest.param("[c:162] [c:606]", [606, 162], [162, 606], id="primera-aparicion"),
    pytest.param("[c:162] [c:606] [c:162]", [606, 162, 162], [162, 606], id="repetidos"),
    pytest.param("[c:162]", [606, 162, 7, 606], [162, 606, 7], id="ausentes-del-texto"),
    pytest.param("[c:999] [c:162]", [162], [162], id="id-desconocido"),
])
def test_orden_citas(respuesta, citas, esperado):
    assert streamlit_app.orden_citas(respuesta, citas) == esperado


def test_render_respuesta_alinea_numeros_del_texto_y_las_fuentes(monkeypatch):
    st = Mock()
    st.expander.return_value = nullcontext()
    monkeypatch.setattr(streamlit_app, "st", st)
    evidencias = [
        SimpleNamespace(chunk_id=cid, fuente_id=f"F{cid}", titulo=titulo, seccion="Montaje",
                        es_secundaria=False, origen="publico", nivel_acceso="publico",
                        url=None, contenido="Ficha técnica")
        for cid, titulo in [(606, "Manual"), (162, "Ficha"), (7, "Anexo")]
    ]
    streamlit_app.render_respuesta({
        "respuesta": "Dato [c:162], otro [c:606] y otra vez [c:162].",
        "advertencias": [], "citas": [606, 7, 162], "evidencias": evidencias, "estado": "completed",
        "meta": {"intencion": "técnica", "ms": 1, "tokens": 2, "costo": 0, "request_id": "prueba"},
    })

    st.expander.assert_called_once_with("Fuentes citadas (3)", expanded=False)
    assert [llamada.args[0] for llamada in st.markdown.call_args_list] == [
        r"Dato **\[1\]**, otro **\[2\]** y otra vez **\[1\]**.",
        "**[1] F162** — Ficha · Montaje",
        "**[2] F606** — Manual · Montaje",
        "**[3] F7** — Anexo · Montaje",
    ]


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
        st.caption.assert_any_call(f":material/warning: {escapada}")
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


@pytest.mark.parametrize("rol, opciones", [
    ("admin", ["Consulta", "Uso y costos"]),
    ("ingenieria", ["Consulta", "Revisiones pendientes"]),
    ("comercial", []),
])
def test_acceso_al_panel_desde_radio(monkeypatch, rol, opciones):
    monkeypatch.setattr("app.security.autenticacion.validar_sesion", lambda _: None)
    app = AppTest.from_file(streamlit_app.__file__)
    app.session_state["usuario"] = {"id": 7, "nombre": "Demo", "rol": rol}
    app.session_state["historial"] = []
    app.run()

    assert not app.exception
    assert (app.sidebar.radio[0].options if app.sidebar.radio else []) == opciones


@pytest.mark.parametrize("fuentes_citadas, captions_esperados", [
    pytest.param([
        {"id": 162, "fuente_id": "F162", "titulo": "Ficha", "seccion": "Alimentación"},
        {"id": 606, "fuente_id": "F606", "titulo": "Manual", "seccion": "Montaje"},
    ], ["\\[1\\] F162 — Ficha · Alimentación  \n\\[2\\] F606 — Manual · Montaje"], id="orden-de-citas"),
    pytest.param([], [], id="sin-fuentes"),
    pytest.param([
        {"id": 606, "fuente_id": "F606", "titulo": "![x](http://evil.invalid/a.png)",
         "seccion": "[clic](http://evil.invalid/)"},
    ], [r"\[2\] F606 — \!\[x\]\(http://evil.invalid/a.png\) · \[clic\]\(http://evil.invalid/\)"],
        id="escape-de-titulo-y-seccion"),
])
def test_revisiones_pendientes_muestra_citas_y_fuentes(monkeypatch, fuentes_citadas, captions_esperados):
    monkeypatch.setattr("app.security.autenticacion.validar_sesion", lambda _: None)
    monkeypatch.setattr("app.graph.aprobacion.pendientes", lambda _: [{
        "id": 42, "version_informe": 1, "solicitante_id": 8,
        "entrada": {"consulta": "¿Cómo se conecta el componente?"},
        "resultado": {"respuesta": "Dato [c:162] y otro [c:606].", "citas": [606, 162]},
        "chequeos": [], "fuentes_citadas": fuentes_citadas,
    }])
    app = AppTest.from_file(streamlit_app.__file__)
    app.session_state["usuario"] = {"id": 7, "nombre": "Demo", "rol": "ingenieria"}
    app.session_state["historial"] = []
    app.run()
    app.sidebar.radio[0].set_value("Revisiones pendientes").run()

    assert not app.exception
    assert app.title[0].value == "Revisiones pendientes"
    informe = next(expansor for expansor in app.expander if expansor.label == "42 · versión 1")
    assert [elemento.value for elemento in informe.get("markdown")] == [r"Dato **\[1\]** y otro **\[2\]**."]
    assert [elemento.value for elemento in informe.get("caption")] == captions_esperados


@pytest.mark.parametrize("situacion", ["datos", "vacio", "error", "denegado"])
def test_panel_uso_y_costos(monkeypatch, situacion):
    from datetime import date

    from app.observability import panel

    monkeypatch.setattr("app.security.autenticacion.validar_sesion", lambda _: None)
    if situacion in ("error", "denegado"):
        error = RuntimeError if situacion == "error" else PermissionError
        monkeypatch.setattr(panel, "uso_del_periodo", Mock(side_effect=error("detalle privado")))
    else:
        cantidad = int(situacion == "datos")
        monkeypatch.setattr(panel, "uso_del_periodo", lambda _: {
            "dias": [{"dia": date(2026, 12, 6), "consultas": cantidad, "costo_usd": 0.0}],
            "consultas": cantidad, "llamadas": cantidad, "costo_usd": 0.0,
            "costo_promedio_usd": 0.0 if cantidad else None,
        })
        monkeypatch.setattr(panel, "latencia_consultas", lambda _: (
            [{"tipo": "consulta", "intencion": "tecnica", "p50_ms": 5, "p95_ms": 9}] if cantidad else []
        ))
        monkeypatch.setattr(panel, "metricas_nodos", lambda _: (
            [{"nodo": "clasificar", "promedio_ms": 5, "promedio_tokens_in": 7}] if cantidad else []
        ))
        monkeypatch.setattr(panel, "bloqueos_guard", lambda _: {"inyeccion": 0})
    app = AppTest.from_file(streamlit_app.__file__)
    app.session_state["usuario"] = {"id": 7, "nombre": "Demo", "rol": "admin"}
    app.session_state["historial"] = []
    app.run()
    app.sidebar.radio[0].set_value("Uso y costos").run()

    assert not app.exception
    assert app.title[0].value == "Uso y costos"
    if situacion == "datos":
        assert len(app.metric) == 3
        assert len(app.dataframe) == 3
        assert len(app.get("vega_lite_chart")) == 2
    elif situacion == "vacio":
        assert "No hay datos" in app.info[0].value
    else:
        esperado = "base de datos" if situacion == "error" else "rol de administración"
        assert esperado in app.error[0].value
        assert "detalle privado" not in app.error[0].value
