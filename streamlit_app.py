"""ATCIU — interfaz web (Streamlit). Monolito modular: la lógica vive en backend/app (ADR 0001)."""
import re
import sys
import time
from html import escape
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "backend"))

import streamlit as st  # noqa: E402

from app.graph.aprobacion import decidir, estados_propios, pendientes  # noqa: E402
from app.graph.consulta import estado_inicial, grafo  # noqa: E402
from app.observability import panel  # noqa: E402
from app.presentacion import ETIQUETAS, filas_chequeos, glosario  # noqa: E402
from app.rag.presentacion import limpiar_fragmento  # noqa: E402
from app.security.guard import MAX_CHARS, validar_texto  # noqa: E402
from app.security.autenticacion import MENSAJE_LOGIN, SesionRevocada, autenticar, validar_sesion  # noqa: E402
from app.security.markdown_seguro import markdown_seguro  # noqa: E402
from app.security.rbac import puede_aprobar  # noqa: E402

ETIQUETAS_PASO = {
    "guard_input": "Validando la consulta y la cuota",
    "clasificar": "Identificando el tema y el robot",
    "recuperar": "Buscando en la documentación aprobada",
    "extraer_parametros": "Extrayendo parámetros citados",
    "resolver_robot": "Consultando las interfaces del robot",
    "compat_engine": "Calculando los chequeos eléctricos",
    "evaluar_evidencia": "Evaluando si la evidencia alcanza",
    "redactar": "Redactando la respuesta con citas",
    "verificar_citas": "Verificando que cada cita exista",
    "respuesta_fija": "Preparando la respuesta",
    "sin_evidencia": "Informando la falta de evidencia",
    "finalizar": "Registrando la consulta",
}
AVATAR_USUARIO = ":material/person:"
AVATAR_ATCIU = ":material/precision_manufacturing:"
ROL_LEGIBLE = {"comercial": "Comercial", "ingenieria": "Ingeniería", "admin": "Administración"}
INTENCION_LEGIBLE = {"comercial_tecnica": "Características de producto", "tecnica": "Especificación técnica",
                     "desarrollo": "Desarrollo / SDK", "integracion": "Integración de hardware",
                     "precio": "Precio (fuera de alcance)", "fuera_de_alcance": "Fuera de alcance"}


# ---------------------------------------------------------------- login
def login() -> None:
    st.title("ATCIU", icon=":material/precision_manufacturing:", anchor=False)
    st.caption("Asistente técnico-comercial y de integración Unitree · uso interno")
    if mensaje := st.session_state.pop("sesion_revocada", None):
        st.warning(mensaje)
    with st.form("login"):
        usuario = st.text_input("Usuario", max_chars=50)
        clave = st.text_input("Contraseña", type="password", max_chars=100)
        enviar = st.form_submit_button("Ingresar", type="primary", width="stretch")
    if enviar:
        try:
            sesion = autenticar(usuario, clave)
        except Exception:  # noqa: BLE001
            st.error("No se pudo conectar con la base de datos. Probá de nuevo en unos minutos.")
            return
        if sesion:
            st.session_state.usuario = sesion
            st.session_state.historial = []
            st.rerun()
        time.sleep(1)
        st.error(MENSAJE_LOGIN)
    st.caption(":material/lock: Acceso solo para usuarios autorizados. Esta versión usa documentación pública oficial de Unitree y "
            "de fabricantes de componentes; no contiene información confidencial.")


