"""Autenticación persistente y comprobación de sesiones."""
from app.db.conexion import conectar
from app.security.hashing import HASH_SENUELO, verificar

MAX_INTENTOS_LOGIN = 5
MENSAJE_LOGIN = "Usuario o contraseña incorrectos."
MENSAJE_SESION = "Tu cuenta fue desactivada o tus permisos cambiaron. Volvé a iniciar sesión."


class SesionRevocada(PermissionError):
    pass


def autenticar(username: str, clave: str) -> dict | None:
    username = username.strip()
    with conectar() as c:
        # Serializa el conteo y la escritura incluso cuando el usuario no existe.
        c.execute("select pg_advisory_xact_lock(1, hashtext(%s))", (username,))
        fallos = c.execute("""select count(*) as total from eventos_auditoria
                              where accion = 'login_fallido' and entidad = 'usuario'
                                and entidad_id = %s and creado_en > statement_timestamp() - interval '15 minutes'""",
                           (username,)).fetchone()
        if fallos["total"] >= MAX_INTENTOS_LOGIN:
            return None

        fila = c.execute("""select id, username, nombre, rol::text as rol, password_hash
                            from usuarios where username = %s and activo""", (username,)).fetchone()
        clave_valida = verificar(clave, fila["password_hash"] if fila else HASH_SENUELO)
        ok = fila is not None and clave_valida
        c.execute("""insert into eventos_auditoria (actor_id, accion, entidad, entidad_id, creado_en)
                     values (%s, %s, 'usuario', %s, statement_timestamp())""",
                  (fila["id"] if ok else None, "login_ok" if ok else "login_fallido", username))
        if ok:
            return {k: fila[k] for k in ("id", "username", "nombre", "rol")}
        return None


def validar_sesion(usuario: dict, *, conexion=None) -> None:
    if conexion is None:
        with conectar() as c:
            validar_sesion(usuario, conexion=c)
        return

    # En las revisiones el bloqueo de fila se mantiene hasta confirmar la decisión.
    fila = conexion.execute("select rol::text as rol from usuarios where id = %s and activo for share",
                            (usuario["id"],)).fetchone()
    if not fila or fila["rol"] != usuario["rol"]:
        raise SesionRevocada(MENSAJE_SESION)
