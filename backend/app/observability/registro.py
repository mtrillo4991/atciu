"""Logs estructurados en JSON (stdout) y persistencia de consumo. Insumo de la Sección 3.2.

Cada línea incluye request_id, nodo, duración en ms y tokens/costo cuando hay LLM.
El logger de httpx (INFO) registra cada llamada al proveedor con su código HTTP (p. ej. 200 OK).
"""
import json
import logging
import sys
import time

_configurado = False


class _FormatoJSON(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        base = {"ts": time.strftime("%Y-%m-%dT%H:%M:%S", time.gmtime(record.created)) + "Z",
                "nivel": record.levelname, "logger": record.name}
        if isinstance(record.msg, dict):
            base.update(record.msg)
        else:
            base["mensaje"] = record.getMessage()
        return json.dumps(base, ensure_ascii=False, default=str)


def logger() -> logging.Logger:
    global _configurado
    if not _configurado:
        h = logging.StreamHandler(sys.stdout)
        h.setFormatter(_FormatoJSON())
        for nombre in ("atciu", "httpx"):
            lg = logging.getLogger(nombre)
            lg.handlers = [h]
            lg.setLevel(logging.INFO)
            lg.propagate = False
        _configurado = True
    return logging.getLogger("atciu")


def log_evento(**campos) -> None:
    logger().info(campos)
