"""
DAG: roofing

Pipeline que carrega parquets (bronze.roofing, bronze.usa_geo_ref) e popula
as tabelas silver no DuckDB.

- setup_schema: executa sql/setup.sql (schemas, UDFs e CREATE TABLE das tabelas silver).
- bronze: roofing = carga incremental por ATTOMID e EffectiveDate; usa_geo_ref = carga full.
- silver: cargas incrementais por id e EffectiveDate (exceto dim_business e dim_date, que são full).
  Ordem: dimensões (dim_business, dim_permit, dim_date, dim_property, dim_owner, dim_address) primeiro, depois fact_permit.

Caminho do banco no container: /opt/airflow/duckdb/marteloai.db
Dados: /opt/airflow/data/
"""

from __future__ import annotations

import pendulum

from airflow.decorators import dag, task, task_group
from airflow.providers.common.sql.operators.sql import SQLExecuteQueryOperator, SQLColumnCheckOperator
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
            database="marteloai",
            sql="bronze_roofing_incremental.sql",
            autocommit=True,
            params={"path": "/opt/airflow/data/roofing.parquet"},
        )

        usa_geo_ref = SQLExecuteQueryOperator(
            task_id="usa_geo_ref",
            sql="CREATE TABLE IF NOT EXISTS bronze.usa_geo_ref AS SELECT * FROM read_parquet('{{ params.path }}')",
            autocommit=True,
            params={"path": "/opt/airflow/data/georef-united-states-of-america-zc-point.parquet"},
        )

        roofing >> usa_geo_ref

    @task_group
    def silver():

        def _id_check():
            """Seguindo o exemplo: null_check (0 nulos, tolerance 0) e distinct_check (equal_to 1)."""
            return {
                "null_check": {"equal_to": 0, "tolerance": 0}
            }

        @task_group
        def dim_business():
            @task
            def load():
                hook = DuckDBHook("duckdb_marteloai")
                conn = hook.get_conn()
                dim_business_script.run(conn)

            column_check = SQLColumnCheckOperator(
                task_id="column_check",
                table="silver.dim_business",
                column_mapping={
                    "id": _id_check(),
                    "name": {"null_check": {"equal_to": 0, "tolerance": 0}},
                },
            )
            load() >> column_check

        @task_group
        def dim_permit():
            @task
            def load():
                hook = DuckDBHook("duckdb_marteloai")
                conn = hook.get_conn()
                dim_permit_script.run(conn)

            column_check = SQLColumnCheckOperator(
                task_id="column_check",
                table="silver.dim_permit",
                column_mapping={
                    "id": _id_check(),
                },
            )
            load() >> column_check

        @task_group
        def dim_date():
            @task
            def load():
                hook = DuckDBHook("duckdb_marteloai")
                conn = hook.get_conn()
                dim_date_script.run(conn)

            column_check = SQLColumnCheckOperator(
                task_id="column_check",
                table="silver.dim_date",
                column_mapping={
                    "id": _id_check(),
                    "date_key": {"null_check": {"equal_to": 0, "tolerance": 0}},
                    "full_date": {"null_check": {"equal_to": 0, "tolerance": 0}},
                },
            )
            load() >> column_check

        @task_group
        def dim_property():
            load = SQLExecuteQueryOperator(
                task_id="load",
                database="marteloai",
                sql="tables/dim_property.sql",
                autocommit=True,
            )
            column_check = SQLColumnCheckOperator(
                task_id="column_check",
                table="silver.dim_property",
                column_mapping={
                    "id": _id_check(),
                },
            )
            load >> column_check

        @task_group
        def dim_owner():
            load = SQLExecuteQueryOperator(
                task_id="load",
                database="marteloai",
                sql="tables/dim_owner.sql",
                autocommit=True,
            )
            column_check = SQLColumnCheckOperator(
                task_id="column_check",
                table="silver.dim_owner",
                column_mapping={
                    "id": _id_check(),
                },
            )
            load >> column_check

        @task_group
        def dim_address():
            load = SQLExecuteQueryOperator(
                task_id="load",
                database="marteloai",
                sql="tables/dim_address.sql",
                autocommit=True,
            )
            column_check = SQLColumnCheckOperator(
                task_id="column_check",
                table="silver.dim_address",
                column_mapping={
                    "id": _id_check(),
                },
            )
            load >> column_check

        @task_group
        def fact_permit():
            load = SQLExecuteQueryOperator(
                task_id="load",
                database="marteloai",
                sql="tables/fact_permit.sql",
                autocommit=True,
            )
            column_check = SQLColumnCheckOperator(
                task_id="column_check",
                table="silver.fact_permit",
                column_mapping={
                    "permit_id": {"null_check": {"equal_to": 0, "tolerance": 0}},
                    "effective_date": {"null_check": {"equal_to": 0, "tolerance": 0}},
                    "date_id": {"null_check": {"equal_to": 0, "tolerance": 0}},
                    "job_value": {"min": {"geq_to": 0}},
                    "fees": {"min": {"geq_to": 0}},
                },
            )
            load >> column_check

        [
            dim_business(),
            dim_permit(),
            dim_date(),
            dim_property(),
            dim_owner(),
            dim_address(),
        ] >> fact_permit()

    setup_schema >> bronze() >> silver()


roofing()
