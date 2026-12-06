"""Exporta un documento Markdown del repo a PDF (A4) con Chrome headless (por defecto, docs/entrega/ENTREGA.md).

- Los enlaces relativos del repo pasan a URLs absolutas de GitHub (en un PDF no hay repo al lado).
- Las imágenes se incrustan desde el disco.
- Los marcadores [COMPLETAR ...] se resaltan en rojo para que no pasen desapercibidos.
- `<!-- diagrama: ruta.md N [horizontal] -->` inserta el N-ésimo bloque Mermaid de ese archivo (fuente única) y
  Chrome lo dibuja con mermaid.js antes de imprimir (requiere red para el CDN). Con `horizontal`,
  el diagrama (y su título) va en una página A4 apaisada. Con `alto=NN`, el diagrama se limita a NN mm de alto
  para que dos diagramas chicos compartan página.

Uso (requiere el paquete `markdown`, fuera de requirements.txt porque no lo usa la app):
    python scripts/exportar_entrega_pdf.py [salida.pdf] [--origen docs/ruta.md]
"""
import argparse
import html as html_lib
import re
import subprocess
import tempfile
from pathlib import Path

import markdown

RAIZ = Path(__file__).resolve().parents[1]
REPO = "https://github.com/mtrillo4991/atciu"
_args = argparse.ArgumentParser(description=__doc__.splitlines()[0])
_args.add_argument("salida", nargs="?", type=Path, default=RAIZ.parent / "ATCIU_Entrega2_Martin_Trillo.pdf")
_args.add_argument("--origen", type=Path, default=RAIZ / "docs/entrega/ENTREGA.md",
                   help="Markdown a exportar (relativo a la raíz del repo o absoluto)")
_opciones = _args.parse_args()
ORIGEN = (RAIZ / _opciones.origen).resolve()
SALIDA = _opciones.salida

CSS = """
@page { size: A4; margin: 16mm 14mm 16mm 14mm; }
@page apaisada { size: A4 landscape; margin: 12mm; }
.horizontal { page: apaisada; }
.horizontal .mermaid svg { max-height: 170mm; }
body { font-family: 'Liberation Sans', Arial, sans-serif; font-size: 10pt; line-height: 1.4; color: #1a1a1a; }
h1 { font-size: 19pt; margin: 0 0 4pt; color: #0b3954; }
h2 { font-size: 14pt; color: #0b3954; border-bottom: 1.5px solid #0b3954; padding-bottom: 2pt;
     margin-top: 18pt; page-break-after: avoid; }
h2:not(:first-of-type) { page-break-before: always; }
h3 { font-size: 11.5pt; color: #0b3954; margin-top: 12pt; page-break-after: avoid; }
table { border-collapse: collapse; width: 100%; margin: 6pt 0 10pt; font-size: 8.6pt; }
th, td { border: 1px solid #b8c4ce; padding: 3pt 5pt; vertical-align: top; text-align: left; }
th { background: #e8eef3; }
tr { page-break-inside: avoid; }
td ul { margin: 0; padding-left: 12pt; }
img { max-width: 100%; border: 1px solid #ccd; margin: 4pt 0; }
td img { max-height: 62mm; }
code { font-size: 8.5pt; background: #f2f4f6; padding: 0 2pt; }
pre { background: #f2f4f6; padding: 6pt; font-size: 8pt; white-space: pre-wrap; }
a { color: #0b5fa5; text-decoration: none; }
.mermaid { text-align: center; margin: 6pt 0 12pt; page-break-inside: avoid; }
.mermaid svg { width: 100% !important; max-width: none !important; height: auto; max-height: 240mm; }
.mermaid.acotado svg { width: auto !important; max-width: 100% !important; max-height: var(--alto); }
.pendiente { background: #ffe0e0; color: #b00000; font-weight: bold; }
"""


def slug_github(texto: str, separador: str = "-") -> str:
    """Mismo criterio que GitHub para los anclajes de encabezados."""
    texto = re.sub(r"[^\w\- ]", "", texto.strip().lower())
    return texto.replace(" ", separador)


def absolutizar(html: str) -> str:
    def reemplazar(m: re.Match) -> str:
        attr, destino = m.group(1), m.group(2)
        if re.match(r"^(https?:|mailto:|#|file:)", destino):
            return m.group(0)
        ruta, _, ancla = destino.partition("#")
        absoluta = (ORIGEN.parent / ruta).resolve()
        if attr == "src":  # imagen: se incrusta desde el disco
            return f'{attr}="{absoluta.as_uri()}"'
        relativa = absoluta.relative_to(RAIZ).as_posix()
        tipo = "tree" if absoluta.is_dir() else "blob"
        return f'{attr}="{REPO}/{tipo}/main/{relativa}' + (f"#{ancla}" if ancla else "") + '"'

    return re.sub(r'(href|src)="([^"]+)"', reemplazar, html)


def insertar_diagramas(texto: str) -> str:
    def reemplazar(m: re.Match) -> str:
        archivo, n = (ORIGEN.parent / m.group(1)).resolve(), int(m.group(2))
        bloques = re.findall(r"```mermaid\n(.*?)```", archivo.read_text(encoding="utf-8"), re.S)
        estilo = f' style="--alto: {m.group(4)}mm"' if m.group(4) else ""
        diagrama = f'<pre class="mermaid{" acotado" if m.group(4) else ""}"{estilo}>{html_lib.escape(bloques[n - 1])}</pre>'
        return f'<div class="horizontal">{diagrama}</div>' if m.group(3) else diagrama

    return re.sub(r"<!-- diagrama: (\S+) (\d+)( horizontal)?(?: alto=(\d+))? -->", reemplazar, texto)


def main() -> None:
    texto = ORIGEN.read_text(encoding="utf-8")
    texto = insertar_diagramas(texto)
    cuerpo = markdown.markdown(texto, extensions=["tables", "fenced_code", "toc"],
                               extension_configs={"toc": {"slugify": slug_github}})
    cuerpo = absolutizar(cuerpo)
    # El título de un diagrama apaisado viaja con él a la página horizontal.
    cuerpo = re.sub(r'(<h3[^>]*>.*?</h3>)\s*<div class="horizontal">', r'<div class="horizontal">\1', cuerpo)
    cuerpo = re.sub(r"(\[(?:COMPLETAR|ACTUALIZAR)[^\]]*\])", r'<span class="pendiente">\1</span>', cuerpo)
    pendientes = len(re.findall(r"\[(?:COMPLETAR|ACTUALIZAR)", texto))
    html = (f'<!DOCTYPE html><html lang="es"><head><meta charset="utf-8"><style>{CSS}</style>'
            '<script src="https://cdn.jsdelivr.net/npm/mermaid@11/dist/mermaid.min.js"></script>'
            '<script>mermaid.initialize({startOnLoad: true, theme: "neutral", securityLevel: "strict"});</script>'
            f'</head><body>{cuerpo}</body></html>')
    with tempfile.NamedTemporaryFile("w", suffix=".html", delete=False, encoding="utf-8") as f:
        f.write(html)
    subprocess.run(["google-chrome", "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
                    "--allow-file-access-from-files", "--virtual-time-budget=20000", f"--print-to-pdf={SALIDA}", Path(f.name).as_uri()],
                   check=True, capture_output=True)
    print(f"PDF: {SALIDA} · marcadores pendientes: {pendientes}")


if __name__ == "__main__":
    main()
