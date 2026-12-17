"""Etiquetas y formatos de presentación para los chequeos y las respuestas."""
import re


ETIQUETAS = {
    "compatible": "Compatible",
    "incompatible": "Incompatible",
    "data_insufficient": "Datos insuficientes",
    "pending_review": "Pendiente de revisión de ingeniería",
    "needs_evidence": "Falta evidencia",
    "pending": "Pendiente",
    "processing": "En proceso",
    "completed": "Completado",
    "approved": "Aprobado",
    "rejected": "Rechazado",
    "failed": "Fallido",
    "tension_en_rango": "Tensión en rango",
    "nivel_logico": "Niveles lógicos",
    "corriente_grupo": "Corriente del grupo",
    "corriente_puerto": "Corriente del puerto",
    "identificar_interfaz": "Identificación de la interfaz",
    "identificar_componente": "Identificación del componente",
    "interfaz_min": "Tensión mínima de la interfaz",
    "interfaz_max": "Tensión máxima de la interfaz",
    "componente_min": "Tensión mínima del componente",
    "componente_max": "Tensión máxima del componente",
    "vih_min": "VIH mínimo",
    "vil_max": "VIL máximo",
    "voh_min": "VOH mínimo",
    "vol_max": "VOL máximo",
    "corriente_total": "Corriente total",
    "fraccion_utilizable": "Fracción utilizable",
    "corriente_por_puerto": "Corriente por puerto",
    "corriente_asignada_grupo": "Corriente asignada al grupo",
    "corriente_asignada_puerto": "Corriente asignada al puerto",
    "cota_asignada_puerto": "Cota de corriente asignada al puerto",
    "corriente_max": "Corriente máxima",
    "corriente_tip": "Corriente típica",
    "indice_componente": "Número de componente",
    "compartido_con": "Compartido con",
    "part_number": "Número de parte",
    "fabricante": "Fabricante",
    "tension_alim_min_v": "Tensión mínima de alimentación",
    "tension_alim_max_v": "Tensión máxima de alimentación",
    "corriente_max_a": "Corriente máxima",
    "corriente_tip_a": "Corriente típica",
    "logica_vih_min_v": "VIH mínimo",
    "logica_vil_max_v": "VIL máximo",
    "fragmento_id": "Identificador del fragmento",
}
_CODIGOS = re.compile(
    r"(?<![\w./-])(?:"
    + "|".join(ETIQUETAS)
    + r"|carga_\d+(?:_maxima|_tipica|_sin_dato)?)(?![\w/-]|\.\w)",
    re.IGNORECASE,
)
_CARGA = re.compile(r"carga_(\d+)(?:_(maxima|tipica|sin_dato))?")


def _etiqueta(codigo: str) -> str:
    if codigo in ETIQUETAS:
        return ETIQUETAS[codigo]
    numero, tipo = _CARGA.fullmatch(codigo).groups()
    if tipo is None:
        return f"Carga {numero}"
    detalle = {"maxima": "máxima", "tipica": "típica", "sin_dato": "sin dato"}[tipo]
    return f"Corriente de la carga {numero} ({detalle})"


def traducir_codigos(texto: str) -> str:
    def sustituir(match):
        codigo = match[0]
        etiqueta = _etiqueta(codigo.lower())
        delimitador = texto[match.start() - 1:match.start()] if match.start() else ""
        entre_comillas = delimitador in ('"', "'", "`") and texto[match.end():match.end() + 1] == delimitador
        if codigo.casefold() == etiqueta.casefold() and not entre_comillas:
            return codigo
        return etiqueta

    return _CODIGOS.sub(sustituir, texto)


