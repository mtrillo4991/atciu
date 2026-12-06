"""Evalúa la recuperación documental con consultas etiquetadas."""
import argparse
import json
import sys
import unicodedata
from collections import defaultdict
from collections.abc import Iterable
from datetime import datetime, timezone
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
DIRECTORIO = RAIZ / "docs/evaluacion-rag"
sys.path.insert(0, str(RAIZ / "backend"))

from app.db.conexion import conectar  # noqa: E402
from app.precios import costo_usd  # noqa: E402
from app.rag.busqueda import K_PRODUCCION, MODOS_BUSQUEDA, Evidencia, buscar, texto_busqueda  # noqa: E402
from app.rag.embeddings import MODELO_EMBEDDINGS, embeber  # noqa: E402

ROL = "ingenieria"
TIPOS = {"codigo_exacto": "Código exacto", "parafraseada": "Parafraseada", "resto": "Resto"}


def normalizar(texto: str) -> str:
    texto = unicodedata.normalize("NFKC", texto).casefold()
    return " ".join(texto.split())


def fuentes_esperadas(documentos: str | list[str] | None) -> list[str]:
    return [documentos] if isinstance(documentos, str) else documentos or []


def es_acierto(evidencia: Evidencia, documentos: str | list[str] | None, frase: str | None) -> bool:
    clave = normalizar(frase or "")
    return bool(clave and evidencia.fuente_id in fuentes_esperadas(documentos)
                and clave in normalizar(evidencia.contenido))


def consultas_invalidas(consultas: list[dict], fragmentos: Iterable[dict]) -> set[str]:
    por_fuente = defaultdict(list)
    for fragmento in fragmentos:
        por_fuente[fragmento["fuente_id"]].append(normalizar(fragmento["contenido"]))
    invalidas = set()
    for consulta in consultas:
        if consulta["tipo"] == "sin_respuesta":
            continue
        clave = normalizar(consulta["frase_esperada"] or "")
        fuentes = fuentes_esperadas(consulta["documento_esperado"])
        if not clave or not any(clave in contenido for fuente in fuentes for contenido in por_fuente[fuente]):
            invalidas.add(consulta["id"])
    return invalidas


def primer_acierto(evidencias: list[Evidencia], consulta: dict) -> int | None:
    return next((pos for pos, evidencia in enumerate(evidencias, 1)
                 if es_acierto(evidencia, consulta["documento_esperado"], consulta["frase_esperada"])), None)


def metricas(rangos: list[int | None], k: int = K_PRODUCCION) -> dict:
    # Cada entrada corresponde a una consulta con respuesta etiquetada.
    n = len(rangos)
    aciertos = [pos for pos in rangos if pos is not None and pos <= k]
    return {
        **{f"hit@{corte}": sum(pos <= corte for pos in aciertos) / n if n else None
           for corte in (1, 3, k)},
        "MRR": sum(1 / pos for pos in aciertos) / n if n else None,
    }


def evaluar(consultas: list[dict]) -> tuple[list[dict], int]:
    resultados = []
    with conectar() as conn:
        # La validación y las búsquedas ven la misma versión del corpus.
        conn.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY")
        fragmentos = conn.execute(
            """select d.fuente_id, c.contenido
               from documento_chunks c
               join documento_versiones v on v.id = c.version_id and v.vigente
               join documentos d on d.id = v.documento_id
               where d.fuente_id = any(%s::text[])""",
            (sorted({fuente for q in consultas for fuente in fuentes_esperadas(q["documento_esperado"])}),),
        )
        invalidas = consultas_invalidas(consultas, fragmentos)
        for consulta in consultas:
            if consulta["id"] in invalidas:
                print(f"Dataset inválido {consulta['id']}: {consulta['frase_esperada']!r} "
                      f"no aparece en {consulta['documento_esperado']!r}", file=sys.stderr)

        textos = {q["id"]: texto_busqueda(q["consulta_busqueda"], q["consulta"])
                  for q in consultas if q["id"] not in invalidas}
        unicos = list(dict.fromkeys(textos.values()))
        vectores, tokens = embeber(unicos) if unicos else ([], 0)
        if len(vectores) != len(unicos) or any(not vector for vector in vectores):
            raise RuntimeError("El servicio devolvió embeddings incompletos")
        por_texto = dict(zip(unicos, vectores))

        for consulta in consultas:
            texto = textos.get(consulta["id"])
            for modo in MODOS_BUSQUEDA:
                evidencias = []
                if texto is not None:
                    evidencias, _ = buscar(
                        texto, ROL, variantes=consulta["variantes"], k=K_PRODUCCION,
                        embedding=por_texto[texto] if modo != "solo_texto" else None,
                        usar_embeddings=False, modo=modo, conexion=conn,
                    )
                resultados.append({
                    **consulta, "modo": modo, "rol": ROL, "k": K_PRODUCCION,
                    "dataset_invalido": texto is None,
                    "primer_acierto": primer_acierto(evidencias, consulta),
                    "mejor_puntaje": evidencias[0].score if evidencias else None,
                    "fragmentos": [{"chunk_id": ev.chunk_id, "fuente_id": ev.fuente_id, "puntaje": ev.score}
                                   for ev in evidencias],
                })
    return resultados, tokens


