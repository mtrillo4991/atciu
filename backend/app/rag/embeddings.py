"""Embeddings con OpenAI (text-embedding-3-small, 1536 dimensiones)."""
from openai import OpenAI

MODELO_EMBEDDINGS = "text-embedding-3-small"
LOTE = 64
_cliente: OpenAI | None = None


def cliente() -> OpenAI:
    global _cliente
    if _cliente is None:
        _cliente = OpenAI(timeout=30, max_retries=1)  # Entrega 1: 1 reintento acotado
    return _cliente


def embeber(textos: list[str]) -> tuple[list[list[float]], int]:
    """Devuelve (vectores, tokens consumidos)."""
    vectores, tokens = [], 0
    for i in range(0, len(textos), LOTE):
        r = cliente().embeddings.create(model=MODELO_EMBEDDINGS, input=textos[i:i + LOTE])
        vectores += [d.embedding for d in r.data]
        tokens += r.usage.total_tokens
    return vectores, tokens


def a_pgvector(v: list[float]) -> str:
    return "[" + ",".join(f"{x:.7f}" for x in v) + "]"
