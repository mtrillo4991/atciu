"""Grafo LangGraph de consulta técnico-comercial (UC-02) e integración (UC-01).

START → guard_input ─(bloqueado)→ finalizar
      → clasificar (A1: intención + variantes + consulta técnica en inglés)
      → router ─(precio / fuera de alcance)→ respuesta_fija → finalizar
      → recuperar (búsqueda híbrida con permisos del rol, en SQL)
      → integración: extraer_parametros (A4) → resolver_robot → compat_engine → redactar
      → evaluar_evidencia (A2) ─(sin evidencia relevante)→ sin_evidencia → finalizar
      → redactar (A5) → verificar_citas ─(falla, 1 reintento)→ redactar
                                       ─(falla de nuevo)→ needs_evidence → finalizar
      → finalizar (persistencia de la tarea, consumo y auditoría)

Nodos con LLM: clasificar, evaluar_evidencia, extraer_parametros, redactar. El resto es código determinístico.
"""
import json
import operator
import os
import re
import secrets
import time
import unicodedata
from typing import Annotated, Literal, TypedDict, get_args

import httpx
from langgraph.graph import END, START, StateGraph
from pydantic import BaseModel, Field

from app import llm, llm_local
from app.db.conexion import conectar
from app.graph import prompts
from app.graph.integracion import Extraccion, filtrar_extraccion, resolver_datos
from app.observability.registro import log_evento
from app.precios import costo_usd
from app.presentacion import ETIQUETAS, agrupar_vinetas, traducir_codigos
from app.rag.busqueda import K_PRODUCCION, Evidencia, buscar, buscar_panorama, texto_busqueda
from app.rag.embeddings import MODELO_EMBEDDINGS
from app.rules.compat_engine import evaluar, resultado_global
from app.security.autenticacion import validar_sesion
from app.security.guard import validar_cuota, validar_texto
from app.security.privacidad import enmascarar_datos_personales
from app.security.salida_compatibilidad import afirma_aptitud

Codigo = Literal[
    "GO2-AIR", "GO2-PRO", "GO2-X", "GO2-EDU", "B2", "G1", "G1-EDU",
    "GO2-W", "G1-PLUS", "G1-D", "H2", "H2-D", "R1", "R1-A", "R1-A-D",
    "A2", "AS2", "Z1", "D2", "R1-7A", "DEX3-1", "DEX5-1",
]
CODIGOS_VARIANTE = list(get_args(Codigo))
Intencion = Literal["comercial_tecnica", "tecnica", "desarrollo", "integracion", "precio", "fuera_de_alcance"]
MAX_INTENTOS_REDACCION = 2
MAX_VARIANTES_PANORAMA = 8  # hasta dos familias (p. ej. Go2 y B2); más que eso es un panorama general
SENALES_PRECIO = re.compile(
    r"\b(?:precios?|cotizacion(?:es)?|cotizar|cuanto\s+(?:sale|cuesta)|stock|"
    r"entrega\s+inmediata|disponibilidad\s+para\s+entrega|price|quote)\b"
)


# ---------------------------------------------------------------- contratos de salida del LLM
class Clasificacion(BaseModel):
    intencion: Intencion
    variantes: list[Codigo]
    consulta_busqueda: str = Field(description="palabras clave técnicas en inglés")
    panorama: bool = Field(description="pide una visión general o introductoria, no un dato puntual")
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
    inicio_consulta: float
    tarea_id: str
    parametros_extraidos: list
    datos_integracion: dict
    chequeos: list
    resultado_compat: str
    usuario: dict            # {id, username, rol}
    consulta: str
    estado: str              # completed | pending_review | needs_evidence | data_insufficient | failed
    motivo_bloqueo: str
    clasificacion: dict
    evidencias: list
    evaluacion: dict
    respuesta: str
    advertencias: list
    advertencias_llm: list[str]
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


def _estructurado(e: Estado, *args, **kwargs):
    try:
        return llm.estructurado(*args, **kwargs)
    except llm.SalidaInvalida as exc:
        if exc.uso is not None:
            registrar_uso(e, [exc.uso])
        raise


