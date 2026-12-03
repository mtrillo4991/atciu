"""Cliente LLM con salida estructurada (Pydantic) y registro de consumo por llamada.

Proveedor agnóstico a nivel de configuración (LLM_MODEL). Entrega 1: timeout 30 s, 1 reintento.
Cada llamada devuelve también un registro de uso: tokens, costo estimado y duración.
"""
import os
import time
from dataclasses import dataclass

from openai import OpenAI
from pydantic import BaseModel

from app.observability.registro import log_evento
from app.precios import costo_usd

_cliente: OpenAI | None = None


def modelo() -> str:
    return os.getenv("LLM_MODEL", "gpt-5.4-mini")


def cliente() -> OpenAI:
    global _cliente
    if _cliente is None:
        _cliente = OpenAI(timeout=30, max_retries=1)
    return _cliente


@dataclass
class Uso:
    nodo: str
    modelo: str
    tokens_in: int
    tokens_out: int
    costo_usd: float
    duracion_ms: int


class SalidaInvalida(ValueError):
    def __init__(self, nodo: str, uso: Uso | None):
        super().__init__(f"{nodo}: el modelo no devolvió una salida válida")
        self.uso = uso


def estructurado(nodo: str, sistema: str, usuario: str, esquema: type[BaseModel], request_id: str,
                 esfuerzo: str = "low") -> tuple[BaseModel, Uso]:
    t0 = time.perf_counter()
    r = cliente().responses.parse(
        model=modelo(),
        input=[{"role": "system", "content": sistema}, {"role": "user", "content": usuario}],
        text_format=esquema,
        reasoning={"effort": esfuerzo},
        max_output_tokens=int(os.getenv("MAX_OUTPUT_TOKENS", "4000")),
    )
    ms = int((time.perf_counter() - t0) * 1000)
    uso = None
    if r.usage is not None:
        tokens_in, tokens_out = r.usage.input_tokens, r.usage.output_tokens
        uso = Uso(nodo, modelo(), tokens_in, tokens_out, costo_usd(modelo(), tokens_in, tokens_out), ms)
        log_evento(evento="llm", request_id=request_id, nodo=nodo, modelo=uso.modelo, tokens_in=tokens_in,
                   tokens_out=tokens_out, costo_usd=round(uso.costo_usd, 6), duracion_ms=ms)
    if r.output_parsed is None:
        raise SalidaInvalida(nodo, uso)
    if uso is None:
        raise ValueError(f"{nodo}: el proveedor no informó el consumo")
    return r.output_parsed, uso
