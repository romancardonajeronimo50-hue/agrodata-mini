from __future__ import annotations

import sys
from pathlib import Path


ROOT_DIR = Path(__file__).resolve().parents[1]
SRC_DIR = ROOT_DIR / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from agrodata_core.config import Settings
from agrodata_core.data_loader import load_csv_dataset
from agrodata_core.reporting import export_report_bundle


DATA_FILE = ROOT_DIR / "data" / "agrodata_semanal.csv"


def test_export_report_bundle_generates_outputs(tmp_path: Path) -> None:
    frame = load_csv_dataset(DATA_FILE)
    settings = Settings(
        base_dir=ROOT_DIR,
        data_file=DATA_FILE,
        reports_dir=tmp_path,
        charts_dir=tmp_path / "charts",
        database_url=None,
        database_table="public.agrodata_semanal",
    )

    outputs = export_report_bundle(frame, settings, stem="prueba", source_label="CSV")

    assert outputs["txt"].exists()
    assert outputs["json"].exists()
    assert outputs["ranking_csv"].exists()
    assert outputs["alertas_csv"].exists()
    assert outputs["chart_png"].exists()
