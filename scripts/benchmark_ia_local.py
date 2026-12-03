"""Benchmark del contrato de A1, sin el grafo ni la persistencia en PostgreSQL."""
import argparse
from datetime import datetime, timezone
import json
import math
import os
from pathlib import Path
import re
from statistics import mean
import sys
from time import perf_counter
from typing import get_args
from uuid import uuid4

import httpx
from openai import OpenAIError
from pydantic import ValidationError

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "backend"))

# Importar el grafo también importa app.config. Usar solo el entorno exportado.
os.environ["PYTHON_DOTENV_DISABLED"] = "1"

from app import llm
from app.graph.consulta import CODIGOS_VARIANTE, Clasificacion, Intencion
from app.graph.prompts import CLASIFICADOR
from app.precios import costo_usd

DIRECTORIO = RAIZ / "docs" / "ia-local" / "benchmark"
SISTEMA = CLASIFICADOR.format(codigos=", ".join(CODIGOS_VARIANTE))
INTENCIONES = get_args(Intencion)
SIN_SALIDA = "sin_salida_valida"


def percentil(valores, proporcion):
    """Interpolación lineal sobre posiciones de 0 a n-1."""
    if not valores:
        return None
    ordenados = sorted(valores)
    posicion = (len(ordenados) - 1) * proporcion
    inferior = math.floor(posicion)
    superior = math.ceil(posicion)
    return ordenados[inferior] + (ordenados[superior] - ordenados[inferior]) * (posicion - inferior)


def metricas(caso, salida):
    esperadas = set(caso["variantes"])
    predichas = set(salida.variantes) if salida else set()
    union = esperadas | predichas
    return {
        "intencion_correcta": salida is not None and salida.intencion == caso["intencion"],
        "variantes_exactas": salida is not None and esperadas == predichas,
        "jaccard": (len(esperadas & predichas) / len(union) if union else 1.0) if salida else 0.0,
    }


def parsear(contenido):
    try:
        return Clasificacion.model_validate_json(contenido)
    except ValidationError:
        return None


def mensaje(consulta):
    return f"<consulta>\n{consulta}\n</consulta>"


def llamar_ollama(cliente, modelo, consulta):
    respuesta = cliente.post("/api/chat", json={
        "model": modelo,
        "messages": [
            {"role": "system", "content": SISTEMA},
            {"role": "user", "content": mensaje(consulta)},
        ],
        "stream": False,
        "format": Clasificacion.model_json_schema(),
        "options": {"temperature": 0},
    })
    respuesta.raise_for_status()
    datos = respuesta.json()
    contenido = datos["message"]["content"]
    salida = parsear(contenido)
    tokens_out = datos.get("eval_count")
    duracion = datos.get("eval_duration")
    return salida, {
        "contenido": contenido,
        "tokens_in": datos.get("prompt_eval_count"),
        "tokens_out": tokens_out,
        "tokens_s": tokens_out * 1e9 / duracion if tokens_out is not None and duracion else None,
        "costo_usd": 0.0,
    }


def llamar_nube(consulta):
    salida, uso = llm.estructurado("clasificar", SISTEMA, mensaje(consulta), Clasificacion, uuid4().hex)
    return salida, {
        "tokens_in": uso.tokens_in,
        "tokens_out": uso.tokens_out,
        "costo_usd": costo_usd(uso.modelo, uso.tokens_in, uso.tokens_out),
    }


def medir(caso, llamada, en_frio, local):
    datos = dict(tokens_in=None, tokens_out=None, tokens_s=None, costo_usd=0.0 if local else None)
    error = None
    inicio = perf_counter()
    try:
        salida, uso = llamada(caso["consulta"])
        datos.update(uso)
        if salida is None:
            error = "salida_invalida"
    except (httpx.HTTPError, OpenAIError, ValueError, KeyError, TypeError) as exc:
        salida = None
        error = type(exc).__name__
    latencia_ms = (perf_counter() - inicio) * 1000
    return {
        "caso": caso,
        "prediccion": salida.model_dump() if salida else None,
        "json_valido": salida is not None,
        "reintentos": 0,
        "latencia_ms": latencia_ms,
        "en_frio": en_frio,
        "error": error,
        **datos,
        **metricas(caso, salida),
    }


def memoria_ollama(cliente, modelo):
    try:
        respuesta = cliente.get("/api/ps")
        respuesta.raise_for_status()
        nombre = modelo if ":" in modelo.rsplit("/", 1)[-1] else f"{modelo}:latest"
        for entrada in respuesta.json()["models"]:
            if nombre in (entrada.get("name"), entrada.get("model")):
                return {campo: entrada.get(campo) for campo in ("size", "size_vram")}
    except (httpx.HTTPError, ValueError, KeyError, TypeError):
        pass
    return {}


