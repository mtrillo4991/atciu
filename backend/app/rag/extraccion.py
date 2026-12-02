"""Extracción de texto por secciones desde HTML, Markdown y PDF.

Objetivo: que cada bloque sea autocontenido. En las tablas de especificaciones,
cada valor queda junto al nombre de su variante; si no, la IA podría atribuir
un dato a la variante equivocada (regla de la Entrega 1: no inferir equivalencias).
"""
import io
import re
from dataclasses import dataclass

from bs4 import BeautifulSoup
from pypdf import PdfReader

# Prefijo de producto para las grillas de unitree.com (las columnas dicen "AIR", "X", etc.).
PRODUCTO_POR_FUENTE = {"F01": "Go2", "F02": "B2", "F03": "G1"}
NOTA_SIMBOLOS = ("Nota: la página usa los símbolos ●, ○ y ◕ sin leyenda publicada; "
                 "no deben interpretarse como 'sí/no/parcial' sin confirmación.")


@dataclass
class Bloque:
    seccion: str
    texto: str


def _limpio(texto: str) -> str:
    return " ".join(texto.split())


# ---------------------------------------------------------------- HTML
def _grillas_unitree(soup: BeautifulSoup, producto: str) -> list[Bloque]:
    """Convierte las grillas div.parameter de unitree.com en líneas por variante."""
    bloques = []
    for grilla in soup.select("div.parameter"):
        versiones = [_limpio(p.get_text(" ")) for p in grilla.select("ul.versions > li > p.name")]
        nombres = [f"{producto} {v}" for v in versiones] or [producto]
        for cat in grilla.select("div.categorys"):
            titulo = _limpio(cat.select_one(".category-name").get_text(" ")) if cat.select_one(".category-name") else "Especificaciones"
            lineas = []
            for li in cat.select("ul.params > li"):
                nombre = li.select_one("p.name")
                valores = [_limpio(v.get_text(" ")) for v in li.select("div.values")]
                if not nombre or not valores:
                    continue
                if len(valores) == len(nombres):
                    pares = "; ".join(f"{n}: {v or '—'}" for n, v in zip(nombres, valores))
                else:  # estructura inesperada: no se asigna a ciegas
                    pares = "valores sin variante asignada: " + " | ".join(valores)
                lineas.append(f"{_limpio(nombre.get_text(' '))} — {pares}")
            if lineas:
                texto = "\n".join(lineas)
                if any(s in texto for s in "●○◕"):
                    texto += "\n" + NOTA_SIMBOLOS
                bloques.append(Bloque(f"Especificaciones {producto} — {titulo}", texto))
        grilla.decompose()

    # Variante B2: ul.parameter > li (div.name + div.value), una sola variante.
    for lista in soup.select("ul.parameter"):
        lineas = []
        for li in lista.select(":scope > li"):
            nombre, valor = li.select_one("div.name"), li.select_one("div.value")
            if nombre and valor:
                valores = " / ".join(_limpio(p.get_text(" ")) for p in valor.find_all("p")) or _limpio(valor.get_text(" "))
                lineas.append(f"{_limpio(nombre.get_text(' '))} — {producto}: {valores}")
        if lineas:
            bloques.append(Bloque(f"Especificaciones {producto}", "\n".join(lineas)))
        lista.decompose()

    # Variante G1: div.params > div.part (div.category + ul.value > li > div.valPart...).
    # La fila "Model" indica el nombre de cada columna.
    for params in soup.select("div.params"):
        nombres = None
        for parte in params.select("div.part"):
            cat = parte.select_one(".category")
            titulo = _limpio(cat.get_text(" ")) if cat else "Especificaciones"
            lineas = []
            for li in parte.select("ul.value > li"):
                celdas = [_limpio(c.get_text(" ")) for c in li.select(":scope > div.valPart")]
                if len(celdas) < 2:
                    continue
                if celdas[0].lower() == "model":
                    nombres = celdas[1:]
                    continue
                valores = celdas[1:]
                if nombres and len(nombres) == len(valores):
                    pares = "; ".join(f"{n}: {v}" for n, v in zip(nombres, valores))
                else:
                    pares = "valores sin variante asignada: " + " | ".join(valores)
                lineas.append(f"{celdas[0]} — {pares}")
            if lineas:
                bloques.append(Bloque(f"Especificaciones {producto} — {titulo}", "\n".join(lineas)))
        params.decompose()
    return bloques


def _tabla_a_lineas(tabla) -> str:
    filas = []
    encabezado = None
    for tr in tabla.find_all("tr"):
        celdas = [_limpio(c.get_text(" ")) for c in tr.find_all(["th", "td"])]
        if not any(celdas):
            continue
        if tr.find("th") and encabezado is None:
            encabezado = celdas
            continue
        if encabezado and len(encabezado) == len(celdas):
            filas.append("; ".join(f"{h}: {c}" for h, c in zip(encabezado, celdas)))
        else:
            filas.append(f"{celdas[0]}: " + " | ".join(celdas[1:]) if len(celdas) > 1 else celdas[0])
    return "\n".join(filas)


