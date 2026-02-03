"""
Script completo de criação de silver.dim_permit:
Uma linha por permit (id = BuildingPermitID) com permit_number, status, type, subtype, description e group.
Carga incremental por EffectiveDate e id.
"""

from __future__ import annotations

import logging

logger = logging.getLogger(__name__)


def fc_normalize_permit_type(permit_type: str | None) -> dict[str, str]:
    """
    Classifica o tipo de permissão em um grupo e descrição.
    Ordem dos WHEN importa: o primeiro match vence.
    """
    if permit_type is None:
        return {"group": "OTHER", "description": "Other or uncategorized permit types"}

    u = (permit_type or "").upper()

    if "NEW" in u and "BUILD" in u:
        return {"group": "BUILDING_NEW", "description": "New building construction (residential or commercial)"}
    if "ADDITION" in u:
        return {"group": "BUILDING_ADDITION", "description": "Building additions and expansions"}
    if "REMODEL" in u or "RENOVATION" in u or "ALTERATION" in u:
        return {"group": "BUILDING_REMODEL", "description": "Building remodels, renovations, and alterations"}
    if "MAINTENANCE" in u or "REPAIR" in u:
        return {"group": "BUILDING_MAINTENANCE", "description": "Minor building maintenance and repairs"}
    if "DEMOLITION" in u:
        return {"group": "DEMOLITION", "description": "Partial or full demolition permits"}
    if "ROOF" in u:
        return {"group": "ROOFING", "description": "Roof installation, replacement, or repair"}
    if "MECHANICAL" in u or "HVAC" in u or "AIR CONDITION" in u:
        return {"group": "MECHANICAL", "description": "Mechanical and HVAC systems"}
    if "ELECTRICAL" in u or "ELECTRIC" in u:
        return {"group": "ELECTRICAL", "description": "Electrical installations and modifications"}
    if "PLUMB" in u:
        return {"group": "PLUMBING", "description": "Plumbing systems and piping"}
    if "SOLAR" in u or "PHOTOVOLTAIC" in u or "RADON" in u:
        return {"group": "SOLAR_ENERGY", "description": "Solar panels and energy-related systems"}
    if "WINDOW" in u or "DOOR" in u or "SHUTTER" in u:
        return {"group": "WINDOWS_DOORS", "description": "Windows, doors, shutters, and openings"}
    if "SHED" in u or "GAZEBO" in u or "SCREEN ENCLOSURE" in u or "AWNING" in u:
        return {"group": "ACCESSORY_STRUCTURE", "description": "Accessory and detached structures"}
    if "SITE" in u or "DRAINAGE" in u or "STREET" in u or "UTILITY" in u:
        return {"group": "SITE_WORK", "description": "Site work, civil, and public works"}
    if "ZONING" in u or "LAND USE" in u or "REZON" in u:
        return {"group": "ZONING", "description": "Zoning and land use permits"}
    if "REVISION" in u or "CHANGE" in u:
        return {"group": "REVISION", "description": "Permit revisions and plan changes"}
    if "SUB" in u or "TRADE" in u:
        return {"group": "SUB_PERMIT", "description": "Trade and sub-permits"}
    if "RESTAURANT" in u or "COMMERCIAL" in u or "RESEARCH" in u:
        return {"group": "SPECIALTY_COMMERCIAL", "description": "Specialty and commercial use permits"}
    if "STOP WORK" in u or "LEGACY" in u or "ADMIN" in u:
        return {"group": "ADMINISTRATIVE", "description": "Administrative and legacy permits"}

    return {"group": "OTHER", "description": "Other or uncategorized permit types"}


def run(conn) -> None:
    # Carga INCREMENTAL: bronze com EffectiveDate > max(effective_date) da fato; insere só ids novos (BuildingPermitID).
    sql = """
        WITH max_date AS (
            SELECT coalesce(max(effective_date), '1900-01-01'::date) AS md FROM marteloai.silver.fact_permit
        ),
        new_bronze AS (
            SELECT r.* FROM marteloai.bronze.roofing r CROSS JOIN max_date WHERE r.EffectiveDate > max_date.md
        )
        SELECT
            BuildingPermitID AS building_permit_id,
            PermitNumber     AS permit_number,
            Status           AS status,
            trim(list_element(split(coalesce("Type", ''), ';'), 1)) AS type_first,
            "Type"           AS type_full,
            SubType          AS sub_type,
            "Description"    AS description
        FROM new_bronze
        ORDER BY BuildingPermitID
    """
    df = conn.execute(sql).fetch_df()
    if df.empty:
        logger.info("Nenhum registro novo para silver.dim_permit")
        return

    # Normalizar type (primeiro item do split) para group e description
    type_str = df["type_first"].fillna("").astype(str).str.strip()
    df["type"] = type_str
    df["group"] = type_str.apply(lambda x: fc_normalize_permit_type(x)["group"])
    df["description"] = df["description"].fillna("").astype(str)
    df["status"] = df["status"].fillna("").astype(str)
    df["sub_type"] = df["sub_type"].fillna("").astype(str)
    df["permit_number"] = df["permit_number"].fillna("").astype(str)
    df["id"] = df["building_permit_id"].astype(str)

    conn.register("dim_permit_df", df)
    conn.execute("""
        INSERT INTO marteloai.silver.dim_permit (id, permit_number, status, type, subtype, description, "group")
        SELECT id, permit_number, status, type, sub_type, description, "group"
        FROM dim_permit_df
        WHERE id NOT IN (SELECT id FROM marteloai.silver.dim_permit)
    """)
    logger.info("Carga incremental silver.dim_permit: %d linhas consideradas", len(df))
