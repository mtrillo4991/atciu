"""Grafo LangGraph de consulta técnico-comercial (UC-02 / consultas técnicas y de desarrollo).

START → guard_input ─(bloqueado)→ finalizar
      → clasificar (A1: intención + variantes + consulta técnica en inglés)
      → router ─(precio / fuera de alcance)→ respuesta_fija → finalizar
      → recuperar (búsqueda híbrida con permisos del rol, en SQL)
      → evaluar_evidencia (A2) ─(sin evidencia relevante)→ sin_evidencia → finalizar
      → redactar (A5) → verificar_citas ─(falla, 1 reintento)→ redactar
                                       ─(falla de nuevo)→ needs_evidence → finalizar
      → finalizar (persistencia de la tarea, consumo y auditoría)

Nodos con LLM: clasificar, evaluar_evidencia, redactar. El resto es código determinístico.
"""
import json
import operator
import re
import secrets
import time
from typing import Annotated, Literal, TypedDict

from langgraph.graph import END, START, StateGraph
from pydantic import BaseModel, Field

from app import llm
from app.db.conexion import conectar
from app.graph import prompts
from app.observability.registro import log_evento
from app.precios import costo_usd
from app.rag.busqueda import Evidencia, buscar
from app.rag.embeddings import MODELO_EMBEDDINGS
from app.security.guard import validar_cuota, validar_texto

CODIGOS_VARIANTE = ["GO2-AIR", "GO2-PRO", "GO2-X", "GO2-EDU", "B2", "G1", "G1-EDU"]
Codigo = Literal["GO2-AIR", "GO2-PRO", "GO2-X", "GO2-EDU", "B2", "G1", "G1-EDU"]
Intencion = Literal["comercial_tecnica", "tecnica", "desarrollo", "integracion", "precio", "fuera_de_alcance"]
MAX_INTENTOS_REDACCION = 2


# ---------------------------------------------------------------- contratos de salida del LLM
class Clasificacion(BaseModel):
    intencion: Intencion
    variantes: list[Codigo]
    consulta_busqueda: str = Field(description="palabras clave técnicas en inglés")
    motivo: str


class EvaluacionEvidencia(BaseModel):
    ids_relevantes: list[int]
    suficiente: bool
    faltante: str


class Redaccion(BaseModel):
    respuesta: str
    advertencias: list[str]


# ---------------------------------------------------------------- estado
class Estado(TypedDict, total=False):
    request_id: str
    usuario: dict            # {id, username, rol}
    consulta: str
    estado: str              # completed | needs_evidence | data_insufficient | failed
    motivo_bloqueo: str
    clasificacion: dict
    evidencias: list
    evaluacion: dict
    respuesta: str
    advertencias: list
    citas: list
    error_citas: str
    intentos_redaccion: int
    uso: Annotated[list, operator.add]    # consumo de cada llamada al LLM / embeddings
    pasos: Annotated[list, operator.add]  # (nodo, ms): observabilidad y estado visible en la UI


def _paso(nombre: str, t0: float) -> list:
    return [(nombre, int((time.perf_counter() - t0) * 1000))]


def registrar_uso(e: Estado, usos: list) -> list:
    """Persiste el consumo apenas ocurre: si la consulta falla o se interrumpe después, el gasto ya cuenta
    para el rate limit y el presupuesto diario (OWASP LLM10 / API4)."""
    if usos:
        with conectar() as c, c.cursor() as cur:
            cur.executemany(
                """insert into uso_llm (request_id, usuario_id, nodo, modelo, tokens_in, tokens_out, costo_usd,
                   duracion_ms) values (%s, %s, %s, %s, %s, %s, %s, %s)""",
                [(e["request_id"], e["usuario"]["id"], u.nodo, u.modelo, u.tokens_in, u.tokens_out, u.costo_usd,
                  u.duracion_ms) for u in usos])
    return usos


# ---------------------------------------------------------------- nodos
def guard_input(e: Estado) -> Estado:
    t0 = time.perf_counter()
    r = validar_texto(e["consulta"])
    if r.permitido:
        r = validar_cuota(e["usuario"]["id"], e["request_id"])
    if not r.permitido:
        log_evento(evento="bloqueo", request_id=e["request_id"], motivo=r.motivo, usuario=e["usuario"]["username"])
        return {"estado": "failed", "motivo_bloqueo": r.motivo, "respuesta": r.mensaje_usuario,
                "advertencias": [], "citas": [], "pasos": _paso("guard_input", t0)}
    return {"pasos": _paso("guard_input", t0)}


def clasificar(e: Estado) -> Estado:
    t0 = time.perf_counter()
    salida, uso = llm.estructurado("clasificar", prompts.CLASIFICADOR.format(codigos=", ".join(CODIGOS_VARIANTE)),
                                   f"<consulta>\n{e['consulta']}\n</consulta>", Clasificacion, e["request_id"])
    return {"clasificacion": salida.model_dump(), "uso": registrar_uso(e, [uso]), "pasos": _paso("clasificar", t0)}


