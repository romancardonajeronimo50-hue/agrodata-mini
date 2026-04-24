from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any

import pandas as pd

from .analytics import (
    generar_alertas,
    perfil_finca,
    resumen_general,
    resumen_por_finca,
    resumen_por_municipio,
    top_semanas,
)
from .config import Settings, get_settings
from .data_loader import load_csv_dataset
from .database import (
    create_postgres_engine,
    read_dataset_from_postgres,
    sync_dataframe_to_postgres,
    table_exists,
)
from .reporting import export_milk_chart, export_report_bundle, formatear_moneda


def main(argv: list[str] | None = None) -> int:
    settings = get_settings()
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        if args.command in (None, "menu"):
            return run_menu(settings)

        if args.command == "sync-db":
            frame = load_csv_dataset(settings.data_file)
            result = sync_to_postgres(
                frame,
                settings=settings,
                database_url=args.database_url,
                table_name=args.table,
            )
            print(
                f"Sincronizacion completada en {result['tabla']} | "
                f"filas procesadas: {result['filas_procesadas']} | "
                f"filas afectadas: {result['filas_afectadas']}"
            )
            return 0

        frame, source_label, note = resolve_dataset(settings, args.source)
        if note:
            print(note)

        if args.command == "resumen":
            print_summary(resumen_general(frame), source_label)
            return 0

        if args.command == "ranking":
            ranking = resumen_por_finca(frame).head(args.limit)
            print(f"\nRANKING DE FINCAS ({source_label})")
            print("-" * 90)
            print(format_table(ranking, money_columns=["total_costo"]))
            return 0

        if args.command == "municipios":
            municipalities = resumen_por_municipio(frame).head(args.limit)
            print(f"\nRANKING DE MUNICIPIOS ({source_label})")
            print("-" * 90)
            print(format_table(municipalities))
            return 0

        if args.command == "finca":
            profile = perfil_finca(frame, args.nombre)
            print_summary(profile["resumen"], source_label)
            print("\nSEMANAS RECIENTES")
            print("-" * 90)
            print(format_table(profile["semanas_recientes"]))
            return 0

        if args.command == "top-semanas":
            weeks = top_semanas(frame, limit=args.limit)
            print(f"\nTOP DE SEMANAS ({source_label})")
            print("-" * 90)
            print(format_table(weeks))
            return 0

        if args.command == "alertas":
            alerts = generar_alertas(frame).head(args.limit)
            print(f"\nALERTAS OPERATIVAS ({source_label})")
            print("-" * 90)
            if alerts.empty:
                print("No se detectaron alertas.")
            else:
                print(format_table(alerts))
            return 0

        if args.command == "reporte":
            outputs = export_report_bundle(
                frame,
                settings,
                stem=args.nombre,
                source_label=source_label,
            )
            print("Archivos generados:")
            for label, path in outputs.items():
                print(f"- {label}: {path}")
            return 0

        if args.command == "grafico":
            output = (
                Path(args.output)
                if args.output
                else settings.charts_dir / "leche_por_finca.png"
            )
            chart_path = export_milk_chart(frame, output)
            print(f"Grafico generado en: {chart_path}")
            return 0

        parser.error("Comando no reconocido.")
        return 2
    except ValueError as exc:
        print(f"Error: {exc}")
        return 1


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="agrodata-mini",
        description="Analitica rural con Pandas y soporte opcional para PostgreSQL.",
    )
    parser.add_argument(
        "--source",
        choices=["auto", "csv", "db"],
        default="auto",
        help="Fuente de datos a utilizar para el analisis.",
    )

    subparsers = parser.add_subparsers(dest="command")
    subparsers.add_parser("menu", help="Abre el menu interactivo.")
    subparsers.add_parser("resumen", help="Muestra el resumen ejecutivo del dataset.")

    ranking_parser = subparsers.add_parser("ranking", help="Muestra el ranking de fincas.")
    ranking_parser.add_argument("--limit", type=positive_int, default=8)

    municipios_parser = subparsers.add_parser(
        "municipios",
        help="Muestra el ranking de municipios por produccion.",
    )
    municipios_parser.add_argument("--limit", type=positive_int, default=8)

    farm_parser = subparsers.add_parser("finca", help="Consulta el detalle de una finca.")
    farm_parser.add_argument("nombre")

    weeks_parser = subparsers.add_parser("top-semanas", help="Lista las mejores semanas.")
    weeks_parser.add_argument("--limit", type=positive_int, default=10)

    alerts_parser = subparsers.add_parser("alertas", help="Lista alertas operativas.")
    alerts_parser.add_argument("--limit", type=positive_int, default=25)

    report_parser = subparsers.add_parser(
        "reporte",
        help="Exporta el paquete profesional de reportes.",
    )
    report_parser.add_argument("--nombre", default="reporte_agrodata")

    chart_parser = subparsers.add_parser("grafico", help="Genera un grafico PNG.")
    chart_parser.add_argument("--output", default=None)

    sync_parser = subparsers.add_parser(
        "sync-db",
        help="Sincroniza el CSV validado hacia PostgreSQL.",
    )
    sync_parser.add_argument("--database-url", default=None)
    sync_parser.add_argument("--table", default=None)
    return parser


