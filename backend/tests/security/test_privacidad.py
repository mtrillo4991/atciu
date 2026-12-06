import pytest

from app.security.privacidad import enmascarar_datos_personales


@pytest.mark.parametrize("original,esperado,tipo", [
    ("Correo Ana+prueba@cliente.example.", "Correo [email].", "email"),
    ("Llamar al +54 9 11 4567-8901.", "Llamar al [teléfono].", "teléfono"),
    ("Llamar al 11 4567-8901", "Llamar al [teléfono]", "teléfono"),
    ("Llamar al 011 4567 8901", "Llamar al [teléfono]", "teléfono"),
    ("Llamar al (011) 4567-8901", "Llamar al [teléfono]", "teléfono"),
    ("Llamar al +5491145678901", "Llamar al [teléfono]", "teléfono"),
    ("Llamar al +1 (202) 555-0123", "Llamar al [teléfono]", "teléfono"),
    ("Documento 12.345.678.", "Documento [dni].", "dni"),
    ("Documento 1.234.567", "Documento [dni]", "dni"),
    ("DNI: 12345678", "DNI: [dni]", "dni"),
    ("1234567 DNI", "[dni] DNI", "dni"),
    ("CUIT 20-12345678-6 y CUIL 27-12345678-4", "CUIT [cuit] y CUIL [cuit]", "cuit"),
])
def test_enmascara_formato(original, esperado, tipo):
    assert enmascarar_datos_personales(original) == (esperado, {tipo: esperado.count(f"[{tipo}]")})


@pytest.mark.parametrize("texto", [
    "IPs 192.168.123.161 y 192.168.123.18",
    "24 V, 10 A, 15000 mAh, 9000mAh, 48V",
    "SN74AHCT125, WS2812B, Patlite LR6, DDR-15-24, Go2 X, B2, G1, H2",
    "ROS 2 Humble, 1.65.0, v2.3.1, v12.345.678",
    "Puerto 8080, pin 3, conector 8+2",
    "Año 2026, fechas 06/12/2026 y 2026-12-06",
    "Series 12345678, 4567-8901, SN-4567-8901, 001234567890 y commits 12ab34cd y deadbeef",
    "Número sin contexto 1145678901",
])
def test_preserva_texto_tecnico(texto):
    assert enmascarar_datos_personales(texto) == (texto, {})


@pytest.mark.parametrize("texto", [
    "rango de 1000 2000 3000 rpm",
    "motores 1200 1500 2000 en el log",
    "serie 2023 0001 0045",
    "valores 1000 2000 3000",
])
def test_no_enmascara_listas_de_valores_tecnicos(texto):
    assert enmascarar_datos_personales(texto) == (texto, {})
