"""Compara la recuperación con embeddings de Ollama y OpenAI sobre el corpus vigente."""
import argparse
import json
import os
import sys
from datetime import datetime, timezone
from math import isfinite, sqrt
from pathlib import Path
from time import perf_counter

import httpx

try:
    import numpy as np
except ImportError:
    np = None

RAIZ = Path(__file__).resolve().parents[1]
SALIDA = RAIZ / "docs/ia-local"
MODELOS = ("nomic-embed-text", "bge-m3")
LOTE = 32

if __name__ == "__main__":
    os.environ["PYTHON_DOTENV_DISABLED"] = "1"
sys.path.insert(0, str(RAIZ))

from scripts.evaluar_rag import (  # noqa: E402
    DIRECTORIO, ROL, TIPOS, consultas_invalidas, metricas, primer_acierto,
)
from app.db.conexion import conectar  # noqa: E402
from app.rag.busqueda import (  # noqa: E402
    FILTRO_FRAGMENTOS, K_CANDIDATOS, K_PRODUCCION, Evidencia, consulta_fts,
    fusion_rrf, ranking_textual_sql, texto_busqueda,
)
from app.rag.embeddings import MODELO_EMBEDDINGS, embeber  # noqa: E402
from app.security.rbac import niveles_permitidos  # noqa: E402


def prefijo(modelo, *, consulta):
    if modelo.rsplit("/", 1)[-1].split(":", 1)[0] == "nomic-embed-text":
        return "search_query: " if consulta else "search_document: "
    return ""


def embeber_local(cliente, modelo, textos, *, consulta=False):
    inicio = prefijo(modelo, consulta=consulta)
    vectores = []
    for i in range(0, len(textos), LOTE):
        entradas = [inicio + texto for texto in textos[i:i + LOTE]]
        respuesta = cliente.post("/api/embed", json={
            "model": modelo, "input": entradas, "truncate": False,
        })
        respuesta.raise_for_status()
        lote = respuesta.json()["embeddings"]
        if len(lote) != len(entradas):
            raise ValueError(f"{modelo} devolvió un lote incompleto")
        vectores.extend(lote)
    return vectores


def tamanos_modelos(cliente):
    try:
        respuesta = cliente.get("/api/tags")
        respuesta.raise_for_status()
        return {m.get("name") or m.get("model"): m.get("size")
                for m in respuesta.json().get("models", [])}
    except (httpx.HTTPError, ValueError):
        return {}


def vector_unitario(vector, dimension):
    if len(vector) != dimension or not dimension or not all(isfinite(x) for x in vector):
        raise ValueError("Embedding inválido o de dimensión incompatible")
    norma = sqrt(sum(x * x for x in vector))
    if not norma or not isfinite(norma):
        raise ValueError("El embedding debe tener norma finita y positiva")
    return [x / norma for x in vector]


class IndiceCoseno:
    def __init__(self, vectores):
        self.ids = list(vectores)
        self.dimension = len(next(iter(vectores.values()))) if vectores else None
        filas = [vector_unitario(v, self.dimension) for v in vectores.values()]
        self.filas = np.asarray(filas) if np is not None else filas

    def ranking(self, vector, elegibles):
        if not self.ids:
            return {}
        unitario = vector_unitario(vector, self.dimension)
        if np is not None:
            puntajes = self.filas @ unitario
        else:
            puntajes = (sum(a * b for a, b in zip(fila, unitario)) for fila in self.filas)
        pares = ((cid, float(p)) for cid, p in zip(self.ids, puntajes) if cid in elegibles)
        return dict(sorted(pares, key=lambda par: (-par[1], par[0]))[:K_CANDIDATOS])


def variantes_compatibles(fragmento, variantes):
    return not variantes or not fragmento["variantes"] or bool(variantes.intersection(fragmento["variantes"]))