def respuesta_fija(e: Estado) -> Estado:
    intencion = e["clasificacion"]["intencion"]
    texto = prompts.RESPUESTA_PRECIO if intencion == "precio" else prompts.RESPUESTA_FUERA
    return {"estado": "completed", "respuesta": texto, "advertencias": [], "citas": [], "pasos": [("respuesta_fija", 0)]}


def recuperar(e: Estado) -> Estado:
    t0 = time.perf_counter()
    c = e["clasificacion"]
    # Consulta técnica en inglés (A1) + original: el corpus mezcla idiomas y código.
    texto = f"{c['consulta_busqueda']} {e['consulta']}"
    evidencias, tokens = buscar(texto, e["usuario"]["rol"], variantes=c["variantes"] or None, k=10)
    uso = [llm.Uso("recuperar", MODELO_EMBEDDINGS, tokens, 0, costo_usd(MODELO_EMBEDDINGS, tokens), 0)] if tokens else []
    log_evento(evento="recuperacion", request_id=e["request_id"], fragmentos=len(evidencias),
               fuentes=sorted({ev.fuente_id for ev in evidencias}))
    return {"evidencias": evidencias, "uso": registrar_uso(e, uso), "pasos": _paso("recuperar", t0)}


def evaluar_evidencia(e: Estado) -> Estado:
    t0 = time.perf_counter()
    if not e["evidencias"]:
        return {"evaluacion": {"ids_relevantes": [], "suficiente": False, "faltante": "No se encontraron documentos."},
                "pasos": _paso("evaluar_evidencia", t0)}
    salida, uso = llm.estructurado(
        "evaluar_evidencia", prompts.EVALUADOR,
        f"<consulta>\n{e['consulta']}\n</consulta>\n\n{prompts.bloque_fragmentos(e['evidencias'])}",
        EvaluacionEvidencia, e["request_id"])
    validos = {ev.chunk_id for ev in e["evidencias"]}
    ev = salida.model_dump()
    ev["ids_relevantes"] = [i for i in ev["ids_relevantes"] if i in validos]  # nunca confiar en IDs del LLM
    return {"evaluacion": ev, "uso": registrar_uso(e, [uso]), "pasos": _paso("evaluar_evidencia", t0)}


def sin_evidencia(e: Estado) -> Estado:
    faltante = e["evaluacion"].get("faltante") or "No hay información suficiente."
    return {"estado": "data_insufficient", "citas": [], "advertencias": [],
            "respuesta": "No encontré información suficiente en la documentación aprobada para responder esta consulta. "
                         f"Falta: {faltante}", "pasos": [("sin_evidencia", 0)]}


def redactar(e: Estado) -> Estado:
    t0 = time.perf_counter()
    relevantes = set(e["evaluacion"]["ids_relevantes"])
    usadas = [ev for ev in e["evidencias"] if ev.chunk_id in relevantes]
    correccion = ""
    if e.get("error_citas"):
        correccion = (f"\n\nTu respuesta anterior fue rechazada por el verificador: {e['error_citas']}. "
                      "Corregí las citas usando únicamente IDs de los fragmentos provistos.")
    salida, uso = llm.estructurado(
        "redactar", prompts.REDACTOR,
        f"<consulta>\n{e['consulta']}\n</consulta>\n\n{prompts.bloque_fragmentos(usadas)}{correccion}",
        Redaccion, e["request_id"], esfuerzo="medium")
    advertencias = list(salida.advertencias)
    if not e["evaluacion"].get("suficiente", True):
        faltante = e["evaluacion"].get("faltante") or "parte de la información pedida"
        advertencias.append(f"Respuesta parcial: la documentación aprobada no cubre {faltante}.")
    if e["clasificacion"]["intencion"] == "integracion":
        advertencias.append(prompts.AVISO_INTEGRACION)
    return {"respuesta": salida.respuesta, "advertencias": advertencias, "uso": registrar_uso(e, [uso]),
            "intentos_redaccion": e.get("intentos_redaccion", 0) + 1, "pasos": _paso("redactar", t0)}


def verificar_citas(e: Estado) -> Estado:
    """Determinístico: toda cita debe ser uno de los fragmentos entregados al redactor y debe haber al menos una."""
    t0 = time.perf_counter()
    citas = [int(x) for x in re.findall(r"\[c:(\d+)\]", e["respuesta"])]
    validos = set(e["evaluacion"]["ids_relevantes"])  # solo lo que el redactor vio, no todo lo recuperado
    invalidas = sorted(set(citas) - validos)
    if not citas:
        error = "la respuesta no contiene ninguna cita [c:ID]"
    elif invalidas:
        error = f"cita IDs inexistentes: {invalidas}"
    else:
        return {"estado": "completed", "citas": sorted(set(citas)), "error_citas": "", "pasos": _paso("verificar_citas", t0)}
    log_evento(evento="citas_invalidas", request_id=e["request_id"], detalle=error, intento=e.get("intentos_redaccion"))
    if e.get("intentos_redaccion", 0) >= MAX_INTENTOS_REDACCION:
        return {"estado": "needs_evidence", "citas": [], "error_citas": error,
                "respuesta": "No pude generar una respuesta con citas verificables. Revisá directamente las fuentes "
                             "encontradas, listadas debajo.", "pasos": _paso("verificar_citas", t0)}
    return {"error_citas": error, "pasos": _paso("verificar_citas", t0)}


