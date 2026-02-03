# Roofing permits – Analytics
# Todas as consultas em células SQL: _df = mo.sql("""...""", engine=conn)
# Load MOTHERDUCK_ACCESS_TOKEN from .env (project root)

from pathlib import Path

from dotenv import load_dotenv

# Load .env from project root (parent of marimo/)
load_dotenv(Path(__file__).resolve().parent.parent / ".env")

import marimo

__generated_with = "0.19.7"
app = marimo.App()


@app.cell
def _(mo):
    mo.md("""
    # Roofing Permits – Analytics
    """)
    return


@app.cell
def _():
    import marimo as mo
    import os
    import duckdb

    _token = os.environ.get("MOTHERDUCK_ACCESS_TOKEN")
    if _token:
        conn = duckdb.connect("md:marteloai", config={"motherduck_token": _token})
    else:
        conn = duckdb.connect(os.environ.get("DUCKDB_PATH", "/data/duckdb/marteloai.db"), read_only=True)
    return conn, mo


@app.cell
def _():
    import altair as alt
    return (alt,)


@app.cell
def _(alt, conn, mo):
    _df_dates = conn.execute("""
        SELECT
            d.full_date,
            d.year,
            d.month,
            count(*) AS permits,
            round(sum(f.job_value), 2) AS total_job_value
        FROM silver.fact_permit f
        LEFT JOIN silver.dim_date d ON f.date_id = d.id
        WHERE d.full_date IS NOT NULL
        GROUP BY d.full_date, d.year, d.month
        ORDER BY d.full_date desc
        LIMIT 90
    """).fetchdf()
    _chart_dates = alt.Chart(_df_dates).mark_line(point=True).encode(
        x=alt.X("full_date:T", title="Data"),
        y=alt.Y("permits:Q", title="Permits"),
        tooltip=["full_date", "permits", "total_job_value"],
    ).properties(title="Permits ao longo do tempo", height=280)
    chart_dates = mo.ui.altair_chart(_chart_dates)
    mo.vstack([mo.md("### Permits ao longo do tempo"), chart_dates])
    return


@app.cell
def _(alt, conn, mo):
    _df_ano_mes = conn.execute("""
        SELECT
            d.year AS ano,
            d.month AS mes,
            count(*) AS permits,
            round(sum(f.job_value), 2) AS total_job_value
        FROM silver.fact_permit f
        LEFT JOIN silver.dim_date d ON f.date_id = d.id
        WHERE d.year IS NOT NULL
        GROUP BY d.year, d.month
        ORDER BY d.year DESC, d.month DESC
        LIMIT 24
    """).fetchdf()
    _df_ano_mes["ano_mes"] = _df_ano_mes["ano"].astype(str) + "-" + _df_ano_mes["mes"].astype(str).str.zfill(2)
    _chart_ano_mes = alt.Chart(_df_ano_mes).mark_bar().encode(
        x=alt.X("ano_mes:N", title="Ano-Mês", sort="-y"),
        y=alt.Y("permits:Q", title="Permits"),
        color=alt.Color("total_job_value:Q", title="Job value", scale=alt.Scale(scheme="blues")),
        tooltip=["ano_mes", "permits", "total_job_value"],
    ).properties(title="Permits por ano e mês", height=280)
    chart_ano_mes = mo.ui.altair_chart(_chart_ano_mes)
    mo.vstack([mo.md("### Permits por ano e mês"), chart_ano_mes])
    return


@app.cell
def _(alt, conn, mo):
    _df_business = conn.execute("""
        SELECT
            coalesce(b."group", '(sem grupo)') AS business_group,
            count(*) AS permits,
            round(sum(f.job_value), 2) AS total_job_value
        FROM silver.fact_permit f
        LEFT JOIN silver.dim_business b ON f.business_id = b.id
        GROUP BY b."group"
        ORDER BY permits DESC
        LIMIT 15
    """).fetchdf()
    _chart_business = alt.Chart(_df_business).mark_bar().encode(
        x=alt.X("permits:Q", title="Permits"),
        y=alt.Y("business_group:N", title="Grupo de negócio", sort="-x"),
        color=alt.value("#2c3e50"),
        tooltip=["business_group", "permits", "total_job_value"],
    ).properties(title="Top grupos de contratados (por permits)", height=320)
    chart_business = mo.ui.altair_chart(_chart_business)
    mo.vstack([mo.md("### Top grupos de contratados"), chart_business])
    return


