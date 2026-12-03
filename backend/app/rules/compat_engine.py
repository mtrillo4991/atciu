"""Chequeos eléctricos puros. Los resultados describen los datos evaluados."""
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation


@dataclass(frozen=True)
class Dato:
    valor: float | Decimal
    fuente: str


@dataclass(frozen=True)
class Alimentacion:
    tension: Dato | None = None
    tension_min: Dato | None = None
    tension_max: Dato | None = None
    corriente_total: Dato | None = None
    corriente_por_puerto: Dato | None = None
    limite_por_puerto: bool = False
    compartido_con: str | None = None
    corriente_asignada: Dato | None = None
    corriente_asignada_puerto: Dato | None = None
    voh_min: Dato | None = None
    vol_max: Dato | None = None


@dataclass(frozen=True)
class Carga:
    tension_min: Dato | None = None
    tension_max: Dato | None = None
    corriente_max: Dato | None = None
    corriente_tip: Dato | None = None
    vih_min: Dato | None = None
    vil_max: Dato | None = None
    usa_logica: bool | None = None
    referencia: str = "Componente"


def _numero(dato):
    if dato is None:
        return None
    try:
        valor = Decimal(str(dato.valor))
    except InvalidOperation:
        return None
    return valor if valor.is_finite() and valor >= 0 else None


def _chequeo(regla, entradas, prueba, faltantes=(), **parametros):
    valores = {k: _numero(dato) for k, (dato, _) in entradas.items()}
    faltantes = [*faltantes, *(k for k, v in valores.items() if v is None)]
    parametros.update({
        k: {"valor": float(valores[k]) if valores[k] is not None else None,
            "unidad": unidad, "fuente": dato.fuente if dato is not None else None}
        for k, (dato, unidad) in entradas.items()
    })
    resultado = "data_insufficient" if faltantes else "compatible" if prueba(valores) else "incompatible"
    return {"regla": regla, "parametros": parametros, "resultado": resultado, "faltantes": faltantes}