# ---------------------------------------------------------------- nodos
def guard_input(e: Estado) -> Estado:
    t0 = time.perf_counter()
    validar_sesion(e["usuario"])
    r = validar_texto(e["consulta"])
    if r.permitido:
        r = validar_cuota(e["usuario"]["id"], e["request_id"])
    # Se enmascara también lo bloqueado: la auditoría conserva el intento sin guardar datos personales.
    consulta, tipos = enmascarar_datos_personales(e["consulta"])
    if tipos:
        log_evento(evento="datos_personales_enmascarados", request_id=e["request_id"], tipos=tipos)
    if not r.permitido:
        log_evento(evento="bloqueo", request_id=e["request_id"], motivo=r.motivo, usuario=e["usuario"]["username"])
        return {"consulta": consulta, "estado": "failed", "motivo_bloqueo": r.motivo, "respuesta": r.mensaje_usuario,
                "advertencias": [], "citas": [], "pasos": _paso("guard_input", t0)}
    return {"consulta": consulta, "pasos": _paso("guard_input", t0)}


def _clasificar_local(e: Estado, sistema: str, usuario: str) -> tuple[Clasificacion | None, list]:
    try:
        salida, uso = llm_local.estructurado("clasificar", sistema, usuario, Clasificacion)
    except httpx.TimeoutException:
        motivo = "timeout"
    except (httpx.HTTPError, httpx.InvalidURL):
        motivo = "error_http"
    except (ValueError, KeyError, TypeError, OverflowError, RecursionError):
        motivo = "respuesta_o_configuracion_invalida"
    else:
        usos = registrar_uso(e, [uso])
        if salida is not None:
            return salida, usos
        log_evento(evento="clasificador_respaldo", request_id=e["request_id"], motivo="salida_invalida")
        return None, usos
    log_evento(evento="clasificador_respaldo", request_id=e["request_id"], motivo=motivo)
    return None, []


def _hay_senal_precio(consulta: str) -> bool:
    texto = unicodedata.normalize("NFKD", consulta.casefold())
    texto = "".join(c for c in texto if unicodedata.category(c) not in ("Mn", "Cf"))
    return bool(SENALES_PRECIO.search(texto))


def clasificar(e: Estado) -> Estado:
    t0 = time.perf_counter()
    sistema = prompts.CLASIFICADOR.format(codigos=", ".join(CODIGOS_VARIANTE))
    usuario = f"<consulta>\n{e['consulta']}\n</consulta>"
    local = os.getenv("CLASIFICADOR_PROVEEDOR", "openai") == "ollama"
    salida, usos = _clasificar_local(e, sistema, usuario) if local else (None, [])
    if salida is None:
        salida, uso = _estructurado(e, "clasificar", sistema, usuario, Clasificacion, e["request_id"])
        usos += registrar_uso(e, [uso])
    if local and salida.intencion != "precio" and _hay_senal_precio(e["consulta"]):
        motivo = "señal explícita de precio o stock"
        log_evento(evento="clasificador_barrera_precio", request_id=e["request_id"], motivo=motivo)
        salida = salida.model_copy(update={"intencion": "precio", "motivo": motivo})
    return {"clasificacion": salida.model_dump(), "uso": usos, "pasos": _paso("clasificar", t0)}


def respuesta_fija(e: Estado) -> Estado:
    intencion = e["clasificacion"]["intencion"]
    texto = prompts.RESPUESTA_PRECIO if intencion == "precio" else prompts.RESPUESTA_FUERA
    return {"estado": "completed", "respuesta": texto, "advertencias": [], "citas": [], "pasos": [("respuesta_fija", 0)]}


def es_panorama(e: Estado) -> bool:
    """Consulta introductoria sobre productos: se responde con las descripciones oficiales en modo explicativo."""
    c = e["clasificacion"]
    return bool(c.get("panorama")) and c["intencion"] in ("comercial_tecnica", "tecnica")


