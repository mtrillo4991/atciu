-- Aplicar manualmente como propietario del esquema después de configurar atciu_app (006).
grant select (nodo, tokens_in, tokens_out, duracion_ms) on atciu.uso_llm to atciu_app;
