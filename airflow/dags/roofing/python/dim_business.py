"""
Script completo de criação de silver.dim_business.

Executa após sql/setup.sql (schemas bronze/silver/gold e UDFs business já criados).
Todas as queries estão inline no script.
"""

from __future__ import annotations

import logging

import networkx as nx
import pandas as pd
from rapidfuzz import fuzz

logger = logging.getLogger(__name__)

MATCH_THRESHOLD = 90

# -----------------------------------------------------------------------------
# Clustering
# -----------------------------------------------------------------------------


def _matching_score(a: str, b: str) -> float:
    return (
        fuzz.token_set_ratio(a, b) * 0.55
        + fuzz.token_sort_ratio(a, b) * 0.30
        + fuzz.WRatio(a, b) * 0.15
    )


def _build_clusters(df: pd.DataFrame) -> pd.DataFrame:
    raw = df["business_name"].dropna().astype(str).str.strip()
    names = raw[raw != ""].unique().tolist()
    logger.info(
        "Iniciando build_clusters: %d nomes únicos de negócio (após filtrar vazios)",
        len(names),
    )

    if not names:
        logger.warning("Nenhum nome de negócio para agrupar")
        return pd.DataFrame(columns=["business_name", "business_group_id"])

    G = nx.Graph()
    G.add_nodes_from(names)

    edges_added = 0
    for i, name1 in enumerate(names):
        for name2 in names[i + 1 :]:
            if name1[0] != name2[0]:
                continue
            if abs(len(name1) - len(name2)) > 10:
                continue
            score = _matching_score(name1, name2)
            if score >= MATCH_THRESHOLD:
                G.add_edge(name1, name2, weight=score)
                edges_added += 1

    clusters = list(nx.connected_components(G))
    logger.info(
        "Grafo construído: %d nós, %d arestas, %d clusters",
        G.number_of_nodes(),
        edges_added,
        len(clusters),
    )

    rows = []
    for cluster in nx.connected_components(G):
        anchor = max(cluster, key=len)
        for name in cluster:
            rows.append({"business_name": name, "business_group_id": anchor})

    result = pd.DataFrame(rows)
    logger.info("build_clusters concluído: %d linhas no resultado", len(result))
    return result


# -----------------------------------------------------------------------------
# Queries (inline; setup.sql já criou schemas e UDFs)
# -----------------------------------------------------------------------------

QUERY_BUSINESS_NAMES = """
SELECT DISTINCT
    unnest(
        split(silver.fc_normalize_business_name(ucase(BusinessName)), ';')
    ) AS business_name
FROM bronze.roofing
WHERE BusinessName IS NOT NULL
"""

CREATE_BUSINESS_CLUSTERS = """
CREATE TABLE IF NOT EXISTS marteloai.silver.business_clusters AS
SELECT
    silver.fc_normalize_business_name(business_name) AS name,
    silver.fc_normalize_business_name(business_group_id) AS group_id
FROM clusters_df
"""

DIM_BUSINESS_SQL = """
CREATE OR REPLACE TABLE silver.dim_business AS
WITH cte_business AS (
    SELECT DISTINCT
        marteloai.silver.fc_normalize_business_name(
            split(BusinessName, ';')[1]
        ) AS name,
        marteloai.silver.fc_get_business_license(name) AS license,
        marteloai.silver.fc_get_business_structure(name) AS structure
    FROM marteloai.bronze.roofing
    WHERE BusinessName IS NOT NULL
)
SELECT DISTINCT
    hash(bs.name)::varchar AS id,
    bc.group_id AS "group",
    bs.name AS name,
    first_value(license) OVER (PARTITION BY bc.group_id ORDER BY license DESC NULLS LAST) AS license,
    first_value(structure) OVER (PARTITION BY bc.group_id ORDER BY structure DESC NULLS LAST) AS structure
FROM cte_business bs
JOIN silver.business_clusters bc ON bs.name = bc.name
ORDER BY bc.group_id
"""


# -----------------------------------------------------------------------------
# Run (requer setup.sql já executado)
# -----------------------------------------------------------------------------


def run(conn) -> None:
    # 1. Query bronze → build_clusters → silver.business_clusters
    df = conn.execute(QUERY_BUSINESS_NAMES).fetch_df()
    clusters_df = _build_clusters(df)
    conn.register("clusters_df", clusters_df)
    conn.execute(CREATE_BUSINESS_CLUSTERS)
    logger.info("Tabela silver.business_clusters criada com %d linhas", len(clusters_df))

    # 2. Criar silver.dim_business
    conn.execute(DIM_BUSINESS_SQL)
    logger.info("Tabela silver.dim_business criada")
