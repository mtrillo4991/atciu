"""Resumen legible del contenido de la base para revisión humana (solo lectura)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "backend"))
from app.db.conexion import conectar  # noqa: E402


def tabla(conn, titulo, sql):
    filas = conn.execute(sql).fetchall()
    print(f"\n## {titulo} ({len(filas)})")
    if not filas:
        return
    cols = list(filas[0].keys())
    anchos = {c: min(45, max(len(c), *(len(str(f[c] if f[c] is not None else "—")) for f in filas))) for c in cols}
    print(" | ".join(c.ljust(anchos[c]) for c in cols))
    for f in filas:
        print(" | ".join(str(f[c] if f[c] is not None else "—")[:45].ljust(anchos[c]) for c in cols))


with conectar() as c:
    tabla(c, "Documentos y versión vigente", """
        select d.fuente_id id, left(d.titulo, 40) titulo, d.origen::text, d.nivel_acceso::text acceso,
               d.es_secundaria secund, v.aprobado, u.username aprobado_por,
               (select count(*) from documento_chunks ch where ch.version_id = v.id) chunks
        from documentos d left join documento_versiones v on v.documento_id = d.id and v.vigente
        left join usuarios u on u.id = v.aprobado_por order by d.fuente_id""")
    tabla(c, "Interfaces del B2", """
        select nombre, tension_nominal_v v_nom, tension_max_v v_max, corriente_max_a i_max,
               corriente_pico_a i_pico, fuente_id fuente, origen::text from interfaces order by id""")
    tabla(c, "Componentes candidatos", """
        select fabricante, part_number, tension_alim_min_v v_min, tension_alim_max_v v_max,
               corriente_max_a i_max, logica_vih_min_v vih, logica_vil_max_v vil, revision_doc rev, fuente_id fuente
        from componentes order by id""")
    tabla(c, "Catálogo comercial (FICTICIO)", """
        select v.nombre variante, i.sku, i.precio_lista_usd precio, i.stock_unidades stock,
               i.plazo_entrega_semanas semanas, i.garantia_meses garantia
        from catalogo_items i join robot_variantes v on v.id = i.variante_id order by i.id""")
    tabla(c, "Usuarios", "select username, rol::text, activo from usuarios order by id")
