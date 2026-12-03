"""Hash de contraseñas con scrypt (stdlib). Formato: scrypt$n$r$p$salt_hex$hash_hex."""
import hashlib
import hmac
import secrets

N, R, P = 2**14, 8, 1


def hashear(clave: str) -> str:
    sal = secrets.token_bytes(16)
    h = hashlib.scrypt(clave.encode(), salt=sal, n=N, r=R, p=P)
    return f"scrypt${N}${R}${P}${sal.hex()}${h.hex()}"


def verificar(clave: str, almacenado: str) -> bool:
    try:
        _, n, r, p, sal, h = almacenado.split("$")
        calc = hashlib.scrypt(clave.encode(), salt=bytes.fromhex(sal), n=int(n), r=int(r), p=int(p))
        return hmac.compare_digest(calc.hex(), h)
    except (ValueError, TypeError):
        return False


# Hash señuelo: si el usuario no existe se verifica igual contra este valor, para que el tiempo de
# respuesta no revele qué usuarios existen (enumeración por tiempo).
HASH_SENUELO = hashear(secrets.token_urlsafe(16))
