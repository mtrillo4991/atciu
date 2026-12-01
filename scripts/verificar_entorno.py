"""Verifica la configuración local de ATCIU sin mostrar secretos.

Uso:  .venv/bin/python scripts/verificar_entorno.py
Comprueba: .env ignorado por git, API key de OpenAI (llamada gratuita a /v1/models)
y conexión a Supabase/PostgreSQL con la extensión pgvector.
"""
import json
import os
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path

from dotenv import load_dotenv

RAIZ = Path(__file__).resolve().parent.parent
MODELOS_REQUERIDOS = ["gpt-5.4-mini", "text-embedding-3-small"]
ok_global = True


def reportar(ok: bool, texto: str) -> None:
    global ok_global
    ok_global &= ok
    print(("  ✅ " if ok else "  ❌ ") + texto)


def verificar_env() -> None:
    print("1) Archivo .env")
    env = RAIZ / ".env"
    if not env.exists():
        reportar(False, "No existe .env (cp .env.example .env)")
        sys.exit(1)
    ignorado = subprocess.run(["git", "check-ignore", "-q", str(env)], cwd=RAIZ).returncode == 0
    reportar(ignorado, ".env está ignorado por git" if ignorado else ".env NO está ignorado: no commitear")
    load_dotenv(env)


def verificar_openai() -> None:
    print("2) OpenAI")
    clave = os.getenv("OPENAI_API_KEY", "").strip()
    if not clave.startswith("sk-"):
        reportar(False, "OPENAI_API_KEY vacía o con formato inesperado")
        return
    print(f"     clave: sk-…{clave[-4:]}")
    pedido = urllib.request.Request(
        "https://api.openai.com/v1/models", headers={"Authorization": f"Bearer {clave}"}
    )
    try:
        with urllib.request.urlopen(pedido, timeout=15) as r:
            modelos = {m["id"] for m in json.load(r)["data"]}
    except urllib.error.HTTPError as e:
        reportar(False, f"OpenAI respondió HTTP {e.code} (401 = clave inválida)")
        return
    except urllib.error.URLError as e:
        reportar(False, f"Sin conexión con OpenAI: {e.reason}")
        return
    reportar(True, f"Clave válida ({len(modelos)} modelos visibles para el proyecto)")
    for m in MODELOS_REQUERIDOS:
        reportar(m in modelos, f"Modelo disponible: {m}")


def verificar_db() -> None:
    print("3) Supabase / PostgreSQL")
    url = os.getenv("DATABASE_URL", "").strip()
    if not url or "user:pass@host" in url:
        reportar(False, "DATABASE_URL sin completar")
        return
    if "[YOUR-PASSWORD]" in url:
        reportar(False, "Falta reemplazar [YOUR-PASSWORD] en DATABASE_URL")
        return
    url = url.replace("postgresql+psycopg://", "postgresql://")
    import psycopg

    try:
        with psycopg.connect(url, connect_timeout=10) as conn:
            version = conn.execute("show server_version").fetchone()[0]
            reportar(True, f"Conexión OK (PostgreSQL {version})")
            conn.execute("create extension if not exists vector")
            pgv = conn.execute("select extversion from pg_extension where extname='vector'").fetchone()
            reportar(pgv is not None, f"pgvector habilitado (v{pgv[0]})" if pgv else "pgvector no disponible")
    except psycopg.Error as e:
        # El mensaje de psycopg no incluye la contraseña.
        reportar(False, f"No se pudo conectar: {type(e).__name__}: {str(e).splitlines()[0]}")


if __name__ == "__main__":
    verificar_env()
    verificar_openai()
    verificar_db()
    print("\nResultado:", "TODO OK" if ok_global else "hay puntos a corregir")
    sys.exit(0 if ok_global else 1)
