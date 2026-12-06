"""Agregados de consultas y consumo para administración."""
from app.db.conexion import conectar

# Hoy y los 13 días anteriores, según la zona horaria de PostgreSQL.
_PERIODO = "creado_en >= current_date - 13 and creado_en < current_date + 1"
_TAREAS = f"tipo in ('consulta', 'integracion') and {_PERIODO}"
_ADMITIDAS = f"{_TAREAS} and resultado->>'motivo_bloqueo' is null"
_CONSUMO = f"nodo <> 'reserva' and {_PERIODO}"


def _leer(usuario: dict, sql: str) -> list[dict]:
    if usuario.get("rol") != "admin":
        raise PermissionError("El panel requiere el rol de administración.")
    with conectar() as conexion:
        admin = conexion.execute(
            "select 1 from atciu.usuarios where id = %s and activo and rol = 'admin'",
            (usuario["id"],),
        ).fetchone()
        if not admin:
            raise PermissionError("El panel requiere el rol de administración.")
        return conexion.execute(sql).fetchall()


def uso_del_periodo(usuario: dict) -> dict:
    """Resume el consumo y devuelve los 14 días, incluso sin actividad."""
    filas = _leer(usuario, f"""
        with consultas as (
            select creado_en::date as dia, count(*) as consultas
            from atciu.tareas where {_ADMITIDAS} group by 1
        ), consumo as (
            select creado_en::date as dia, sum(costo_usd) as costo_usd,
                   sum(costo_usd) filter (where nodo <> 'ingesta') as costo_consultas_usd,
                   count(*) as llamadas
            from atciu.uso_llm where {_CONSUMO} group by 1
        )
        select current_date - dias.atras as dia,
               coalesce(consultas.consultas, 0) as consultas,
               coalesce(consumo.costo_usd, 0) as costo_usd,
               coalesce(consumo.costo_consultas_usd, 0) as costo_consultas_usd,
               coalesce(consumo.llamadas, 0) as llamadas
        from generate_series(13, 0, -1) as dias(atras)
        left join consultas on consultas.dia = current_date - dias.atras
        left join consumo on consumo.dia = current_date - dias.atras
        order by dia
    """)
    consultas = sum(fila["consultas"] for fila in filas)
    costo = sum(fila["costo_usd"] for fila in filas)
    costo_consultas = sum(fila["costo_consultas_usd"] for fila in filas)
    return {
        "dias": [{"dia": fila["dia"], "consultas": fila["consultas"],
                  "costo_usd": float(fila["costo_usd"])} for fila in filas],
        "consultas": consultas,
        "llamadas": sum(fila["llamadas"] for fila in filas),
        "costo_usd": float(costo),
        "costo_promedio_usd": float(costo_consultas / consultas) if consultas else None,
    }


def latencia_consultas(usuario: dict) -> list[dict]:
    return _leer(usuario, f"""
        select tipo, coalesce(resultado->'clasificacion'->>'intencion', 'sin clasificar') as intencion,
               count(*) as muestras,
               percentile_cont(0.50) within group (order by
                   (resultado->>'duracion_total_ms')::double precision) as p50_ms,
               percentile_cont(0.95) within group (order by
                   (resultado->>'duracion_total_ms')::double precision) as p95_ms
        from atciu.tareas
        where {_ADMITIDAS} and jsonb_typeof(resultado->'duracion_total_ms') = 'number'
        group by 1, 2 order by 1, 2
    """)


def metricas_nodos(usuario: dict) -> list[dict]:
    return _leer(usuario, f"""
        with latencia as (
            select paso->>0 as nodo, avg((paso->>1)::double precision) as promedio_ms
            from atciu.tareas
            cross join lateral jsonb_array_elements(
                case when jsonb_typeof(resultado->'pasos') = 'array' then resultado->'pasos'
                     else '[]'::jsonb end
            ) as pasos(paso)
            where {_ADMITIDAS} and jsonb_typeof(paso->1) = 'number'
            group by 1
        ), llamadas as (
            select nodo, avg(duracion_ms)::double precision as promedio_llamada_ms,
                   avg(tokens_in)::double precision as promedio_tokens_in,
                   avg(tokens_out)::double precision as promedio_tokens_out
            from atciu.uso_llm where {_CONSUMO} group by 1
        )
        select nodo, promedio_ms, promedio_llamada_ms, promedio_tokens_in, promedio_tokens_out
        from latencia full join llamadas using (nodo) order by nodo
    """)


def bloqueos_guard(usuario: dict) -> dict[str, int]:
    filas = _leer(usuario, f"""
        select resultado->>'motivo_bloqueo' as motivo, count(*) as total
        from atciu.tareas
        where {_TAREAS} and resultado->>'motivo_bloqueo' in ('inyeccion', 'rate_limit', 'presupuesto')
        group by 1
    """)
    conteos = {fila["motivo"]: fila["total"] for fila in filas}
    return {motivo: conteos.get(motivo, 0) for motivo in ("inyeccion", "rate_limit", "presupuesto")}
