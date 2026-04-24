from __future__ import annotations

from dataclasses import dataclass
from datetime import date

import pandas as pd


@dataclass(frozen=True, slots=True)
class AlertThresholds:
    min_litros_por_animal: float = 50.0
    max_lluvia_mm: float = 135.0
    max_costo_por_litro: float = 700.0


def clasificar_produccion(promedio_leche: float) -> str:
    if promedio_leche >= 1800:
        return "Alta"
    if promedio_leche >= 1400:
        return "Media"
    return "Baja"


def resumen_general(frame: pd.DataFrame) -> dict[str, object]:
    ranking = resumen_por_finca(frame)
    municipios = resumen_por_municipio(frame)
    mejor_semana = frame.loc[frame["litros_leche"].idxmax()]

    return {
        "registros": int(len(frame)),
        "fincas": int(frame["finca_id"].nunique()),
        "municipios": int(frame["municipio"].nunique()),
        "periodo_inicio": _as_date(frame["fecha_inicio"].min()),
        "periodo_fin": _as_date(frame["fecha_inicio"].max()),
        "total_leche": int(frame["litros_leche"].sum()),
        "total_maiz": int(frame["kg_maiz"].sum()),
        "total_sorgo": int(frame["kg_sorgo"].sum()),
        "total_costo": int(frame["costo_alimento"].sum()),
        "promedio_lluvia": round(float(frame["lluvia_mm"].mean()), 2),
        "promedio_temperatura": round(float(frame["temperatura_promedio"].mean()), 2),
        "promedio_leche": round(float(frame["litros_leche"].mean()), 2),
        "promedio_litros_por_animal": round(float(frame["litros_por_animal"].mean()), 2),
        "promedio_costo_por_litro": round(float(frame["costo_por_litro"].mean()), 2),
        "clasificacion_global": clasificar_produccion(float(frame["litros_leche"].mean())),
        "mejor_finca": str(ranking.iloc[0]["finca"]),
        "municipio_lider": str(municipios.iloc[0]["municipio"]),
        "mejor_semana": {
            "finca": str(mejor_semana["finca"]),
            "semana": int(mejor_semana["semana"]),
            "fecha_inicio": _as_date(mejor_semana["fecha_inicio"]),
            "litros_leche": int(mejor_semana["litros_leche"]),
        },
    }


def resumen_por_finca(frame: pd.DataFrame) -> pd.DataFrame:
    grouped = (
        frame.groupby(["finca_id", "finca", "municipio"], as_index=False)
        .agg(
            semanas=("semana", "count"),
            total_leche=("litros_leche", "sum"),
            promedio_leche=("litros_leche", "mean"),
            mejor_semana_leche=("litros_leche", "max"),
            total_costo=("costo_alimento", "sum"),
            lluvia_promedio=("lluvia_mm", "mean"),
            temperatura_promedio=("temperatura_promedio", "mean"),
            animales_promedio=("animales_activos", "mean"),
            litros_por_animal=("litros_por_animal", "mean"),
            costo_por_litro=("costo_por_litro", "mean"),
        )
        .sort_values(["total_leche", "promedio_leche"], ascending=False)
        .reset_index(drop=True)
    )

    grouped["promedio_leche"] = grouped["promedio_leche"].round(2)
    grouped["lluvia_promedio"] = grouped["lluvia_promedio"].round(2)
    grouped["temperatura_promedio"] = grouped["temperatura_promedio"].round(2)
    grouped["animales_promedio"] = grouped["animales_promedio"].round(2)
    grouped["litros_por_animal"] = grouped["litros_por_animal"].round(2)
    grouped["costo_por_litro"] = grouped["costo_por_litro"].round(2)
    grouped["clasificacion"] = grouped["promedio_leche"].map(clasificar_produccion)
    return grouped


def resumen_por_municipio(frame: pd.DataFrame) -> pd.DataFrame:
    grouped = (
        frame.groupby("municipio", as_index=False)
        .agg(
            fincas=("finca_id", "nunique"),
            total_leche=("litros_leche", "sum"),
            promedio_leche=("litros_leche", "mean"),
            lluvia_promedio=("lluvia_mm", "mean"),
            costo_por_litro=("costo_por_litro", "mean"),
        )
        .sort_values(["total_leche", "promedio_leche"], ascending=False)
        .reset_index(drop=True)
    )
    grouped["promedio_leche"] = grouped["promedio_leche"].round(2)
    grouped["lluvia_promedio"] = grouped["lluvia_promedio"].round(2)
    grouped["costo_por_litro"] = grouped["costo_por_litro"].round(2)
    return grouped


def top_semanas(frame: pd.DataFrame, limit: int = 10) -> pd.DataFrame:
    top = frame.nlargest(limit, "litros_leche")[
        [
            "semana",
            "fecha_inicio",
            "finca",
            "municipio",
            "litros_leche",
            "litros_por_animal",
            "costo_por_litro",
            "incidencia_sanitaria",
        ]
    ].copy()
    top["litros_por_animal"] = top["litros_por_animal"].round(2)
    top["costo_por_litro"] = top["costo_por_litro"].round(2)
    return top.reset_index(drop=True)


def filtrar_finca(frame: pd.DataFrame, nombre_finca: str) -> pd.DataFrame:
    consulta = nombre_finca.strip()
    if not consulta:
        return frame.iloc[0:0].copy()

    exact = frame[frame["finca"].str.casefold() == consulta.casefold()]
    if not exact.empty:
        return exact.copy()

    partial = frame[frame["finca"].str.contains(consulta, case=False, na=False)]
    return partial.copy()


