"""Crea o actualiza los usuarios de demostración (uno por rol).

Contraseñas: variables DEMO_PASS_COMERCIAL / DEMO_PASS_INGENIERIA / DEMO_PASS_ADMIN del .env.
Si faltan, se generan al azar y se AGREGAN al .env (nunca se imprimen).
"""
import secrets
import string
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "backend"))
import os  # noqa: E402

from app.db.conexion import conectar  # noqa: E402
from app.security.hashing import hashear  # noqa: E402

USUARIOS = [
    ("comercial_demo", "Usuario Comercial (demo)", "comercial", "DEMO_PASS_COMERCIAL"),
    ("ingenieria_demo", "Usuario Ingeniería (demo)", "ingenieria", "DEMO_PASS_INGENIERIA"),
    ("admin_demo", "Usuario Administrador (demo)", "admin", "DEMO_PASS_ADMIN"),
]


def main() -> None:
    nuevas = []
    with conectar() as conn:
        for username, nombre, rol, var in USUARIOS:
            clave = os.getenv(var)
            if not clave:
                clave = "".join(secrets.choice(string.ascii_letters + string.digits) for _ in range(16))
                nuevas.append(f"{var}={clave}")
            conn.execute(
                """insert into usuarios (username, nombre, rol, password_hash) values (%s, %s, %s, %s)
                   on conflict (username) do update set nombre = excluded.nombre, rol = excluded.rol,
                   password_hash = excluded.password_hash""",
                (username, nombre, rol, hashear(clave)),
            )
            print(f"  ✅ {username} ({rol})")
    if nuevas:
        with open(RAIZ / ".env", "a", encoding="utf-8") as f:
            f.write("\n# Contraseñas de usuarios demo (generadas por scripts/crear_usuarios.py)\n" + "\n".join(nuevas) + "\n")
        print(f"  ℹ️  {len(nuevas)} contraseña(s) nueva(s) agregadas al .env")


if __name__ == "__main__":
    main()
