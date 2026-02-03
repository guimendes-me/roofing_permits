"""
Script completo de criação de silver.dim_date.

Gera uma espinha de datas (date spine) com atributos de calendário
e mapeamento de feriados federais dos EUA.
"""

from __future__ import annotations

import logging
from datetime import date, timedelta

import pandas as pd

logger = logging.getLogger(__name__)

# Faixa de datas para a dimensão (ajustar conforme necessidade)
DATE_START = date(2020, 1, 1)
DATE_END = date(2030, 12, 31)


def _nth_weekday_of_month(year: int, month: int, weekday: int, n: int) -> date | None:
    """n=1: primeiro, n=2: segundo, ... weekday: 0=seg, 6=dom."""
    first = date(year, month, 1)
    # weekday() em Python: 0=segunda, 6=domingo
    offset = (weekday - first.weekday()) % 7
    if offset:
        first += timedelta(days=offset)
    else:
        first += timedelta(days=7)
    first += timedelta(weeks=n - 1)
    if first.month != month:
        return None
    return first


def _last_weekday_of_month(year: int, month: int, weekday: int) -> date:
    """Última ocorrência de weekday no mês (0=seg, 6=dom)."""
    last_day = date(year, month + 1, 1) - timedelta(days=1)
    offset = (last_day.weekday() - weekday) % 7
    return last_day - timedelta(days=offset)


def us_federal_holidays(year: int) -> list[tuple[date, str]]:
    """Feriados federais dos EUA para o ano. Retorna lista de (date, nome)."""
    # Python weekday: 0=Monday, 6=Sunday
    # MLK Day: 3rd Monday January
    # Presidents Day: 3rd Monday February
    # Memorial Day: last Monday May
    # Juneteenth: June 19
    # Independence Day: July 4
    # Labor Day: 1st Monday September
    # Columbus Day: 2nd Monday October
    # Veterans Day: November 11
    # Thanksgiving: 4th Thursday November
    # Christmas: December 25
    result: list[tuple[date, str]] = []
    result.append((date(year, 1, 1), "New Year's Day"))
    mlk = _nth_weekday_of_month(year, 1, 0, 3)  # Monday=0
    if mlk:
        result.append((mlk, "Martin Luther King Jr. Day"))
    pres = _nth_weekday_of_month(year, 2, 0, 3)
    if pres:
        result.append((pres, "Presidents' Day"))
    mem = _last_weekday_of_month(year, 5, 0)
    result.append((mem, "Memorial Day"))
    result.append((date(year, 6, 19), "Juneteenth"))
    result.append((date(year, 7, 4), "Independence Day"))
    labor = _nth_weekday_of_month(year, 9, 0, 1)
    if labor:
        result.append((labor, "Labor Day"))
    col = _nth_weekday_of_month(year, 10, 0, 2)
    if col:
        result.append((col, "Columbus Day"))
    result.append((date(year, 11, 11), "Veterans Day"))
    # Thanksgiving: 4th Thursday (Thursday=3)
    thanksgiving = _nth_weekday_of_month(year, 11, 3, 4)
    if thanksgiving:
        result.append((thanksgiving, "Thanksgiving"))
    result.append((date(year, 12, 25), "Christmas Day"))
    return result


def run(conn) -> None:
    holidays_flat: list[tuple[date, str]] = []
    for y in range(DATE_START.year, DATE_END.year + 1):
        holidays_flat.extend(us_federal_holidays(y))
    holidays_df = pd.DataFrame(holidays_flat, columns=["full_date", "holiday_name"])
    holidays_df["full_date"] = pd.to_datetime(holidays_df["full_date"])

    dates = []
    d = DATE_START
    while d <= DATE_END:
        dates.append(d)
        d += timedelta(days=1)

    df = pd.DataFrame(
        {
            "full_date": dates,
        }
    )
    # Garantir datetime64 para o accessor .dt
    df["full_date"] = pd.to_datetime(df["full_date"])
    df["date_key"] = df["full_date"].dt.strftime("%Y%m%d")
    df["year"] = df["full_date"].dt.year
    df["month"] = df["full_date"].dt.month
    df["day"] = df["full_date"].dt.day
    df["day_of_week"] = df["full_date"].dt.weekday + 1  # 1=segunda, 7=domingo
    df["day_of_week_name"] = df["full_date"].dt.strftime("%A")
    df["week_of_year"] = df["full_date"].dt.isocalendar().week.astype(int)
    df["quarter"] = df["full_date"].dt.quarter
    df["is_weekend"] = df["day_of_week"].isin([6, 7])

    df = df.merge(
        holidays_df,
        on="full_date",
        how="left",
    )
    df["holiday_name"] = df["holiday_name"].fillna("")
    df["is_holiday"] = df["holiday_name"] != ""

    # id = date_key (YYYYMMDD) para JOIN com a fato
    df["id"] = df["date_key"].astype("int64")

    conn.register("dim_date_df", df)
    conn.execute("""
        CREATE OR REPLACE TABLE silver.dim_date AS
        SELECT
            id,
            date_key,
            full_date,
            year,
            month,
            day,
            day_of_week,
            day_of_week_name,
            week_of_year,
            quarter,
            is_weekend,
            is_holiday,
            holiday_name
        FROM dim_date_df
        ORDER BY full_date
    """)
    logger.info(
        "Tabela silver.dim_date criada com %d linhas (%s a %s)",
        len(df),
        DATE_START,
        DATE_END,
    )
