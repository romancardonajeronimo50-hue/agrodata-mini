from __future__ import annotations

from pathlib import Path

import pandas as pd


REQUIRED_COLUMNS = [
    "finca_id",
    "finca",
    "municipio",
    "semana",
    "fecha_inicio",
    "litros_leche",
    "kg_maiz",
    "kg_sorgo",
    "costo_alimento",
    "lluvia_mm",
    "temperatura_promedio",
    "animales_activos",
    "incidencia_sanitaria",
    "observacion",
]

INTEGER_COLUMNS = [
    "finca_id",
    "semana",
    "litros_leche",
    "kg_maiz",
    "kg_sorgo",
    "costo_alimento",
    "animales_activos",
]

FLOAT_COLUMNS = ["lluvia_mm", "temperatura_promedio"]
TEXT_COLUMNS = ["finca", "municipio", "incidencia_sanitaria", "observacion"]


def load_csv_dataset(csv_path: Path) -> pd.DataFrame:
    if not csv_path.exists():
        raise FileNotFoundError(f"No se encontro el archivo de datos: {csv_path}")

    frame = pd.read_csv(csv_path, encoding="utf-8")
    return normalize_dataset(frame)


def normalize_dataset(frame: pd.DataFrame) -> pd.DataFrame:
    missing_columns = sorted(set(REQUIRED_COLUMNS) - set(frame.columns))
    if missing_columns:
        faltantes = ", ".join(missing_columns)
        raise ValueError(f"El dataset no contiene las columnas requeridas: {faltantes}")

    dataset = frame[REQUIRED_COLUMNS].copy()

    for column in TEXT_COLUMNS:
        dataset[column] = dataset[column].astype("string").str.strip()

    dataset["fecha_inicio"] = pd.to_datetime(
        dataset["fecha_inicio"],
        format="%Y-%m-%d",
        errors="raise",
    )

    for column in INTEGER_COLUMNS:
        dataset[column] = pd.to_numeric(dataset[column], errors="raise").astype("int64")

    for column in FLOAT_COLUMNS:
        dataset[column] = pd.to_numeric(dataset[column], errors="raise").astype("float64")

    if dataset[INTEGER_COLUMNS + FLOAT_COLUMNS].lt(0).any().any():
        raise ValueError("Se detectaron valores negativos en las metricas numericas.")

    duplicated_keys = int(dataset.duplicated(subset=["finca_id", "semana"]).sum())
    if duplicated_keys:
        raise ValueError(
            "Se detectaron filas duplicadas para la llave compuesta "
            f"(finca_id, semana): {duplicated_keys}"
        )

    dataset["kg_forraje_total"] = dataset["kg_maiz"] + dataset["kg_sorgo"]
    dataset["litros_por_animal"] = (
        dataset["litros_leche"] / dataset["animales_activos"]
    ).round(2)
    dataset["costo_por_litro"] = (
        dataset["costo_alimento"] / dataset["litros_leche"]
    ).round(2)
    dataset["kg_forraje_por_litro"] = (
        dataset["kg_forraje_total"] / dataset["litros_leche"]
    ).round(4)

    return dataset.sort_values(["fecha_inicio", "finca_id"]).reset_index(drop=True)
