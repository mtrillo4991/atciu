"""Exporta un documento Markdown del repo a PDF (A4) con Chrome headless (por defecto, docs/entrega/ENTREGA.md).

- Los enlaces relativos del repo pasan a URLs absolutas de GitHub (en un PDF no hay repo al lado).
- Las imágenes se incrustan desde el disco.
- Los marcadores [COMPLETAR ...] se resaltan en rojo para que no pasen desapercibidos.
- `<!-- diagrama: ruta.md N [horizontal] -->` inserta el N-ésimo bloque Mermaid de ese archivo (fuente única) y
  Chrome lo dibuja con mermaid.js antes de imprimir (requiere red para el CDN). Con `horizontal`,
  el diagrama (y su título) va en una página A4 apaisada. Con `alto=NN`, el diagrama se limita a NN mm de alto
  para que dos diagramas chicos compartan página.
- Pie con el texto de `--pie` y "Página N de M"; las imágenes sueltas llevan "Figura N." con su texto alternativo.
- `<!-- sin-salto -->` antes de un título `##` evita el salto de página de esa sección.
- Con `--indice`, agrega antes de la primera sección un índice de títulos (h2 y h3) con su página real
  (dos pasadas: la primera ubica cada título y la segunda escribe los números).
- Marcadores del PDF generados desde los títulos, y título y autor en las propiedades (si está `pypdf`).
- Con `--credenciales`, el texto entre `<!-- credenciales -->` y `<!-- /credenciales -->` se reemplaza por las
  contraseñas demo leídas de `.env` (DEMO_PASS_*) y se escribe al lado del PDF `ATCIU_Acceso_Corrector.txt`.
  Las contraseñas nunca se imprimen y el PDF no puede quedar dentro del repo (es público).

Uso (requiere los paquetes `markdown` y, opcionalmente, `pypdf`; fuera de requirements.txt porque no los usa la app):
    python scripts/exportar_entrega_pdf.py [salida.pdf] [--origen docs/ruta.md] [--indice] [--pie "texto"]
                                           [--credenciales]
"""
import argparse
import html as html_lib
import re
import subprocess
import sys
import tempfile
from pathlib import Path

import markdown

RAIZ = Path(__file__).resolve().parents[1]
REPO = "https://github.com/mtrillo4991/atciu"
_args = argparse.ArgumentParser(description=__doc__.splitlines()[0])
_args.add_argument("salida", nargs="?", type=Path, default=RAIZ.parent / "ATCIU_Entrega2_Martin_Trillo.pdf")
_args.add_argument("--origen", type=Path, default=RAIZ / "docs/entrega/ENTREGA.md",
                   help="Markdown a exportar (relativo a la raíz del repo o absoluto)")
_args.add_argument("--indice", action="store_true", help="agrega un índice con número de página")
_args.add_argument("--pie", default="ATCIU · Martín Trillo · UTN FRBA", help="texto del pie de página")
_args.add_argument("--autor", default="Martín Trillo")
_args.add_argument("--credenciales", action="store_true",
                   help="incluye las contraseñas demo de .env (solo para el PDF que se sube al campus)")
_opciones = _args.parse_args()
ORIGEN = (RAIZ / _opciones.origen).resolve()
SALIDA = _opciones.salida

PIE = _opciones.pie.replace("\\", "").replace('"', "'")
MARGENES = f"""
  @bottom-left {{ content: "{PIE}"; font: 7.5pt 'Liberation Sans', Arial, sans-serif; color: #6b7785; }}
  @bottom-right {{ content: "Página " counter(page) " de " counter(pages);
                   font: 7.5pt 'Liberation Sans', Arial, sans-serif; color: #6b7785; }}"""
CSS = """
@page { size: A4; margin: 16mm 14mm 16mm 14mm; MARGENES }
@page apaisada { size: A4 landscape; margin: 12mm 12mm 14mm 12mm; MARGENES }
.horizontal { page: apaisada; }
.horizontal .mermaid svg { max-height: 170mm; }
body { font-family: 'Liberation Sans', Arial, sans-serif; font-size: 10pt; line-height: 1.4; color: #1a1a1a; }
h1 { font-size: 19pt; margin: 0 0 4pt; color: #0b3954; }
h2 { font-size: 14pt; color: #0b3954; border-bottom: 1.5px solid #0b3954; padding-bottom: 2pt;
     margin-top: 18pt; page-break-after: avoid; }
h2:not(:first-of-type):not(.sin-salto) { page-break-before: always; }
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
figure { margin: 6pt 0 10pt; text-align: center; page-break-inside: avoid; }
figure img { margin: 0; }
figcaption { font-size: 8.5pt; color: #4a5866; margin-top: 2pt; }
.indice { page-break-before: always; page-break-after: always; }
.indice-titulo { font-size: 14pt; font-weight: bold; color: #0b3954; border-bottom: 1.5px solid #0b3954;
                 padding-bottom: 2pt; margin: 0 0 8pt; }
.indice-fila { display: flex; align-items: baseline; margin: 2.5pt 0; font-size: 10pt; }
.indice-fila.n3 { padding-left: 14pt; font-size: 9pt; color: #333; }
.indice-fila a { color: inherit; }
.indice-fila .relleno { flex: 1; border-bottom: 1px dotted #9aa5b1; margin: 0 4pt; transform: translateY(-3pt); }
.indice-fila.n2 { font-weight: bold; margin-top: 6pt; }
""".replace("MARGENES", MARGENES)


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


