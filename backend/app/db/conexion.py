"""Conexión a PostgreSQL (Supabase). Todas las consultas usan el esquema 'atciu'."""
from contextlib import contextmanager
from threading import Lock

from psycopg.rows import dict_row

from app.config import database_url

_pool = None
_pool_lock = Lock()


def _obtener_pool():
    global _pool
    with _pool_lock:
        if _pool is None:
            from psycopg_pool import ConnectionPool

            _pool = ConnectionPool(
                database_url(),
                min_size=1,
                max_size=5,
                timeout=10,
                check=ConnectionPool.check_connection,
                kwargs={
                    "row_factory": dict_row,
                    "prepare_threshold": None,
                    "connect_timeout": 10,
                    "options": "-c search_path=atciu,public -c statement_timeout=15000",
                },
                open=True,
            )
        return _pool


@contextmanager
def conectar(*, autocommit: bool = False):
    with _obtener_pool().connection() as conn:
        if autocommit:
            conn.autocommit = True
        try:
            yield conn
        finally:
            if autocommit and not conn.closed:
                conn.autocommit = False