def resumen(resultados: list[dict], tokens: int, fecha: str) -> str:
    cortes = ("hit@1", "hit@3", f"hit@{K_PRODUCCION}", "MRR")
    invalidas = sorted({r["id"] for r in resultados if r["dataset_invalido"]})
    lineas = [
        "# Evaluación de recuperación RAG", "",
        f"Fecha UTC · {fecha}. Rol · {ROL}.",
        f"Embeddings · {tokens} tokens, USD {costo_usd(MODELO_EMBEDDINGS, tokens):.8f} estimados.",
        f"Dataset inválido · {len(invalidas)} consultas" + (f" ({', '.join(invalidas)})." if invalidas else "."),
        "", "Las métricas incluyen solo consultas con respuesta y etiqueta válida.", "",
        "| Modo | Tipo | Consultas | " + " | ".join(cortes) + " |",
        "| --- | --- | ---: | ---: | ---: | ---: | ---: |",
    ]
    for modo in MODOS_BUSQUEDA:
        validas = [r for r in resultados if r["modo"] == modo and not r["dataset_invalido"]
                   and r["tipo"] != "sin_respuesta"]
        for tipo, etiqueta in [(None, "Total"), *TIPOS.items()]:
            rangos = [r["primer_acierto"] for r in validas if tipo is None or r["tipo"] == tipo]
            valores = metricas(rangos)
            celdas = [f"{valores[c]:.4f}" if valores[c] is not None else "—" for c in cortes]
            lineas.append(f"| {modo} | {etiqueta} | {len(rangos)} | " + " | ".join(celdas) + " |")
    lineas += ["", "## Mejor puntaje para consultas sin respuesta", "",
               "| Consulta | Modo | Mejor puntaje |", "| --- | --- | ---: |"]
    for r in resultados:
        if r["tipo"] == "sin_respuesta":
            puntaje = r["mejor_puntaje"]
            valor = f"{puntaje:.6f}" if puntaje is not None else "—"
            lineas.append(f"| {r['id']} | {r['modo']} | {valor} |")
    return "\n".join(lineas) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--limite", type=int, help="Evalúa las primeras N consultas")
    args = parser.parse_args()
    if args.limite is not None and args.limite < 1:
        parser.error("--limite debe ser mayor que cero")

    with (DIRECTORIO / "consultas.jsonl").open(encoding="utf-8") as archivo:
        consultas = [json.loads(linea) for linea in archivo if linea.strip()][:args.limite]
    if not consultas:
        parser.error("El dataset está vacío")

    resultados, tokens = evaluar(consultas)
    fecha = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S.%fZ")
    detalle = DIRECTORIO / f"resultados_{fecha}.jsonl"
    with detalle.open("x", encoding="utf-8") as archivo:
        for resultado in resultados:
            archivo.write(json.dumps(resultado, ensure_ascii=False) + "\n")
    informe = DIRECTORIO / "resumen.md"
    informe.write_text(resumen(resultados, tokens, fecha), encoding="utf-8")
    print(f"Resultados de {len(consultas)} consultas en {detalle} y {informe}")


if __name__ == "__main__":
    main()
