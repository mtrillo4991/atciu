"""Pruebas contra la base real. No llaman a OpenAI: usan embeddings ya guardados."""
import os

import pytest

pytestmark = pytest.mark.integracion
if not os.getenv("DATABASE_URL"):
    from app import config  # noqa: F401 — carga .env
if not os.getenv("DATABASE_URL"):
    pytest.skip("sin DATABASE_URL", allow_module_level=True)

import secrets  # noqa: E402
from contextlib import contextmanager  # noqa: E402

from app.db.conexion import conectar  # noqa: E402
from app.rag.busqueda import TIPOS_PANORAMA, buscar, buscar_panorama  # noqa: E402


def _embedding_de(fuente_id: str) -> list[float]:
    with conectar() as c:
        v = c.execute("""select c.embedding::text e from documento_chunks c
                         join documento_versiones v on v.id = c.version_id join documentos d on d.id = v.documento_id
                         where d.fuente_id = %s and v.vigente order by c.orden limit 1""", (fuente_id,)).fetchone()
    return [float(x) for x in v["e"].strip("[]").split(",")]


@contextmanager
def _documento_temporal(chunks: list[tuple[str, str]]):
    """Documento vigente creado solo para la prueba. Desde el 8/12/2026 el corpus no tiene datos
    internos (se retiraron S01 y S02), así que el control por nivel se prueba con datos temporales."""
    with conectar() as c:
        doc = c.execute("""insert into documentos (fuente_id, titulo, tipo, origen, nivel_acceso)
                           values (%s, 'prueba temporal', 'interno', 'sintetico', 'interno_tecnico')
                           returning id""", (f"ZZ{secrets.token_hex(4)}",)).fetchone()["id"]
        vid = c.execute("""insert into documento_versiones (documento_id, etiqueta, sha256, aprobado, vigente)
                           values (%s, 'test', md5(random()::text), true, true) returning id""", (doc,)).fetchone()["id"]
        for i, (contenido, nivel) in enumerate(chunks):
            c.execute("""insert into documento_chunks (version_id, orden, contenido, nivel_acceso)
                         values (%s, %s, %s, %s)""", (vid, i, contenido, nivel))
    try:
        yield doc
    finally:
        with conectar() as c:
            c.execute("delete from documento_chunks where version_id = %s", (vid,))
            c.execute("delete from documento_versiones where id = %s", (vid,))
            c.execute("delete from documentos where id = %s", (doc,))


PERMITIDOS = {"comercial": {"publico", "interno_comercial"},
              "ingenieria": {"publico", "interno_comercial", "interno_tecnico"},
              "admin": {"publico"}}


@pytest.mark.parametrize("fuente", ["M01", "M04", "F02", "G15"])
@pytest.mark.parametrize("rol", ["comercial", "ingenieria", "admin"])
def test_nunca_devuelve_niveles_no_permitidos(rol, fuente):
    ev, tokens = buscar("costo margen corriente 24V Go2 X", rol, k=30, embedding=_embedding_de(fuente))
    assert tokens == 0
    assert ev, "debería haber resultados públicos"
    assert {e.nivel_acceso for e in ev} <= PERMITIDOS[rol]


def test_cada_rol_ve_solo_sus_niveles_internos():
    marca = "zzqxnivelesinternos"
    niveles = ("interno_comercial", "interno_tecnico", "restringido")
    with _documento_temporal([(f"dato {nivel} {marca}", nivel) for nivel in niveles]):
        for rol, permitidos in PERMITIDOS.items():
            ev, _ = buscar(marca, rol, k=10, usar_embeddings=False)
            vistos = {e.nivel_acceso for e in ev}
            assert vistos == permitidos & set(niveles)
            assert "restringido" not in vistos


def test_no_quedan_precios_vigentes():
    """Decisión 2/12/2026: ATCIU no maneja precios; ningún documento vigente (público ni sintético) contiene VALORES
    de precio, margen o stock (las menciones a la regla 'no se manejan precios' sí están permitidas).
    Ampliado el 3/12: la prueba en producción mostró el precio del G1 en las fuentes citadas."""
    with conectar() as c:
        n = c.execute("""select count(*) n from documento_chunks c join documento_versiones v on v.id = c.version_id
                         and v.vigente join documentos d on d.id = v.documento_id
                         where c.contenido ~* '(USD|US\\$|\\$)\\s*[0-9]|margen[^.\\n]*[0-9]+\\s*%|stock:\\s*[0-9]'""").fetchone()["n"]
    assert n == 0


def test_degrada_a_texto_completo_sin_embeddings():
    ev, tokens = buscar("WS2812B", "comercial", k=5, usar_embeddings=False)
    assert tokens == 0 and ev and ev[0].fuente_id == "F08"


def test_version_no_aprobada_es_invisible():
    """Una versión cargada sin aprobación (no vigente) no debe aparecer en la búsqueda."""
    marca = "zzqxversionnoaprobada"
    with conectar() as c:
        doc = c.execute("""insert into documentos (fuente_id, titulo, tipo, origen, nivel_acceso)
                           values (%s, 'prueba temporal', 'interno', 'sintetico', 'publico')
                           returning id""", (f"ZZ{secrets.token_hex(4)}",)).fetchone()["id"]
        vid = c.execute("""insert into documento_versiones (documento_id, etiqueta, sha256, aprobado, vigente)
                           values (%s, 'test', md5(random()::text), false, false) returning id""", (doc,)).fetchone()["id"]
        c.execute("""insert into documento_chunks (version_id, orden, contenido, nivel_acceso)
                     values (%s, 0, %s, 'publico')""", (vid, f"texto de prueba {marca}"))
    try:
        ev, _ = buscar(marca, "ingenieria", k=5, usar_embeddings=False)
        assert ev == []
    finally:
        with conectar() as c:
            c.execute("delete from documento_chunks where version_id = %s", (vid,))
            c.execute("delete from documento_versiones where id = %s", (vid,))
            c.execute("delete from documentos where id = %s", (doc,))


@pytest.mark.parametrize("rol", ["comercial", "ingenieria", "admin"])
def test_panorama_fragmentos_de_presentacion_de_cada_documento_de_producto(rol):
    """Consultas introductorias: cubre varios productos, solo fichas y guías oficiales, sin código ni datasheets."""
    ev, tokens = buscar_panorama("robot models overview", rol, embedding=_embedding_de("M04"))
    from collections import Counter
    por_fuente = Counter(e.fuente_id for e in ev)
    assert tokens == 0 and len(por_fuente) >= 10
    assert max(por_fuente.values()) <= 2, "a lo sumo dos fragmentos por documento"
    assert {e.nivel_acceso for e in ev} <= PERMITIDOS[rol]
    with conectar() as c:
        tipos = {f["tipo"] for f in c.execute(
            "select distinct d.tipo from documentos d where d.fuente_id = any(%s)", ([e.fuente_id for e in ev],))}
        ordenes = {f["orden"] for f in c.execute(
            "select orden from documento_chunks where id = any(%s)", ([e.chunk_id for e in ev],))}
    assert tipos <= set(TIPOS_PANORAMA) and max(ordenes) <= 2
    filtrado, _ = buscar_panorama("robot overview", rol, variantes=["G1"], embedding=_embedding_de("M04"))
    assert filtrado and all(not e.variantes or "G1" in e.variantes for e in filtrado)