def run_menu(settings: Settings) -> int:
    frame, source_label, note = resolve_dataset(settings, "auto")
    if note:
        print(note)

    while True:
        print("\nAGRODATA MINI - CENTRO ANALITICO")
        print(f"Fuente activa: {source_label}")
        print("1. Ver resumen ejecutivo")
        print("2. Ver ranking de fincas")
        print("3. Ver ranking de municipios")
        print("4. Buscar una finca")
        print("5. Ver top de semanas")
        print("6. Ver alertas operativas")
        print("7. Exportar paquete profesional de reportes")
        print("8. Generar grafico PNG")
        print("9. Sincronizar CSV a PostgreSQL")
        print("10. Salir")

        option = input("Seleccione una opcion: ").strip()

        if option == "1":
            print_summary(resumen_general(frame), source_label)
        elif option == "2":
            print("\nRANKING DE FINCAS")
            print("-" * 90)
            print(format_table(resumen_por_finca(frame), money_columns=["total_costo"]))
        elif option == "3":
            print("\nRANKING DE MUNICIPIOS")
            print("-" * 90)
            print(format_table(resumen_por_municipio(frame)))
        elif option == "4":
            nombre = input("Ingrese el nombre de la finca: ").strip()
            try:
                profile = perfil_finca(frame, nombre)
            except ValueError as exc:
                print(exc)
                continue
            print_summary(profile["resumen"], source_label)
            print("\nSEMANAS RECIENTES")
            print("-" * 90)
            print(format_table(profile["semanas_recientes"]))
        elif option == "5":
            print("\nTOP DE SEMANAS")
            print("-" * 90)
            print(format_table(top_semanas(frame, limit=10)))
        elif option == "6":
            alerts = generar_alertas(frame).head(30)
            print("\nALERTAS OPERATIVAS")
            print("-" * 90)
            if alerts.empty:
                print("No se detectaron alertas.")
            else:
                print(format_table(alerts))
        elif option == "7":
            outputs = export_report_bundle(frame, settings, source_label=source_label)
            print("Archivos generados:")
            for label, path in outputs.items():
                print(f"- {label}: {path}")
        elif option == "8":
            path = export_milk_chart(frame, settings.charts_dir / "leche_por_finca.png")
            print(f"Grafico generado en: {path}")
        elif option == "9":
            try:
                result = sync_to_postgres(frame, settings)
            except ValueError as exc:
                print(exc)
                continue
            print(
                f"Sincronizacion completada en {result['tabla']} | "
                f"filas procesadas: {result['filas_procesadas']} | "
                f"filas afectadas: {result['filas_afectadas']}"
            )
        elif option == "10":
            print("Gracias por usar AgroData Mini.")
            return 0
        else:
            print("Opcion invalida. Intente nuevamente.")


