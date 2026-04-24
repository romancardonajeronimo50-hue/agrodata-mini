from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
import os
from pathlib import Path


DEFAULT_BASE_DIR = Path(__file__).resolve().parents[2]


@dataclass(frozen=True, slots=True)
class Settings:
    base_dir: Path
    data_file: Path
    reports_dir: Path
    charts_dir: Path
    database_url: str | None
    database_table: str

    def ensure_output_dirs(self) -> None:
        self.reports_dir.mkdir(parents=True, exist_ok=True)
        self.charts_dir.mkdir(parents=True, exist_ok=True)


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    base_dir = Path(os.getenv("AGRODATA_BASE_DIR", DEFAULT_BASE_DIR)).expanduser().resolve()
    data_file = Path(
        os.getenv("AGRODATA_DATA_FILE", base_dir / "data" / "agrodata_semanal.csv")
    ).expanduser().resolve()
    reports_dir = Path(
        os.getenv("AGRODATA_REPORTS_DIR", base_dir / "reports")
    ).expanduser().resolve()
    charts_dir = Path(
        os.getenv("AGRODATA_CHARTS_DIR", reports_dir / "charts")
    ).expanduser().resolve()
    database_url = os.getenv("AGRODATA_DATABASE_URL")
    database_table = os.getenv("AGRODATA_DB_TABLE", "public.agrodata_semanal")

    settings = Settings(
        base_dir=base_dir,
        data_file=data_file,
        reports_dir=reports_dir,
        charts_dir=charts_dir,
        database_url=database_url,
        database_table=database_table,
    )
    settings.ensure_output_dirs()
    return settings
