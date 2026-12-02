"""Control de acceso por rol (RBAC). Se aplica en código y en SQL, nunca por instrucción al LLM.

Matriz de la Entrega 1 (sección 4.2), adaptada:
- comercial:  información pública + interna comercial.
- ingenieria: además, interna técnica; puede aprobar informes y publicar versiones.
- admin:      gestiona la plataforma; NO adquiere facultades técnicas ni comerciales internas.
- 'restringido' no está habilitado para ningún rol del MVP.
"""
NIVELES_POR_ROL: dict[str, tuple[str, ...]] = {
    "comercial": ("publico", "interno_comercial"),
    "ingenieria": ("publico", "interno_comercial", "interno_tecnico"),
    "admin": ("publico",),
}

PUEDE_APROBAR = {"ingenieria"}


def niveles_permitidos(rol: str) -> tuple[str, ...]:
    """Niveles de acceso legibles por un rol. Rol desconocido → solo público (falla cerrada)."""
    return NIVELES_POR_ROL.get(rol, ("publico",))


def puede_aprobar(rol: str) -> bool:
    return rol in PUEDE_APROBAR
