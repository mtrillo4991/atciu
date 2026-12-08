"""Limpieza de fragmentos para su visualización."""
import re


def limpiar_fragmento(texto: str) -> str:
    lineas = []
    for linea in texto.splitlines():
        linea = re.sub(r"[^\S\n]+", " ", linea).strip()
        if len(linea) <= 2 or "□" in linea or "�" in linea:
            continue
        if not lineas or linea != lineas[-1]:
            lineas.append(linea)
    return "\n".join(lineas)
