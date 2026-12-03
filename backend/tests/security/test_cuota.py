from contextlib import contextmanager
from unittest.mock import Mock

import pytest

from app.security import guard


@pytest.mark.parametrize("total,costo,motivo", [
    (10, "0.499999", ""),
    (11, "0", "rate_limit"),
    (1, "0.50", "presupuesto"),
    (1, "0.51", "presupuesto"),
])
def test_cuota_reserva_antes_de_contar(monkeypatch, total, costo, motivo):
    db = Mock()
    db.execute.return_value.fetchone.return_value = {"ultimo_minuto": total, "costo_hoy": costo}

    @contextmanager
    def conectar():
        yield db
        assert db.execute.call_count == (5 if motivo else 4)

    monkeypatch.setattr(guard, "conectar", conectar)
    monkeypatch.setenv("RATE_LIMIT_PER_MIN", "10")
    monkeypatch.setenv("DAILY_BUDGET_USD_PER_USER", "0.50")

    resultado = guard.validar_cuota(7, "CON-prueba")
    assert resultado.permitido == (not motivo)
    assert resultado.motivo == motivo
    bloqueo, savepoint, reserva, conteo, *reversiones = (llamada.args for llamada in db.execute.call_args_list)
    assert "pg_advisory_xact_lock" in bloqueo[0] and bloqueo[1] == (7,)
    assert savepoint == ("savepoint reserva_cuota",)
    assert "insert into uso_llm" in reserva[0] and "'reserva'" in reserva[0]
    assert reserva[1] == ("CON-prueba", 7)
    assert "count(distinct request_id)" in conteo[0] and "sum(costo_usd)" in conteo[0]
    assert conteo[1] == (7,)
    if motivo:
        assert reversiones == [("rollback to savepoint reserva_cuota",)]
    else:
        assert not reversiones
