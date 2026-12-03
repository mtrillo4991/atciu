"""Salida del LLM en Markdown sin imágenes ni enlaces (OWASP LLM05, hallazgo H09).

Se escapan los caracteres que forman imágenes, enlaces y referencias ([ ] ( ) < > !), así que
`![x](https://...)` o `[clic](https://...)` se muestran como texto y el navegador no hace ninguna
solicitud. Se conservan negritas, listas y saltos de línea, que no dependen de esos caracteres.
Streamlit además ignora el HTML crudo (unsafe_allow_html=False).
"""
import re

_ESPECIALES = re.compile(r"([\\\[\]()<>!])")


def markdown_seguro(texto: str) -> str:
    return _ESPECIALES.sub(r"\\\1", texto or "")