# ---------------------------------------------------------------- render de respuestas
def render_chequeos(chequeos, resultado):
    if resultado in ETIQUETAS:
        st.write("Resultado de los chequeos: " + ETIQUETAS[resultado])
    filas = filas_chequeos(chequeos)
    if not filas:
        return
    celdas = []
    for fila in filas:
        detalle = "<br>".join(
            f"<strong>{campo}:</strong> {escape(fila[campo])}"
            for campo in ("Componente", "Faltantes", "Parámetros", "Fuentes") if fila[campo] != "—"
        )
        celdas.append(f"<tr><th scope='row'>{escape(fila['Chequeo'])}</th>"
                      f"<td>{escape(fila['Resultado'])}</td><td>{detalle or '—'}</td></tr>")
    st.html(
        "<style>.chequeos th,.chequeos td{text-align:left;vertical-align:top;padding:.4rem .5rem;"
        "border-bottom:1px solid rgba(128,128,128,.3)}</style>"
        "<table class='chequeos' style='width:100%;table-layout:fixed;overflow-wrap:anywhere;border-collapse:collapse'>"
        "<thead><tr><th scope='col' style='width:25%'>Chequeo</th>"
        "<th scope='col' style='width:25%'>Resultado</th><th scope='col'>Detalle</th></tr></thead>"
        f"<tbody>{''.join(celdas)}</tbody></table>"
    )


def cerrar_sesion_revocada(exc: SesionRevocada) -> None:
    st.session_state.clear()
    st.session_state.sesion_revocada = str(exc)
    st.rerun()


def revisiones_pendientes(usuario):
    st.title("Revisiones pendientes", anchor=False)
    if mensaje := st.session_state.pop("revision_registrada", None):
        st.success(mensaje)
    try:
        tareas = pendientes(usuario)
    except SesionRevocada as exc:
        cerrar_sesion_revocada(exc)
    except PermissionError as exc:
        st.error(str(exc))
        return
    except Exception:  # noqa: BLE001
        st.error("No se pudo cargar la lista de revisiones.")
        return
    if not tareas:
        st.info("No hay informes pendientes de revisión.")
    for tarea in tareas:
        tid, version = tarea["id"], tarea["version_informe"]
        informe = tarea["resultado"] or {}
        clave = f"{tid}:v{version}"
        with st.expander(f"{tid} · versión {version}"):
            st.text(tarea["entrada"].get("consulta", ""))
            if informe.get("interfaz"):
                st.text(informe["interfaz"])
            citas = informe.get("citas") or []
            respuesta = informe.get("respuesta") or ""
            st.markdown(numerar_citas(respuesta, citas))
            fuentes = {f["id"]: f for f in tarea.get("fuentes_citadas") or []}
            if lineas := [f"\\[{n}\\] {markdown_seguro(f['fuente_id'])} — {markdown_seguro(f['titulo'])}"
                          + (f" · {markdown_seguro(f['seccion'])}" if f.get("seccion") else "")
                          for n, cid in enumerate(orden_citas(respuesta, citas), 1) if (f := fuentes.get(cid))]:
                st.caption("  \n".join(lineas))
            for aviso in informe.get("advertencias", []):
                st.text(re.sub(r"\s*\[c:\d+\]", "", aviso))  # igual que en el chat: sin marcadores de cita
            render_chequeos(tarea["chequeos"], informe.get("resultado_compat"))
            if tarea["solicitante_id"] == usuario["id"]:
                st.caption("Otro integrante de ingeniería debe revisar este informe.")
                continue
            with st.form(clave):
                comentario = st.text_area("Comentario", max_chars=1000)
                columnas = st.columns(2)
                aprobar = columnas[0].form_submit_button("Aprobar")
                rechazar = columnas[1].form_submit_button("Rechazar")
            if aprobar or rechazar:
                try:
                    decidir(tid, usuario, "approve" if aprobar else "reject", comentario, clave,
                             version_informe=version)
                except SesionRevocada as exc:
                    cerrar_sesion_revocada(exc)
                except (ValueError, PermissionError) as exc:
                    st.error(str(exc))
                except Exception:  # noqa: BLE001
                    st.error("No se pudo registrar la revisión. Volvé a intentar.")
                else:
                    st.session_state.revision_registrada = f"Revisión registrada para {tid}."
                    st.rerun()


def orden_citas(respuesta: str, citas: list[int]) -> list[int]:
    """Ordena las citas verificadas por primera aparición y deja las ausentes al final."""
    pendientes = dict.fromkeys(citas)
    orden = []
    for marcador in re.finditer(r"\[c:(\d+)\]", respuesta):
        cid = int(marcador.group(1))
        if cid in pendientes:
            orden.append(cid)
            del pendientes[cid]
    return orden + list(pendientes)