def filas_chequeos(chequeos: list[dict]) -> list[dict]:
    filas = []
    for chequeo in chequeos:
        parametros = chequeo["parametros"]
        datos = [(campo, dato) for campo, dato in parametros.items()
                 if isinstance(dato, dict) and dato.get("valor") is not None]
        componentes = parametros.get("componente") or ", ".join(parametros.get("componentes", {}).values())
        resultado = ETIQUETAS.get(chequeo["resultado"], chequeo["resultado"])
        if chequeo["regla"] == "identificar_componente" and chequeo["resultado"] == "compatible":
            resultado = "Identificado"
        filas.append({
            "Chequeo": traducir_codigos(chequeo["regla"]),
            "Componente": componentes or "—",
            "Resultado": resultado,
            "Faltantes": ", ".join(map(traducir_codigos, chequeo["faltantes"])) or "—",
            "Parámetros": " · ".join(
                f"{ETIQUETAS.get(campo) or traducir_codigos(campo)}: {dato['valor']} {dato.get('unidad', '')}".strip()
                for campo, dato in datos
            ) or "—",
            "Fuentes": ", ".join(dict.fromkeys(re.sub(r"\s*\[c:\d+\]", "", dato["fuente"])
                                               for _, dato in datos if dato.get("fuente"))) or "—",
        })
    return filas


_VINETA_TIPO = re.compile(r"^- \*\*([^*:]+):\*\*\s*(.*)$")


def agrupar_vinetas(texto: str) -> str:
    """Une las viñetas seguidas con el mismo encabezado ("- **Humanoides:** a" y "- **Humanoides:** b").

    En el panorama de productos el LLM a veces repite el tipo en cada producto; el formato no depende de él.
    """
    salida: list[str] = []
    anterior, blancos = None, []  # encabezado de la última viñeta y líneas vacías aún sin emitir
    for linea in texto.split("\n"):
        if not linea.strip():
            blancos.append(linea)
            continue
        m = _VINETA_TIPO.match(linea.strip())
        encabezado = m.group(1).strip().lower() if m else None
        if encabezado and encabezado == anterior:
            salida[-1] = f"{salida[-1].rstrip().rstrip(';')}; {m.group(2).strip()}"
        else:
            salida.extend(blancos)
            salida.append(linea)
            anterior = encabezado
        blancos = []
    return "\n".join(salida + blancos)


# Glosario fijo para el rol Comercial: la explicación de la jerga no depende de que el LLM la incluya.
GLOSARIO = {
    "VIH": "tensión mínima que una entrada lee como 1",
    "VIL": "tensión máxima que una entrada lee como 0",
    "VOH": "tensión mínima de una salida en 1",
    "VOL": "tensión máxima de una salida en 0",
    "RS485": "conexión de datos por cable entre equipos",
    "CAN": "red de datos usada en vehículos y robots",
    "Ethernet": "cable de red",
    "SDK": "kit de programación del fabricante",
    "ROS 2": "software estándar para programar robots",
    "ROS2": "software estándar para programar robots",
    "LiDAR": "sensor láser que mide distancias en 3D",
    "mAh": "capacidad de la batería",
    "IPv4": "dirección numérica de red",
    "PoE": "alimentación eléctrica por el cable de red",
    "GPIO": "pines de entrada y salida de señales",
    "UART": "conexión serie de datos",
    "USB": "conector estándar de datos y alimentación",
    # Panorama de productos (consultas introductorias):
    "grados de libertad": "articulaciones que el robot puede mover por separado",
    "carga útil": "peso que el robot puede llevar encima",
    "IP67": "protección contra polvo y contra inmersión breve en agua",
    "TOPS": "capacidad de cálculo para inteligencia artificial",
}
# Admite un número pegado antes ("9000mAh"), pero no letras: "CANAL" no es CAN.
_TERMINO = {t: re.compile(rf"(?<![A-Za-z_-]){re.escape(t)}(?![A-Za-z0-9_-])") for t in GLOSARIO}


def glosario(texto: str) -> list[tuple[str, str]]:
    """Términos del glosario presentes en el texto, en orden de aparición y sin repetir definiciones."""
    hallados = sorted((m.start(), t) for t, patron in _TERMINO.items() if (m := patron.search(texto)))
    vistos, resultado = set(), []
    for _, termino in hallados:
        if GLOSARIO[termino] not in vistos:
            vistos.add(GLOSARIO[termino])
            resultado.append((termino, GLOSARIO[termino]))
    return resultado