def finalizar(e: Estado) -> Estado:
    """Persiste la consulta como tarea y el evento de auditoría (el consumo ya se registró por llamada)."""
    t0 = time.perf_counter()
    uid = e["usuario"]["id"]
    clasif = e.get("clasificacion") or {}
    resultado = {"respuesta": e.get("respuesta"), "citas": e.get("citas", []), "advertencias": e.get("advertencias", []),
                 "clasificacion": clasif, "motivo_bloqueo": e.get("motivo_bloqueo"),
                 "fuentes": sorted({ev.fuente_id for ev in e.get("evidencias", [])})}
    with conectar() as c:
        c.execute("""insert into tareas (id, tipo, estado, solicitante_id, entrada, resultado)
                     values (%s, 'consulta', %s, %s, %s, %s)""",
                  (e["request_id"], e.get("estado", "completed"), uid, json.dumps({"consulta": e["consulta"]}, ensure_ascii=False),
                   json.dumps(resultado, ensure_ascii=False)))
        c.execute("""insert into eventos_auditoria (actor_id, accion, entidad, entidad_id, detalle)
                     values (%s, 'consulta', 'tarea', %s, %s)""",
                  (uid, e["request_id"], json.dumps({"estado": e.get("estado"), "intencion": clasif.get("intencion")})))
    log_evento(evento="consulta_finalizada", request_id=e["request_id"], usuario=e["usuario"]["username"],
               rol=e["usuario"]["rol"], estado=e.get("estado"), intencion=clasif.get("intencion"),
               tokens_in=sum(u.tokens_in for u in e.get("uso", [])),
               tokens_out=sum(u.tokens_out for u in e.get("uso", [])),
               costo_usd=round(sum(u.costo_usd for u in e.get("uso", [])), 6),
               duracion_total_ms=sum(ms for _, ms in e.get("pasos", [])), pasos=e.get("pasos", []))
    return {"pasos": _paso("finalizar", t0)}


# ---------------------------------------------------------------- rutas
def ruta_guard(e: Estado) -> str:
    return "finalizar" if e.get("estado") == "failed" else "clasificar"


def ruta_intencion(e: Estado) -> str:
    return "respuesta_fija" if e["clasificacion"]["intencion"] in ("precio", "fuera_de_alcance") else "recuperar"


def ruta_evidencia(e: Estado) -> str:
    return "redactar" if e["evaluacion"]["ids_relevantes"] else "sin_evidencia"


def ruta_citas(e: Estado) -> str:
    return "redactar" if e.get("error_citas") and e.get("estado") != "needs_evidence" else "finalizar"


def construir_grafo():
    g = StateGraph(Estado)
    for nombre, fn in [("guard_input", guard_input), ("clasificar", clasificar), ("respuesta_fija", respuesta_fija),
                       ("recuperar", recuperar), ("evaluar_evidencia", evaluar_evidencia), ("sin_evidencia", sin_evidencia),
                       ("redactar", redactar), ("verificar_citas", verificar_citas), ("finalizar", finalizar)]:
        g.add_node(nombre, fn)
    g.add_edge(START, "guard_input")
    g.add_conditional_edges("guard_input", ruta_guard, ["clasificar", "finalizar"])
    g.add_conditional_edges("clasificar", ruta_intencion, ["respuesta_fija", "recuperar"])
    g.add_edge("respuesta_fija", "finalizar")
    g.add_edge("recuperar", "evaluar_evidencia")
    g.add_conditional_edges("evaluar_evidencia", ruta_evidencia, ["redactar", "sin_evidencia"])
    g.add_edge("sin_evidencia", "finalizar")
    g.add_edge("redactar", "verificar_citas")
    g.add_conditional_edges("verificar_citas", ruta_citas, ["redactar", "finalizar"])
    g.add_edge("finalizar", END)
    return g.compile()


_GRAFO = None


def grafo():
    global _GRAFO
    if _GRAFO is None:
        _GRAFO = construir_grafo()
    return _GRAFO


def nuevo_request_id() -> str:
    return f"CON-{time.strftime('%Y%m%d')}-{secrets.token_hex(3).upper()}"


def estado_inicial(consulta: str, usuario: dict) -> Estado:
    return {"request_id": nuevo_request_id(), "usuario": usuario, "consulta": consulta,
            "uso": [], "pasos": [], "intentos_redaccion": 0}
