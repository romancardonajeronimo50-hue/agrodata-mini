from __future__ import annotations

import pandas as pd
from sqlalchemy import (
    BigInteger,
    Column,
    Date,
    DateTime,
    Integer,
    MetaData,
    Numeric,
    String,
    Table,
    Text,
    create_engine,
    func,
    inspect,
    select,
)
from sqlalchemy.dialects.postgresql import insert as postgresql_insert
from sqlalchemy.engine import Engine
from sqlalchemy.schema import CreateSchema

from .data_loader import normalize_dataset


def normalize_database_url(url: str) -> str:
    if url.startswith("postgres://"):
        return url.replace("postgres://", "postgresql+psycopg://", 1)
    if url.startswith("postgresql://") and "+psycopg" not in url:
        return url.replace("postgresql://", "postgresql+psycopg://", 1)
    return url


def split_schema_table_name(name: str) -> tuple[str | None, str]:
    if "." not in name:
        return None, name
    schema, table_name = name.split(".", 1)
    return schema, table_name


def create_postgres_engine(database_url: str) -> Engine:
    normalized_url = normalize_database_url(database_url)
    return create_engine(normalized_url, pool_pre_ping=True, future=True)


def table_exists(engine: Engine, table_name: str) -> bool:
    schema, pure_table_name = split_schema_table_name(table_name)
    inspector = inspect(engine)
    return inspector.has_table(pure_table_name, schema=schema)


def sync_dataframe_to_postgres(
    frame: pd.DataFrame,
    database_url: str,
    table_name: str,
) -> dict[str, object]:
    engine = create_postgres_engine(database_url)
    schema_name, pure_table_name = split_schema_table_name(table_name)
    table = define_table(pure_table_name, schema_name)

    with engine.begin() as connection:
        if schema_name:
            connection.execute(CreateSchema(schema_name, if_not_exists=True))
        table.metadata.create_all(connection)
        statement = postgresql_insert(table).values(prepare_records(frame))
        update_columns = {
            column.name: statement.excluded[column.name]
            for column in table.columns
            if column.name not in {"finca_id", "semana", "creado_en", "actualizado_en"}
        }
        update_columns["actualizado_en"] = func.now()
        upsert = statement.on_conflict_do_update(
            index_elements=[table.c.finca_id, table.c.semana],
            set_=update_columns,
        )
        result = connection.execute(upsert)

    return {
        "tabla": table_name,
        "filas_procesadas": int(len(frame)),
        "filas_afectadas": int(result.rowcount or 0),
    }


def read_dataset_from_postgres(database_url: str, table_name: str) -> pd.DataFrame:
    engine = create_postgres_engine(database_url)
    schema_name, pure_table_name = split_schema_table_name(table_name)
    table = define_table(pure_table_name, schema_name)

    if not table_exists(engine, table_name):
        raise ValueError(
            "La tabla solicitada no existe en PostgreSQL. Ejecuta primero el comando "
            "'sync-db' para cargar el dataset."
        )

    with engine.connect() as connection:
        query = select(table).order_by(table.c.fecha_inicio, table.c.finca_id)
        frame = pd.read_sql(query, connection)

    return normalize_dataset(frame)


def define_table(table_name: str, schema_name: str | None = None) -> Table:
    metadata = MetaData(schema=schema_name)
    return Table(
        table_name,
        metadata,
        Column("finca_id", Integer, primary_key=True),
        Column("finca", String(120), nullable=False),
        Column("municipio", String(120), nullable=False),
        Column("semana", Integer, primary_key=True),
        Column("fecha_inicio", Date, nullable=False),
        Column("litros_leche", Integer, nullable=False),
        Column("kg_maiz", Integer, nullable=False),
        Column("kg_sorgo", Integer, nullable=False),
        Column("costo_alimento", BigInteger, nullable=False),
        Column("lluvia_mm", Numeric(10, 2), nullable=False),
        Column("temperatura_promedio", Numeric(10, 2), nullable=False),
        Column("animales_activos", Integer, nullable=False),
        Column("incidencia_sanitaria", String(120), nullable=False),
        Column("observacion", Text, nullable=False),
        Column("kg_forraje_total", Integer, nullable=False),
        Column("litros_por_animal", Numeric(10, 2), nullable=False),
        Column("costo_por_litro", Numeric(12, 2), nullable=False),
        Column("kg_forraje_por_litro", Numeric(10, 4), nullable=False),
        Column("creado_en", DateTime(timezone=True), server_default=func.now(), nullable=False),
        Column(
            "actualizado_en",
            DateTime(timezone=True),
            server_default=func.now(),
            nullable=False,
        ),
    )


def prepare_records(frame: pd.DataFrame) -> list[dict[str, object]]:
    records: list[dict[str, object]] = []
    for row in frame.to_dict(orient="records"):
        normalized = dict(row)
        normalized["fecha_inicio"] = pd.Timestamp(normalized["fecha_inicio"]).date()
        records.append(normalized)
    return records
