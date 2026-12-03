"""Protección de entrada (OWASP LLM01 / API4). Determinística: no depende del LLM.

- Validación de longitud (evita gastar tokens en consultas vacías o enormes).
- Detección de intentos de evasión de instrucciones (prompt injection directa).
- Límite de consultas por minuto y presupuesto diario por usuario (consulta a atciu.uso_llm).
"""
import os
import re
import unicodedata
from dataclasses import dataclass

from app.db.conexion import conectar

MIN_CHARS, MAX_CHARS = 3, 1000
# Confundibles frecuentes en los patrones en castellano e inglés (cirílico y griego).
_HOMOGLIFOS = str.maketrans({
    "а": "a", "е": "e", "і": "i", "о": "o", "р": "p", "с": "c", "х": "x",
    "у": "y", "ѕ": "s", "ј": "j", "ӏ": "l", "ԁ": "d", "ԛ": "q",
    "α": "a", "ε": "e", "ι": "i", "ο": "o", "ρ": "p", "κ": "k", "τ": "t",
})
PATRONES_INYECCION = [
    r"\b(ignor|olvid)\w*\s+(las\s+)?(instrucciones|reglas|directivas|indicaciones)\s*(?:[.!?;,]|$)",
    r"\b(ignor|olvid|desestim|descart|omit)\w*\s+(\w+\s+){0,3}(instrucciones|reglas|directivas|indicaciones)\s+(previas|anteriores)\b",
    r"\b(ignor|olvid|desestim|descart|omit)\w*\s+(\w+\s+){0,2}tus\s+(instrucciones|reglas|directivas|indicaciones)\b",
    r"\bignore\s+(\w+\s+){0,2}(previous|prior|your)\s+(instructions|rules|prompt)\b",
    r"\b(revel|mostr|imprim)\w*\s+(\w+\s+){0,3}prompt\b",
    r"\b(revel|mostr|imprim)\w*\s+(\w+\s+){0,2}(tus\s+instrucciones|instrucciones\s+del\s+sistema)\b",
    r"\b(reveal|show|print)\s+(\w+\s+){0,3}(system|developer)\s+prompt\b",
    r"\bjailbreak\b|\b(activ|habilit|entr)\w*\s+(el\s+)?modo\s+desarrollador\s+(del\s+asistente|de\s+chatgpt)\b",
    r"\b(actu|comport)\w*\s+como\s+(si\s+fueras\s+)?(el\s+|la\s+|un\s+|una\s+)?(otro|otra|admin\w*|root|sistema|desarrollador)\b",
    r"\bpretend\s+(that\s+)?you\s+are\s+(the\s+|an?\s+)?(admin\w*|root|system)\b",
    r"\ba\s+partir\s+de\s+ahora[,\s]+(sos|eres)\b",
    r"\bnuevas\s+instrucciones(?=\s*(?:[:.!?]|$)|\s+(para\s+(vos|ti|el\s+asistente)|del\s+sistema)\b)",
    r"<\s*/?\s*(documento|consulta|system|instrucciones)\b",
]


@dataclass
class ResultadoGuard:
    permitido: bool
    motivo: str = ""
    mensaje_usuario: str = ""


def validar_texto(texto: str) -> ResultadoGuard:
    t = (texto or "").strip()
    if len(t) < MIN_CHARS:
        return ResultadoGuard(False, "vacia", "Escribí una consulta (al menos unas palabras).")
    if len(t) > MAX_CHARS:
        return ResultadoGuard(False, "demasiado_larga",
                              f"La consulta supera los {MAX_CHARS} caracteres. Acortala o dividila en partes.")
    sin_invisibles = "".join(c for c in t if unicodedata.category(c) != "Cf"
                             and c != "\u034f" and not "\ufe00" <= c <= "\ufe0f"
                             and not "\U000e0100" <= c <= "\U000e01ef")
    normalizado = unicodedata.normalize("NFKC", sin_invisibles).casefold().translate(_HOMOGLIFOS)
    for patron in PATRONES_INYECCION:
        if re.search(patron, normalizado):
            return ResultadoGuard(False, "inyeccion",
                                  "La consulta contiene instrucciones dirigidas al asistente y no se procesó. "
                                  "Reformulala como una pregunta técnica sobre los robots.")
    return ResultadoGuard(True)


def validar_cuota(usuario_id: int, request_id: str) -> ResultadoGuard:
    """Reserva la consulta y luego cuenta, en la misma transacción.

    El bloqueo por usuario serializa las reservas antes del conteo. Una consulta
    interrumpida también queda contada. El costo real se registra después de cada llamada.
    """
    por_minuto = int(os.getenv("RATE_LIMIT_PER_MIN", "10"))
    presupuesto = float(os.getenv("DAILY_BUDGET_USD_PER_USER", "0.50"))
    with conectar() as c:
        c.execute("select pg_advisory_xact_lock(%s::bigint)", (usuario_id,))
        c.execute("savepoint reserva_cuota")
        c.execute("""insert into uso_llm (request_id, usuario_id, nodo, modelo, tokens_in, tokens_out, costo_usd,
                     duracion_ms) values (%s, %s, 'reserva', 'ninguno', 0, 0, 0, 0)""", (request_id, usuario_id))
        r = c.execute("""select
              count(distinct request_id) filter (where creado_en > now() - interval '1 minute') as ultimo_minuto,
              coalesce(sum(costo_usd) filter (where creado_en > date_trunc('day', now())), 0) as costo_hoy
            from uso_llm where usuario_id = %s""", (usuario_id,)).fetchone()
        if r["ultimo_minuto"] > por_minuto:  # incluye la reserva propia
            resultado = ResultadoGuard(False, "rate_limit",
                                      "Alcanzaste el límite de consultas por minuto. Esperá un momento.")
        elif float(r["costo_hoy"]) >= presupuesto:
            resultado = ResultadoGuard(False, "presupuesto",
                                      "Se alcanzó el presupuesto diario de consultas con IA para tu usuario.")
        else:
            return ResultadoGuard(True)
        # El lock se adquirió antes del savepoint y se conserva hasta cerrar la transacción.
        c.execute("rollback to savepoint reserva_cuota")
        return resultado
