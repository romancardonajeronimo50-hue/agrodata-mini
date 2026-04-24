CREATE SCHEMA IF NOT EXISTS public;

CREATE TABLE IF NOT EXISTS public.agrodata_semanal (
    finca_id INTEGER NOT NULL,
    finca VARCHAR(120) NOT NULL,
    municipio VARCHAR(120) NOT NULL,
    semana INTEGER NOT NULL,
    fecha_inicio DATE NOT NULL,
    litros_leche INTEGER NOT NULL,
    kg_maiz INTEGER NOT NULL,
    kg_sorgo INTEGER NOT NULL,
    costo_alimento BIGINT NOT NULL,
    lluvia_mm NUMERIC(10, 2) NOT NULL,
    temperatura_promedio NUMERIC(10, 2) NOT NULL,
    animales_activos INTEGER NOT NULL,
    incidencia_sanitaria VARCHAR(120) NOT NULL,
    observacion TEXT NOT NULL,
    kg_forraje_total INTEGER NOT NULL,
    litros_por_animal NUMERIC(10, 2) NOT NULL,
    costo_por_litro NUMERIC(12, 2) NOT NULL,
    kg_forraje_por_litro NUMERIC(10, 4) NOT NULL,
    creado_en TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    actualizado_en TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (finca_id, semana)
);

CREATE INDEX IF NOT EXISTS ix_agrodata_semanal_fecha_inicio
    ON public.agrodata_semanal (fecha_inicio);

CREATE INDEX IF NOT EXISTS ix_agrodata_semanal_municipio
    ON public.agrodata_semanal (municipio);
