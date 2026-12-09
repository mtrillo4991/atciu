from app.rag.busqueda import consulta_fts, fusion_rrf
from app.rag.chunking import MAX_CHARS, detectar_variantes, dividir
from app.rag.extraccion import Bloque, extraer_codigo, extraer_html, separar_identificador

GRILLA_GO2 = b"""<html><body><div class="parameter">
<ul class="versions"><li></li><li><p class="name">AIR</p></li><li><p class="name">X</p></li></ul>
<div class="categorys"><div class="category-name">Performance</div><ul class="params">
<li><p class="name">Payload</p><div class="values"><p>7kg</p></div><div class="values"><p>8kg</p></div></li>
</ul></div></div></body></html>"""


def test_grilla_unitree_asigna_cada_valor_a_su_variante():
    bloques = extraer_html(GRILLA_GO2, "F01")
    assert bloques[0].texto == "Payload — Go2 AIR: 7kg; Go2 X: 8kg"


def test_grilla_con_columnas_desparejas_no_asigna_a_ciegas():
    html = GRILLA_GO2.replace(b'<div class="values"><p>8kg</p></div>', b"")
    assert "sin variante asignada" in extraer_html(html, "F01")[0].texto


def test_detecta_go2x_sin_confundir_g1_edu():
    assert detectar_variantes("datos del Go2 X", "F99") == ["GO2-X"]
    assert detectar_variantes("G1 EDU: 18 months", "F99") == ["G1-EDU"]


def test_variantes_por_defecto_del_documento():
    assert detectar_variantes("texto sin modelo", "F02") == ["B2"]
    assert detectar_variantes("texto sin modelo", "F08") == []


def test_chunks_respetan_tamano_y_llevan_cita():
    texto = "\n".join(f"línea {i} " + "x" * 90 for i in range(60))
    chunks = dividir([Bloque("p. 3", texto)], "F09", "Datasheet")
    assert len(chunks) > 1
    for c in chunks:
        assert c.contenido.startswith("[F09 · Datasheet · p. 3]")
        assert len(c.contenido) <= MAX_CHARS + 60


def test_consulta_fts_es_segura_ante_inyeccion_sql():
    q = consulta_fts("WS2812B'); drop table x; -- | & !")
    assert set(q.replace(" | ", " ").split()) <= {"ws2812b", "drop", "table"}


def test_rrf_premia_coincidencias_en_ambos_rankings():
    p = fusion_rrf([[1, 2, 3], [3, 4]])
    assert max(p, key=p.get) == 3


def test_consulta_fts_quita_palabras_vacias_y_conserva_modelos():
    q = consulta_fts("¿Puedo probar el código del B2 en simulación antes?").split(" | ")
    assert "b2" in q and "simulación" in q
    assert not {"de", "el", "puedo", "antes", "en"} & set(q)


def test_separa_identificadores_de_codigo():
    assert separar_identificador("GetFsmId") == "get fsm id"
    assert separar_identificador("terminal_handle") == "terminal handle"


def test_codigo_se_corta_por_funcion():
    src = b"import x\n\nclass SportClient:\n    def Move(self, vx):\n        pass\n    def StandUp(self):\n        pass\n"
    secciones = [b.seccion for b in extraer_codigo(src, "py")]
    assert any("Move (move)" in s for s in secciones) and any("StandUp (stand up)" in s for s in secciones)


def test_quitar_precios_elimina_filas_de_precio_y_conserva_el_resto():
    from app.rag.chunking import quitar_precios
    texto = ("Battery Life — G1: About 2h\n"
             "Price(Tax and Shipping cost excluded) — G1: US $13.5K; G1 EDU: Contact sales\n"
             "Price（Tax and freight excluded） — Go2 AIR: $1600; Go2 PRO: $2800\n"
             "Charger — G1: 54V 5A")
    assert quitar_precios(texto) == "Battery Life — G1: About 2h\nCharger — G1: 54V 5A"