def evaluar(interfaz: Alimentacion, cargas: list[Carga], fraccion_utilizable: float = 0.8,
            *, faltan_cargas: bool = False) -> list[dict]:
    """Suma las cargas nuevas de la interfaz y las asignadas en el grupo completo.

    El consumo ya asignado al puerto, si se informa, debe estar incluido en el del grupo.
    """
    margen = Dato(fraccion_utilizable, "política de evaluación")
    if not 0 < (_numero(margen) or 0) <= 1:
        raise ValueError("La fracción utilizable debe estar entre 0 (excluido) y 1.")
    chequeos = [] if cargas else [_chequeo("tension_en_rango", {}, None, ["componentes"])]
    if not cargas and not faltan_cargas:
        return chequeos
    corrientes = {}
    for i, carga in enumerate(cargas, 1):
        tension_min, tension_max = interfaz.tension_min, interfaz.tension_max
        if tension_min is None and tension_max is None:
            tension_min = tension_max = interfaz.tension
        chequeos.append(_chequeo("tension_en_rango", {
            "interfaz_min": (tension_min, "V"), "interfaz_max": (tension_max, "V"),
            "componente_min": (carga.tension_min, "V"), "componente_max": (carga.tension_max, "V"),
        }, lambda v: v["componente_min"] <= v["interfaz_min"] <= v["interfaz_max"] <= v["componente_max"],
            componente=carga.referencia, indice_componente=i))
        tipo = "maxima" if carga.corriente_max is not None else "tipica" if carga.corriente_tip is not None else "sin_dato"
        corrientes[f"carga_{i}_{tipo}"] = (carga.corriente_max if tipo == "maxima" else carga.corriente_tip, "A")
        if carga.usa_logica is not False:
            chequeos.append(_chequeo("nivel_logico", {
                "vih_min": (carga.vih_min, "V"), "vil_max": (carga.vil_max, "V"),
                "voh_min": (interfaz.voh_min, "V"), "vol_max": (interfaz.vol_max, "V"),
            }, lambda v: v["vil_max"] < v["vih_min"] and v["vol_max"] < v["voh_min"]
                and v["voh_min"] >= v["vih_min"] and v["vol_max"] <= v["vil_max"],
                componente=carga.referencia, indice_componente=i))

    asignada = interfaz.corriente_asignada
    asignada_puerto = interfaz.corriente_asignada_puerto
    referencias = {f"carga_{i}": carga.referencia for i, carga in enumerate(cargas, 1)}
    consumos_grupo = dict(corrientes)
    if asignada is not None or asignada_puerto is not None or interfaz.compartido_con:
        consumos_grupo["corriente_asignada_grupo"] = (asignada, "A")
    faltantes = []
    if _numero(asignada_puerto) is not None and _numero(asignada) is not None:
        if _numero(asignada_puerto) > _numero(asignada):
            faltantes.append("consumos asignados coherentes entre puerto y grupo")
    chequeos.append(_chequeo("corriente_grupo", {
        **consumos_grupo, "corriente_total": (interfaz.corriente_total, "A"),
        "fraccion_utilizable": (margen, "proporción"),
    }, lambda v: sum(v[k] for k in consumos_grupo) <= v["corriente_total"] * v["fraccion_utilizable"],
        faltantes, componentes=referencias, compartido_con=interfaz.compartido_con))
    if interfaz.limite_por_puerto or interfaz.corriente_por_puerto is not None:
        entradas = {**corrientes, "corriente_por_puerto": (interfaz.corriente_por_puerto, "A")}
        faltantes_puerto = list(faltantes)
        if asignada_puerto is not None:
            entradas["corriente_asignada_puerto"] = (asignada_puerto, "A")
        elif asignada is not None:
            # Con el total asignado como cota, solo la zona intermedia requiere el desglose.
            entradas["cota_asignada_puerto"] = (asignada, "A")
            nuevas = [_numero(dato) for dato, _ in corrientes.values()]
            limite, cota = _numero(interfaz.corriente_por_puerto), _numero(asignada)
            if limite is not None and cota is not None and all(v is not None for v in nuevas):
                if sum(nuevas) <= limite < sum(nuevas) + cota:
                    faltantes_puerto.append("corriente_asignada_puerto")
        chequeos.append(_chequeo("corriente_puerto", entradas,
                                 lambda v: sum(v[k] for k in entradas if k != "corriente_por_puerto")
                                 <= v["corriente_por_puerto"],
                                 faltantes_puerto, componentes=referencias))
    hay_tipica_sin_maxima = any(c.corriente_max is None and c.corriente_tip is not None for c in cargas)
    for chequeo in chequeos:
        if chequeo["regla"] not in ("corriente_grupo", "corriente_puerto"):
            continue
        if faltan_cargas:
            chequeo["resultado"] = "data_insufficient"
            chequeo["faltantes"].append("consumo de todas las cargas solicitadas")
        elif hay_tipica_sin_maxima and chequeo["resultado"] != "incompatible":
            es_grupo = chequeo["regla"] == "corriente_grupo"
            limite = _numero(interfaz.corriente_total if es_grupo else interfaz.corriente_por_puerto)
            consumo = sum(_numero(dato) or 0 for dato, _ in corrientes.values())
            consumo += _numero(asignada if es_grupo else asignada_puerto) or 0
            if limite is not None and consumo > limite * (_numero(margen) if es_grupo else 1):
                chequeo["resultado"] = "incompatible"
                chequeo["faltantes"] = []
            else:
                chequeo["resultado"] = "data_insufficient"
                chequeo["faltantes"].append("corriente máxima del componente")
    return chequeos


def resultado_global(chequeos: list[dict]) -> str:
    resultados = {c["resultado"] for c in chequeos}
    for resultado in ("incompatible", "data_insufficient", "compatible"):
        if resultado in resultados:
            return resultado
    return "data_insufficient"