def resumir(filas):
    matriz = {real: dict.fromkeys((*INTENCIONES, SIN_SALIDA), 0) for real in INTENCIONES}
    for fila in filas:
        real = fila["caso"]["intencion"]
        prediccion = fila["prediccion"]
        matriz[real][prediccion["intencion"] if prediccion else SIN_SALIDA] += 1
    calientes = [fila["latencia_ms"] for fila in filas if not fila["en_frio"]]
    velocidades = [fila["tokens_s"] for fila in filas if fila["tokens_s"] is not None]
    costos = [fila["costo_usd"] for fila in filas if fila["costo_usd"] is not None]
    return {
        "intencion": mean(fila["intencion_correcta"] for fila in filas),
        "variantes": mean(fila["variantes_exactas"] for fila in filas),
        "jaccard": mean(fila["jaccard"] for fila in filas),
        "validos": sum(fila["json_valido"] for fila in filas),
        "p50": percentil(calientes, .5),
        "p95": percentil(calientes, .95),
        "tokens_s": mean(velocidades) if velocidades else None,
        "usd_1000": mean(costos) * 1000 if len(costos) == len(filas) else None,
        "frio": filas[0],
        "matriz": matriz,
    }


def valor(numero, decimales=1):
    return "—" if numero is None else f"{numero:.{decimales}f}"


def mib(bytes_):
    return valor(bytes_ / 1024**2 if bytes_ is not None else None)


def tabla(encabezados, filas):
    def linea(celdas):
        return "| " + " | ".join(map(str, celdas)) + " |"
    return "\n".join([linea(encabezados), linea(["---"] * len(encabezados)), *(linea(fila) for fila in filas)])


def escribir_resumen(corridas, fecha):
    tabla_modelos = []
    detalles = []
    for modelo, filas, memoria, archivo in corridas:
        r = resumir(filas)
        size, vram = memoria.get("size"), memoria.get("size_vram")
        ram = max(0, size - vram) if size is not None and vram is not None else None
        tabla_modelos.append([
            modelo, f"{r['intencion']:.1%}", f"{r['variantes']:.1%}", valor(r["jaccard"], 3),
            f"{r['validos']}/{len(filas)}", valor(r["p50"]), valor(r["p95"]), valor(r["tokens_s"]),
            valor(r["usd_1000"], 4), mib(ram), mib(size), mib(vram),
        ])
        frio = r["frio"]
        estado = frio["error"] or "JSON válido"
        matriz = tabla(["Esperada / predicha", *INTENCIONES, SIN_SALIDA],
                       ([real, *conteos.values()] for real, conteos in r["matriz"].items()))
        detalles.append(
            f"## {modelo}\n\nPrimera llamada (en frío): {valor(frio['latencia_ms'])} ms ({estado}). "
            f"[Resultados crudos]({archivo})\n\n{matriz}"
        )
    general = tabla(
        ["Modelo", "Precisión intención", "Variantes exactas", "Jaccard medio", "JSON válidos",
         "p50 (ms)", "p95 (ms)", "Tokens/s", "USD/1000 consultas", "RAM est. (MiB)",
         "size (MiB)", "size_vram (MiB)"], tabla_modelos,
    )
    notas = (
        "La primera llamada se excluye de p50/p95. «En frío» identifica la primera observación "
        "de esta corrida, que puede encontrar el modelo ya cargado. Las demás latencias incluyen "
        "los fallos. Tokens/s es la media de las tasas de generación informadas por Ollama. "
        "RAM estimada es size menos size_vram en /api/ps al terminar cada modelo y no representa "
        "el RSS total. El costo local de API es cero. Si falta consumo de nube, no se extrapola el costo."
    )
    (DIRECTORIO / "resumen.md").write_text(
        "\n\n".join([f"# Benchmark A1 · {fecha}", general, notas, *detalles]) + "\n", encoding="utf-8"
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--modelos", nargs="+", default=[], metavar="MODELO")
    parser.add_argument("--nube", action="store_true", help="Incluye una corrida paga con el modelo de app.llm")
    parser.add_argument("--limite", type=int, metavar="N")
    args = parser.parse_args()
    if not args.modelos and not args.nube:
        parser.error("indicá --modelos o --nube")
    if args.limite is not None and args.limite < 1:
        parser.error("--limite debe ser positivo")

    casos = [json.loads(linea) for linea in (DIRECTORIO / "consultas.jsonl").read_text(encoding="utf-8").splitlines()]
    casos = casos[:args.limite]
    fecha = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    corridas = []
    with httpx.Client(base_url="http://localhost:11434", timeout=180, trust_env=False) as cliente:
        proveedores = [("ollama", modelo) for modelo in dict.fromkeys(args.modelos)]
        if args.nube:
            proveedores.append(("openai", llm.modelo()))
        for proveedor, modelo in proveedores:
            local = proveedor == "ollama"
            if local:
                def llamada(consulta):
                    return llamar_ollama(cliente, modelo, consulta)
            else:
                llm.cliente().max_retries = 0
                llamada = llamar_nube
            nombre = re.sub(r"[^a-zA-Z0-9_.-]", "_", modelo)
            archivo = f"resultados_{proveedor}_{nombre}_{fecha}.jsonl"
            filas = []
            with (DIRECTORIO / archivo).open("w", encoding="utf-8") as destino:
                for i, caso in enumerate(casos):
                    fila = medir(caso, llamada, en_frio=i == 0, local=local)
                    fila.update(modelo=modelo, proveedor=proveedor)
                    destino.write(json.dumps(fila, ensure_ascii=False) + "\n")
                    destino.flush()
                    filas.append(fila)
            memoria = memoria_ollama(cliente, modelo) if local else {}
            corridas.append((f"{proveedor}/{modelo}", filas, memoria, archivo))
    escribir_resumen(corridas, fecha)


if __name__ == "__main__":
    main()
