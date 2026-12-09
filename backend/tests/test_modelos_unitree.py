import re
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

from app.graph import integracion, prompts
from app.graph.consulta import CODIGOS_VARIANTE, Clasificacion, compat_engine, resolver_robot
from app.rag.chunking import VARIANTES_GUIAS_MODELO, detectar_variantes, dividir
from app.rag.extraccion import Bloque


@pytest.mark.parametrize(("texto", "variantes"), [
    ("Go2-W", ["GO2-W"]),
    ("Go2", []),
    ("G1", ["G1"]),
    ("G1+", ["G1-PLUS"]),
    ("G1-PLUS", ["G1-PLUS"]),
    ("G1-D", ["G1-D"]),
    ("G1-Comp", []),
    ("G1-EDU", ["G1-EDU"]),
    ("H2", ["H2"]),
    ("H2-D", ["H2-D"]),
    ("R1", ["R1"]),
    ("R1-A", ["R1-A"]),
    ("R1-A-D", ["R1-A-D"]),
    ("R1-7A", ["R1-7A"]),
    ("R1-7a", ["R1-7A"]),
    ("A2", ["A2"]),
    ("A2-W", []),
    ("As2", ["AS2"]),
    ("Dex3-1", ["DEX3-1"]),
    ("Dex5-1", ["DEX5-1"]),
    ("Z1", ["Z1"]),
    ("D2 Arm", ["D2"]),
    ("D2 robotic arm", ["D2"]),
    ("Unitree D2", ["D2"]),
    ("pin D2", []),
    ("AZ1 Dex3-10 Dex5-10", []),
])
def test_patrones_de_modelos(texto, variantes):
    assert detectar_variantes(texto, "F99") == variantes


def test_guia_restringe_etiquetas_a_su_modelo():
    chunks = dividir([Bloque("Especificaciones", "Comparación con B2")], "M14", "Guía oficial")
    assert chunks[0].variantes == ["A2"]
    assert detectar_variantes("El A2 supera al B2", "M14") == ["A2"]
    assert detectar_variantes("Go2 EDU frente a Go2-W", "M04") == ["GO2-EDU"]
    assert detectar_variantes("Sin mención explícita", "M06") == ["G1", "G1-EDU"]
    assert detectar_variantes("B2", "F01") == ["B2"]


def test_seed_guias_y_contrato_del_clasificador():
    seed = Path(__file__).resolve().parents[1] / "app/db/seed/007_modelos_y_guias_unitree.sql"
    sql = seed.read_text(encoding="utf-8")
    codigos = set(re.findall(r"\('Unitree [^']+', '([A-Z0-9-]+)',", sql))
    fuentes = set(re.findall(r"\('(M\d+)',", sql))
    assert fuentes == set(VARIANTES_GUIAS_MODELO) == {f"M{i:02}" for i in range(3, 21)}
    assert codigos == {v for variantes in VARIANTES_GUIAS_MODELO.values() for v in variantes} - {
        "B2", "GO2-AIR", "GO2-PRO", "GO2-X", "GO2-EDU", "G1", "G1-EDU",
    }
    assert codigos <= set(CODIGOS_VARIANTE)
    assert set(Clasificacion.model_json_schema()["properties"]["variantes"]["items"]["enum"]) == set(CODIGOS_VARIANTE)


def test_prompts_de_respuesta_breve():
    assert "1 a 3 oraciones o una lista corta" in prompts.REDACTOR
    assert "solo si se pide explícitamente más detalle" in prompts.REDACTOR
    assert "[c:ID]" in prompts.REDACTOR
    assert "Por defecto, sé breve" in prompts.REDACTOR_INTEGRACION
    assert "sin jerga innecesaria" in prompts.REDACTOR_COMERCIAL
    assert "paréntesis" not in prompts.REDACTOR_COMERCIAL
    assert "resumen" not in prompts.REDACTOR_COMERCIAL


@pytest.mark.parametrize(("modelo", "codigo"), [("R1-A-D", "R1-A-D"), ("G1+", "G1-PLUS")])
def test_integracion_sin_interfaces_devuelve_datos_insuficientes(monkeypatch, modelo, codigo):
    conexion = MagicMock()
    ejecutar = conexion.__enter__.return_value.execute
    ejecutar.return_value.fetchall.return_value = []
    monkeypatch.setattr(integracion, "conectar", lambda: conexion)

    estado = resolver_robot({
        "consulta": f"¿Puedo conectar un sensor al {modelo}?",
        "parametros_extraidos": [],
        "usuario": {"rol": "ingenieria"},
    })
    assert ejecutar.call_args.args[1][0] == codigo
    assert estado["datos_integracion"]["interfaz_id"] is None
    assert compat_engine(estado)["resultado_compat"] == "data_insufficient"


def test_una_guia_unitree_no_aporta_parametros_de_carga_externa():
    campos = dict.fromkeys(integracion.ComponenteExtraido.model_fields)
    campos["part_number"] = {"valor": "A2", "fragmento_id": 1}
    salida = integracion.Extraccion(componentes=[integracion.ComponenteExtraido(**campos)])
    evidencias = [SimpleNamespace(chunk_id=1, fuente_id="M14")]
    assert integracion.filtrar_extraccion(salida, evidencias, "Conectar un A2 al B2") == []