def recuperar(e: Estado) -> Estado:
    t0 = time.perf_counter()
    c = e["clasificacion"]
    texto = texto_busqueda(c["consulta_busqueda"], e["consulta"])
    if es_panorama(e):
        # Un panorama general no se filtra por variante: si el clasificador lista muchas, es que pidió "todos".
        variantes = c["variantes"] if 0 < len(c["variantes"]) <= MAX_VARIANTES_PANORAMA else None
        evidencias, tokens = buscar_panorama(texto, e["usuario"]["rol"], variantes=variantes)
    else:
        evidencias, tokens = buscar(texto, e["usuario"]["rol"], variantes=c["variantes"] or None, k=K_PRODUCCION)
    uso = [llm.Uso("recuperar", MODELO_EMBEDDINGS, tokens, 0, costo_usd(MODELO_EMBEDDINGS, tokens), 0)] if tokens else []
    log_evento(evento="recuperacion", request_id=e["request_id"], fragmentos=len(evidencias),
               fuentes=sorted({ev.fuente_id for ev in evidencias}))
    return {"evidencias": evidencias, "uso": registrar_uso(e, uso), "pasos": _paso("recuperar", t0)}


def evaluar_evidencia(e: Estado) -> Estado:
    t0 = time.perf_counter()
    if not e["evidencias"]:
        return {"evaluacion": {"ids_relevantes": [], "suficiente": False, "faltante": "No se encontraron documentos."},
                "pasos": _paso("evaluar_evidencia", t0)}
    if es_panorama(e):
        # Cada fragmento es la descripción oficial de un producto distinto: todos sirven para el panorama.
        return {"evaluacion": {"ids_relevantes": [ev.chunk_id for ev in e["evidencias"]], "suficiente": True,
                               "faltante": ""}, "pasos": _paso("evaluar_evidencia", t0)}
    salida, uso = _estructurado(
        e, "evaluar_evidencia", prompts.EVALUADOR,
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
                         f"Falta: {traducir_codigos(faltante)}", "pasos": [("sin_evidencia", 0)]}


def extraer_parametros(e: Estado) -> Estado:
    t0 = time.perf_counter()
    evidencias = e["evidencias"]
    cambios = {"tarea_id": f"INT-{time.strftime('%Y%m%d')}-{secrets.token_hex(16).upper()}",
               "parametros_extraidos": [],
               "evaluacion": {"ids_relevantes": [ev.chunk_id for ev in evidencias]}}
    if evidencias:
        evidencias_a4 = evidencias[:6]
        salida, uso = _estructurado(
            e,
            "extraer_parametros", prompts.EXTRACTOR_INTEGRACION,
            f"<consulta>\n{e['consulta']}\n</consulta>\n\n{prompts.bloque_fragmentos(evidencias_a4)}",
            Extraccion, e["request_id"])
        cambios["parametros_extraidos"] = filtrar_extraccion(salida, evidencias_a4, e["consulta"])
        cambios["uso"] = registrar_uso(e, [uso])
    return {**cambios, "pasos": _paso("extraer_parametros", t0)}


def resolver_robot(e: Estado) -> Estado:
    t0 = time.perf_counter()
    datos = resolver_datos(e["consulta"], CODIGOS_VARIANTE,
                          e["parametros_extraidos"], e["usuario"]["rol"])
    return {"datos_integracion": datos, "pasos": _paso("resolver_robot", t0)}


def compat_engine(e: Estado) -> Estado:
    t0 = time.perf_counter()
    datos = e["datos_integracion"]
    chequeos = evaluar(datos["interfaz"], datos["cargas"], faltan_cargas=datos.get("faltan_cargas", False))
    if not datos["interfaz_id"]:
        chequeos.append({"regla": "identificar_interfaz", "parametros": {},
                         "resultado": "data_insufficient", "faltantes": ["interfaz y variante inequívocas"]})
    for chequeo in chequeos:
        parametros = chequeo["parametros"]
        indice = parametros.get("indice_componente")
        if indice:
            componente = datos["catalogo"][indice - 1]
            parametros.update(componente["identidad"])
            faltantes = componente.get("faltantes", [])
        elif "componentes" in parametros:
            parametros["identidades"] = [c["identidad"] for c in datos["catalogo"]]
            faltantes = list(dict.fromkeys(f for c in datos["catalogo"] for f in c.get("faltantes", [])))
        else:
            continue
        if faltantes:
            chequeo["faltantes"].extend(faltantes)
            if chequeo["resultado"] == "compatible":
                chequeo["resultado"] = "data_insufficient"
    return {"chequeos": chequeos, "resultado_compat": resultado_global(chequeos),
            "pasos": _paso("compat_engine", t0)}


