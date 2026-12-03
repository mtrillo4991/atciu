from copy import deepcopy
from unittest.mock import Mock

import pytest

from app.graph import aprobacion


TAREA = "INT-prueba"
REVISOR = {"id": 2, "rol": "ingenieria"}
CLAVE = "INT-prueba:v1"


class BaseSimulada:
    def __init__(self):
        self.rol = "ingenieria"
        self.tarea = {"solicitante_id": 1, "estado": "pending_review", "version_informe": 1}
        self.aprobaciones = {}
        self.auditoria = []
        self.falla_auditoria = False
        self.operaciones = []

    def __enter__(self):
        self._inicio = deepcopy((self.tarea, self.aprobaciones, self.auditoria))
        return self

    def __exit__(self, tipo, *_):
        if tipo:
            self.tarea, self.aprobaciones, self.auditoria = self._inicio

    def execute(self, sql, valores=()):
        self.operaciones.append(sql)
        fila = None
        if "from usuarios" in sql:
            fila = {"rol": self.rol} if self.rol else None
        elif "from tareas" in sql:
            assert "for update" in sql and "tipo = 'integracion'" in sql
            fila = self.tarea
        elif "from aprobaciones" in sql:
            fila = self.aprobaciones.get(valores[0])
        elif "insert into aprobaciones" in sql:
            assert "on conflict do nothing" in sql
            tid, uid, decision, version, comentario, clave = valores
            if not any(a["tarea_id"] == tid and a["version_informe"] == version for a in self.aprobaciones.values()):
                self.aprobaciones[clave] = dict(tarea_id=tid, revisor_id=uid, decision=decision,
                                                version_informe=version, comentario=comentario)
                fila = {"id": 3}
        elif "update tareas" in sql:
            self.tarea["estado"] = valores[0]
        elif "insert into eventos_auditoria" in sql:
            if self.falla_auditoria:
                raise RuntimeError("DB")
            self.auditoria.append(valores)
        else:
            pytest.fail(f"Operación inesperada: {sql}")
        return Mock(fetchone=Mock(return_value=fila))


@pytest.fixture
def base(monkeypatch):
    base = BaseSimulada()
    monkeypatch.setattr(aprobacion, "conectar", lambda: base)
    return base


@pytest.mark.parametrize("decision,estado", [("approve", "approved"), ("reject", "rejected")])
def test_decision_idempotente_transaccional(base, decision, estado):
    for _ in range(2):
        assert aprobacion.decidir(TAREA, REVISOR, decision, " comentario ", CLAVE) == estado
    assert base.tarea["estado"] == estado
    assert base.aprobaciones[CLAVE]["comentario"] == "comentario"
    assert len(base.auditoria) == len(base.aprobaciones) == 1


@pytest.mark.parametrize("rol", ["comercial", "admin", None])
def test_no_confia_en_el_rol_de_sesion(base, rol):
    base.rol = rol
    with pytest.raises(PermissionError):
        aprobacion.decidir(TAREA, REVISOR, "approve", "", CLAVE)
    assert len(base.operaciones) == 1
    assert not base.aprobaciones


def test_solicitante_no_se_aprueba(base):
    base.tarea["solicitante_id"] = REVISOR["id"]
    with pytest.raises(PermissionError):
        aprobacion.decidir(TAREA, REVISOR, "approve", "", CLAVE)
    assert not base.aprobaciones


def test_decision_diferente_misma_clave_y_segunda_clave_misma_version(base):
    aprobacion.decidir(TAREA, REVISOR, "approve", "", CLAVE)
    with pytest.raises(ValueError, match="clave de idempotencia"):
        aprobacion.decidir(TAREA, REVISOR, "reject", "", CLAVE)
    # Incluso si una tarea vuelve por error a pendiente, sigue vigente la restricción por versión.
    base.tarea["estado"] = "pending_review"
    with pytest.raises(ValueError, match="Ya hay una decisión"):
        aprobacion.decidir(TAREA, REVISOR, "reject", "", "otra-clave")
    assert len(base.auditoria) == 1


def test_version_obsoleta(base):
    base.tarea["version_informe"] = 2
    with pytest.raises(ValueError, match="versión del informe cambió"):
        aprobacion.decidir(TAREA, REVISOR, "approve", "", CLAVE, version_informe=1)
    assert not base.aprobaciones


def test_error_de_auditoria_revierte_decision_y_estado(base):
    base.falla_auditoria = True
    with pytest.raises(RuntimeError):
        aprobacion.decidir(TAREA, REVISOR, "approve", "", CLAVE)
    assert not base.aprobaciones
    assert base.tarea["estado"] == "pending_review"