def numerar_citas(respuesta: str, citas: list[int]) -> str:
    """Escapa la respuesta y sustituye los marcadores por números en orden de aparición."""
    orden = {cid: n for n, cid in enumerate(orden_citas(respuesta, citas), 1)}

    def reemplazar(m):
        cid = int(m.group(1))
        return f" **\\[{orden[cid]}\\]**" if cid in orden else ""

    return re.sub(r"\s*\\\[c:(\d+)\\\]", reemplazar, markdown_seguro(respuesta))


def render_respuesta(item: dict, estado_actual: str | None = None) -> None:
    ev_por_id = {e.chunk_id: e for e in item["evidencias"]}
    orden = {cid: n for n, cid in enumerate(orden_citas(item["respuesta"], item["citas"]), 1)}
    texto = numerar_citas(item["respuesta"], item["citas"])
    estado = estado_actual or item["estado"]
    if estado == "failed":
        st.warning(texto)
        return
    if item.get("resultado_compat"):
        if estado == "approved":
            st.success("Informe aprobado por ingeniería")
        elif estado == "rejected":
            st.error("Informe rechazado por ingeniería")
        else:
            st.warning("Pendiente de revisión de ingeniería")
        if item.get("interfaz"):
            st.text(item["interfaz"])
        render_chequeos(item["chequeos"], item.get("resultado_compat"))
    if estado in ("data_insufficient", "needs_evidence"):
        st.warning(texto)
    else:
        st.markdown(texto)
    for adv in item["advertencias"]:
        st.caption(":material/warning: " + markdown_seguro(re.sub(r"\s*\[c:\d+\]", "", adv)))
    # Coincidencia con el mundo real (Nielsen 2): glosario fijo para quien no es de ingeniería.
    # Solo en respuestas técnicas con citas: en las respuestas fijas (fuera de alcance, precio) no aporta.
    if item["citas"] and st.session_state.get("usuario", {}).get("rol") == "comercial":
        if terminos := glosario(item["respuesta"]):
            st.caption(":material/menu_book: **Términos técnicos:** " + " · ".join(f"**{t}**: {d}" for t, d in terminos))
    if orden:
        with st.expander(f"Fuentes citadas ({len(orden)})", expanded=False):
            for cid, numero in orden.items():
                e = ev_por_id.get(cid)
                if not e:
                    continue
                marcas = []
                if e.es_secundaria:
                    marcas.append("fuente secundaria")
                if e.origen == "sintetico":
                    marcas.append("dato ficticio")
                if e.nivel_acceso != "publico":
                    marcas.append("interno")
                sufijo = f" · _{', '.join(marcas)}_" if marcas else ""
                enlace = f" · [abrir]({e.url})" if e.url else ""
                st.markdown(f"**[{numero}] {e.fuente_id}** — {e.titulo} · {e.seccion or ''}{sufijo}{enlace}")
                encabezado, separador, resto = e.contenido.partition("\n")
                fragmento = resto if separador and encabezado.startswith(f"[{e.fuente_id} · ") else e.contenido
                if fragmento := limpiar_fragmento(fragmento)[:700]:
                    st.code(fragmento, language=None, wrap_lines=True)
    elif item["evidencias"] and (estado == "needs_evidence" or item.get("resultado_compat")):
        with st.expander("Fuentes encontradas"):
            for e in item["evidencias"][:6]:
                st.markdown(f"- **{e.fuente_id}** — {e.titulo} · {e.seccion or ''}")
    meta = item["meta"]
    st.caption(f"{meta['intencion']} · {meta['ms'] / 1000:.1f} s · {meta['tokens']} tokens · "
               f"USD {meta['costo']:.4f} · id {meta['request_id']}")