def redactar(e: Estado) -> Estado:
    t0 = time.perf_counter()
    relevantes = set(e["evaluacion"]["ids_relevantes"])
    usadas = [ev for ev in e["evidencias"] if ev.chunk_id in relevantes]
    integracion = e["clasificacion"]["intencion"] == "integracion"
    if integracion and not usadas:
        return {"respuesta": "La tabla muestra los chequeos y los datos faltantes del informe.",
                "advertencias": [prompts.AVISO_INTEGRACION], "advertencias_llm": [],
                "pasos": _paso("redactar", t0)}
    informe = ""
    if integracion:
        chequeos = [{**c, "resultado": ETIQUETAS[c["resultado"]]} for c in e["chequeos"]]
        informe = "\n\nInforme calculado:\n" + traducir_codigos(json.dumps(
            {"resultado": ETIQUETAS[e["resultado_compat"]], "interfaz": e["datos_integracion"]["nombre_interfaz"],
             "chequeos": chequeos}, ensure_ascii=False))
    correccion = ""
    if e.get("error_citas"):
        correccion = (f"\n\nTu respuesta anterior fue rechazada por el verificador: {e['error_citas']}. "
                      "Usá únicamente citas de los fragmentos provistos y evitá afirmaciones de aptitud.")
    sistema = prompts.REDACTOR
    if integracion:
        sistema += prompts.REDACTOR_INTEGRACION
    elif es_panorama(e):
        sistema += prompts.REDACTOR_PANORAMA
    if e["usuario"]["rol"] == "comercial":
        sistema += prompts.REDACTOR_COMERCIAL
    salida, uso = _estructurado(
        e, "redactar", sistema,
        f"<consulta>\n{e['consulta']}\n</consulta>\n\n{prompts.bloque_fragmentos(usadas)}{informe}{correccion}",
        Redaccion, e["request_id"], esfuerzo="low")
    advertencias = []
    if not e["evaluacion"].get("suficiente", True):
        faltante = e["evaluacion"].get("faltante") or "parte de la información pedida"
        advertencias.append(f"Respuesta parcial. Falta en la documentación aprobada: {faltante.rstrip('.')}.")
    if integracion:
        advertencias.append(prompts.AVISO_INTEGRACION)
    respuesta = agrupar_vinetas(salida.respuesta) if es_panorama(e) else salida.respuesta
    return {"respuesta": respuesta, "advertencias": advertencias,
            "advertencias_llm": salida.advertencias, "uso": registrar_uso(e, [uso]),
            "intentos_redaccion": e.get("intentos_redaccion", 0) + 1, "pasos": _paso("redactar", t0)}


_CITA = re.compile(r"\[c:(\d+)\]")


def _filtrar_advertencias_llm(advertencias: list[str]) -> list[str]:
    def clave(texto):
        return " ".join(texto.casefold().split()).rstrip(".")

    vistas = {clave(prompts.AVISO_INTEGRACION)}
    resultado = []
    for aviso in advertencias:
        normalizado = clave(aviso)
        if not normalizado or normalizado in vistas or re.search(r"secundari|fictici[oa]", normalizado):
            continue
        vistas.add(normalizado)
        resultado.append(aviso.strip())
        if len(resultado) == 2:
            break
    return resultado


def _advertencias_finales(e: Estado, citas: set[int], advertencias: list[str]) -> list[str]:
    resultado = list(map(traducir_codigos, advertencias))
    ids = citas | {int(cid) for aviso in advertencias for cid in _CITA.findall(aviso)}
    for ev in e.get("evidencias", []):
        if ev.chunk_id not in ids:
            continue
        if ev.es_secundaria:
            resultado.append(f"Fuente secundaria: {ev.fuente_id} — {ev.titulo}.")
        if ev.origen == "sintetico":
            resultado.append(f"Dato ficticio: {ev.fuente_id} — {ev.titulo}.")
    return list(dict.fromkeys(resultado))


