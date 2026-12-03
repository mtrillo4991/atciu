-- Ventana de intentos fallidos por nombre de usuario.
create index ix_auditoria_login_fallido on atciu.eventos_auditoria (entidad_id, creado_en)
    where accion = 'login_fallido' and entidad = 'usuario';
