# AgroData Mini

Proyecto de analitica rural en Python orientado a operaciones agropecuarias semanales.  
La version actual convierte el script inicial en una aplicacion modular con:

- analisis de datos con **Pandas**;
- sincronizacion opcional a **PostgreSQL**;
- validacion de calidad del dataset;
- reportes ejecutivos en **TXT**, **JSON** y **CSV**;
- generacion automatica de grafico **PNG**;
- CLI profesional y menu interactivo.

## Estructura

```text
agrodata-mini/
|- data/
|  \- agrodata_semanal.csv
|- docs/
|  \- notas_tecnicas.md
|- reports/
|- sql/
|  \- postgresql_schema.sql
|- src/
|  |- agrodata_mini.py
|  \- agrodata_core/
|- tests/
|- .env.example
|- pyproject.toml
|- requirements.txt
\- README.md
```

## Mejoras aplicadas

- Se separo la aplicacion en modulos de configuracion, carga, analitica, reportes y base de datos.
- El CSV ahora se valida, tipa y enriquece con metricas como `litros_por_animal` y `costo_por_litro`.
- Se agrego soporte real para **PostgreSQL** con carga idempotente por llave `(finca_id, semana)`.
- El proyecto ya no depende de mostrar graficos en pantalla; ahora los exporta como artefactos reutilizables.
- Se anadieron pruebas para los flujos mas importantes.

## Instalacion

```bash
python -m pip install -r requirements.txt
```

Opcionalmente puedes instalarlo como paquete local:

```bash
python -m pip install -e .
```

## Configuracion

1. Copia `.env.example` a tu entorno preferido.
2. Ajusta estas variables si vas a usar PostgreSQL:

```bash
AGRODATA_DATABASE_URL=postgresql+psycopg://postgres:postgres@localhost:5432/agrodata
AGRODATA_DB_TABLE=public.agrodata_semanal
```

## Uso rapido

Modo interactivo:

```bash
python src/agrodata_mini.py
```

Resumen ejecutivo:

```bash
python src/agrodata_mini.py resumen
```

Ranking de fincas:

```bash
python src/agrodata_mini.py ranking --limit 5
```

Exportar paquete completo de reportes:

```bash
python src/agrodata_mini.py reporte --nombre reporte_agrodata
```

Sincronizar el dataset a PostgreSQL:

```bash
python src/agrodata_mini.py sync-db
```

Forzar lectura desde PostgreSQL:

```bash
python src/agrodata_mini.py --source db resumen
```

## Salidas generadas

El comando `reporte` produce automaticamente:

- `reports/reporte_agrodata.txt`
- `reports/reporte_agrodata.json`
- `reports/ranking_fincas.csv`
- `reports/alertas_operativas.csv`
- `reports/charts/leche_por_finca.png`

## Pruebas

```bash
$env:PYTHONPATH = "src"
python -m pytest
```

## Dataset

La base incluida contiene:

- **416 registros**
- **8 fincas**
- **52 semanas**
- indicadores de produccion, clima, alimentacion y seguimiento sanitario

## Siguiente nivel sugerido

- incorporar dashboards con Streamlit;
- crear indicadores historicos por trimestre;
- automatizar la carga desde APIs o formularios de campo.