def leer_base(consultas):
    niveles = list(niveles_permitidos(ROL))
    with conectar() as conn:
        conn.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY")
        filas = conn.execute(f"""
            select c.id, d.fuente_id, c.contenido, c.variantes, c.nivel_acceso::text,
                   c.embedding::text as embedding
            from documentos d join documento_versiones vd on vd.documento_id = d.id
            join (select c.* {FILTRO_FRAGMENTOS}) c on c.version_id = vd.id
            order by c.id
        """, {"niveles": niveles, "variantes": None}).fetchall()
        invalidas = consultas_invalidas(consultas, filas)
        textos, textuales, tiempos_fts = {}, {}, {}
        for consulta in consultas:
            cid = consulta["id"]
            if cid in invalidas:
                continue
            texto = texto_busqueda(consulta["consulta_busqueda"], consulta["consulta"])
            textos[cid] = texto
            inicio = perf_counter()
            tsq = consulta_fts(texto)
            textuales[cid] = conn.execute("select " + ranking_textual_sql(), {
                "niveles": niveles, "variantes": consulta["variantes"] or None,
                "tsq": tsq, "lim": K_CANDIDATOS,
            }).fetchone()["textual"] if tsq else []
            tiempos_fts[cid] = perf_counter() - inicio
    return {fila["id"]: fila for fila in filas}, invalidas, textos, textuales, tiempos_fts


def resultado(consulta, modo, modelo, puntajes, fragmentos, invalida, segundos):
    evidencias = []
    for cid, score in sorted(puntajes.items(), key=lambda par: par[1], reverse=True)[:K_PRODUCCION]:
        fila = fragmentos[cid]
        evidencias.append(Evidencia(cid, fila["fuente_id"], "", None, None, fila["contenido"],
                                    fila["nivel_acceso"], "", False, fila["variantes"], score))
    return {
        **consulta, "modo": modo, "modelo": modelo, "rol": ROL, "k": K_PRODUCCION,
        "dataset_invalido": invalida, "primer_acierto": primer_acierto(evidencias, consulta),
        "segundos_consulta": segundos,
        "mejor_puntaje": evidencias[0].score if evidencias else None,
        "fragmentos": [{"chunk_id": e.chunk_id, "fuente_id": e.fuente_id, "puntaje": e.score}
                       for e in evidencias],
    }


def evaluar_modelo(consultas, datos, modelo, proveedor, embeber_consultas, vectores,
                   segundos_indexacion, tamano=None):
    fragmentos, invalidas, textos, textuales, tiempos_fts = datos
    inicio = perf_counter()
    indice = IndiceCoseno(vectores)
    preparacion = perf_counter() - inicio
    unicos = list(dict.fromkeys(textos.values()))
    inicio = perf_counter()
    embeddings, tokens = embeber_consultas(unicos) if unicos else ([], 0)
    if len(embeddings) != len(unicos):
        raise ValueError(f"{modelo} devolvió embeddings de consulta incompletos")
    segundos_embedding = (perf_counter() - inicio) / len(unicos) if unicos else 0
    por_texto = dict(zip(unicos, embeddings))
    resultados = []
    for consulta in consultas:
        cid = consulta["id"]
        invalida = cid in invalidas
        segundos_vector = segundos_hibrida = None
        vectorial, hibrida = {}, {}
        if not invalida:
            inicio = perf_counter()
            variantes = set(consulta["variantes"] or [])
            elegibles = {i for i, fila in fragmentos.items() if variantes_compatibles(fila, variantes)}
            vectorial = indice.ranking(por_texto[textos[cid]], elegibles)
            segundos_vector = segundos_embedding + perf_counter() - inicio
            hibrida = fusion_rrf([list(vectorial), textuales[cid]])
            segundos_hibrida = segundos_embedding + tiempos_fts[cid] + perf_counter() - inicio
        for modo, puntajes, segundos in [
            (f"solo_vector_{proveedor}", vectorial, segundos_vector),
            (f"hibrida_{proveedor}", hibrida, segundos_hibrida),
        ]:
            resultados.append(resultado(consulta, modo, modelo, puntajes, fragmentos, invalida, segundos))
    return resultados, {
        "modelo": modelo, "proveedor": proveedor, "dimension": indice.dimension,
        "fragmentos_indexados": len(vectores), "tamano_bytes": tamano,
        "segundos_indexacion": segundos_indexacion + preparacion if segundos_indexacion is not None else None,
        "segundos_preparacion_indice": preparacion, "tokens": tokens,
    }