def resolve_dataset(settings: Settings, source: str) -> tuple[pd.DataFrame, str, str | None]:
    if source == "csv":
        return load_csv_dataset(settings.data_file), "CSV", None

    if source == "db":
        if not settings.database_url:
            raise ValueError(
                "No hay conexion configurada. Define AGRODATA_DATABASE_URL para usar PostgreSQL."
            )
        return (
            read_dataset_from_postgres(settings.database_url, settings.database_table),
            "PostgreSQL",
            None,
        )

    if settings.database_url:
        engine = None
        try:
            engine = create_postgres_engine(settings.database_url)
            if table_exists(engine, settings.database_table):
                return (
                    read_dataset_from_postgres(settings.database_url, settings.database_table),
                    "PostgreSQL",
                    None,
                )
            fallback = (
                "La tabla configurada en PostgreSQL no existe todavia. "
                "Se usara el CSV local."
            )
            return load_csv_dataset(settings.data_file), "CSV", fallback
        except Exception as exc:  # pragma: no cover - via de respaldo
            fallback = (
                "No fue posible leer PostgreSQL en modo automatico "
                f"({exc.__class__.__name__}). Se usara el CSV local."
            )
            return load_csv_dataset(settings.data_file), "CSV", fallback
        finally:
            if engine is not None:
                engine.dispose()

    return load_csv_dataset(settings.data_file), "CSV", None


def sync_to_postgres(
    frame: pd.DataFrame,
    settings: Settings,
    database_url: str | None = None,
    table_name: str | None = None,
) -> dict[str, Any]:
    final_url = database_url or settings.database_url
    final_table = table_name or settings.database_table
    if not final_url:
        raise ValueError(
            "No hay conexion configurada para PostgreSQL. "
            "Define AGRODATA_DATABASE_URL o pasa --database-url."
        )
    return sync_dataframe_to_postgres(frame, final_url, final_table)


def print_summary(summary: dict[str, object], source_label: str) -> None:
    best_week = summary["mejor_semana"]
    print(f"\nRESUMEN EJECUTIVO ({source_label})")
    print("-" * 90)
    print(f"Periodo: {summary['periodo_inicio']} a {summary['periodo_fin']}")
    print(f"Registros: {summary['registros']} | Fincas: {summary['fincas']} | Municipios: {summary['municipios']}")
    print(
        f"Total leche: {summary['total_leche']} litros | "
        f"Total maiz: {summary['total_maiz']} kg | "
        f"Total sorgo: {summary['total_sorgo']} kg"
    )
    print(
        f"Costo total: {formatear_moneda(summary['total_costo'])} | "
        f"Costo medio por litro: {summary['promedio_costo_por_litro']:.2f}"
    )
    print(
        f"Lluvia promedio: {summary['promedio_lluvia']:.2f} mm | "
        f"Temperatura promedio: {summary['promedio_temperatura']:.2f} C"
    )
    print(
        f"Productividad media: {summary['promedio_litros_por_animal']:.2f} L/animal | "
        f"Clasificacion: {summary['clasificacion_global']}"
    )
    print(
        f"Mejor finca: {summary['mejor_finca']} | "
        f"Municipio lider: {summary['municipio_lider']}"
    )
    print(
        f"Mejor semana: {best_week['finca']} / semana {best_week['semana']} / "
        f"{best_week['litros_leche']} litros / {best_week['fecha_inicio']}"
    )


def format_table(
    frame: pd.DataFrame,
    money_columns: list[str] | None = None,
) -> str:
    if frame.empty:
        return "Sin datos."

    table = frame.copy()
    money_columns = money_columns or []

    for column in table.columns:
        if pd.api.types.is_datetime64_any_dtype(table[column]):
            table[column] = table[column].dt.date.astype(str)
        elif column in money_columns:
            table[column] = table[column].map(formatear_moneda)
        elif pd.api.types.is_float_dtype(table[column]):
            table[column] = table[column].map(lambda value: f"{value:.2f}")

    return table.to_string(index=False)


def positive_int(value: str) -> int:
    parsed = int(value)
    if parsed <= 0:
        raise argparse.ArgumentTypeError("El valor debe ser mayor que cero.")
    return parsed