def numerar_figuras(cuerpo: str) -> str:
    """Las imágenes sueltas (no las de tablas) pasan a figuras numeradas con su texto alternativo."""
    contador = 0

    def reemplazar(m: re.Match) -> str:
        nonlocal contador
        contador += 1
        return f'<figure>{m.group(1)}<figcaption>Figura {contador}. {m.group(2)}</figcaption></figure>'

    return re.sub(r'<p>(<img alt="([^"]*)"[^>]*>)</p>', reemplazar, cuerpo)


def titulos(cuerpo: str) -> list[tuple[int, str, str]]:
    """(nivel, id, texto) de cada h2 y h3, en orden."""
    return [(int(n), i, re.sub(r"<[^>]+>", "", t).strip())
            for n, i, t in re.findall(r'<h([23])[^>]*?\bid="([^"]+)"[^>]*>(.*?)</h\1>', cuerpo, re.S)]


def con_indice(cuerpo: str, paginas: dict[str, int] | None) -> str:
    filas = "".join(
        f'<div class="indice-fila n{n}"><a href="#{i}">{html_lib.escape(html_lib.unescape(t))}</a>'
        f'<span class="relleno"></span><span>{(paginas or {}).get(i, 88)}</span></div>'
        for n, i, t in titulos(cuerpo[cuerpo.find("<h2"):]))  # lo anterior es la hoja 1, antes del índice
    indice = f'<div class="indice"><p class="indice-titulo">Índice</p>{filas}</div>'
    return cuerpo.replace("<h2", indice + "<h2", 1)


def imprimir(cuerpo: str, salida: Path, titulo: str) -> None:
    html = (f'<!DOCTYPE html><html lang="es"><head><meta charset="utf-8"><title>{html_lib.escape(titulo)}</title>'
            f'<style>{CSS}</style>'
            '<script src="https://cdn.jsdelivr.net/npm/mermaid@11/dist/mermaid.min.js"></script>'
            '<script>mermaid.initialize({startOnLoad: true, theme: "neutral", securityLevel: "strict"});</script>'
            f'</head><body>{cuerpo}</body></html>')
    with tempfile.NamedTemporaryFile("w", suffix=".html", delete=False, encoding="utf-8") as f:
        f.write(html)
    subprocess.run(["google-chrome", "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
                    "--generate-pdf-document-outline", "--allow-file-access-from-files",
                    "--virtual-time-budget=20000", f"--print-to-pdf={salida}", Path(f.name).as_uri()],
                   check=True, capture_output=True)


def ubicar_titulos(pdf: Path, cuerpo: str) -> dict[str, int]:
    """Página de cada título, buscando su texto después de la página del índice."""
    textos = [subprocess.run(["pdftotext", "-layout", "-f", str(p), "-l", str(p), str(pdf), "-"],
                             capture_output=True, text=True, check=True).stdout
              for p in range(1, _paginas(pdf) + 1)]
    normal = [re.sub(r"\s+", " ", t) for t in textos]
    inicio = next((k for k, t in enumerate(normal) if "Índice" in t), 0) + 1
    paginas, desde = {}, inicio
    for _, i, t in titulos(cuerpo):
        buscado = re.sub(r"\s+", " ", html_lib.unescape(t))[:45]
        for k in range(desde, len(normal)):
            if buscado in normal[k]:
                paginas[i], desde = k + 1, k
                break
    return paginas


def _paginas(pdf: Path) -> int:
    info = subprocess.run(["pdfinfo", str(pdf)], capture_output=True, text=True, check=True).stdout
    return int(re.search(r"Pages:\s+(\d+)", info).group(1))


def propiedades(pdf: Path, titulo: str) -> None:
    try:
        from pypdf import PdfReader, PdfWriter
    except ImportError:
        print("Aviso: sin pypdf no se cargan título ni autor en las propiedades del PDF.")
        return
    escritor = PdfWriter(clone_from=PdfReader(pdf))
    escritor.add_metadata({"/Title": titulo, "/Author": _opciones.autor, "/Subject": "Trabajo de fin de ciclo — UTN FRBA"})
    with open(pdf, "wb") as f:
        escritor.write(f)


USUARIOS_DEMO = (("comercial_demo", "Comercial", "DEMO_PASS_COMERCIAL"),
                 ("ingenieria_demo", "Ingeniería", "DEMO_PASS_INGENIERIA"),
                 ("admin_demo", "Administración", "DEMO_PASS_ADMIN"))
