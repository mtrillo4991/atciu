"""Configuración central: lee variables de entorno (.env local o secrets del hosting)."""
import os
from pathlib import Path

from dotenv import load_dotenv

RAIZ = Path(__file__).resolve().parents[2]
if os.getenv("PYTHON_DOTENV_DISABLED") != "1":
    load_dotenv(RAIZ / ".env")


def database_url() -> str:
    """URL para psycopg (acepta el formato SQLAlchemy 'postgresql+psycopg://')."""
    url = os.environ.get("DATABASE_URL", "").strip()
    if not url:
        raise RuntimeError("Falta DATABASE_URL")
    return url.replace("postgresql+psycopg://", "postgresql://", 1)
