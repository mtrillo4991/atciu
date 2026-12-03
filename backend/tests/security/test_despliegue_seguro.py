import re
from pathlib import Path

import yaml

from app.graph.consulta import nuevo_request_id
from scripts import db_aplicar


RAIZ = Path(__file__).resolve().parents[3]


def test_rol_propuesto_queda_fuera_del_aplicador():
    sql = RAIZ / "backend/app/db/migrations/006_rol_app_minimo.sql"
    assert sql.is_file()
    assert "create role atciu_app nologin" in sql.read_text()
    aplicables = {archivo.name for archivo, _ in db_aplicar.descubrir_archivos()}
    assert sql.name not in aplicables
    assert "005_indice_login.sql" in aplicables


def test_ci_y_hook_cubren_tests_offline_y_gitleaks():
    hook = yaml.safe_load((RAIZ / ".pre-commit-config.yaml").read_text())["repos"][0]
    assert hook["repo"] == "https://github.com/gitleaks/gitleaks"
    assert {"id": "gitleaks"} in hook["hooks"]

    ci = yaml.load((RAIZ / ".github/workflows/ci.yml").read_text(), Loader=yaml.BaseLoader)
    assert set(ci["on"]) == {"push", "pull_request"}
    tests, escaneo = (ci["jobs"][job] for job in ("tests-offline", "gitleaks"))
    assert any("pytest -q --ignore=backend/tests/integracion" in paso.get("run", "") for paso in tests["steps"])
    assert any(f"gitleaks:{hook['rev']} git --redact" in paso.get("run", "") for paso in escaneo["steps"])


def test_request_id_usa_128_bits(monkeypatch):
    def token_hex(bytes_):
        assert bytes_ == 16
        return "af" * bytes_

    monkeypatch.setattr("app.graph.consulta.secrets.token_hex", token_hex)
    assert re.fullmatch(r"CON-\d{8}-(AF){16}", nuevo_request_id())
