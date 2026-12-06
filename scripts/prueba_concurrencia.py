"""Mide la consulta técnica con el grafo y el pool de la aplicación."""
import argparse
import json
import math
import os
import sys
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict
from datetime import datetime, timezone
from itertools import cycle, islice
from pathlib import Path
from statistics import mean
from time import perf_counter, sleep

RAIZ = Path(__file__).resolve().parents[1]
DIRECTORIO = RAIZ / "docs/rendimiento"
CONSULTAS = (
    "¿Qué corriente máxima entrega la salida de 24 V del B2?",
    "¿Cuál es la autonomía del Go2 Pro?",
    "¿Qué función del SDK devuelve el modo FSM del G1?",
    "¿Cuántos grados de libertad tiene el G1 EDU?",
    "¿Qué conector usa el puerto RS485 del B2?",
    "¿Qué velocidad máxima alcanza el Go2 X?",
    "¿Qué sensores lidar trae el B2?",
    "¿Cuánto pesa el G1?",
)
CUOTA = {"rate_limit", "presupuesto"}


def usuarios_activos(conectar):
    with conectar() as conn:
        return conn.execute(
            "select id, username, rol::text as rol from atciu.usuarios where activo order by id"
        ).fetchall()


def medir(consulta, usuario, grafo, estado_inicial):
    fila = {"consulta": consulta, "usuario_id": usuario["id"], "pasos": [], "uso": []}
    inicio = perf_counter()
    try:
        estado = estado_inicial(consulta, usuario)
        fila["request_id"] = estado["request_id"]
        resultado = grafo().invoke(estado)
    except Exception as exc:
        fila["duracion_ms"] = (perf_counter() - inicio) * 1000
        fila["error"] = type(exc).__name__
    else:
        fila["duracion_ms"] = (perf_counter() - inicio) * 1000
        fila["estado"] = resultado.get("estado", "completed")
        fila["pasos"] = resultado["pasos"]
        fila["uso"] = [asdict(uso) for uso in resultado.get("uso", [])]
        motivo = resultado.get("motivo_bloqueo")
        if motivo in CUOTA:
            fila["rechazo"] = motivo
        elif fila["estado"] == "failed":
            fila["error"] = motivo or "failed"
    return fila


def percentil(valores, fraccion):
    if not valores:
        return None
    ordenados = sorted(valores)
    posicion = (len(ordenados) - 1) * fraccion
    inferior, superior = math.floor(posicion), math.ceil(posicion)
    return ordenados[inferior] + (ordenados[superior] - ordenados[inferior]) * (posicion - inferior)


def resumir(filas):
    completadas = [fila for fila in filas if "error" not in fila and "rechazo" not in fila]
    duraciones = [fila["duracion_ms"] for fila in completadas]
    por_nodo = defaultdict(list)
    for fila in completadas:
        for nodo, ms in fila["pasos"]:
            por_nodo[nodo].append(ms)
    return {
        "n": len(filas),
        "completadas": len(completadas),
        "errores": dict(Counter(fila["error"] for fila in filas if "error" in fila)),
        "rechazos_cuota": dict(Counter(fila["rechazo"] for fila in filas if "rechazo" in fila)),
        "p50_ms": percentil(duraciones, 0.50),
        "p95_ms": percentil(duraciones, 0.95),
        "max_ms": max(duraciones, default=None),
        "promedio_nodo_ms": {nodo: mean(tiempos) for nodo, tiempos in sorted(por_nodo.items())},
        "costo_total_usd": math.fsum(uso["costo_usd"] for fila in filas for uso in fila["uso"]),
    }


def ejecutar(args, archivo, conexion, consulta):
    usuarios = usuarios_activos(conexion.conectar)
    if not usuarios:
        raise ValueError("No hay usuarios activos en atciu.usuarios.")
    turnos = cycle(usuarios)
    consulta.grafo()  # Compila una sola vez antes de lanzar los hilos.
    pool = conexion._obtener_pool()
    niveles = [args.solo_nivel] if args.solo_nivel else args.niveles

    for indice, nivel in enumerate(niveles):
        if indice:
            sleep(args.pausa)
        n = max(len(CONSULTAS), nivel)
        if args.limite is not None:
            n = min(n, args.limite)
        preguntas = islice(cycle(CONSULTAS), n)
        antes = pool.get_stats()
        with ThreadPoolExecutor(max_workers=min(nivel, n)) as ejecutor:
            pendientes = [
                ejecutor.submit(medir, pregunta, next(turnos), consulta.grafo, consulta.estado_inicial)
                for pregunta in preguntas
            ]
            filas = [tarea.result() for tarea in pendientes]
        despues = pool.get_stats()
        for fila in filas:
            escribir(archivo, {"tipo": "consulta", "nivel": nivel, **fila})
        resumen = {"tipo": "resumen", "nivel": nivel, "hilos": min(nivel, n),
                   **resumir(filas), "pool_antes": antes, "pool_despues": despues}
        escribir(archivo, resumen)
        archivo.flush()
        print(json.dumps(resumen, ensure_ascii=False))


def escribir(archivo, fila):
    archivo.write(json.dumps(fila, ensure_ascii=False) + "\n")


def argumentos(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--niveles", nargs="+", type=int, default=[1, 3, 5, 8],
                        help="Cantidad de hilos por nivel (por defecto 1 3 5 8).")
    parser.add_argument("--solo-nivel", type=int, help="Ejecuta solo este nivel de concurrencia.")
    parser.add_argument("--limite", type=int, help="Máximo de consultas por nivel.")
    parser.add_argument("--pausa", type=float, default=65, help="Segundos entre niveles (por defecto 65).")
    args = parser.parse_args(argv)
    if min(args.niveles) < 1 or any(valor is not None and valor < 1 for valor in (args.solo_nivel, args.limite)):
        parser.error("Los niveles y el límite deben ser positivos.")
    if not math.isfinite(args.pausa) or args.pausa < 0:
        parser.error("La pausa debe ser un número finito mayor o igual a cero.")
    return args


def main():
    args = argumentos()
    os.environ["PYTHON_DOTENV_DISABLED"] = "1"
    sys.path.insert(0, str(RAIZ / "backend"))
    from app.db import conexion
    from app.graph import consulta

    DIRECTORIO.mkdir(parents=True, exist_ok=True)
    marca = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S_%fZ")
    ruta = DIRECTORIO / f"concurrencia_{marca}.jsonl"
    try:
        with ruta.open("x", encoding="utf-8") as archivo:
            ejecutar(args, archivo, conexion, consulta)
    except Exception as exc:
        # Las excepciones de servicios pueden incluir datos de conexión.
        raise SystemExit(f"No se completó la prueba ({type(exc).__name__}).") from None
    print(f"Resultados en {ruta}")


if __name__ == "__main__":
    main()
