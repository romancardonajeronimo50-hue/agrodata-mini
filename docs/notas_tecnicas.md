# Notas tecnicas

## Arquitectura

La aplicacion quedo separada en cinco capas:

- `config.py`: centraliza rutas y variables de entorno.
- `data_loader.py`: valida y normaliza el CSV con Pandas.
- `analytics.py`: calcula KPIs, rankings, perfiles y alertas.
- `database.py`: sincroniza y consulta PostgreSQL con SQLAlchemy + psycopg.
- `reporting.py`: genera entregables TXT, JSON, CSV y PNG.

## Reglas de calidad de datos

Durante la carga del CSV se validan:

- presencia de todas las columnas esperadas;
- conversion segura de tipos numericos y fechas;
- ausencia de valores negativos en metricas cuantitativas;
- ausencia de duplicados por llave `(finca_id, semana)`.

## Integracion con PostgreSQL

- Conexion por `AGRODATA_DATABASE_URL`.
- Tabla configurable con `AGRODATA_DB_TABLE`.
- Carga mediante `upsert` para evitar duplicados.
- Llave primaria compuesta: `finca_id` + `semana`.

## Reporteria

El bundle de reportes exporta:

- resumen ejecutivo en `.txt`;
- payload estructurado en `.json`;
- ranking de fincas en `.csv`;
- alertas operativas en `.csv`;
- grafico de produccion total en `.png`.

## Flujo recomendado

1. Validar el CSV local.
2. Ejecutar `sync-db` para persistir en PostgreSQL.
3. Consumir analitica desde CLI o desde la tabla cargada.
4. Usar los artefactos del directorio `reports/` para presentacion o seguimiento.
