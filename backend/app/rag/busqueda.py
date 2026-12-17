"""Búsqueda híbrida: similitud vectorial (pgvector) + texto completo (tsvector), fusionadas con RRF.

Garantías (en SQL, no en el prompt):
- Solo versiones vigentes (aprobadas y publicadas).
- Solo niveles de acceso permitidos para el rol (security/rbac.py).
Si no hay embedding de la consulta (p. ej. OpenAI caído), degrada a solo texto completo.
"""
import re
from contextlib import nullcontext
from dataclasses import dataclass

from psycopg import Connection

from app.db.conexion import conectar
from app.rag.embeddings import a_pgvector, embeber_consulta
from app.security.rbac import niveles_permitidos

K_CANDIDATOS = 30
K_RRF = 60  # constante estándar de Reciprocal Rank Fusion
K_PRODUCCION = 10
# Fuentes introductorias: páginas oficiales de producto y secciones "About" de las guías de Unitree.
TIPOS_PANORAMA = ("pagina_web", "captura_manual")
MAX_DOCUMENTOS_PANORAMA = 25
ORDEN_MAX_PANORAMA = 2  # presentación, lista de productos o introducción: los primeros fragmentos de cada documento
FRAGMENTOS_POR_DOCUMENTO_PANORAMA = 2  # uno solo podía ser un aviso (p. ej. atribución de videos) y no la descripción
MODOS_BUSQUEDA = ("hibrida", "solo_texto", "solo_vector")


@dataclass
class Evidencia:
    chunk_id: int
    fuente_id: str
    titulo: str
    url: str | None
    seccion: str | None
    contenido: str
    nivel_acceso: str
    origen: str
    es_secundaria: bool
    variantes: list[str]
    score: float


# Palabras vacías (es/en): la configuración 'simple' de Postgres no las elimina.
PALABRAS_VACIAS = set("""
de la el los las un una unos unas y o u a al del en con por para sin sobre que como cual cuál cuales
es son ser esta este estos estas eso esa ese hay tiene tienen puedo puede pueden se su sus lo le les
me mi mis mas más muy ya no si sí antes despues después desde hasta cuanto cuánto cuanta cuánta
the of and or to in on for with is are be can how what which from by at an it this that
""".split())


def texto_busqueda(consulta_busqueda: str, consulta: str) -> str:
    """Combina las palabras clave de A1 con la consulta original."""
    return f"{consulta_busqueda} {consulta}"


def consulta_fts(texto: str) -> str | None:
    """Convierte la consulta en un tsquery OR seguro (solo alfanuméricos, sin palabras vacías).

    Se conservan tokens de 2 caracteres solo si tienen dígitos (B2, G1) para no perder modelos.
    """
    tokens = {t.lower() for t in re.findall(r"[0-9A-Za-zÁÉÍÓÚáéíóúÑñ]{2,}", texto)}
    tokens = {t for t in tokens if t not in PALABRAS_VACIAS and (len(t) >= 3 or any(c.isdigit() for c in t))}
    return " | ".join(sorted(tokens)) or None


def fusion_rrf(rankings: list[list[int]], k: int = K_RRF) -> dict[int, float]:
    """Reciprocal Rank Fusion: suma 1/(k + posición) de cada ranking."""
    puntajes: dict[int, float] = {}
    for ranking in rankings:
        for pos, cid in enumerate(ranking, start=1):
            puntajes[cid] = puntajes.get(cid, 0.0) + 1.0 / (k + pos)
    return puntajes


FILTRO_FRAGMENTOS = """
    from documento_chunks c
    join documento_versiones v on v.id = c.version_id and v.vigente
    where c.nivel_acceso = any(%(niveles)s::atciu.nivel_acceso[])
      and (%(variantes)s::text[] is null or c.variantes && %(variantes)s::text[] or cardinality(c.variantes) = 0)
"""


def ranking_textual_sql() -> str:
    return f"""array(select c.id {FILTRO_FRAGMENTOS}
                     and c.tsv @@ to_tsquery('simple', %(tsq)s)
                     order by ts_rank(c.tsv, to_tsquery('simple', %(tsq)s)) desc
                     limit %(lim)s) as textual"""


def buscar(texto: str, rol: str, *, variantes: list[str] | None = None, k: int = 8,
           embedding: list[float] | None = None, usar_embeddings: bool = True,
           modo: str = "hibrida", conexion: Connection | None = None) -> tuple[list[Evidencia], int]:
    """Devuelve evidencias ordenadas y tokens. Acepta una conexión gestionada por el llamador."""
    if modo not in MODOS_BUSQUEDA:
        raise ValueError(f"Modo de búsqueda desconocido: {modo}")
    tokens = 0
    if modo != "solo_texto" and embedding is None and usar_embeddings:
        try:
            embedding, tokens = embeber_consulta(texto)
        except Exception:  # noqa: BLE001 — degradación documentada: seguir solo con texto completo
            embedding = None
    params = {"niveles": list(niveles_permitidos(rol)), "variantes": variantes or None, "lim": K_CANDIDATOS}
    consultas = []
    if modo != "solo_texto" and embedding is not None:
        params["q"] = a_pgvector(embedding)
        consultas.append(f"array(select c.id {FILTRO_FRAGMENTOS} order by c.embedding <=> %(q)s::vector limit %(lim)s) as vectorial")
    tsq = consulta_fts(texto) if modo != "solo_vector" else None
    if tsq:
        params["tsq"] = tsq
        consultas.append(ranking_textual_sql())
    if not consultas:
        return [], tokens
    with (conectar() if conexion is None else nullcontext(conexion)) as conn:
        rankings = conn.execute("select " + ", ".join(consultas), params).fetchone()
        puntajes = fusion_rrf(list(rankings.values()))
        mejores = sorted(puntajes, key=puntajes.get, reverse=True)[:k]
        if not mejores:
            return [], tokens
        return _hidratar(conn, mejores, rol, puntajes), tokens


