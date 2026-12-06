from contextlib import contextmanager
from unittest.mock import Mock

import pytest

from app.security import guard


@pytest.mark.parametrize("permitido,motivo,mensaje", [
    (True, "", ""),
    (False, "rate_limit", "Alcanzaste el límite de consultas por minuto. Esperá un momento."),
    (False, "presupuesto", "Se alcanzó el presupuesto diario de consultas con IA para tu usuario."),
])
def test_cuota_mapea_resultado_en_una_sentencia(monkeypatch, permitido, motivo, mensaje):
    db = Mock()
    db.execute.return_value.fetchone.return_value = {"permitido": permitido, "motivo": motivo}

    @contextmanager
    def conectar(*, autocommit):
        assert autocommit
        yield db

    monkeypatch.setattr(guard, "conectar", conectar)
    monkeypatch.setenv("RATE_LIMIT_PER_MIN", "8")
    monkeypatch.setenv("DAILY_BUDGET_USD_PER_USER", "0.75")

    assert guard.validar_cuota(7, "CON-prueba") == guard.ResultadoGuard(permitido, motivo, mensaje)
    db.execute.assert_called_once_with(
        "select permitido, motivo from atciu.validar_cuota(%s, %s, %s, %s)", (7, "CON-prueba", 8, 0.75)
    )
