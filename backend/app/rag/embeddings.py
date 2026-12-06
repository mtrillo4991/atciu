"""Embeddings con OpenAI (text-embedding-3-small, 1536 dimensiones)."""
from collections import OrderedDict
from threading import Lock
from time import monotonic

from openai import OpenAI

MODELO_EMBEDDINGS = "text-embedding-3-small"
LOTE = 64
_cliente: OpenAI | None = None
_CACHE_MAX = 256
_CACHE_TTL_S = 300
_cache_consultas: OrderedDict[tuple[str, str], tuple[float, tuple[float, ...]]] = OrderedDict()
_cache_lock = Lock()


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


def embeber_consulta(texto: str) -> tuple[list[float], int]:
    """Reutiliza el vector exacto de búsqueda y devuelve cero tokens en un acierto."""
    clave = (MODELO_EMBEDDINGS, texto)
    with _cache_lock:
        entrada = _cache_consultas.pop(clave, None)
        if entrada is not None and entrada[0] > monotonic():
            _cache_consultas[clave] = entrada
            return list(entrada[1]), 0

    vectores, tokens = embeber([texto])
    vector = vectores[0]
    with _cache_lock:
        _cache_consultas[clave] = (monotonic() + _CACHE_TTL_S, tuple(vector))
        _cache_consultas.move_to_end(clave)
        if len(_cache_consultas) > _CACHE_MAX:
            _cache_consultas.popitem(last=False)
    return vector, tokens


def a_pgvector(v: list[float]) -> str:
    return "[" + ",".join(f"{x:.7f}" for x in v) + "]"