def _hidratar(conn: Connection, ids: list[int], rol: str, puntajes: dict[int, float]) -> list[Evidencia]:
    """Trae el contenido de los fragmentos en el orden dado, volviendo a filtrar por nivel de acceso."""
    filas = conn.execute(
        """select c.id, d.fuente_id, d.titulo, d.url, c.seccion, c.contenido, c.nivel_acceso::text,
                  d.origen::text, d.es_secundaria, c.variantes
           from documento_chunks c join documento_versiones v on v.id = c.version_id
           join documentos d on d.id = v.documento_id
           where c.id = any(%s) and c.nivel_acceso = any(%s::atciu.nivel_acceso[])""",
        (ids, list(niveles_permitidos(rol)))).fetchall()
    por_id = {f["id"]: f for f in filas}
    return [Evidencia(chunk_id=i, fuente_id=por_id[i]["fuente_id"], titulo=por_id[i]["titulo"], url=por_id[i]["url"],
                      seccion=por_id[i]["seccion"], contenido=por_id[i]["contenido"],
                      nivel_acceso=por_id[i]["nivel_acceso"], origen=por_id[i]["origen"],
                      es_secundaria=por_id[i]["es_secundaria"], variantes=por_id[i]["variantes"], score=puntajes[i])
            for i in ids if i in por_id]


def buscar_panorama(texto: str, rol: str, *, variantes: list[str] | None = None,
                    max_documentos: int = MAX_DOCUMENTOS_PANORAMA, embedding: list[float] | None = None,
                    conexion: Connection | None = None) -> tuple[list[Evidencia], int]:
    """Consultas introductorias: fragmentos de presentación de CADA documento de producto.

    De cada documento se toman, entre sus primeros fragmentos (presentación, lista de productos, introducción),
    los dos más afines a la consulta, ordenados por documento.

    La búsqueda general concentra los resultados en la fuente más parecida (p. ej. un catálogo de modelos
    3D); para un panorama hace falta cubrir varios productos con su descripción oficial. Mismos filtros de
    vigencia, rol y variante que `buscar`. Sin embedding, degrada a la búsqueda general.
    """
    tokens = 0
    if embedding is None:
        try:
            embedding, tokens = embeber_consulta(texto)
        except Exception:  # noqa: BLE001 — degradación documentada
            return buscar(texto, rol, variantes=variantes, k=K_PRODUCCION, usar_embeddings=False, conexion=conexion)
    params = {"niveles": list(niveles_permitidos(rol)), "variantes": variantes or None,
              "q": a_pgvector(embedding), "tipos": list(TIPOS_PANORAMA), "lim": max_documentos,
              "orden_max": ORDEN_MAX_PANORAMA, "por_doc": FRAGMENTOS_POR_DOCUMENTO_PANORAMA}
    with (conectar() if conexion is None else nullcontext(conexion)) as conn:
        filas = conn.execute(
            f"""select id, distancia from (
                   select c.id, c.orden, v.documento_id, c.embedding <=> %(q)s::vector as distancia,
                          row_number() over (partition by v.documento_id
                                             order by c.embedding <=> %(q)s::vector) as puesto,
                          min(c.embedding <=> %(q)s::vector) over (partition by v.documento_id) as mejor
                   {FILTRO_FRAGMENTOS}
                     and c.orden <= %(orden_max)s
                     and exists (select 1 from documentos d where d.id = v.documento_id and d.tipo = any(%(tipos)s))
                   ) por_documento
               where puesto <= %(por_doc)s
                 and documento_id in (
                     select documento_id from (
                         select v.documento_id, min(c.embedding <=> %(q)s::vector) as m
                         {FILTRO_FRAGMENTOS}
                           and c.orden <= %(orden_max)s
                           and exists (select 1 from documentos d where d.id = v.documento_id and d.tipo = any(%(tipos)s))
                         group by v.documento_id order by m limit %(lim)s) mejores)
               order by mejor, documento_id, orden""", params).fetchall()
        if not filas:
            return [], tokens
        puntajes = {f["id"]: 1.0 - float(f["distancia"]) for f in filas}
        return _hidratar(conn, [f["id"] for f in filas], rol, puntajes), tokens
