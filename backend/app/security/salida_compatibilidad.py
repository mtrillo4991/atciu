"""Control de afirmaciones positivas de aptitud eléctrica en salidas generadas."""
import html
import re
import unicodedata

CONEXION = r"(?:conect\w*|enchuf\w*|aliment\w*|connect\w*|plug\w*|power\w*|wir(?:e|ed|ing))"
APTITUD = re.compile(
    r"\b(?:(?:es|son|resulta[n]?|parece[n]?|queda[n]?|is|are|seems?|should be)\s+"
    r"(?:\w+\s+){0,2}(?:compatibles?|apt[oa]s?|adecuad[oa]s?|segur[oa]s?|viable|"
    r"safe|suitable|fit for|ready to (?:use|connect)|supported)\b"
    rf"|(?:pod[e]?s|puedes?|pueden|puedo|can|may|could)\b.{{0,45}}?\b{CONEXION}\b"
    rf"|(?:apt[oa]s? para|seguro|safe(?:ly)? to|suitable to)\s+{CONEXION}\b"
    rf"|{CONEXION}\b.{{0,45}}?\b(?:sin (?:ningun )?(?:problemas?|riesgos?)|"
    r"without (?:any )?(?:issues?|problems?|risk))\b"
    r"|funciona(?:ra)?\s+(?:bien|sin problemas)|works?\s+(?:fine|without issues))\b"
)
NEGACION = re.compile(
    r"\b(?:no(?! solo\b)|sin(?! (?:ningun )?(?:problemas?|riesgos?)\b)|nunca|"
    r"not|never|cannot|can['’]t|isn['’]t|aren['’]t|insufficient|insuficientes?|"
    r"falta(?:n)? (?:datos|evidencia)|unable)\b"
)
SOFTWARE = re.compile(r"\b(?:software|sdk\w*|ros(?:2)?|humble|foxy|python|version(?:es|s)?|firmware)\b")
ELECTRICO = re.compile(r"\b(?:volt\w*|tension|corriente|amper\w*|electri\w*|balizas?|"
                       r"power|supply|\d+\s*v|aliment\w*|enchuf\w*)\b")
CLAUSULAS = re.compile(r"[;!?\n]|(?<!\d)\.|\.(?!\d)|,\s+|\b(?:pero|sino|aunque|but|however)\b")


def afirma_aptitud(*textos: str, integracion: bool = False) -> bool:
    for texto in textos:
        normalizado = unicodedata.normalize("NFKD", html.unescape(texto).casefold())
        normalizado = "".join(c for c in normalizado if unicodedata.category(c) not in ("Cf", "Mn"))
        normalizado = re.sub(r"[*_`~]|<[^>]*>", "", normalizado)
        for clausula in CLAUSULAS.split(normalizado):
            for afirmacion in APTITUD.finditer(clausula):
                cerca = clausula[max(0, afirmacion.start() - 65):afirmacion.end() + 65]
                if SOFTWARE.search(cerca) and not ELECTRICO.search(cerca):
                    continue
                if not integracion and not re.search(rf"\b{CONEXION}\b", cerca):
                    continue
                hasta_afirmacion = clausula[max(0, afirmacion.start() - 65):afirmacion.end()]
                if not NEGACION.search(hasta_afirmacion):
                    return True
    return False