# ---------------------------------------------------------------- consulta
def procesar(consulta: str) -> None:
    usuario = st.session_state.usuario
    estado = estado_inicial(consulta, {k: usuario[k] for k in ("id", "username", "rol")})
    final: dict = dict(estado)
    t0 = time.perf_counter()
    with st.status("Procesando la consulta…", expanded=True) as status:
        try:
            for actualizacion in grafo().stream(estado, stream_mode="updates"):
                for nodo, cambios in actualizacion.items():
                    st.write(":material/check: " + ETIQUETAS_PASO.get(nodo, nodo))
                    for k, v in (cambios or {}).items():
                        final[k] = final.get(k, []) + v if k in ("uso", "pasos") else v
            status.update(label="Consulta procesada", state="complete", expanded=False)
        except SesionRevocada as exc:
            cerrar_sesion_revocada(exc)
        except Exception:  # noqa: BLE001 — nunca mostrar trazas crudas al usuario (Nielsen 9)
            status.update(label="No se pudo completar la consulta", state="error", expanded=False)
            st.session_state.historial.append({
                "consulta": consulta,
                "error": "El servicio de IA o la base de datos no respondieron. Tu consulta no se procesó; "
                         "probá de nuevo en unos minutos. Si persiste, avisá al administrador indicando el id "
                         f"{estado['request_id']}.",
                "meta": {"request_id": estado["request_id"]},
            })
            return
    uso = final.get("uso", [])
    st.session_state.historial.append({
        "consulta": consulta, "respuesta": final.get("respuesta", ""), "estado": final.get("estado", "completed"),
        "citas": final.get("citas", []), "advertencias": final.get("advertencias", []),
        "evidencias": final.get("evidencias", []),
        "chequeos": final.get("chequeos", []), "resultado_compat": final.get("resultado_compat"),
        "interfaz": final.get("datos_integracion", {}).get("nombre_interfaz"),
        "meta": {"request_id": final.get("tarea_id", estado["request_id"]),
                 "intencion": INTENCION_LEGIBLE.get((final.get("clasificacion") or {}).get("intencion"), "Consulta bloqueada"),
                 "ms": int((time.perf_counter() - t0) * 1000),
                 "tokens": sum(u.tokens_in + u.tokens_out for u in uso), "costo": sum(u.costo_usd for u in uso)},
    })


def uso_y_costos(usuario: dict) -> None:
    st.title("Uso y costos", anchor=False)
    st.caption("Últimos 14 días calendario, incluido hoy, según la zona horaria de la base de datos.")
    try:
        uso = panel.uso_del_periodo(usuario)
        consultas = panel.latencia_consultas(usuario)
        nodos = panel.metricas_nodos(usuario)
        bloqueos = panel.bloqueos_guard(usuario)
    except PermissionError:
        st.error("El panel requiere el rol de administración.")
        return
    except Exception:  # noqa: BLE001
        st.error("No se pudieron consultar las métricas en la base de datos. Probá de nuevo en unos minutos.")
        return

    if not (uso["consultas"] or uso["llamadas"] or any(bloqueos.values())):
        st.info("No hay datos de consultas, consumo ni bloqueos del guard en este período.")
    else:
        columnas = st.columns(3)
        # 4 decimales: con 6 el valor se cortaba ("USD 0.8150…") en la columna.
        columnas[0].metric("Consultas finalizadas", uso["consultas"], border=True)
        columnas[1].metric("Costo total", f"USD {uso['costo_usd']:.4f}", border=True)
        promedio = uso["costo_promedio_usd"]
        columnas[2].metric("Costo promedio por consulta", f"USD {promedio:.4f}" if promedio is not None else "—",
                           border=True)
        st.caption("El total incluye ingesta. El promedio usa el gasto de consultas y las consultas finalizadas sin bloqueo.")
        if uso["consultas"] or uso["llamadas"]:
            # Días como categorías "dd/mm" en orden cronológico: barras legibles y fechas en español
            # (el eje temporal de Vega usa el idioma del navegador: "Thu 26", "Dec 06").
            dias = [{"Día": f"{d['dia']:%d/%m}", "Consultas": d["consultas"], "USD": d["costo_usd"]}
                    for d in uso["dias"]]
            st.subheader("Consultas por día", anchor=False)
            st.bar_chart(dias, x="Día", y="Consultas", sort=False, alt="Consultas finalizadas por día")
            st.subheader("Costo por día", anchor=False)
            st.bar_chart(dias, x="Día", y="USD", sort=False, alt="Costo en USD por día")
    if consultas:
        st.subheader("Latencia de punta a punta por tipo e intención", anchor=False)
        st.dataframe(consultas, hide_index=True)
    if nodos:
        st.subheader("Latencia y tokens promedio por nodo", anchor=False)
        st.caption("promedio_ms mide el paso completo. La latencia de llamada y los tokens se promedian por llamada registrada.")
        st.dataframe(nodos, hide_index=True)
    st.subheader("Bloqueos del guard", anchor=False)
    st.dataframe([{"Motivo": motivo, "Bloqueos": total} for motivo, total in bloqueos.items()], hide_index=True)
    st.caption("Logins bloqueados por límite de intentos: la auditoría actual no los registra.")