def verificar_citas(e: Estado) -> Estado:
    """Determinístico: toda cita debe ser uno de los fragmentos entregados al redactor y debe haber al menos una."""
    t0 = time.perf_counter()
    citas = {int(x) for x in _CITA.findall(e["respuesta"])}
    validos = set(e["evaluacion"]["ids_relevantes"])  # solo lo que el redactor vio, no todo lo recuperado
    integracion = e["clasificacion"]["intencion"] == "integracion"
    estado_valido = "pending_review" if integracion else "completed"
    # El grafo genera informes antes de toda aprobación humana. Las advertencias del
    # redactor también forman parte de la salida que recibe el usuario.
    del_llm = e.get("advertencias_llm", [])
    del_sistema = e.get("advertencias", [])
    advertencias = [a for a in [*del_llm, *del_sistema] if a != prompts.AVISO_INTEGRACION]
    citas_advertencias = {int(x) for a in advertencias for x in _CITA.findall(a)}
    invalidas = sorted((citas | citas_advertencias) - validos)
    aptitud = afirma_aptitud(e["respuesta"], *advertencias, integracion=integracion)
    if aptitud:
        error = "la redacción afirma aptitud sin una evaluación compatible aprobada por ingeniería"
    elif not citas and (not integracion or validos):
        error = "la respuesta no contiene ninguna cita [c:ID]"
    elif invalidas:
        error = f"cita IDs inexistentes: {invalidas}"
    else:
        return {"estado": estado_valido, "citas": sorted(citas), "error_citas": "",
                "respuesta": traducir_codigos(e["respuesta"]),
                "advertencias": _advertencias_finales(e, citas, _filtrar_advertencias_llm(del_llm) + del_sistema),
                "pasos": _paso("verificar_citas", t0)}
    log_evento(evento="citas_invalidas", request_id=e["request_id"], detalle=error, intento=e.get("intentos_redaccion"))
    if e.get("intentos_redaccion", 0) >= MAX_INTENTOS_REDACCION:
        respuesta = ("La redacción automática no pasó la verificación. Revisá las fuentes disponibles." if aptitud
                     else "No pude generar una respuesta con citas verificables. Revisá directamente las fuentes "
                          "encontradas, listadas debajo.")
        advertencias_fallback = []
        if integracion:
            advertencias_fallback = [prompts.AVISO_INTEGRACION]
        elif not aptitud:
            validas_llm = [a for a in del_llm if {int(x) for x in _CITA.findall(a)} <= validos]
            validas_sistema = [a for a in del_sistema if a != prompts.AVISO_INTEGRACION
                               and {int(x) for x in _CITA.findall(a)} <= validos]
            advertencias_fallback = _filtrar_advertencias_llm(validas_llm) + validas_sistema
        return {"estado": "pending_review" if integracion else "needs_evidence", "citas": [],
                "error_citas": error, "advertencias": _advertencias_finales(e, set(), advertencias_fallback),
                "respuesta": respuesta, "pasos": _paso("verificar_citas", t0)}
    return {"error_citas": error, "pasos": _paso("verificar_citas", t0)}


