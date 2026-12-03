-- Propuesta MANUAL. Ejecutar como propietario del esquema desde una sesión administrativa.
-- Asignar una clave con \password atciu_app en psql y luego habilitar con
-- ALTER ROLE atciu_app LOGIN. Configurar la URL de la app en el gestor de secretos.
-- Verificar los permisos heredados de PUBLIC en el entorno antes de habilitar el rol.
begin;

create role atciu_app nologin nosuperuser nocreatedb nocreaterole noinherit noreplication nobypassrls;

grant usage on schema atciu to atciu_app;
grant select on atciu.documentos, atciu.documento_versiones, atciu.documento_chunks,
    atciu.robot_variantes, atciu.interfaces, atciu.grupos_alimentacion,
    atciu.componentes to atciu_app;
grant select (id, username, nombre, rol, password_hash, activo) on atciu.usuarios to atciu_app;
-- PostgreSQL exige UPDATE en alguna columna para SELECT FOR SHARE.
-- Se limita a id para evitar permisos de modificación de rol, estado o contraseña.
grant update (id) on atciu.usuarios to atciu_app;

grant select (id, tipo, estado, solicitante_id, entrada, resultado, version_informe, creado_en),
    insert (id, tipo, estado, solicitante_id, entrada, resultado),
    update (estado, resultado, actualizado_en) on atciu.tareas to atciu_app;
grant select (id, tarea_id, regla, parametros, resultado, faltantes),
    insert (tarea_id, interface_id, componente_id, regla, parametros, resultado, faltantes)
    on atciu.chequeos_compatibilidad to atciu_app;
grant select (id, tarea_id, revisor_id, decision, version_informe, comentario, idempotency_key),
    insert (tarea_id, revisor_id, decision, version_informe, comentario, idempotency_key)
    on atciu.aprobaciones to atciu_app;
grant select (accion, entidad, entidad_id, creado_en),
    insert (actor_id, accion, entidad, entidad_id, detalle, creado_en)
    on atciu.eventos_auditoria to atciu_app;
grant select (usuario_id, request_id, costo_usd, creado_en),
    insert (request_id, usuario_id, nodo, modelo, tokens_in, tokens_out, costo_usd, duracion_ms)
    on atciu.uso_llm to atciu_app;

commit;
