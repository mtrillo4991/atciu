from contextlib import nullcontext
from datetime import datetime, timedelta, timezone
from unittest.mock import Mock

import pytest

from app.graph import aprobacion, consulta
from app.security import autenticacion as auth


USUARIO = {"id": 7, "username": "demo", "nombre": "Demo", "rol": "ingenieria"}


class AuditoriaSimulada:
    def __init__(self):
        self.ahora = datetime.now(timezone.utc)
        self.eventos = []
        self.operaciones = []

    def execute(self, sql, params):
        self.operaciones.append(sql)
        if "pg_advisory_xact_lock" in sql:
            return None
        if "select count" in sql:
            assert "interval '15 minutes'" in sql
            assert "accion = 'login_fallido'" in sql
            total = sum(accion == "login_fallido" and nombre == params[0]
                        and fecha > self.ahora - timedelta(minutes=15)
                        for (_, accion, nombre), fecha in self.eventos)
            return Mock(fetchone=Mock(return_value={"total": total}))
        if "from usuarios" in sql:
            fila = dict(USUARIO, password_hash="hash-simulado") if params[0] == "demo" else None
            return Mock(fetchone=Mock(return_value=fila))
        assert "insert into eventos_auditoria" in sql
        self.eventos.append((params, self.ahora))


@pytest.mark.parametrize("username", ["demo", "inexistente"])
def test_login_persistente_por_usuario(monkeypatch, username):
    base = AuditoriaSimulada()
    conexiones = Mock(side_effect=lambda: nullcontext(base))
    verificar = Mock(side_effect=lambda clave, _: clave == "correcta")
    monkeypatch.setattr(auth, "conectar", conexiones)
    monkeypatch.setattr(auth, "verificar", verificar)
    for _ in range(5):
        assert auth.autenticar(f" {username} ", "incorrecta") is None
    assert [evento for evento, _ in base.eventos] == [(None, "login_fallido", username)] * 5
    assert all("pg_advisory_xact_lock" in sql for sql in base.operaciones[::4])
    assert auth.autenticar(username, "correcta") is None
    assert verificar.call_count == 5
    if username == "inexistente":
        verificar.assert_called_with("incorrecta", auth.HASH_SENUELO)
    assert conexiones.call_count == 6

    base.ahora += timedelta(minutes=15)
    sesion = auth.autenticar(username, "correcta")
    if username == "demo":
        assert sesion == USUARIO
        assert base.eventos[-1][0] == (7, "login_ok", username)
    else:
        assert sesion is None
        assert base.eventos[-1][0] == (None, "login_fallido", username)


def test_login_exitoso_de_otro_usuario_durante_bloqueo(monkeypatch):
    base = AuditoriaSimulada()
    base.eventos = [((None, "login_fallido", "otro"), base.ahora)] * 5
    monkeypatch.setattr(auth, "conectar", lambda: nullcontext(base))
    monkeypatch.setattr(auth, "verificar", lambda *_: True)
    assert auth.autenticar("demo", "correcta") == USUARIO
    assert base.eventos[-1][0] == (7, "login_ok", "demo")


@pytest.mark.parametrize("fila", [None, {"rol": "comercial"}, {"rol": "ingenieria"}])
def test_guard_consulta_revalida_antes_de_usar_cuota(monkeypatch, fila):
    db = Mock()
    db.execute.return_value.fetchone.return_value = fila
    monkeypatch.setattr(auth, "conectar", lambda: nullcontext(db))
    cuota = Mock(return_value=consulta.validar_texto("Consulta legítima"))
    monkeypatch.setattr(consulta, "validar_cuota", cuota)
    estado = consulta.estado_inicial("¿Qué corriente da el B2?", USUARIO)
    if fila and fila["rol"] == USUARIO["rol"]:
        consulta.guard_input(estado)
        cuota.assert_called_once_with(USUARIO["id"], estado["request_id"])
    else:
        with pytest.raises(auth.SesionRevocada, match="Volvé a iniciar sesión"):
            consulta.guard_input(estado)
        cuota.assert_not_called()
    sql, params = db.execute.call_args.args
    assert "and activo" in sql
    assert params == (USUARIO["id"],)


@pytest.mark.parametrize("fila,rol_sesion", [(None, "ingenieria"), ({"rol": "admin"}, "ingenieria"),
                                            ({"rol": "ingenieria"}, "comercial")])
@pytest.mark.parametrize("operacion", [
    aprobacion.pendientes,
    lambda usuario: aprobacion.decidir("INT-prueba", usuario, "approve", "", "prueba:v1"),
])
def test_revision_revoca_la_sesion_antes_de_acceder_a_tareas(monkeypatch, operacion, fila, rol_sesion):
    db = Mock()
    db.execute.return_value.fetchone.return_value = fila
    monkeypatch.setattr(aprobacion, "conectar", lambda: nullcontext(db))
    with pytest.raises(auth.SesionRevocada):
        operacion(dict(USUARIO, rol=rol_sesion))
    db.execute.assert_called_once()
    assert "for share" in db.execute.call_args.args[0]