def app() -> None:
    usuario = st.session_state.usuario
    try:
        validar_sesion(usuario)
    except SesionRevocada as exc:
        cerrar_sesion_revocada(exc)
    except Exception:  # noqa: BLE001
        st.error("No se pudo verificar tu sesión. Probá de nuevo en unos minutos.")
        return
    pagina = "Consulta"
    with st.sidebar:
        secciones = ["Consulta"]
        if puede_aprobar(usuario["rol"]):
            secciones.append("Revisiones pendientes")
        if usuario["rol"] == "admin":
            secciones.append("Uso y costos")
        if len(secciones) > 1:
            pagina = st.radio("Sección", secciones)
        st.markdown(f"**{usuario['nombre']}**  \nRol: {ROL_LEGIBLE.get(usuario['rol'], usuario['rol'])}")
        if st.button("Nueva conversación", icon=":material/add_comment:", width="stretch"):
            st.session_state.historial = []
            st.rerun()
        if st.button("Cerrar sesión", icon=":material/logout:", width="stretch"):
            st.session_state.clear()
            st.rerun()
        st.caption("ATCIU responde con documentación aprobada y cita cada dato. No aprueba conexiones de "
                   "hardware ni responde precios.")

    if pagina == "Revisiones pendientes":
        revisiones_pendientes(usuario)
        return
    if pagina == "Uso y costos":
        uso_y_costos(usuario)
        return

    st.title("ATCIU", icon=":material/precision_manufacturing:", anchor=False)
    st.caption("Consultas técnicas sobre robots Unitree: especificaciones, interfaces, SDK e integraciones.")

    historial = st.session_state.historial
    ids_integracion = [item["meta"]["request_id"] for item in historial if item.get("resultado_compat")]
    estados = {}
    if ids_integracion:
        try:
            estados = estados_propios(usuario["id"], ids_integracion)
        except Exception:  # noqa: BLE001
            st.warning("No se pudo actualizar el estado de las revisiones.")
    for item in historial:
        with st.chat_message("user", avatar=AVATAR_USUARIO):
            st.text(item["consulta"])
        with st.chat_message("assistant", avatar=AVATAR_ATCIU):
            if item.get("error"):
                st.error(item["error"])
            else:
                render_respuesta(item, estados.get(item["meta"]["request_id"]))

    # submit_mode="disable": bloquea el campo mientras se procesa; un segundo envío reiniciaría el script
    # y cortaría la consulta en curso sin aviso (Nielsen 5).
    # Texto corto: en celular el largo anterior se cortaba. El límite lo muestra el contador del campo.
    consulta = st.chat_input("Escribí tu consulta técnica…", max_chars=MAX_CHARS,
                             submit_mode="disable")
    if consulta:
        # Prevención de errores (Nielsen 5): validación local antes de gastar tokens.
        v = validar_texto(consulta)
        with st.chat_message("user", avatar=AVATAR_USUARIO):
            st.text(consulta)
        with st.chat_message("assistant", avatar=AVATAR_ATCIU):
            if not v.permitido and v.motivo in ("vacia", "demasiado_larga"):
                st.warning(v.mensaje_usuario)
                return
            procesar(consulta)
        st.rerun()


if __name__ == "__main__":
    st.set_page_config(page_title="ATCIU · Asistente técnico Unitree", page_icon=":material/precision_manufacturing:", layout="centered")
    if "usuario" not in st.session_state:
        login()
    else:
        app()
