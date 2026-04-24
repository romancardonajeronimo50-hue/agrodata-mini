from __future__ import annotations

import sys
from pathlib import Path


ROOT_DIR = Path(__file__).resolve().parents[1]
SRC_DIR = ROOT_DIR / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from agrodata_core.database import normalize_database_url, split_schema_table_name


def test_normalize_database_url_supports_postgres_alias() -> None:
    assert (
        normalize_database_url("postgres://user:pass@localhost:5432/agrodata")
        == "postgresql+psycopg://user:pass@localhost:5432/agrodata"
    )
    assert (
        normalize_database_url("postgresql://user:pass@localhost:5432/agrodata")
        == "postgresql+psycopg://user:pass@localhost:5432/agrodata"
    )


def test_split_schema_table_name_parses_schema() -> None:
    assert split_schema_table_name("public.agrodata_semanal") == (
        "public",
        "agrodata_semanal",
    )
    assert split_schema_table_name("agrodata_semanal") == (None, "agrodata_semanal")
