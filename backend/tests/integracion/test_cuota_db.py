"""Semántica de la migración 007 en una base de pruebas con permisos de escritura."""
from uuid import uuid4

import pytest

from app.db.conexion import conectar

pytestmark = pytest.mark.integracion


def test_reservas_y_limites_en_postgres():
    prefijo = f"cuota-{uuid4().hex}"
    with conectar() as conn:
        try:
            usuario = conn.execute(
                """insert into atciu.usuarios (username, nombre, rol, password_hash)
                   values (%s, 'Prueba de cuota', 'comercial', 'sin-login')
                   returning id""",
                (prefijo,),
            ).fetchone()["id"]

            def reservar(sufijo, limite, presupuesto):
                return conn.execute(
                    "select * from atciu.validar_cuota(%s, %s, %s, %s)",
                    (usuario, f"{prefijo}-{sufijo}", limite, presupuesto),
                ).fetchone()

            assert reservar("primera", 1, 0.50) == {"permitido": True, "motivo": ""}
            assert reservar("primera", 1, 0.50) == {"permitido": True, "motivo": ""}
            assert reservar("segunda", 1, 0) == {"permitido": False, "motivo": "rate_limit"}

            conn.execute(
                """insert into atciu.uso_llm
                   (request_id, usuario_id, nodo, modelo, tokens_in, tokens_out, costo_usd, duracion_ms)
                   values (%s, %s, 'clasificar', 'prueba', 1, 1, 0.50, 0)""",
                (f"{prefijo}-primera", usuario),
            )
            assert reservar("tercera", 2, 0.50) == {"permitido": False, "motivo": "presupuesto"}
            assert reservar("cuarta", 2, 0.51) == {"permitido": True, "motivo": ""}

            filas = conn.execute(
                """select request_id, count(*) as reservas from atciu.uso_llm
                   where usuario_id = %s and nodo = 'reserva'
                   group by request_id order by request_id""",
                (usuario,),
            ).fetchall()
            assert filas == [
                {"request_id": f"{prefijo}-cuarta", "reservas": 1},
                {"request_id": f"{prefijo}-primera", "reservas": 2},
            ]
        finally:
            conn.rollback()
