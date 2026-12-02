from app.security.hashing import hashear, verificar
from app.security.rbac import niveles_permitidos, puede_aprobar


def test_comercial_no_ve_tecnico_ni_restringido():
    assert "interno_tecnico" not in niveles_permitidos("comercial")
    assert "restringido" not in niveles_permitidos("comercial")


def test_ningun_rol_ve_restringido():
    for rol in ("comercial", "ingenieria", "admin"):
        assert "restringido" not in niveles_permitidos(rol)


def test_admin_no_adquiere_facultades_tecnicas():
    # Entrega 1: el administrador de plataforma no aprueba ni ve información técnica interna.
    assert not puede_aprobar("admin")
    assert "interno_tecnico" not in niveles_permitidos("admin")


def test_rol_desconocido_falla_cerrado():
    assert niveles_permitidos("hacker") == ("publico",)
    assert not puede_aprobar("hacker")


def test_solo_ingenieria_aprueba():
    assert puede_aprobar("ingenieria") and not puede_aprobar("comercial")


def test_hash_verifica_y_no_guarda_texto_plano():
    h = hashear("clave-de-prueba")
    assert "clave-de-prueba" not in h
    assert verificar("clave-de-prueba", h)
    assert not verificar("otra", h)
    assert not verificar("clave-de-prueba", "formato-roto")
