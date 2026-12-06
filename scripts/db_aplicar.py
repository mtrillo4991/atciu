"""Aplica migraciones y datos iniciales pendientes, en orden y una sola vez.

Uso:  .venv/bin/python scripts/db_aplicar.py [--solo-listar]
Registra lo aplicado en atciu_meta.aplicados (nombre de archivo + sha256).
Si un archivo ya aplicado cambió, se detiene: los cambios van en un archivo nuevo.
"""
import hashlib
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "backend"))

from app.db.conexion import conectar  # noqa: E402

CARPETAS = [RAIZ / "backend/app/db/migrations", RAIZ / "backend/app/db/seed"]


MIGRACIONES_MANUALES = {
    "migrations/006_rol_app_minimo.sql",
    "migrations/008_panel_lectura.sql",
}


def descubrir_archivos():
    # Orden global por número y, dentro del mismo número, migración antes del seed.
    return sorted(((archivo, i) for i, carpeta in enumerate(CARPETAS) for archivo in carpeta.glob("*.sql")
                   if f"{carpeta.name}/{archivo.name}" not in MIGRACIONES_MANUALES),
                  key=lambda x: (int(x[0].name.split("_")[0]), x[1]))


def main(solo_listar: bool) -> None:
    with conectar() as conn:
        conn.execute("create schema if not exists atciu_meta")
        conn.execute("""create table if not exists atciu_meta.aplicados (
            archivo text primary key, sha256 text not null, aplicado_en timestamptz default now())""")
        aplicados = {r["archivo"]: r["sha256"] for r in conn.execute("select * from atciu_meta.aplicados")}
        conn.commit()

        for archivo, _ in descubrir_archivos():
            carpeta = archivo.parent
            if True:
                nombre = f"{carpeta.name}/{archivo.name}"
                sql = archivo.read_text(encoding="utf-8")
                sha = hashlib.sha256(sql.encode()).hexdigest()
                if nombre in aplicados:
                    if aplicados[nombre] != sha:
                        sys.exit(f"❌ {nombre} cambió después de aplicarse. Crear un archivo nuevo.")
                    print(f"  = {nombre} (ya aplicado)")
                    continue
                if solo_listar:
                    print(f"  … {nombre} (pendiente)")
                    continue
                # Cada archivo en su propia transacción: si falla, no queda a medias.
                with conn.transaction():
                    conn.execute(sql)
                    conn.execute("insert into atciu_meta.aplicados (archivo, sha256) values (%s, %s)", (nombre, sha))
                print(f"  ✅ {nombre}")


if __name__ == "__main__":
    main("--solo-listar" in sys.argv)
