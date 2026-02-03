"""
DAG: roofing

Pipeline que carrega parquets (bronze.roofing, bronze.usa_geo_ref) e popula
as tabelas silver no DuckDB.

- setup_schema: executa sql/setup.sql (schemas, UDFs e CREATE TABLE das tabelas silver).
- bronze: carga full dos parquets em bronze.roofing e bronze.usa_geo_ref.
- silver: cargas incrementais por id e EffectiveDate (exceto dim_business e dim_date, que são full).
  Ordem: dimensões (dim_business, dim_permit, dim_date, dim_property, dim_owner, dim_address) primeiro, depois fact_permit.

Caminho do banco no container: /opt/airflow/duckdb/marteloai.db
Dados: /opt/airflow/data/
"""

from __future__ import annotations

import sys
from pathlib import Path

import pendulum

from airflow.decorators import dag, task, task_group
from airflow.providers.common.sql.operators.sql import SQLExecuteQueryOperator
from duckdb_provider.hooks.duckdb_hook import DuckDBHook

from roofing.python import dim_business as dim_business_script
from roofing.python import dim_date as dim_date_script
from roofing.python import dim_permit as dim_permit_script


@dag(
    dag_id="roofing",
    description="Pipeline roofing permits: bronze → silver (dimensões + fato)",
    default_args={
        "conn_id": "duckdb_marteloai",
    },
    template_searchpath=["/opt/airflow/dags/roofing/sql"],
    schedule=None,
    start_date=pendulum.datetime(2025, 1, 1, tz="UTC"),
    catchup=False,
)
def roofing():

    setup_schema = SQLExecuteQueryOperator(
        task_id="setup_schema",
        database="marteloai",
        sql="setup.sql",
        autocommit=True,
    )

    @task_group
    def bronze():
        roofing = SQLExecuteQueryOperator(
            task_id="roofing",
            sql="CREATE TABLE IF NOT EXISTS bronze.roofing AS SELECT * FROM read_parquet('{{ params.path }}')",
            autocommit=True,
            params={"path": "/opt/airflow/data/roofing.parquet"},
        )

        usa_geo_ref = SQLExecuteQueryOperator(
            task_id="usa_geo_ref",
            sql="CREATE TABLE IF NOT EXISTS bronze.usa_geo_ref AS SELECT * FROM read_parquet('{{ params.path }}')",
            autocommit=True,
            params={"path": "/opt/airflow/data/georef-united-states-of-america-zc-point.parquet"},
        )

        [roofing, usa_geo_ref]


    @task_group
    def silver():
        @task
        def dim_business():
            hook = DuckDBHook("duckdb_marteloai")
            conn = hook.get_conn()
            dim_business_script.run(conn)

        @task
        def dim_permit():
            hook = DuckDBHook("duckdb_marteloai")
            conn = hook.get_conn()
            dim_permit_script.run(conn)

        @task
        def dim_date():
            hook = DuckDBHook("duckdb_marteloai")
            conn = hook.get_conn()
            dim_date_script.run(conn)

        dim_property = SQLExecuteQueryOperator(
            task_id="dim_property",
            database="marteloai",
            sql="tables/dim_property.sql",
            autocommit=True,
        )
        dim_owner = SQLExecuteQueryOperator(
            task_id="dim_owner",
            database="marteloai",
            sql="tables/dim_owner.sql",
            autocommit=True,
        )
        dim_address = SQLExecuteQueryOperator(
            task_id="dim_address",
            database="marteloai",
            sql="tables/dim_address.sql",
            autocommit=True,
        )
        fact_permit = SQLExecuteQueryOperator(
            task_id="fact_permit",
            database="marteloai",
            sql="tables/fact_permit.sql",
            autocommit=True,
        )

        [
            dim_business(),
            dim_permit(),
            dim_date(),
            dim_property,
            dim_owner,
            dim_address,
        ] >> fact_permit

    setup_schema >> bronze() >> silver()


roofing()
