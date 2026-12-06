"""Cliente Ollama con el mismo contrato estructurado que usa el benchmark A1."""
import math
import os
import time

import httpx
from pydantic import ValidationError

from app.llm import Uso
from app.precios import costo_usd


def parsear(contenido, esquema):
    try:
        return esquema.model_validate_json(contenido)
    except ValidationError:
        return None


def llamar_ollama(cliente, modelo, sistema, usuario, esquema):
    respuesta = cliente.post("/api/chat", json={
        "model": modelo,
        "messages": [
            {"role": "system", "content": sistema},
            {"role": "user", "content": usuario},
        ],
        "stream": False,
        "format": esquema.model_json_schema(),
        "options": {"temperature": 0},
    })
    respuesta.raise_for_status()
    datos = respuesta.json()
    contenido = datos["message"]["content"]
    salida = parsear(contenido, esquema)
    tokens_out = datos.get("eval_count")
    duracion = datos.get("eval_duration")
    return salida, {
        "contenido": contenido,
        "tokens_in": datos.get("prompt_eval_count"),
        "tokens_out": tokens_out,
        "tokens_s": tokens_out * 1e9 / duracion if tokens_out is not None and duracion else None,
        "costo_usd": 0.0,
    }


def estructurado(nodo, sistema, usuario, esquema):
    modelo = os.getenv("OLLAMA_MODELO", "qwen2.5:3b")
    url = os.getenv("OLLAMA_URL", "http://localhost:11434")
    timeout = float(os.getenv("OLLAMA_TIMEOUT_S", "20"))
    if not math.isfinite(timeout) or timeout <= 0:
        raise ValueError("OLLAMA_TIMEOUT_S debe ser finito y positivo")

    inicio = time.perf_counter()
    with httpx.Client(base_url=url, timeout=timeout, trust_env=False) as cliente:
        salida, datos = llamar_ollama(cliente, modelo, sistema, usuario, esquema)

    nombre = f"ollama:{modelo}"
    tokens_in = _tokens(datos["tokens_in"])
    tokens_out = _tokens(datos["tokens_out"])
    duracion_ms = int((time.perf_counter() - inicio) * 1000)
    return salida, Uso(nodo, nombre, tokens_in, tokens_out,
                       costo_usd(nombre, tokens_in, tokens_out), duracion_ms)


def _tokens(valor):
    return valor if type(valor) is int and 0 <= valor <= 2_147_483_647 else 0
