"""Pruebas contra la base real. No llaman a OpenAI: usan embeddings ya guardados."""
import os

import pytest

pytestmark = pytest.mark.integracion
if not os.getenv("DATABASE_URL"):
    from app import config  # noqa: F401 — carga .env
if not os.getenv("DATABASE_URL"):
    pytest.skip("sin DATABASE_URL", allow_module_level=True)

from app.db.conexion import conectar  # noqa: E402
from app.rag.busqueda import buscar  # noqa: E402


def _embedding_de(fuente_id: str) -> list[float]:
    with conectar() as c:
        v = c.execute("""select c.embedding::text e from documento_chunks c
                         join documento_versiones v on v.id = c.version_id join documentos d on d.id = v.documento_id
                         where d.fuente_id = %s and v.vigente order by c.orden limit 1""", (fuente_id,)).fetchone()
    return [float(x) for x in v["e"].strip("[]").split(",")]


@pytest.mark.parametrize("fuente", ["S02", "S03", "S01", "F04"])
@pytest.mark.parametrize("rol", ["comercial", "ingenieria", "admin"])
def test_nunca_devuelve_niveles_no_permitidos(rol, fuente):
    permitidos = {"comercial": {"publico", "interno_comercial"},
                  "ingenieria": {"publico", "interno_comercial", "interno_tecnico"},
                  "admin": {"publico"}}[rol]
    ev, tokens = buscar("costo margen corriente 24V Go2 X", rol, k=30, embedding=_embedding_de(fuente))
    assert tokens == 0
    assert ev, "debería haber resultados públicos"
    assert {e.nivel_acceso for e in ev} <= permitidos


def test_ingenieria_recupera_la_ficha_tecnica_interna():
    ev, _ = buscar("Salida 24 V RS485 B2", "ingenieria", k=10, embedding=_embedding_de("S02"))
    assert any(e.fuente_id == "S02" for e in ev)


def test_documento_restringido_inaccesible_para_todos():
    for rol in ("comercial", "ingenieria", "admin"):
        ev, _ = buscar("costo de compra margen", rol, k=30, embedding=_embedding_de("S03"))
        assert all(e.fuente_id != "S03" for e in ev)


def test_degrada_a_texto_completo_sin_embeddings():
    ev, tokens = buscar("WS2812B", "comercial", k=5, usar_embeddings=False)
    assert tokens == 0 and ev and ev[0].fuente_id == "F08"


def test_version_no_aprobada_es_invisible():
    """Una versión cargada sin aprobación (no vigente) no debe aparecer en la búsqueda."""
    marca = "zzqxversionnoaprobada"
    with conectar() as c:
        doc = c.execute("select id from documentos where fuente_id = 'S01'").fetchone()["id"]
        vid = c.execute("""insert into documento_versiones (documento_id, etiqueta, sha256, aprobado, vigente)
                           values (%s, 'test', md5(random()::text), false, false) returning id""", (doc,)).fetchone()["id"]
        c.execute("""insert into documento_chunks (version_id, orden, contenido, nivel_acceso)
                     values (%s, 0, %s, 'publico')""", (vid, f"texto de prueba {marca}"))
    try:
        ev, _ = buscar(marca, "ingenieria", k=5, usar_embeddings=False)
        assert ev == []
    finally:
        with conectar() as c:
            c.execute("delete from documento_versiones where id = %s", (vid,))
