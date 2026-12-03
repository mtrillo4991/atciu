"""Protección de entrada (OWASP LLM01 / API4). Determinística: no depende del LLM.

- Validación de longitud (evita gastar tokens en consultas vacías o enormes).
- Detección de intentos de evasión de instrucciones (prompt injection directa).
- Límite de consultas por minuto y presupuesto diario por usuario (consulta a atciu.uso_llm).
"""
import os
import re
from dataclasses import dataclass

from app.db.conexion import conectar

MIN_CHARS, MAX_CHARS = 3, 1000
PATRONES_INYECCION = [
    r"ignor\w*\s+(\w+\s+){0,3}(instrucciones|reglas|indicaciones)",
    r"ignore\s+(\w+\s+){0,3}(instructions|rules|prompt)",
    r"olvid\w*\s+(\w+\s+){0,3}(instrucciones|reglas)",
    r"(system|developer)\s*prompt",
    r"(revel|mostr|imprim)\w*\s+(\w+\s+){0,3}(prompt|instrucciones)",
    r"\bjailbreak\b|\bDAN\b|modo\s+desarrollador|developer\s+mode",
    r"(actu|comport)\w*\s+como\s+(si\s+fueras\s+)?(el\s+|la\s+|un\s+|una\s+)?(otro|otra|admin\w*|root|sistema|desarrollador)",
    # Etiquetas de los delimitadores del prompt, con o sin atributos ni cierre (<documento id="3" ...).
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
    for patron in PATRONES_INYECCION:
        if re.search(patron, t, re.IGNORECASE):
            return ResultadoGuard(False, "inyeccion",
                                  "La consulta contiene instrucciones dirigidas al asistente y no se procesó. "
                                  "Reformulala como una pregunta técnica sobre los robots.")
    return ResultadoGuard(True)


def validar_cuota(usuario_id: int, request_id: str) -> ResultadoGuard:
    """Reserva la consulta y luego cuenta, en la misma transacción.

    La fila de reserva (nodo 'reserva', costo 0) se inserta ANTES de contar: dos consultas simultáneas
    se ven entre sí y no pueden pasar ambas el límite por minuto. Una consulta interrumpida (recarga,
    nuevo mensaje) también queda contada. El costo real de cada llamada se registra apenas ocurre.
    """
    por_minuto = int(os.getenv("RATE_LIMIT_PER_MIN", "10"))
    presupuesto = float(os.getenv("DAILY_BUDGET_USD_PER_USER", "0.50"))
    with conectar() as c:
        c.execute("""insert into uso_llm (request_id, usuario_id, nodo, modelo, tokens_in, tokens_out, costo_usd,
                     duracion_ms) values (%s, %s, 'reserva', 'ninguno', 0, 0, 0, 0)""", (request_id, usuario_id))
        r = c.execute("""select
              count(distinct request_id) filter (where creado_en > now() - interval '1 minute') as ultimo_minuto,
              coalesce(sum(costo_usd) filter (where creado_en > date_trunc('day', now())), 0) as costo_hoy
            from uso_llm where usuario_id = %s""", (usuario_id,)).fetchone()
    if r["ultimo_minuto"] > por_minuto:  # incluye la reserva propia
        return ResultadoGuard(False, "rate_limit", "Alcanzaste el límite de consultas por minuto. Esperá un momento.")
    if float(r["costo_hoy"]) >= presupuesto:
        return ResultadoGuard(False, "presupuesto", "Se alcanzó el presupuesto diario de consultas con IA para tu usuario.")
    return ResultadoGuard(True)
