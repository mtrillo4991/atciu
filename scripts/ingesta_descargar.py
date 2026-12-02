"""Descarga las fuentes públicas a data/raw/ (fuera de git).

Uso:  .venv/bin/python scripts/ingesta_descargar.py [F01 F02 ...]
Los archivos descargados son datos no confiables: solo se parsean, nunca se ejecutan.
"""
import sys
from pathlib import Path

import httpx

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "backend"))
from app.rag.fuentes import FUENTES  # noqa: E402

DESTINO = RAIZ / "data/raw"
MAX_BYTES = 15 * 1024 * 1024
UA = "Mozilla/5.0 (X11; Linux x86_64) ATCIU-ingesta-academica"


def main(ids: list[str]) -> None:
    DESTINO.mkdir(parents=True, exist_ok=True)
    with httpx.Client(follow_redirects=True, timeout=30, headers={"User-Agent": UA}) as cliente:
        for fid in ids or sorted(FUENTES):
            url, tipo = FUENTES[fid]
            r = cliente.get(url)
            r.raise_for_status()
            if len(r.content) > MAX_BYTES:
                sys.exit(f"❌ {fid}: excede {MAX_BYTES} bytes")
            if tipo == "pdf" and not r.content.startswith(b"%PDF"):
                sys.exit(f"❌ {fid}: se esperaba PDF y llegó {r.headers.get('content-type')}")
            (DESTINO / f"{fid}.{tipo}").write_bytes(r.content)
            print(f"  ✅ {fid} {tipo:4} {len(r.content):>9,} bytes")


if __name__ == "__main__":
    main(sys.argv[1:])
