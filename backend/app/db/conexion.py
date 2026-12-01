"""Conexión a PostgreSQL (Supabase). Todas las consultas usan el esquema 'atciu'."""
from contextlib import contextmanager

import psycopg
from psycopg.rows import dict_row

from app.config import database_url


@contextmanager
def conectar():
    # prepare_threshold=None: el pooler de Supabase no admite prepared statements persistentes.
    with psycopg.connect(database_url(), row_factory=dict_row, prepare_threshold=None,
                         options="-c search_path=atciu,public") as conn:
        yield conn
