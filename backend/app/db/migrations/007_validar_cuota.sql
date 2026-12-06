create or replace function atciu.validar_cuota(
    p_usuario_id bigint,
    p_request_id text,
    p_por_minuto numeric,
    p_presupuesto double precision
)
returns table (permitido boolean, motivo text)
language plpgsql
volatile
security invoker
set search_path = pg_catalog
as $$
declare
    ultimo_minuto bigint;
    costo_hoy double precision;
begin
    -- El bloqueo queda fuera de la subtransacción y dura hasta el fin de la transacción.
    perform pg_advisory_xact_lock(p_usuario_id);
    motivo := '';
    begin
        insert into atciu.uso_llm (
            request_id, usuario_id, nodo, modelo, tokens_in, tokens_out, costo_usd, duracion_ms
        ) values (p_request_id, p_usuario_id, 'reserva', 'ninguno', 0, 0, 0, 0);

        select count(distinct request_id) filter (where creado_en > now() - interval '1 minute'),
               coalesce(sum(costo_usd) filter (where creado_en > date_trunc('day', now())), 0)::double precision
        into ultimo_minuto, costo_hoy
        from atciu.uso_llm
        where usuario_id = p_usuario_id;

        if ultimo_minuto > p_por_minuto then
            motivo := 'rate_limit';
        elsif costo_hoy <> 'NaN'::double precision and p_presupuesto <> 'NaN'::double precision
              and costo_hoy >= p_presupuesto then
            motivo := 'presupuesto';
        end if;

        if motivo <> '' then
            raise exception using errcode = 'PQC01', message = 'Cuota rechazada';
        end if;
    exception
        when sqlstate 'PQC01' then
            -- La excepción revierte la reserva y conserva el motivo.
            null;
    end;
    permitido := motivo = '';
    return next;
end;
$$;
