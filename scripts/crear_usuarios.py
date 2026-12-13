"""Crea o actualiza los usuarios de demostración (uno por rol).

Contraseñas: variables DEMO_PASS_COMERCIAL / DEMO_PASS_INGENIERIA / DEMO_PASS_ADMIN del .env.
Si faltan, se generan al azar y se AGREGAN al .env (nunca se imprimen).
Formato: palabra-palabra-NN (p. ej. "faro-tango-47"), fácil de dictar y de escribir. Con 150 palabras y un
número de dos dígitos hay ≈ 2 millones de combinaciones; con el bloqueo de 5 intentos fallidos cada 15 minutos,
adivinarla en línea es inviable.
"""
import secrets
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


PALABRAS = """
abeto acero agua aguila alba ancla arena arroz astro atlas avena balsa banco barco barro bosque brisa bronce
bruma cabra cacao cactus caldo calma campo canal canela cardo carta casco cedro cielo cima cobre cofre cometa
conejo copa coral cuarzo cuerda delta dique dorado duna eco ebano faro fiera flor foca fresno fuego gacela
galgo gaviota girasol globo granito grillo halcon hielo hierro higo hoja horno indio isla jade jaguar jazmin
lago lapiz laurel lava leon lima lince llama lobo luna madera mango manta mar marfil mate menta mesa metal
mirlo molino monte musgo nardo niebla nogal nube nutria oasis ola olivo onda oro oso pampa panda papel pardo
perla piedra pino planeta plata playa pluma polar pradera puma quena radar rama rayo rio roble roca rosa
salvia selva sierra sol tango tapir tejo tigre tilo topacio torre trigo trueno tucan tundra uva valle vela
viento volcan yeso zafiro zorro
""".split()


def generar_clave() -> str:
    return f"{secrets.choice(PALABRAS)}-{secrets.choice(PALABRAS)}-{secrets.randbelow(90) + 10}"


def main() -> None:
    nuevas = []
    with conectar() as conn:
        for username, nombre, rol, var in USUARIOS:
            clave = os.getenv(var)
            if not clave:
                clave = generar_clave()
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
