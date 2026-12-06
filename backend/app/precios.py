"""Tarifas de referencia (USD por millón de tokens). Verificar antes de producción.

gpt-5.4-mini y gpt-5.4: referencias de la Entrega 1 [R1–R2], consulta 07/11/2026.
text-embedding-3-small: tarifa publicada por OpenAI.
"""
PRECIOS = {
    "gpt-5.4-mini": (0.75, 4.50),
    "gpt-5.4": (2.50, 15.00),
    "text-embedding-3-small": (0.02, 0.0),
}


def costo_usd(modelo: str, tokens_in: int, tokens_out: int = 0) -> float:
    if modelo.startswith("ollama:"):
        return 0.0
    # Modelo desconocido → tarifa más cara de la tabla: el presupuesto diario nunca queda desactivado en silencio.
    entrada, salida = PRECIOS.get(modelo, max(PRECIOS.values()))
    return (tokens_in * entrada + tokens_out * salida) / 1_000_000