def generar_alertas(
    frame: pd.DataFrame,
    thresholds: AlertThresholds | None = None,
) -> pd.DataFrame:
    limits = thresholds or AlertThresholds()
    alert_frames: list[pd.DataFrame] = []

    baja_productividad = frame[frame["litros_por_animal"] < limits.min_litros_por_animal].copy()
    if not baja_productividad.empty:
        baja_productividad["severidad"] = "alta"
        baja_productividad["tipo_alerta"] = "baja_productividad"
        baja_productividad["mensaje"] = baja_productividad.apply(
            lambda row: (
                f"{row['finca']} - semana {int(row['semana'])}: "
                f"{row['litros_por_animal']:.2f} litros/animal, por debajo del umbral "
                f"de {limits.min_litros_por_animal:.0f}."
            ),
            axis=1,
        )
        alert_frames.append(_seleccionar_alert_columns(baja_productividad))

    lluvia_alta = frame[frame["lluvia_mm"] > limits.max_lluvia_mm].copy()
    if not lluvia_alta.empty:
        lluvia_alta["severidad"] = "media"
        lluvia_alta["tipo_alerta"] = "lluvia_alta"
        lluvia_alta["mensaje"] = lluvia_alta.apply(
            lambda row: (
                f"{row['finca']} - semana {int(row['semana'])}: lluvia de "
                f"{row['lluvia_mm']:.1f} mm, revisar drenajes, pasturas y humedad."
            ),
            axis=1,
        )
        alert_frames.append(_seleccionar_alert_columns(lluvia_alta))

    costo_alto = frame[frame["costo_por_litro"] > limits.max_costo_por_litro].copy()
    if not costo_alto.empty:
        costo_alto["severidad"] = "media"
        costo_alto["tipo_alerta"] = "costo_alto"
        costo_alto["mensaje"] = costo_alto.apply(
            lambda row: (
                f"{row['finca']} - semana {int(row['semana'])}: costo de "
                f"{row['costo_por_litro']:.2f} por litro, revisar eficiencia alimentaria."
            ),
            axis=1,
        )
        alert_frames.append(_seleccionar_alert_columns(costo_alto))

    observacion_sanitaria = frame[
        frame["incidencia_sanitaria"].str.casefold() == "observacion"
    ].copy()
    if not observacion_sanitaria.empty:
        observacion_sanitaria["severidad"] = "alta"
        observacion_sanitaria["tipo_alerta"] = "seguimiento_sanitario"
        observacion_sanitaria["mensaje"] = observacion_sanitaria.apply(
            lambda row: (
                f"{row['finca']} - semana {int(row['semana'])}: incidencia sanitaria en "
                "observacion, priorizar revision veterinaria."
            ),
            axis=1,
        )
        alert_frames.append(_seleccionar_alert_columns(observacion_sanitaria))

    if not alert_frames:
        return pd.DataFrame(
            columns=[
                "severidad",
                "tipo_alerta",
                "finca",
                "municipio",
                "semana",
                "fecha_inicio",
                "litros_leche",
                "litros_por_animal",
                "costo_por_litro",
                "lluvia_mm",
                "mensaje",
            ]
        )

    severity_rank = {"alta": 0, "media": 1, "baja": 2}
    alerts = pd.concat(alert_frames, ignore_index=True)
    alerts["severity_rank"] = alerts["severidad"].map(severity_rank).fillna(9)
    alerts = alerts.sort_values(
        ["severity_rank", "fecha_inicio", "finca", "tipo_alerta"],
        ascending=[True, False, True, True],
    ).drop(columns="severity_rank")
    return alerts.reset_index(drop=True)


def perfil_finca(frame: pd.DataFrame, nombre_finca: str) -> dict[str, object]:
    farm_data = filtrar_finca(frame, nombre_finca)
    if farm_data.empty:
        raise ValueError(f"No se encontraron registros para la finca '{nombre_finca}'.")

    summary = resumen_general(farm_data)
    recent = farm_data.sort_values("fecha_inicio", ascending=False).head(5).copy()
    recent["costo_por_litro"] = recent["costo_por_litro"].round(2)

    return {
        "resumen": summary,
        "semanas_recientes": recent.reset_index(drop=True),
    }


def reporte_calidad(frame: pd.DataFrame) -> dict[str, object]:
    nulls = {
        column: int(frame[column].isna().sum())
        for column in frame.columns
        if int(frame[column].isna().sum()) > 0
    }
    return {
        "duplicados_clave": int(frame.duplicated(subset=["finca_id", "semana"]).sum()),
        "valores_faltantes": nulls,
        "registros_baja_productividad": int((frame["litros_por_animal"] < 50).sum()),
        "registros_lluvia_alta": int((frame["lluvia_mm"] > 135).sum()),
        "registros_costo_alto": int((frame["costo_por_litro"] > 700).sum()),
    }


def _seleccionar_alert_columns(frame: pd.DataFrame) -> pd.DataFrame:
    columns = [
        "severidad",
        "tipo_alerta",
        "finca",
        "municipio",
        "semana",
        "fecha_inicio",
        "litros_leche",
        "litros_por_animal",
        "costo_por_litro",
        "lluvia_mm",
        "mensaje",
    ]
    return frame[columns].copy()


def _as_date(value: pd.Timestamp) -> date:
    return pd.Timestamp(value).date()
