"""Enmascarado conservador de datos personales en consultas técnicas."""
import re

# Ante un formato ambiguo se conserva el texto para no alterar valores técnicos.
_PATRONES = {
    "email": re.compile(r"[\w.!#$%&'*+/=?^`{|}~-]+@[\w-]+(?:\.[\w-]+)*\.[a-zA-Z]{2,}(?![\w-])"),
    "cuit": re.compile(r"(?<![\w-])[0-9]{2}-[0-9]{8}-[0-9](?![\w-])"),
    "dni": re.compile(
        r"(?<![\w.-])[0-9]{1,2}\.[0-9]{3}\.[0-9]{3}(?![\w-]|\.[\w])"
        r"|(?<=\bDNI)(?P<separador>[ \t]*[.:#]?[ \t]*)[0-9]{7,8}(?![\w/-]|\.[\w])"
        r"|(?<![\w./-])[0-9]{7,8}(?=[ \t]+DNI\b)",
        re.IGNORECASE,
    ),
    "teléfono": re.compile(
        r"(?<![\w.+/-])(?:"
        r"\+(?=(?:[ ()-]*[0-9]){8,15}(?![ ()-]*[0-9]))"
        r"(?:[0-9]{1,3} ?\([0-9]{2,4}\) ?)?[0-9](?:[ -]?[0-9])*"
        # Sin "+": con guion antes de los últimos 4 dígitos ("11 4567-8901"), con código de área entre
        # paréntesis o con 0 inicial ("011 4567 8901"). Solo espacios y sin 0 inicial no alcanza: así se
        # ven listas de valores técnicos ("1000 2000 3000 rpm").
        r"|(?:\([0-9]{2,5}\)[ -]?[0-9]{3,4}[ -]|[0-9]{2,5}[ -][0-9]{3,4}-|0[0-9]{1,4} [0-9]{3,4} )[0-9]{4}"
        r")(?![\w+/-]|\.[\w]|[ \t]*[0-9])"
    ),
}


def enmascarar_datos_personales(texto: str) -> tuple[str, dict[str, int]]:
    tipos = {}
    for tipo, patron in _PATRONES.items():
        marcador = f"[{tipo}]"
        reemplazo = rf"\g<separador>{marcador}" if tipo == "dni" else marcador
        texto, cantidad = patron.subn(reemplazo, texto)
        if cantidad:
            tipos[tipo] = cantidad
    return texto, tipos
