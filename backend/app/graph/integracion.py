"""Contratos de A4 y resolución de datos del catálogo técnico."""
import re
from decimal import Decimal
from typing import Generic, TypeVar

from pydantic import BaseModel

from app.db.conexion import conectar
from app.rag.chunking import VARIANTES_GUIAS_MODELO
from app.rag.fuentes import ARCHIVOS_GITHUB
from app.rules.compat_engine import Alimentacion, Carga, Dato
from app.security.rbac import niveles_permitidos

T = TypeVar("T")


class ValorCitado(BaseModel, Generic[T]):
    valor: T
    fragmento_id: int


class ComponenteExtraido(BaseModel):
    fabricante: ValorCitado[str] | None
    part_number: ValorCitado[str] | None
    tension_alim_min_v: ValorCitado[float] | None
    tension_alim_max_v: ValorCitado[float] | None
    corriente_tip_a: ValorCitado[float] | None
    corriente_max_a: ValorCitado[float] | None
    logica_vih_min_v: ValorCitado[float] | None
    logica_vil_max_v: ValorCitado[float] | None


class Extraccion(BaseModel):
    componentes: list[ComponenteExtraido]


CAMPOS_CARGA = {
    "tension_min": "tension_alim_min_v", "tension_max": "tension_alim_max_v",
    "corriente_max": "corriente_max_a", "corriente_tip": "corriente_tip_a",
    "vih_min": "logica_vih_min_v", "vil_max": "logica_vil_max_v",
}


FUENTES_ROBOT = {"F01", "F02", "F03", "F04", "F05", "F06", "F07",
                 "M01", "M02", "S01", "S02", *VARIANTES_GUIAS_MODELO, *ARCHIVOS_GITHUB}
PATRONES_CODIGO = {"G1": r"G1(?!\+)", "G1-PLUS": r"(?:G1-PLUS|G1\+)"}
CANTIDADES = dict(zip("un una uno dos tres cuatro cinco seis siete ocho nueve diez".split(),
                      (1, 1, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10)))
CANTIDAD = r"(?<![\w.,])(" + "|".join(CANTIDADES) + r"|[1-9][0-9]{0,2})"
TIPO_CARGA = r"(?:componentes?|balizas?|sensor(?:es)?|tiras?|luces|m[oó]dulos?|cargas?|unidades?)"


def _normalizar(texto):
    return re.sub(r"[\s‐‑‒–—-]+", " ", texto.casefold()).strip()


def _cantidad(texto, identificador):
    coincidencia = re.search(rf"{CANTIDAD}\s+(?:{TIPO_CARGA}\s+)?{identificador}(?!\w)", texto)
    if not coincidencia:
        return None
    valor = coincidencia[1]
    return int(valor) if valor.isdecimal() else CANTIDADES[valor]


def filtrar_extraccion(salida: Extraccion, evidencias, consulta: str) -> list[dict]:
    fuentes = {ev.chunk_id: ev.fuente_id for ev in evidencias}
    grupos = {}
    for componente in salida.componentes:
        marca = _normalizar(componente.fabricante.valor) if componente.fabricante else ""
        if re.search(r"\b(?:unitree\w*|weston\s*robot)\b", marca):
            continue
        citados = {campo: dato for campo, dato in componente.model_dump().items()
                   if dato and dato["fragmento_id"] in fuentes}
        if not citados or all(fuentes[dato["fragmento_id"]] in FUENTES_ROBOT for dato in citados.values()):
            continue
        datos = {campo: {"valor": dato["valor"], "fuente": f"{fuentes[dato['fragmento_id']]} [c:{dato['fragmento_id']}]"}
                 for campo, dato in citados.items() if fuentes[dato["fragmento_id"]] not in FUENTES_ROBOT}
        parte = _normalizar(datos.get("part_number", {}).get("valor", ""))
        grupos.setdefault((marca, parte), []).append(datos)

    texto = _normalizar(consulta)
    menciones = {}
    for (marca, parte), cargas in grupos.items():
        modelo = re.split(r" *\(", parte, maxsplit=1)[0]
        if not modelo:
            continue
        patron_modelo = r"\s*".join(map(re.escape, modelo.split()))
        mencion = re.search(rf"(?<!\w){patron_modelo}(?!\w)", texto)
        if mencion:
            identificador = rf"(?:{re.escape(marca)}\s+)?{patron_modelo}" if marca else patron_modelo
            menciones.setdefault(mencion.span(), []).append((cargas, _cantidad(texto, identificador)))
    if menciones:
        seleccionadas = []
        fin_anterior = 0
        # Para una mención compartida, conservar el modelo más específico y evitar duplicados.
        for (inicio, fin), candidatos in sorted(menciones.items(), key=lambda item: (item[0][0], -item[0][1])):
            if inicio < fin_anterior:
                continue
            fin_anterior = fin
            if len(candidatos) != 1:
                continue
            cargas, cantidad = candidatos[0]
            if cantidad is None and len(menciones) == 1:
                cantidad = _cantidad(texto, TIPO_CARGA)
            cantidad = cantidad or 1
            seleccionadas.extend(cargas[:cantidad])
        return seleccionadas
    if len(grupos) == 1:
        cargas = next(iter(grupos.values()))
        cantidad = _cantidad(texto, TIPO_CARGA) or 1
        return cargas[:cantidad]
    return []