def evaluar(consultas, modelos, cliente):
    datos = leer_base(consultas)
    fragmentos = datos[0]
    if not fragmentos:
        raise ValueError("El corpus vigente para ingeniería está vacío")
    almacenados = {cid: json.loads(f["embedding"]) for cid, f in fragmentos.items()
                   if f["embedding"] is not None}
    if not almacenados:
        raise ValueError("El corpus vigente carece de embeddings almacenados de OpenAI")
    resultados, referencia = evaluar_modelo(
        consultas, datos, MODELO_EMBEDDINGS, "openai", embeber, almacenados, None,
    )
    modelos_medidos = [referencia]
    tamanos = tamanos_modelos(cliente)
    for modelo in modelos:
        inicio = perf_counter()
        vectores = embeber_local(cliente, modelo, [f["contenido"] for f in fragmentos.values()])
        duracion = perf_counter() - inicio
        filas, meta = evaluar_modelo(
            consultas, datos, modelo, "local",
            lambda textos: (embeber_local(cliente, modelo, textos, consulta=True), 0),
            dict(zip(fragmentos, vectores)), duracion,
            tamanos.get(modelo, tamanos.get(modelo + ":latest")),
        )
        resultados.extend(filas)
        modelos_medidos.append(meta)
    return resultados, modelos_medidos


NOTAS = """El benchmark usa el corpus vigente visible para ingeniería y el filtro de
variantes de producción. Combina hasta 30 candidatos vectoriales y 30 de
texto completo con RRF (k=60) y evalúa los primeros 10. El coseno se calcula
sobre todo el corpus elegible, con NumPy si está disponible o con Python puro.
La referencia usa los vectores de OpenAI almacenados y omite los fragmentos que
carecen de ellos en la rama vectorial. Los mismos candidatos de texto completo
se reutilizan para todos los modelos.

Solo `nomic-embed-text` recibe el prefijo `search_document: ` para fragmentos
y `search_query: ` para consultas. La indexación local incluye la generación por
lotes y la preparación del índice en memoria. La latencia media por consulta
combina el tiempo amortizado de embedding por texto único con el filtrado y
ranking vectorial, más la búsqueda textual y la fusión para los modos híbridos.
El tamaño es el informado por `/api/tags`, en bytes.

Las métricas excluyen las consultas sin respuesta y las etiquetas inválidas.
Los JSONL incluyen los resultados de ambos grupos y los metadatos de la corrida.

## Interpretación

[MEDIR] Comparar cada modelo local con la referencia para el mismo modo y
revisar si la fusión recupera los aciertos perdidos en códigos exactos o
paráfrasis. Contrastar esos resultados con la latencia, el tiempo de indexación
y el espacio en disco antes de decidir si conviene migrar.

## Ejecución

Con los modelos ya instalados en Ollama y la configuración de PostgreSQL y
OpenAI disponible en el entorno, ejecutar desde la raíz:

```bash
python scripts/evaluar_embeddings_locales.py --modelos nomic-embed-text bge-m3
```

El script lee PostgreSQL en una transacción de solo lectura. Ollama recibe el
corpus y las consultas por loopback. OpenAI recibe una sola vez cada texto de
búsqueda distinto para calcular los vectores de referencia. Cada ejecución
escribe un JSONL fechado en `docs/ia-local/benchmark/` y actualiza este informe.
"""


