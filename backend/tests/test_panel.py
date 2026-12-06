from contextlib import nullcontext
from datetime import date
from decimal import Decimal
from unittest.mock import Mock

import pytest

from app.observability import panel

ADMIN = {"id": 1, "rol": "admin"}
FUNCIONES = (panel.uso_del_periodo, panel.latencia_consultas, panel.metricas_nodos, panel.bloqueos_guard)


@pytest.fixture
def conexion(monkeypatch):
    conexion = Mock()
    monkeypatch.setattr(panel, "conectar", Mock(return_value=nullcontext(conexion)))
    return conexion


@pytest.mark.parametrize("funcion", FUNCIONES)
@pytest.mark.parametrize("rol", ["comercial", "ingenieria"])
def test_rechaza_roles_no_admin_antes_de_consultar(conexion, funcion, rol):
    with pytest.raises(PermissionError):
        funcion({"id": 1, "rol": rol})
    panel.conectar.assert_not_called()


@pytest.mark.parametrize("funcion", FUNCIONES)
def test_rechaza_admin_sin_permiso_vigente(conexion, funcion):
    conexion.execute.return_value.fetchone.return_value = None
    with pytest.raises(PermissionError):
        funcion(ADMIN)
    conexion.execute.assert_called_once()
    sql, parametros = conexion.execute.call_args.args
    assert "atciu.usuarios" in sql and "activo and rol = 'admin'" in sql
    assert parametros == (1,)


def test_uso_del_periodo(conexion):
    dia = date(2026, 12, 6)
    conexion.execute.return_value.fetchall.return_value = [
        {"dia": dia, "consultas": 2, "costo_usd": Decimal("0.002400"),
         "costo_consultas_usd": Decimal("0.001400"), "llamadas": 5}
    ]
    assert panel.uso_del_periodo(ADMIN) == {
        "dias": [{"dia": dia, "consultas": 2, "costo_usd": 0.0024}],
        "consultas": 2, "costo_usd": 0.0024, "costo_promedio_usd": 0.0007, "llamadas": 5,
    }
    sql = conexion.execute.call_args.args[0]
    assert "generate_series(13, 0, -1)" in sql
    assert "current_date - 13" in sql and "current_date + 1" in sql
    assert "nodo <> 'reserva'" in sql
    assert "filter (where nodo <> 'ingesta')" in sql
    assert "resultado->>'motivo_bloqueo' is null" in sql


def test_costo_sin_consultas_finalizadas(conexion):
    conexion.execute.return_value.fetchall.return_value = [
        {"dia": date(2026, 12, 6), "consultas": 0, "costo_usd": Decimal("0.002"),
         "costo_consultas_usd": Decimal("0.002"), "llamadas": 1}
    ]
    resumen = panel.uso_del_periodo(ADMIN)
    assert resumen["costo_usd"] == 0.002
    assert resumen["costo_promedio_usd"] is None


def test_latencia_consultas(conexion):
    filas = [{"tipo": "consulta", "intencion": "tecnica", "muestras": 3, "p50_ms": 100, "p95_ms": 190}]
    conexion.execute.return_value.fetchall.return_value = filas
    assert panel.latencia_consultas(ADMIN) == filas
    sql = conexion.execute.call_args.args[0]
    assert "percentile_cont(0.50)" in sql and "percentile_cont(0.95)" in sql
    assert "resultado->'clasificacion'->>'intencion'" in sql
    assert "duracion_total_ms" in sql and "group by 1, 2" in sql


def test_metricas_nodos(conexion):
    filas = [{"nodo": "compat_engine", "promedio_ms": 4, "promedio_tokens_in": None, "promedio_tokens_out": None}]
    conexion.execute.return_value.fetchall.return_value = filas
    assert panel.metricas_nodos(ADMIN) == filas
    sql = conexion.execute.call_args.args[0]
    assert "jsonb_array_elements" in sql and "resultado->'pasos'" in sql
    assert "avg(duracion_ms)" in sql
    assert "avg(tokens_in)" in sql and "avg(tokens_out)" in sql
    assert "nodo <> 'reserva'" in sql


def test_bloqueos_guard_completa_motivos_sin_eventos(conexion):
    conexion.execute.return_value.fetchall.return_value = [{"motivo": "inyeccion", "total": 3}]
    assert panel.bloqueos_guard(ADMIN) == {"inyeccion": 3, "rate_limit": 0, "presupuesto": 0}
    sql = conexion.execute.call_args.args[0]
    assert "from atciu.tareas" in sql
    assert "resultado->>'motivo_bloqueo' in ('inyeccion', 'rate_limit', 'presupuesto')" in sql