@app.cell
def _(alt, conn, mo):
    _df_permit_type = conn.execute("""
        SELECT
            coalesce(p."group", '(sem tipo)') AS permit_group,
            count(*) AS permits,
            round(sum(f.job_value), 2) AS total_job_value
        FROM silver.fact_permit f
        LEFT JOIN silver.dim_permit p ON f.permit_id = p.id
        GROUP BY p."group"
        ORDER BY permits DESC
        LIMIT 12
    """).fetchdf()
    _chart_permit = alt.Chart(_df_permit_type).mark_bar().encode(
        x=alt.X("permits:Q", title="Permits"),
        y=alt.Y("permit_group:N", title="Tipo de permit", sort="-x"),
        color=alt.value("#16a085"),
        tooltip=["permit_group", "permits", "total_job_value"],
    ).properties(title="Permits por tipo (dim_permit)", height=300)
    chart_permit = mo.ui.altair_chart(_chart_permit)
    mo.vstack([mo.md("### Permits por tipo"), chart_permit])
    return


@app.cell
def _(alt, conn, mo):
    _df_owner = conn.execute("""
        SELECT
            coalesce(o.owner_type_description, '(não informado)') AS owner_type,
            count(*) AS permits,
            round(sum(f.job_value), 2) AS total_job_value
        FROM silver.fact_permit f
        LEFT JOIN silver.dim_owner o ON f.owner_id = o.id
        GROUP BY o.owner_type_description
        ORDER BY permits DESC
    """).fetchdf()
    _chart_owner = alt.Chart(_df_owner).mark_arc(innerRadius=50).encode(
        theta=alt.Theta("permits:Q", title="Permits"),
        color=alt.Color("owner_type:N", title="Tipo de proprietário", legend=alt.Legend(orient="bottom")),
        tooltip=["owner_type", "permits", "total_job_value"],
    ).properties(title="Permits por tipo de proprietário", height=280)
    chart_owner = mo.ui.altair_chart(_chart_owner)
    mo.vstack([mo.md("### Permits por tipo de proprietário"), chart_owner])
    return


@app.cell
def _(alt, conn, mo):
    _df_county = conn.execute("""
        SELECT
            coalesce(prop.county_name, '(não informado)') AS county_name,
            count(*) AS permits,
            round(sum(f.job_value), 2) AS total_job_value
        FROM silver.fact_permit f
        LEFT JOIN silver.dim_property prop ON f.property_id = prop.id
        GROUP BY prop.county_name
        ORDER BY permits DESC
        LIMIT 15
    """).fetchdf()
    _chart_county = alt.Chart(_df_county).mark_bar().encode(
        x=alt.X("permits:Q", title="Permits"),
        y=alt.Y("county_name:N", title="County", sort="-x"),
        color=alt.value("#8e44ad"),
        tooltip=["county_name", "permits", "total_job_value"],
    ).properties(title="Permits por county (dim_property)", height=320)
    chart_county = mo.ui.altair_chart(_chart_county)
    mo.vstack([mo.md("### Permits por county"), chart_county])
    return


@app.cell
def _(alt, conn, mo):
    _df_roof = conn.execute("""
        SELECT
            coalesce(roof_material, '(não informado)') AS roof_material,
            count(*) AS permits,
            round(sum(job_value), 2) AS total_job_value
        FROM silver.fact_permit
        WHERE roof_material IS NOT NULL
        GROUP BY roof_material
        ORDER BY permits DESC
        LIMIT 10
    """).fetchdf()
    _chart_roof = alt.Chart(_df_roof).mark_bar().encode(
        x=alt.X("permits:Q", title="Permits"),
        y=alt.Y("roof_material:N", title="Material de teto", sort="-x"),
        color=alt.value("#e67e22"),
        tooltip=["roof_material", "permits", "total_job_value"],
    ).properties(title="Permits por material de teto", height=260)
    chart_roof = mo.ui.altair_chart(_chart_roof)
    mo.vstack([mo.md("### Permits por material de teto"), chart_roof])
    return


if __name__ == "__main__":
    app.run()