def resumen(resultados, modelos, fecha):
    cortes = ("hit@1", "hit@3", "hit@10", "MRR")
    lineas = ["# Evaluación de embeddings locales", "", f"Fecha UTC · {fecha}. Rol · {ROL}.", "",
              "| Modelo | Modo | Tipo | Consultas | hit@1 | hit@3 | hit@10 | MRR | Media (ms) |",
              "| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for meta in modelos:
        modelo, proveedor = meta["modelo"], meta["proveedor"]
        for modo in (f"solo_vector_{proveedor}", f"hibrida_{proveedor}"):
            filas = [r for r in resultados if r["modelo"] == modelo and r["modo"] == modo
                     and not r["dataset_invalido"]]
            for tipo, etiqueta in [(None, "Total"), *TIPOS.items()]:
                rangos = [r["primer_acierto"] for r in filas if r["tipo"] != "sin_respuesta"
                          and (tipo is None or r["tipo"] == tipo)]
                tiempos = [r["segundos_consulta"] for r in filas if tipo is None or r["tipo"] == tipo]
                media = f"{1000 * sum(tiempos) / len(tiempos):.3f}" if tiempos else "—"
                valores = metricas(rangos)
                celdas = " | ".join(f"{valores[c]:.4f}" if rangos else "—" for c in cortes)
                lineas.append(f"| {modelo} | {modo} | {etiqueta} | {len(rangos)} | {celdas} | {media} |")
    lineas += ["", "| Modelo | Fragmentos vectorizados | Dimensión | Indexación (s) | Tamaño (bytes) |",
               "| --- | ---: | ---: | ---: | ---: |"]
    for meta in modelos:
        duracion, tamano = meta["segundos_indexacion"], meta["tamano_bytes"]
        segundos = f"{duracion:.3f}" if duracion is not None else "—"
        bytes_modelo = tamano if tamano is not None else "—"
        lineas.append(f"| {meta['modelo']} | {meta['fragmentos_indexados']} | {meta['dimension']} | "
                      f"{segundos} | {bytes_modelo} |")
    invalidas = sorted({r["id"] for r in resultados if r["dataset_invalido"]})
    lineas += ["", f"Etiquetas inválidas · {', '.join(invalidas) or 'ninguna'}.",
               f"Tokens de OpenAI · {sum(m['tokens'] for m in modelos)}.", "", NOTAS]
    return "\n".join(lineas)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--modelos", nargs="+", default=MODELOS)
    args = parser.parse_args()
    url = httpx.URL(os.getenv("OLLAMA_URL", "http://localhost:11434"))
    if url.scheme not in {"http", "https"} or url.host not in {"localhost", "127.0.0.1", "::1"}:
        parser.error("OLLAMA_URL debe apuntar a Ollama por loopback")
    try:
        timeout = float(os.getenv("OLLAMA_TIMEOUT_S", "120"))
        if not isfinite(timeout) or timeout <= 0:
            raise ValueError
    except ValueError:
        parser.error("OLLAMA_TIMEOUT_S debe ser finito y positivo")
    with (DIRECTORIO / "consultas.jsonl").open(encoding="utf-8") as archivo:
        consultas = [json.loads(linea) for linea in archivo if linea.strip()]
    if not consultas:
        parser.error("El dataset está vacío")

    with httpx.Client(base_url=url, timeout=timeout, trust_env=False) as cliente:
        resultados, modelos = evaluar(consultas, list(dict.fromkeys(args.modelos)), cliente)
    fecha = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S.%fZ")
    detalle = SALIDA / "benchmark" / f"resultados_embeddings_{fecha}.jsonl"
    with detalle.open("x", encoding="utf-8") as archivo:
        metadatos = {"registro": "metadatos", "fecha_utc": fecha, "rol": ROL, "modelos": modelos}
        for fila in (metadatos, *resultados):
            archivo.write(json.dumps(fila, ensure_ascii=False, allow_nan=False) + "\n")
    informe = SALIDA / "embeddings_locales.md"
    informe.write_text(resumen(resultados, modelos, fecha), encoding="utf-8")
    print(f"Resultados de {len(consultas)} consultas en {detalle} y {informe}")


if __name__ == "__main__":
    main()