def _coincide_modelo(a, b):
    a, b = _normalizar(a), _normalizar(b)
    for corto, largo in ((a, b), (b, a)):
        if not corto:
            continue
        patron = r"\s*".join(map(re.escape, corto.replace(" ", "")))
        if re.match(rf"{patron}(?:$|[\s(/_,.:;])", largo):
            return True
    return False


def _carga(datos, fila, solo_alimentacion):
    valores = {}
    for atributo, campo in CAMPOS_CARGA.items():
        if fila and fila[campo] is not None:
            valores[atributo] = Dato(fila[campo], _fuente(fila, "componentes"))
        elif campo in datos:
            valores[atributo] = Dato(**datos[campo])
    identidad = {}
    for campo in ("fabricante", "part_number"):
        if fila:
            identidad[campo] = {"valor": fila[campo], "fuente": _fuente(fila, "componentes")}
        elif campo in datos:
            identidad[campo] = datos[campo]
    referencia = " ".join(v["valor"] for v in identidad.values()) or "Componente sin identificar"
    return Carga(**valores, usa_logica=False if solo_alimentacion else None, referencia=referencia), identidad


def _fuente(fila, tabla):
    fuente = fila["fuente_id"] or tabla
    return f"{fuente} (dato ficticio)" if fila["origen"] == "sintetico" else fuente


def _interfaz_elegida(filas, consulta):
    texto = consulta.casefold()
    candidatas = [i for i in filas if i["nombre"].casefold() in texto or i["grupo"].casefold() in texto]
    if not candidatas:
        # La tensión mencionada selecciona una salida del catálogo; nunca aporta su especificación.
        tensiones = {Decimal(v.replace(",", ".")) for v in re.findall(r"(?<![\w.,])(\d+(?:[.,]\d+)?)\s*v\b", texto)}
        candidatas = [i for i in filas if
                      (i["tension_v"] is not None and i["tension_v"] in tensiones)
                      or ("usb" in i["nombre"].casefold() and re.search(r"\busb\b", texto))]
    return candidatas[0] if len(candidatas) == 1 else None


