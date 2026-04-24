from __future__ import annotations

from datetime import date, datetime
import json
from pathlib import Path

import matplotlib
import pandas as pd

from .analytics import (
    generar_alertas,
    reporte_calidad,
    resumen_general,
    resumen_por_finca,
    resumen_por_municipio,
    top_semanas,
)
from .config import Settings


matplotlib.use("Agg")
from matplotlib import pyplot as plt


def formatear_moneda(valor: float) -> str:
    return f"${valor:,.0f}".replace(",", ".")


def export_report_bundle(
    frame: pd.DataFrame,
    settings: Settings,
    stem: str = "reporte_agrodata",
    source_label: str = "CSV",
) -> dict[str, Path]:
    settings.ensure_output_dirs()
    txt_path = settings.reports_dir / f"{stem}.txt"
    json_path = settings.reports_dir / f"{stem}.json"
    ranking_path = settings.reports_dir / "ranking_fincas.csv"
    alerts_path = settings.reports_dir / "alertas_operativas.csv"
    chart_path = settings.charts_dir / "leche_por_finca.png"

    payload = build_report_payload(frame, source_label=source_label)
    txt_path.write_text(build_text_report(payload), encoding="utf-8")
    json_path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2, default=_json_default),
        encoding="utf-8",
    )
    resumen_por_finca(frame).to_csv(ranking_path, index=False, encoding="utf-8")
    generar_alertas(frame).to_csv(alerts_path, index=False, encoding="utf-8")
    export_milk_chart(frame, chart_path)

    return {
        "txt": txt_path,
        "json": json_path,
        "ranking_csv": ranking_path,
        "alertas_csv": alerts_path,
        "chart_png": chart_path,
    }


def build_report_payload(frame: pd.DataFrame, source_label: str) -> dict[str, object]:
    general = resumen_general(frame)
    ranking = resumen_por_finca(frame).head(5).to_dict(orient="records")
    municipios = resumen_por_municipio(frame).head(5).to_dict(orient="records")
    mejores_semanas = top_semanas(frame, limit=5).to_dict(orient="records")
    alertas = generar_alertas(frame).head(20).to_dict(orient="records")
    calidad = reporte_calidad(frame)

    return {
        "metadata": {
            "fuente": source_label,
            "generado_en": datetime.now().isoformat(timespec="seconds"),
        },
        "resumen_general": general,
        "top_fincas": ranking,
        "top_municipios": municipios,
        "top_semanas": mejores_semanas,
        "alertas": alertas,
        "calidad_datos": calidad,
    }


def build_text_report(payload: dict[str, object]) -> str:
    general = payload["resumen_general"]
    mejores_fincas = payload["top_fincas"]
    mejores_semanas = payload["top_semanas"]
    alertas = payload["alertas"]
    calidad = payload["calidad_datos"]
    metadata = payload["metadata"]

    lines = [
        "AGRODATA MINI - REPORTE EJECUTIVO",
        "=" * 60,
        f"Fuente analitica: {metadata['fuente']}",
        f"Generado en: {metadata['generado_en']}",
        "",
        "RESUMEN GENERAL",
        "-" * 60,
        f"Periodo: {general['periodo_inicio']} a {general['periodo_fin']}",
        f"Registros analizados: {general['registros']}",
        f"Fincas cubiertas: {general['fincas']}",
        f"Municipios cubiertos: {general['municipios']}",
        f"Total leche: {general['total_leche']} litros",
        f"Total maiz: {general['total_maiz']} kg",
        f"Total sorgo: {general['total_sorgo']} kg",
        f"Costo total de alimento: {formatear_moneda(general['total_costo'])}",
        f"Promedio lluvia: {general['promedio_lluvia']:.2f} mm",
        f"Promedio temperatura: {general['promedio_temperatura']:.2f} C",
        f"Productividad media: {general['promedio_litros_por_animal']:.2f} L/animal",
        f"Costo medio por litro: {general['promedio_costo_por_litro']:.2f}",
        f"Clasificacion global: {general['clasificacion_global']}",
        f"Mejor finca: {general['mejor_finca']}",
        "",
        "TOP FINCAS",
        "-" * 60,
    ]

    for position, farm in enumerate(mejores_fincas, start=1):
        lines.append(
            f"{position}. {farm['finca']} ({farm['municipio']}) | "
            f"Leche: {farm['total_leche']} L | "
            f"Promedio semanal: {farm['promedio_leche']:.2f} | "
            f"Costo/L: {farm['costo_por_litro']:.2f} | "
            f"Clasificacion: {farm['clasificacion']}"
        )

    lines.extend(["", "MEJORES SEMANAS", "-" * 60])
    for week in mejores_semanas:
        lines.append(
            f"Semana {week['semana']} | {week['fecha_inicio']} | {week['finca']} | "
            f"{week['litros_leche']} L | {week['litros_por_animal']:.2f} L/animal"
        )

    lines.extend(["", "ALERTAS RELEVANTES", "-" * 60])
    if alertas:
        for alert in alertas:
            lines.append(f"[{alert['severidad'].upper()}] {alert['mensaje']}")
    else:
        lines.append("No se detectaron alertas relevantes.")

    lines.extend(
        [
            "",
            "CALIDAD DE DATOS",
            "-" * 60,
            f"Duplicados por llave (finca_id, semana): {calidad['duplicados_clave']}",
            f"Registros con baja productividad: {calidad['registros_baja_productividad']}",
            f"Registros con lluvia alta: {calidad['registros_lluvia_alta']}",
            f"Registros con costo alto: {calidad['registros_costo_alto']}",
            f"Valores faltantes: {calidad['valores_faltantes'] or 'ninguno'}",
        ]
    )

    return "\n".join(lines)


def export_milk_chart(frame: pd.DataFrame, output_path: Path) -> Path:
    ranking = resumen_por_finca(frame).sort_values("total_leche", ascending=True)
    fig, ax = plt.subplots(figsize=(11, 6))
    bars = ax.barh(ranking["finca"], ranking["total_leche"], color="#2E7D32")
    ax.set_title("Produccion total de leche por finca")
    ax.set_xlabel("Litros de leche")
    ax.set_ylabel("Finca")

    for bar in bars:
        width = bar.get_width()
        ax.text(
            width + 500,
            bar.get_y() + bar.get_height() / 2,
            f"{int(width):,}".replace(",", "."),
            va="center",
            fontsize=9,
        )

    fig.tight_layout()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output_path, dpi=180, bbox_inches="tight")
    plt.close(fig)
    return output_path


def _json_default(value: object) -> object:
    if isinstance(value, (datetime, date, pd.Timestamp)):
        return value.isoformat()
    if pd.isna(value):
        return None
    if hasattr(value, "item"):
        return value.item()
    raise TypeError(f"Valor no serializable: {type(value)!r}")
