"""Carga documentos al corpus: extrae, divide, calcula embeddings y publica versiones.

Uso:
  .venv/bin/python scripts/ingesta_cargar.py --previsualizar          # sin DB ni OpenAI
  .venv/bin/python scripts/ingesta_cargar.py --aprobar-como ingenieria_demo [F01 M03 ...]

Reglas (Entrega 1, ciclo de publicación):
- Cada carga crea una versión identificada por el sha256 del texto extraído.
  Si el texto no cambió, no se crea otra versión ni se gastan tokens.
- Solo un usuario con permiso de aprobación (rol ingeniería) puede publicar.
  Sin aprobación, la versión queda guardada pero NO vigente: el buscador no la ve.
- Cada documento se procesa en su propia transacción y queda auditado.
"""
import argparse
import hashlib
import json
import sys
import time
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "backend"))

from app.db.conexion import conectar  # noqa: E402
from app.precios import costo_usd  # noqa: E402
from app.rag.chunking import dividir  # noqa: E402
from app.rag.embeddings import MODELO_EMBEDDINGS, a_pgvector, embeber  # noqa: E402
from app.rag.extraccion import extraer  # noqa: E402
from app.rag.fuentes import FUENTES  # noqa: E402
from app.security.rbac import puede_aprobar  # noqa: E402

SINTETICOS: set[str] = set()  # S01 y S02 se retiraron el 8/12/2026 (seed 009)


def leer_fuente(fid: str) -> tuple[bytes, str]:
    if fid in SINTETICOS:
        return (RAIZ / f"data/seed/docs/{fid}.md").read_bytes(), "md"
    if fid.startswith("M"):  # captura manual de support.unitree.com (transcripción textual)
        return (RAIZ / f"data/raw/manual/{fid}.md").read_bytes(), "md"
    _, tipo = FUENTES[fid]
    ruta = RAIZ / f"data/raw/{fid}.{tipo}"
    if not ruta.exists():
        sys.exit(f"❌ Falta {ruta.name}: correr scripts/ingesta_descargar.py")
    return ruta.read_bytes(), tipo


def preparar(fid: str, titulo: str):
    contenido, tipo = leer_fuente(fid)
    chunks = dividir(extraer(contenido, tipo, fid), fid, titulo)
    texto = "\n".join(c.contenido for c in chunks)
    return chunks, hashlib.sha256(texto.encode()).hexdigest()


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("ids", nargs="*")
    ap.add_argument("--aprobar-como")
    ap.add_argument("--previsualizar", action="store_true")
    args = ap.parse_args()
    ids = args.ids or sorted(FUENTES) + sorted(SINTETICOS) + ["M01", "M02"]

    if args.previsualizar:
        for fid in ids:
            chunks, sha = preparar(fid, fid)
            print(f"  {fid}: {len(chunks):3} chunks, {sum(len(c.contenido) for c in chunks):6} chars, sha {sha[:10]}")
        return

    request_id = f"ingesta-{int(time.time())}"
    with conectar() as conn:
        aprobador = None
        if args.aprobar_como:
            aprobador = conn.execute("select id, rol from usuarios where username = %s and activo",
                                     (args.aprobar_como,)).fetchone()
            if not aprobador or not puede_aprobar(aprobador["rol"]):
                sys.exit(f"❌ {args.aprobar_como} no existe o no tiene permiso de aprobación")

        for fid in ids:
            doc = conn.execute("select id, titulo, nivel_acceso from documentos where fuente_id = %s", (fid,)).fetchone()
            if not doc:
                sys.exit(f"❌ {fid} no está en atciu.documentos")
            chunks, sha = preparar(fid, doc["titulo"])
            if conn.execute("select 1 from documento_versiones where documento_id = %s and sha256 = %s",
                            (doc["id"], sha)).fetchone():
                print(f"  = {fid} sin cambios (sha {sha[:10]})")
                continue

            t0 = time.perf_counter()
            vectores, tokens = embeber([c.contenido for c in chunks])
            ms = int((time.perf_counter() - t0) * 1000)

            with conn.transaction():
                aprobado = aprobador is not None
                if aprobado:
                    conn.execute("update documento_versiones set vigente = false where documento_id = %s and vigente",
                                 (doc["id"],))
                version_id = conn.execute(
                    """insert into documento_versiones (documento_id, etiqueta, sha256, aprobado, aprobado_por,
                       aprobado_en, vigente) values (%s, %s, %s, %s, %s, case when %s then now() end, %s)
                       returning id""",
                    (doc["id"], f"captura {time.strftime('%Y-%m-%d')}", sha, aprobado,
                     aprobador["id"] if aprobado else None, aprobado, aprobado),
                ).fetchone()["id"]
                with conn.cursor() as cur:
                    cur.executemany(
                        """insert into documento_chunks (version_id, orden, seccion, contenido, nivel_acceso,
                           variantes, embedding) values (%s, %s, %s, %s, %s, %s, %s::vector)""",
                        [(version_id, c.orden, c.seccion, c.contenido, doc["nivel_acceso"], c.variantes, a_pgvector(v))
                         for c, v in zip(chunks, vectores)],
                    )
                conn.execute(
                    """insert into uso_llm (request_id, usuario_id, nodo, modelo, tokens_in, tokens_out, costo_usd,
                       duracion_ms) values (%s, %s, 'ingesta', %s, %s, 0, %s, %s)""",
                    (request_id, aprobador["id"] if aprobador else None, MODELO_EMBEDDINGS, tokens,
                     costo_usd(MODELO_EMBEDDINGS, tokens), ms),
                )
                conn.execute(
                    """insert into eventos_auditoria (actor_id, accion, entidad, entidad_id, detalle)
                       values (%s, %s, 'documento_version', %s, %s)""",
                    (aprobador["id"] if aprobador else None,
                     "publicar_version" if aprobado else "cargar_version_sin_aprobar", str(version_id),
                     json.dumps({"fuente_id": fid, "sha256": sha, "chunks": len(chunks), "tokens": tokens})),
                )
            estado = "publicada" if aprobado else "guardada SIN aprobar (no vigente)"
            print(f"  ✅ {fid}: {len(chunks)} chunks, {tokens} tokens, {ms} ms → {estado}")


if __name__ == "__main__":
    main()