def finalizar(e: Estado) -> Estado:
    """Persiste la consulta como tarea y el evento de auditoría (el consumo ya se registró por llamada)."""
    t0 = time.perf_counter()
    pasos_previos = e.get("pasos", [])
    inicio = e.get("inicio_consulta", t0 - sum(ms for _, ms in pasos_previos) / 1000)
    uid = e["usuario"]["id"]
    clasif = e.get("clasificacion") or {}
    resultado = {"respuesta": e.get("respuesta"), "citas": e.get("citas", []), "advertencias": e.get("advertencias", []),
                 "clasificacion": clasif, "motivo_bloqueo": e.get("motivo_bloqueo"),
                 "fuentes": sorted({ev.fuente_id for ev in e.get("evidencias", [])})}
    tarea_id = e.get("tarea_id", e["request_id"])
    tipo = "integracion" if "tarea_id" in e else "consulta"
    if tipo == "integracion":
        resultado.update(resultado_compat=e["resultado_compat"],
                         interfaz=e["datos_integracion"]["nombre_interfaz"], request_id=e["request_id"])
    with conectar() as c:
        c.execute("""insert into tareas (id, tipo, estado, solicitante_id, entrada, resultado)
                     values (%s, %s, %s, %s, %s, %s)""",
                  (tarea_id, tipo, e.get("estado", "completed"), uid, json.dumps({"consulta": e["consulta"]}, ensure_ascii=False),
                   json.dumps(resultado, ensure_ascii=False)))
        if tipo == "integracion":
            datos = e["datos_integracion"]
            for chequeo in e["chequeos"]:
                parametros = chequeo["parametros"]
                indice = parametros.get("indice_componente")
                componente_id = datos["catalogo"][indice - 1]["id"] if indice else None
                c.execute("""insert into chequeos_compatibilidad
                             (tarea_id, interface_id, componente_id, regla, parametros, resultado, faltantes)
                             values (%s, %s, %s, %s, %s, %s, %s)""",
                          (tarea_id, datos["interfaz_id"], componente_id, chequeo["regla"],
                           json.dumps(parametros, ensure_ascii=False), chequeo["resultado"], chequeo["faltantes"]))
        # La última sentencia y el commit quedan incluidos en el log posterior al commit.
        metricas = {"duracion_total_ms": int((time.perf_counter() - inicio) * 1000),
                    "pasos": pasos_previos + _paso("finalizar", t0)}
        c.execute("""with auditoria as (
                         insert into eventos_auditoria (actor_id, accion, entidad, entidad_id, detalle)
                         values (%s, %s, 'tarea', %s, %s)
                     )
                     update tareas set resultado = resultado || %s::jsonb where id = %s""",
                  (uid, tipo, tarea_id, json.dumps({"estado": e.get("estado"), "intencion": clasif.get("intencion")}),
                   json.dumps(metricas), tarea_id))
    paso_final = _paso("finalizar", t0)
    log_evento(evento="consulta_finalizada", request_id=e["request_id"], tarea_id=tarea_id, usuario=e["usuario"]["username"],
               rol=e["usuario"]["rol"], estado=e.get("estado"), intencion=clasif.get("intencion"),
               tokens_in=sum(u.tokens_in for u in e.get("uso", [])),
               tokens_out=sum(u.tokens_out for u in e.get("uso", [])),
               costo_usd=round(sum(u.costo_usd for u in e.get("uso", [])), 6),
               duracion_total_ms=int((time.perf_counter() - inicio) * 1000), pasos=pasos_previos + paso_final)
    return {"pasos": paso_final}


# ---------------------------------------------------------------- rutas
def ruta_guard(e: Estado) -> str:
    return "finalizar" if e.get("estado") == "failed" else "clasificar"


def ruta_intencion(e: Estado) -> str:
    return "respuesta_fija" if e["clasificacion"]["intencion"] in ("precio", "fuera_de_alcance") else "recuperar"


def ruta_recuperacion(e: Estado) -> str:
    return "extraer_parametros" if e["clasificacion"]["intencion"] == "integracion" else "evaluar_evidencia"


def ruta_evidencia(e: Estado) -> str:
    return "redactar" if e["evaluacion"]["ids_relevantes"] else "sin_evidencia"


def ruta_citas(e: Estado) -> str:
    return "redactar" if e.get("error_citas") and e["intentos_redaccion"] < MAX_INTENTOS_REDACCION else "finalizar"


def construir_grafo():
    g = StateGraph(Estado)
    for nombre, fn in [("guard_input", guard_input), ("clasificar", clasificar), ("respuesta_fija", respuesta_fija),
                       ("recuperar", recuperar), ("evaluar_evidencia", evaluar_evidencia), ("sin_evidencia", sin_evidencia),
                       ("extraer_parametros", extraer_parametros), ("resolver_robot", resolver_robot),
                       ("compat_engine", compat_engine), ("redactar", redactar),
                       ("verificar_citas", verificar_citas), ("finalizar", finalizar)]:
        g.add_node(nombre, fn)
    g.add_edge(START, "guard_input")
    g.add_conditional_edges("guard_input", ruta_guard, ["clasificar", "finalizar"])
    g.add_conditional_edges("clasificar", ruta_intencion, ["respuesta_fija", "recuperar"])
    g.add_edge("respuesta_fija", "finalizar")
    g.add_conditional_edges("recuperar", ruta_recuperacion, ["evaluar_evidencia", "extraer_parametros"])
    g.add_edge("extraer_parametros", "resolver_robot")
    g.add_edge("resolver_robot", "compat_engine")
    g.add_edge("compat_engine", "redactar")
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
    return f"CON-{time.strftime('%Y%m%d')}-{secrets.token_hex(16).upper()}"


def estado_inicial(consulta: str, usuario: dict) -> Estado:
    return {"request_id": nuevo_request_id(), "usuario": usuario, "consulta": consulta,
            "uso": [], "pasos": [], "intentos_redaccion": 0, "inicio_consulta": time.perf_counter()}