APP = "https://atciu-cygnus.streamlit.app"


def leer_credenciales(env: Path) -> list[tuple[str, str, str]]:
    """(usuario, rol, contraseña) desde .env; la última definición de cada variable gana. No imprime valores."""
    valores = {}
    for linea in env.read_text(encoding="utf-8").splitlines():
        m = re.match(r"\s*(DEMO_PASS_[A-Z]+)\s*=\s*(.*?)\s*$", linea)
        if m:
            valores[m.group(1)] = m.group(2).strip("'\"")
    faltan = [var for _, _, var in USUARIOS_DEMO if not valores.get(var)]
    if faltan:
        sys.exit(f"Faltan en .env: {', '.join(faltan)}")
    return [(usuario, rol, valores[var]) for usuario, rol, var in USUARIOS_DEMO]


def con_credenciales(texto: str, credenciales: list[tuple[str, str, str]]) -> str:
    # nowrap: una clave con guiones no debe partirse entre líneas (se copiaría con un salto).
    linea = "**Usuario / contraseña:** " + " · ".join(
        f'<span style="white-space:nowrap"><code>{u}</code> / <code>{c}</code></span>'
        for u, _, c in credenciales)
    texto, n = re.subn(r"<!-- credenciales -->.*?<!-- /credenciales -->", lambda _: linea, texto, flags=re.S)
    if n != 1:
        sys.exit(f"Se esperaba un bloque <!-- credenciales --> en {ORIGEN.name} y hay {n}")
    return texto


def escribir_acceso(destino: Path, credenciales: list[tuple[str, str, str]]) -> None:
    cuentas = "\n".join(f"  {rol:<15} usuario: {u:<16} contraseña: {c}" for u, rol, c in credenciales)
    destino.write_text(f"""ATCIU — Acceso para la corrección (Entrega 2, UTN FRBA)

Aplicación: {APP}
Repositorio: {REPO}

Cuentas demo (una por rol):
{cuentas}

- Si aparece una pantalla de hibernación de Streamlit, pulsar «Yes, get this app back up!» y esperar 1-3 minutos.
- Cinco intentos fallidos en 15 minutos bloquean ese usuario durante 15 minutos: en ese caso, usar otro.
- Cada usuario tiene un tope diario de gasto en IA; si se alcanza, la app lo informa.
- Consultas sugeridas: sección «Para el corrector» del README del repositorio.
- Estas contraseñas son solo para la corrección y se cambian después de la nota.
""", encoding="utf-8")


def main() -> None:
    texto = ORIGEN.read_text(encoding="utf-8")
    credenciales = None
    if _opciones.credenciales:
        if SALIDA.resolve().is_relative_to(RAIZ):
            sys.exit("Con --credenciales el PDF debe quedar fuera del repo (es público)")
        credenciales = leer_credenciales(RAIZ / ".env")
        texto = con_credenciales(texto, credenciales)
    titulo = re.search(r"^# (.+)$", texto, re.M).group(1).strip()
    texto = insertar_diagramas(texto)
    cuerpo = markdown.markdown(texto, extensions=["tables", "fenced_code", "toc"],
                               extension_configs={"toc": {"slugify": slug_github}})
    cuerpo = absolutizar(cuerpo)
    # El título de un diagrama apaisado viaja con él a la página horizontal.
    cuerpo = re.sub(r'(<h3[^>]*>.*?</h3>)\s*<div class="horizontal">', r'<div class="horizontal">\1', cuerpo)
    cuerpo = re.sub(r"(\[(?:COMPLETAR|ACTUALIZAR)[^\]]*\])", r'<span class="pendiente">\1</span>', cuerpo)
    cuerpo = numerar_figuras(cuerpo)
    # `<!-- sin-salto -->` antes de un título de sección: la sección sigue en la misma página.
    cuerpo = re.sub(r"<!-- sin-salto -->\s*<h2", '<h2 class="sin-salto"', cuerpo)
    pendientes = len(re.findall(r"\[(?:COMPLETAR|ACTUALIZAR)", texto))
    if _opciones.indice:
        imprimir(con_indice(cuerpo, None), SALIDA, titulo)  # primera pasada: ubica cada título
        cuerpo = con_indice(cuerpo, ubicar_titulos(SALIDA, cuerpo))
    imprimir(cuerpo, SALIDA, titulo)
    propiedades(SALIDA, titulo)
    print(f"PDF: {SALIDA} · {_paginas(SALIDA)} páginas · marcadores pendientes: {pendientes}")
    if credenciales:
        acceso = SALIDA.resolve().parent / "ATCIU_Acceso_Corrector.txt"
        escribir_acceso(acceso, credenciales)
        print(f"Credenciales incluidas ({len(credenciales)}) en el PDF y en {acceso}")


if __name__ == "__main__":
    main()