def extraer_html(contenido: bytes, fuente_id: str) -> list[Bloque]:
    soup = BeautifulSoup(contenido, "html.parser")
    for t in soup(["script", "style", "noscript", "nav", "footer", "header", "svg", "form"]):
        t.decompose()
    bloques = []
    if fuente_id in PRODUCTO_POR_FUENTE:
        bloques += _grillas_unitree(soup, PRODUCTO_POR_FUENTE[fuente_id])

    # Resto del contenido, agrupado por encabezados h1–h3.
    cuerpo = soup.find("main") or soup.find("article") or soup.body or soup
    seccion, partes = "Introducción", []

    def cerrar():
        texto = "\n".join(p for p in partes if p)
        if len(texto) > 40:
            bloques.append(Bloque(seccion, texto))

    for el in cuerpo.find_all(["h1", "h2", "h3", "h4", "p", "li", "table"]):
        if el.find_parent("table") is not None:
            continue
        if el.name in ("h1", "h2", "h3", "h4"):
            cerrar()
            seccion, partes = _limpio(el.get_text(" ")) or seccion, []
        elif el.name == "table":
            partes.append(_tabla_a_lineas(el))
        elif el.name == "li" and el.find(["p", "li"]):
            continue  # se toma el contenido interno, no el contenedor
        else:
            partes.append(_limpio(el.get_text(" ")))
    cerrar()
    return bloques


# ---------------------------------------------------------------- Markdown
def extraer_md(contenido: bytes) -> list[Bloque]:
    bloques, seccion, partes = [], "Introducción", []
    for linea in contenido.decode("utf-8", errors="replace").splitlines():
        m = re.match(r"^#{1,4}\s+(.*)", linea)
        if m:
            if "".join(partes).strip():
                bloques.append(Bloque(seccion, "\n".join(partes).strip()))
            seccion, partes = m.group(1).strip(), []
        else:
            partes.append(linea.rstrip())
    if "".join(partes).strip():
        bloques.append(Bloque(seccion, "\n".join(partes).strip()))
    return bloques


# ---------------------------------------------------------------- PDF
def extraer_pdf(contenido: bytes) -> list[Bloque]:
    lector = PdfReader(io.BytesIO(contenido))
    bloques = []
    for n, pagina in enumerate(lector.pages, start=1):
        texto = (pagina.extract_text() or "").strip()
        texto = re.sub(r"[ \t]+", " ", texto)
        if len(texto) > 40:
            bloques.append(Bloque(f"p. {n}", texto))
    return bloques


# ---------------------------------------------------------------- Código
_INICIO_PY = re.compile(r"^(\s{0,4})(class|def|async def)\s+(\w+)")
_INICIO_CPP = re.compile(r"^\s{0,4}(?:class|struct)\s+(\w+)|^\s{0,8}[\w:<>,~\*&\s]+?\b(\w+)\s*\([^;]*\)\s*(?:const)?\s*(?:override)?\s*\{?\s*$")
_NO_FUNCION = {"if", "for", "while", "switch", "return", "else", "catch"}


def extraer_codigo(contenido: bytes, lenguaje: str) -> list[Bloque]:
    """Corta el código por clase/función para que cada fragmento sea un ejemplo entendible."""
    bloques, nombre, actual = [], "encabezado e imports", []
    for linea in contenido.decode("utf-8", errors="replace").splitlines():
        nuevo = None
        if lenguaje == "py":
            m = _INICIO_PY.match(linea)
            nuevo = m.group(3) if m else None
        else:
            m = _INICIO_CPP.match(linea)
            if m:
                nuevo = m.group(1) or m.group(2)
                nuevo = None if nuevo in _NO_FUNCION else nuevo
        if nuevo and "".join(actual).strip():
            bloques.append(Bloque(nombre, "\n".join(actual).strip("\n")))
            actual = []
        if nuevo:
            nombre = nuevo
        actual.append(linea.rstrip())
    if "".join(actual).strip():
        bloques.append(Bloque(nombre, "\n".join(actual).strip("\n")))
    etiqueta = "Python" if lenguaje == "py" else "C++"
    return [Bloque(f"{etiqueta} · {b.seccion} ({separar_identificador(b.seccion)})", b.texto) for b in bloques]


def separar_identificador(nombre: str) -> str:
    """'GetFsmId' → 'get fsm id'; 'terminal_handle' → 'terminal handle' (mejora la búsqueda)."""
    nombre = re.sub(r"([a-z0-9])([A-Z])", r"\1 \2", nombre.replace("_", " "))
    return re.sub(r"([A-Z]+)([A-Z][a-z])", r"\1 \2", nombre).lower().strip()


def extraer(contenido: bytes, tipo: str, fuente_id: str) -> list[Bloque]:
    if tipo == "html":
        return extraer_html(contenido, fuente_id)
    if tipo == "md":
        return extraer_md(contenido)
    if tipo == "pdf":
        return extraer_pdf(contenido)
    if tipo in ("py", "cpp"):
        return extraer_codigo(contenido, tipo)
    raise ValueError(f"tipo no soportado: {tipo}")
