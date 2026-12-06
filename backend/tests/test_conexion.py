from contextlib import nullcontext
from unittest.mock import Mock

import pytest

from app.db import conexion


def test_autocommit_se_restaura_si_falla_la_consulta(monkeypatch):
    conn = Mock(autocommit=False, closed=False)
    pool = Mock()
    pool.connection.return_value = nullcontext(conn)
    monkeypatch.setattr(conexion, "_obtener_pool", lambda: pool)

    with pytest.raises(RuntimeError, match="consulta fallida"):
        with conexion.conectar(autocommit=True) as prestada:
            assert prestada.autocommit is True
            raise RuntimeError("consulta fallida")

    assert conn.autocommit is False
