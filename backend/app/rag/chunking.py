"""División de bloques en fragmentos (chunks) citables y etiquetado de variantes."""
import re
from dataclasses import dataclass, field

from app.rag.extraccion import Bloque

MAX_CHARS = 1200
SOLAPAMIENTO_LINEAS = 1

# Las variantes específicas preceden a los modelos base, que excluyen sufijos.
PATRONES_VARIANTE = [
    ("GO2-W", r"\bGo2-W\b"),
    ("GO2-AIR", r"\bGo2\s*AIR\b"),
    ("GO2-PRO", r"\bGo2\s*PRO\b"),
    ("GO2-X", r"\bGo2\s*X\b"),
    ("GO2-EDU", r"\bGo2\s*EDU\b"),
    ("B2", r"\bB2\b"),
    ("G1-EDU", r"\bG1[\s-]*EDU\b"),
    ("G1-D", r"\bG1-D\b(?!-\w)"),
    ("G1-PLUS", r"\bG1(?:\+(?!\w)|-PLUS\b)"),
    ("G1", r"\bG1\b(?![-+]|\s*EDU\b)"),
    ("H2-D", r"\bH2-D\b"),
    ("H2", r"\bH2\b(?!-\w)"),
    ("R1-A-D", r"\bR1-A-D\b"),
    ("R1-A", r"\bR1-A\b(?!-\w)"),
    ("R1-7A", r"\bR1-7A\b"),
    ("R1", r"\bR1\b(?!-\w)"),
    ("A2", r"\bA2\b(?!-\w)"),
    ("AS2", r"\bAs2\b"),
    ("Z1", r"\bZ1\b"),
    ("D2", r"\b(?:D2\s+(?:robotic\s+)?arm|Unitree\s+D2)\b"),
    ("DEX3-1", r"\bDex3-1\b"),
    ("DEX5-1", r"\bDex5-1\b"),
]

VARIANTES_GUIAS_MODELO = {
    "M03": ["B2"],
    "M04": ["GO2-AIR", "GO2-PRO", "GO2-X", "GO2-EDU"],
    "M05": ["GO2-W"],
    "M06": ["G1", "G1-EDU"],
    "M07": ["G1-PLUS"],
    "M08": ["G1-D"],
    "M09": ["H2"],
    "M10": ["H2-D"],
    "M11": ["R1"],
    "M12": ["R1-A"],
    "M13": ["R1-A-D"],
    "M14": ["A2"],
    "M15": ["AS2"],
    "M16": ["Z1"],
    "M17": ["D2"],
    "M18": ["R1-7A"],
    "M19": ["DEX3-1"],
    "M20": ["DEX5-1"],
}

# Si el texto no menciona variantes, se usan las del documento.
VARIANTES_POR_FUENTE = {
    **VARIANTES_GUIAS_MODELO,
    "F01": ["GO2-AIR", "GO2-PRO", "GO2-X", "GO2-EDU"],
    "F02": ["B2"], "F04": ["B2"], "S02": ["B2"], "M01": ["B2"], "M02": ["B2"],
    "F03": ["G1", "G1-EDU"],
    "F05": ["GO2-AIR", "GO2-PRO", "GO2-EDU"],
    # SDK: según F01/F03, el SDK está disponible en Go2 EDU (parcial en X) y en G1 EDU.
    **{f: ["B2"] for f in ("G02", "G06", "G09", "G11")},
    **{f: ["GO2-EDU", "GO2-X"] for f in ("G03", "G07", "G12")},
    **{f: ["G1-EDU"] for f in ("G04", "G05", "G08", "G10", "G13")},
}


@dataclass
class Chunk:
    orden: int
    seccion: str
    contenido: str
    variantes: list[str] = field(default_factory=list)


def detectar_variantes(texto: str, fuente_id: str) -> list[str]:
    encontradas = [cod for cod, pat in PATRONES_VARIANTE if re.search(pat, texto, re.IGNORECASE)]
    por_fuente = VARIANTES_POR_FUENTE.get(fuente_id, [])
    if fuente_id in VARIANTES_GUIAS_MODELO:
        encontradas = [codigo for codigo in encontradas if codigo in por_fuente]
    return encontradas or por_fuente


def _partir(texto: str) -> list[str]:
    """Parte por líneas sin superar MAX_CHARS, repitiendo la última línea como contexto."""
    lineas = [l for l in texto.splitlines() if l.strip()]
    partes, actual = [], []
    for linea in lineas:
        while len(linea) > MAX_CHARS:  # línea larguísima (PDF sin saltos)
            corte = linea.rfind(" ", 0, MAX_CHARS)
            corte = corte if corte > MAX_CHARS // 2 else MAX_CHARS
            if actual:
                partes.append("\n".join(actual)); actual = []
            partes.append(linea[:corte]); linea = linea[corte:].lstrip()
        if actual and len("\n".join(actual + [linea])) > MAX_CHARS:
            partes.append("\n".join(actual))
            actual = actual[-SOLAPAMIENTO_LINEAS:] if SOLAPAMIENTO_LINEAS else []
        actual.append(linea)
    if actual:
        partes.append("\n".join(actual))
    return partes


# Decisión 2/12/2026: ATCIU no maneja precios. Las páginas oficiales publican filas de precio
# ("Price(Tax and freight excluded) — Go2 AIR: $1600 ..."); se eliminan en la ingesta, antes de los embeddings.
_LINEA_PRECIO = re.compile(r"^\s*(price|precio)\b|(US\s?\$|USD|\$)\s*[0-9]", re.IGNORECASE)


def quitar_precios(texto: str) -> str:
    return "\n".join(linea for linea in texto.splitlines() if not _LINEA_PRECIO.search(linea))


def dividir(bloques: list[Bloque], fuente_id: str, titulo: str) -> list[Chunk]:
    chunks = []
    for bloque in bloques:
        texto = quitar_precios(bloque.texto)
        if not texto.strip():
            continue
        for parte in _partir(texto):
            # Encabezado de contexto: mejora la recuperación y deja la cita autocontenida.
            contenido = f"[{fuente_id} · {titulo} · {bloque.seccion}]\n{parte}"
            chunks.append(Chunk(len(chunks), bloque.seccion, contenido, detectar_variantes(contenido, fuente_id)))
    return chunks
