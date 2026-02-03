# Roofing Permits – Data Pipeline

Data pipeline for **roofing building permits**: ingestion, cleaning, deduplication, and dimensional modeling in **Bronze → Silver**, orchestrated with **Apache Airflow** and analytics in **Marimo** (SQL + Altair).

- **Stack:** DuckDB (MotherDuck), Airflow, Marimo, Docker.
- **Database:** use **MotherDuck** — configure an Airflow Connection with token and database name (see [Pipeline and execution](docs/pipeline-and-execution.md#motherduck--connection-in-airflow)).
- **Data:** Parquet files for permits (2022+) and geographic reference (USA Zip Codes).
- **Silver:** fact table `fact_permit` and dimensions `dim_business`, `dim_property`, `dim_owner`, `dim_permit`, `dim_date`, `dim_address`; incremental loads by `id` and `EffectiveDate`.

## How to run

```bash
docker compose build && docker compose up -d
```

- **Airflow UI:** http://localhost:8085  
- **Marimo (analytics):** http://localhost:9090 (app in `marimo/app.py`)

## Documentation

- [**Challenge**](docs/challenge.md) – statement, criteria, and deliverables  
- [**Data and model**](docs/data-and-model.md) – Parquet structure, sources, and Silver model  
- [**Pipeline and execution**](docs/pipeline-and-execution.md) – Airflow, Marimo, and how to run the project  
