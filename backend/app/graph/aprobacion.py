"""Revisión humana de informes persistidos, independiente del grafo."""
import json

from app.db.conexion import conectar
from app.security.autenticacion import validar_sesion
from app.security.rbac import puede_aprobar

ESTADOS = {"approve": "approved", "reject": "rejected"}


def _validar_revisor(c, revisor):
    validar_sesion(revisor, conexion=c)
    if not puede_aprobar(revisor["rol"]):
        raise PermissionError("La revisión requiere un usuario activo de ingeniería.")


def decidir(tarea_id, revisor, decision, comentario, idempotency_key, *, version_informe=None):
    """Registra una decisión y devuelve su estado, también en un reintento idéntico."""
    if decision not in ESTADOS or not idempotency_key or not idempotency_key.strip():
        raise ValueError("La decisión o su clave de idempotencia no es válida.")
    uid = revisor["id"]
    comentario = (comentario or "").strip()
    with conectar() as c:
        _validar_revisor(c, revisor)
        tarea = c.execute("""select solicitante_id, estado::text as estado, version_informe from tareas
                             where id = %s and tipo = 'integracion' for update""", (tarea_id,)).fetchone()
        if not tarea:
            raise ValueError("No se encontró el informe de integración.")
        if tarea["solicitante_id"] == uid:
            raise PermissionError("El solicitante no puede revisar su propio informe.")
        version = tarea["version_informe"]
        if version_informe is not None and version != version_informe:
            raise ValueError("La versión del informe cambió. Actualizá la lista.")
        previa = c.execute("""select tarea_id, revisor_id, decision, version_informe, comentario
                              from aprobaciones where idempotency_key = %s""", (idempotency_key,)).fetchone()
        if previa:
            esperado = (tarea_id, uid, decision, version, comentario)
            guardado = tuple(previa[k] for k in ("tarea_id", "revisor_id", "decision", "version_informe", "comentario"))
            if guardado != esperado:
                raise ValueError("La clave de idempotencia ya se usó para otra decisión.")
            return ESTADOS[decision]
        if tarea["estado"] != "pending_review":
            raise ValueError("El informe ya no está pendiente de revisión.")

        insertada = c.execute("""insert into aprobaciones
                                 (tarea_id, revisor_id, decision, version_informe, comentario, idempotency_key)
                                 values (%s, %s, %s, %s, %s, %s) on conflict do nothing returning id""",
                              (tarea_id, uid, decision, version, comentario, idempotency_key)).fetchone()
        if not insertada:
            raise ValueError("Ya hay una decisión para esta versión o clave.")
        estado = ESTADOS[decision]
        c.execute("update tareas set estado = %s, actualizado_en = now() where id = %s", (estado, tarea_id))
        c.execute("""insert into eventos_auditoria (actor_id, accion, entidad, entidad_id, detalle)
                     values (%s, 'revisar_integracion', 'tarea', %s, %s)""",
                  (uid, tarea_id, json.dumps({"decision": decision, "version_informe": version,
                                             "aprobacion_id": insertada["id"]})))
        return estado


def pendientes(revisor) -> list[dict]:
    with conectar() as c:
        _validar_revisor(c, revisor)
        return c.execute("""select t.id, t.solicitante_id, t.version_informe, t.entrada, t.resultado,
                                   coalesce((select jsonb_agg(jsonb_build_object(
                                       'regla', ch.regla, 'parametros', ch.parametros,
                                       'resultado', ch.resultado, 'faltantes', ch.faltantes) order by ch.id)
                                       from chequeos_compatibilidad ch where ch.tarea_id = t.id), '[]') as chequeos,
                                   -- Fuente de cada fragmento citado, para numerar las citas igual que en el chat.
                                   coalesce((select jsonb_agg(jsonb_build_object(
                                       'id', dc.id, 'fuente_id', d.fuente_id, 'titulo', d.titulo, 'seccion', dc.seccion))
                                       from documento_chunks dc
                                       join documento_versiones v on v.id = dc.version_id
                                       join documentos d on d.id = v.documento_id
                                       where jsonb_typeof(t.resultado -> 'citas') = 'array'
                                         and dc.id in (select (jsonb_array_elements_text(t.resultado -> 'citas'))::bigint)),
                                       '[]') as fuentes_citadas
                            from tareas t where t.tipo = 'integracion' and t.estado = 'pending_review'
                            order by t.creado_en, t.id""").fetchall()



def estados_propios(solicitante_id: int, tarea_ids: list[str]) -> dict[str, str]:
    with conectar() as c:
        filas = c.execute("""select id, estado::text as estado from tareas
                             where tipo = 'integracion' and solicitante_id = %s and id = any(%s)""",
                          (solicitante_id, tarea_ids)).fetchall()
    return {fila["id"]: fila["estado"] for fila in filas}
