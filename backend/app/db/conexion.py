"""Conexión a PostgreSQL (Supabase). Todas las consultas usan el esquema 'atciu'."""
from contextlib import contextmanager

import psycopg
from psycopg.rows import dict_row

from app.config import database_url


@contextmanager
def conectar():
    # prepare_threshold=None: el pooler de Supabase no admite prepared statements persistentes.
    # connect_timeout / statement_timeout: si el pooler o una consulta se cuelgan, la UI no queda bloqueada.
    with psycopg.connect(database_url(), row_factory=dict_row, prepare_threshold=None, connect_timeout=10,
                         options="-c search_path=atciu,public -c statement_timeout=15000") as conn:
        yield conn