def resolver_datos(consulta: str, variantes: list[str], parametros: list[dict], rol: str) -> dict:
    """Resuelve una interfaz de alimentación y los componentes visibles para el rol."""
    niveles = list(niveles_permitidos(rol))
    # La variante se identifica en la consulta mediante los códigos admitidos, sin depender de A1.
    codigos = {v for v in variantes if re.search(
        rf"(?<![\w-]){PATRONES_CODIGO.get(v, re.escape(v))}(?![\w-])", consulta, re.I)}
    solo_alimentacion = bool(re.search(r"\b(?:solo|sólo) (?:la )?alimentaci[oó]n\b|\bsin conexi[oó]n de datos\b", consulta, re.I))
    fila_interfaz = None
    cargas, catalogo = [], []
    if len(codigos) == 1 or parametros:
        with conectar() as c:
            if len(codigos) == 1:
                filas = c.execute("""select i.id, i.nombre, i.tipo, i.tension_min_v, i.tension_max_v,
                                            i.corriente_max_a, i.fuente_id, i.origen,
                                            g.nombre as grupo, g.tension_v, g.corriente_total_a,
                                            g.compartido_con, g.fuente_id as fuente_grupo, g.origen as origen_grupo
                                     from interfaces i join robot_variantes v on v.id = i.variante_id
                                     join grupos_alimentacion g on g.id = i.grupo_id and g.variante_id = v.id
                                     left join documentos di on di.fuente_id = i.fuente_id
                                     left join documentos dg on dg.fuente_id = g.fuente_id
                                     where v.codigo = %s and i.tipo in ('alimentacion', 'mixta')
                                       and i.nivel_acceso = any(%s::nivel_acceso[])
                                       and (di.id is null or di.nivel_acceso = any(%s::nivel_acceso[]))
                                       and (dg.id is null or dg.nivel_acceso = any(%s::nivel_acceso[]))""",
                                  (next(iter(codigos)), niveles, niveles, niveles)).fetchall()
                fila_interfaz = _interfaz_elegida(filas, consulta)
            catalogo_por_fabricante = {}
            for datos in parametros:
                fabricante, parte = datos.get("fabricante"), datos.get("part_number")
                candidatos = []
                if fabricante and parte:
                    marca = re.sub(r"[\W_]+", "", fabricante["valor"].lower())
                    if marca not in catalogo_por_fabricante:
                        catalogo_por_fabricante[marca] = c.execute(
                            """select co.* from componentes co
                               left join documentos d on d.fuente_id = co.fuente_id
                               where regexp_replace(lower(co.fabricante), '[^[:alnum:]]+', '', 'g') = %s
                                 and (d.id is null or d.nivel_acceso = any(%s::nivel_acceso[]))""",
                            (marca, niveles)).fetchall()
                    candidatos = [fila for fila in catalogo_por_fabricante[marca]
                                  if _coincide_modelo(parte["valor"], fila["part_number"])]
                ambiguo = len(candidatos) > 1
                fila = candidatos[0] if len(candidatos) == 1 else None
                identidad_extraida = {campo: datos[campo] for campo in ("fabricante", "part_number") if campo in datos}
                carga, identidad = _carga(identidad_extraida if ambiguo else datos, fila, solo_alimentacion)
                cargas.append(carga)
                faltantes = [campo for campo in ("fabricante", "part_number") if not identidad.get(campo, {}).get("valor")]
                if ambiguo:
                    faltantes.append("modelo exacto")
                catalogo.append({"id": fila["id"] if fila else None, "identidad": identidad, "faltantes": faltantes})

    interfaz = Alimentacion()
    if fila_interfaz:
        f = fila_interfaz
        fuente_i = _fuente(f, "interfaces")
        fuente_g = _fuente({"fuente_id": f["fuente_grupo"], "origen": f["origen_grupo"]}, "grupos_alimentacion")

        def dato(campo, fuente):
            return Dato(f[campo], fuente) if f[campo] is not None else None

        interfaz = Alimentacion(
            tension=dato("tension_v", fuente_g),
            tension_min=dato("tension_min_v", fuente_i), tension_max=dato("tension_max_v", fuente_i),
            corriente_total=dato("corriente_total_a", fuente_g), corriente_por_puerto=dato("corriente_max_a", fuente_i),
            limite_por_puerto="usb" in f["nombre"].casefold(), compartido_con=f["compartido_con"],
        )
    # Contar las cantidades explícitas aunque A4 no haya extraído ninguna carga.
    modelos = {
        (_normalizar(d.get("fabricante", {}).get("valor", "")),
         re.split(r" *\(", _normalizar(d["part_number"]["valor"]), maxsplit=1)[0])
        for d in parametros if d.get("part_number")
    }
    identificadores = []
    for marca, modelo in sorted(modelos, key=lambda par: (-len(par[1]), par)):
        if modelo:
            patron_modelo = r"\s*".join(map(re.escape, modelo.split()))
            identificadores.append(rf"(?:{re.escape(marca)}\s+)?{patron_modelo}" if marca else patron_modelo)
    alternativas = "|".join([*identificadores, TIPO_CARGA])
    patron = rf"{CANTIDAD}\s+(?:{alternativas})(?!\w)"
    cantidades = re.findall(patron, _normalizar(consulta))
    solicitadas = sum(int(v) if v.isdecimal() else CANTIDADES[v] for v in cantidades)
    identificadas = sum(not componente["faltantes"] for componente in catalogo)
    return {
        "interfaz": interfaz, "interfaz_id": fila_interfaz["id"] if fila_interfaz else None,
        "nombre_interfaz": fila_interfaz["nombre"] if fila_interfaz else None,
        "cargas": cargas, "catalogo": catalogo,
        "faltan_cargas": identificadas < max(1, solicitadas, len(parametros)),
    }
