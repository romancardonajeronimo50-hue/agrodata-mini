from __future__ import annotations

import sys
from pathlib import Path


ROOT_DIR = Path(__file__).resolve().parents[1]
SRC_DIR = ROOT_DIR / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from agrodata_core.analytics import generar_alertas, resumen_general, resumen_por_finca
from agrodata_core.data_loader import load_csv_dataset


DATA_FILE = ROOT_DIR / "data" / "agrodata_semanal.csv"


def test_general_summary_matches_expected_totals() -> None:
    frame = load_csv_dataset(DATA_FILE)
    summary = resumen_general(frame)

    assert summary["registros"] == 416
    assert summary["total_leche"] == 736_813
    assert summary["total_costo"] == 434_387_973
    assert summary["mejor_finca"] == "Buenavista"
    assert summary["periodo_inicio"].isoformat() == "2025-01-06"
    assert summary["periodo_fin"].isoformat() == "2025-12-29"


def test_ranking_is_sorted_by_total_milk() -> None:
    frame = load_csv_dataset(DATA_FILE)
    ranking = resumen_por_finca(frame)

    assert ranking.iloc[0]["finca"] == "Buenavista"
    assert int(ranking.iloc[0]["total_leche"]) == 124_619
    assert ranking["total_leche"].is_monotonic_decreasing


def test_alerts_are_generated_with_required_columns() -> None:
    frame = load_csv_dataset(DATA_FILE)
    alerts = generar_alertas(frame)

    assert not alerts.empty
    assert {
        "severidad",
        "tipo_alerta",
        "finca",
        "semana",
        "mensaje",
    }.issubset(alerts.columns)
