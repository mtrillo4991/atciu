import io
import json
from contextlib import nullcontext
from threading import Barrier
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from app.llm import Uso
from scripts import prueba_concurrencia as prueba


@pytest.mark.parametrize(("valores", "fraccion", "esperado"), [
    ([], 0.95, None),
    ([10], 0.95, 10),
    ([40, 10, 20, 30], 0.50, 25),
    ([40, 10, 20, 30], 0.95, 38.5),
])
def test_percentil(valores, fraccion, esperado):
    assert prueba.percentil(valores, fraccion) == esperado


def test_resumen_separa_rechazos_y_errores():
    filas = [
        {"duracion_ms": 100, "pasos": [("redactar", 10), ("redactar", 20)],
         "uso": [{"costo_usd": 0.005}]},
        {"duracion_ms": 300, "pasos": [("redactar", 30), ("recuperar", 15)], "uso": []},
        {"duracion_ms": 500, "pasos": [("redactar", 999)], "uso": [], "error": "TimeoutError"},
        {"duracion_ms": 5, "pasos": [], "uso": [], "rechazo": "rate_limit"},
    ]
    assert prueba.resumir(filas) == {
        "n": 4, "completadas": 2, "errores": {"TimeoutError": 1}, "rechazos_cuota": {"rate_limit": 1},
        "p50_ms": 200, "p95_ms": 290, "max_ms": 300,
        "promedio_nodo_ms": {"recuperar": 15, "redactar": 20}, "costo_total_usd": 0.005,
    }
    assert prueba.resumir(filas[2:])["p95_ms"] is None


def test_carga_reparte_usuarios_y_registra_resultados(monkeypatch):
    base = Mock()
    base.execute.return_value.fetchall.return_value = [{"id": 4}, {"id": 9}]
    pool = Mock()
    pool.get_stats.side_effect = [{"requests_num": n} for n in (1, 4, 4, 7)]
    conexion = SimpleNamespace(conectar=lambda: nullcontext(base), _obtener_pool=lambda: pool)
    pausa = Mock()
    monkeypatch.setattr(prueba, "sleep", pausa)
    barrera = Barrier(3)
    indice = {pregunta: n for n, pregunta in enumerate(prueba.CONSULTAS)}

    def invocar(estado):
        pregunta = estado["consulta"]
        if estado["usuario"]["id"] == (9, 4, 9)[indice[pregunta]]:
            barrera.wait(timeout=5)
        if pregunta == prueba.CONSULTAS[0]:
            return {"estado": "data_insufficient", "pasos": [("recuperar", 7)],
                    "uso": [Uso("recuperar", "modelo", 1, 0, 0.005, 7)]}
        if pregunta == prueba.CONSULTAS[1]:
            return {"estado": "failed", "motivo_bloqueo": "presupuesto", "pasos": [("guard_input", 1)]}
        raise TimeoutError("Detalle del proveedor")

    consulta = SimpleNamespace(
        grafo=lambda: SimpleNamespace(invoke=invocar),
        estado_inicial=lambda pregunta, usuario: {"consulta": pregunta, "usuario": usuario, "request_id": "CON"},
    )
    salida = io.StringIO()
    prueba.ejecutar(prueba.argumentos(["--niveles", "1", "3", "--limite", "3"]), salida, conexion, consulta)

    sql = base.execute.call_args.args[0]
    assert "from atciu.usuarios where activo order by id" in sql
    filas = [json.loads(linea) for linea in salida.getvalue().splitlines()]
    assert [fila["usuario_id"] for fila in filas if fila["tipo"] == "consulta"] == [4, 9, 4, 9, 4, 9]
    assert filas[0]["uso"][0]["costo_usd"] == 0.005
    assert filas[0]["request_id"] == "CON"
    assert filas[3]["hilos"] == 1
    assert filas[7]["hilos"] == 3
    assert filas[7]["rechazos_cuota"] == {"presupuesto": 1}
    assert filas[7]["errores"] == {"TimeoutError": 1}
    assert filas[7]["completadas"] == 1
    assert filas[7]["pool_antes"] == {"requests_num": 4}
    assert filas[7]["pool_despues"] == {"requests_num": 7}
    pausa.assert_called_once_with(65)


def test_solo_nivel_sin_usuarios():
    base = Mock()
    base.execute.return_value.fetchall.return_value = []
    conexion = SimpleNamespace(conectar=lambda: nullcontext(base))
    with pytest.raises(ValueError, match="No hay usuarios activos"):
        prueba.ejecutar(prueba.argumentos(["--solo-nivel", "1"]), io.StringIO(), conexion, None)


@pytest.mark.parametrize("argv", [
    ["--niveles", "0"], ["--solo-nivel", "-1"], ["--limite", "0"], ["--pausa", "nan"],
])
def test_argumentos_invalidos(argv):
    with pytest.raises(SystemExit) as error:
        prueba.argumentos(argv)
    assert error.value.code == 2
