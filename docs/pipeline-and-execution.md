# Pipeline and execution

## Overview

- **Orchestration:** Apache Airflow (DAG `roofing`).
- **Database:** **MotherDuck** (recommended) — DuckDB in the cloud; the pipeline uses the connection configured in Airflow.
- **Analytics:** Marimo (SQL + Altair) in `marimo/app.py`.

The pipeline runs: `setup_schema` (schemas, UDFs, and CREATE TABLE) → **bronze** (Parquet load) → **silver** (dimensions and fact with incremental loads by `id` and `EffectiveDate`, except `dim_business` and `dim_date`, which are full loads).

---

## MotherDuck – Connection in Airflow

The project uses **MotherDuck** as the database. You must create a **Connection** in Airflow with the authentication token and MotherDuck database name.

### How to configure

1. Open **Airflow UI** → **Admin** → **Connections**.
2. Click **+ Add a new record**.
3. Fill in:
   - **Connection Id:** `duckdb_marteloai` (or the same ID used in the DAG/tasks).
   - **Connection Type:** as required by the DuckDB provider (e.g. *HTTP* or *Generic*; see `airflow-provider-duckdb` documentation).
   - **Host:** MotherDuck database name (e.g. `marteloai`).
   - **Login:** may be left blank or use a placeholder if the provider requires it.
   - **Password:** **MotherDuck token** (obtained at [MotherDuck](https://motherduck.com/); the token is the connection "password").
   - **Extra:** if the provider uses JSON for the token, e.g. `{"motherduck_token": "your_token_here"}`.

Adjust the fields according to the DuckDB/MotherDuck connector documentation you use in Airflow (some providers use only *Extra* with the token and database name).

### Connection configuration screenshot

Include below a screenshot of the **Connection** edit screen in Airflow (Admin → Connections), showing **Connection Id**, **Host** (MotherDuck database name), **Password** or **Extra** (token), and other filled fields.

_(Replace the space below with the actual image, e.g. saved as `docs/images/airflow-connection-motherduck.png`.)_

<!-- Replace with actual image path, e.g.: ![MotherDuck Connection](images/airflow-connection-motherduck.png) -->
![MotherDuck connection configuration in Airflow](https://via.placeholder.com/800x450?text=Insert+screenshot+of+MotherDuck+Connection+screen+in+Airflow)

---

## Apache Airflow (Docker)

The pipeline can be orchestrated with Apache Airflow via Docker Compose. It uses the **custom image** `airflow-marteloai` (built from `airflow/Dockerfile`). Airflow folders live under **`./airflow`**.

### Prerequisites

- Docker and Docker Compose
- **MotherDuck account and token** — create the connection in Airflow (see [MotherDuck – Connection in Airflow](#motherduck--connection-in-airflow) above)
- Structure under `airflow/`: `dags/`, `logs/`, `config/`, `plugins/`, and on the host: `data/` (Parquet files); the database used is **MotherDuck** configured in the Connection

### Mounted volumes (docker-compose)

- `./airflow/dags` → `/opt/airflow/dags`
- `./airflow/logs` → `/opt/airflow/logs`
- `./airflow/config` → `/opt/airflow/config`
- `./airflow/plugins` → `/opt/airflow/plugins`
- `./data` → `/opt/airflow/data`

In DAGs/tasks, the database is accessed via the Airflow **Connection** (MotherDuck). Input data is at:

- Data: `/opt/airflow/data/` (Parquet files on host in `./data`)

### Start Airflow

```bash
# Build custom image airflow-marteloai (airflow/Dockerfile)
docker compose build

# Optional: create .env with AIRFLOW_UID (Linux/Mac: echo "AIRFLOW_UID=$(id -u)" >> .env)
docker compose up -d
```

- **Airflow UI:** http://localhost:8085 (user `admin`, password `admin`)
- **Marimo (app):** http://localhost:9090 (after `docker compose up -d`, `marimo` service)

---

## Marimo (analytics)

The app in `marimo/app.py` connects to **MotherDuck** (environment variable `MOTHERDUCK_TOKEN`) or a local DuckDB, runs SQL in cells, and displays Altair charts (permits over time, by year/month, by business group, permit type, owner type, county, roof material).

- **Local (no Docker):** set `MOTHERDUCK_TOKEN` and optionally `DUCKDB_PATH`; then `uv run marimo edit marimo/app.py` or `uv run marimo run marimo/app.py --port 9090`
- **Docker:** `marimo` service in `docker-compose` (port 9090); for MotherDuck, pass the token via environment variable.

---

## Recommended execution order

1. Create the MotherDuck **Connection** in Airflow (Admin → Connections) with token and database name (and add the configuration screenshot to the documentation).
2. Place the Parquet files in `data/` (`roofing.parquet`, `georef-united-states-of-america-zc-point.parquet`).
3. Run `docker compose build && docker compose up -d`.
4. In the Airflow UI, trigger the `roofing` DAG and wait for completion.
5. Open Marimo at http://localhost:9090 for analytics and charts (set `MOTHERDUCK_TOKEN` in the environment if using MotherDuck).
