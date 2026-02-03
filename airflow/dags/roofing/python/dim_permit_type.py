"""
Script completo de criação de silver.dim_permit_type:
1. Query bronze (distinct hash(Type), unnest(split(Type,';')), SubType)
2. Aplica fc_normalize_permit_type para obter group
3. Cria silver.dim_permit_type com colunas id, type, sub_type, group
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

    # 1. Building – New Construction
    if "NEW" in u and "BUILD" in u:
        return {
            "group": "BUILDING_NEW",
            "description": "New building construction (residential or commercial)",
        }

    # 2. Building – Additions
    if "ADDITION" in u:
        return {
            "group": "BUILDING_ADDITION",
            "description": "Building additions and expansions",
        }

    # 3. Building – Remodel / Renovation
    if "REMODEL" in u or "RENOVATION" in u or "ALTERATION" in u:
        return {
            "group": "BUILDING_REMODEL",
            "description": "Building remodels, renovations, and alterations",
        }

    # 4. Building – Maintenance & Repair
    if "MAINTENANCE" in u or "REPAIR" in u:
        return {
            "group": "BUILDING_MAINTENANCE",
            "description": "Minor building maintenance and repairs",
        }

    # 5. Demolition
    if "DEMOLITION" in u:
        return {
            "group": "DEMOLITION",
            "description": "Partial or full demolition permits",
        }

    # 6. Roofing
    if "ROOF" in u:
        return {
            "group": "ROOFING",
            "description": "Roof installation, replacement, or repair",
        }

    # 7. Mechanical / HVAC
    if "MECHANICAL" in u or "HVAC" in u or "AIR CONDITION" in u:
        return {
            "group": "MECHANICAL",
            "description": "Mechanical and HVAC systems",
        }

    # 8. Electrical
    if "ELECTRICAL" in u or "ELECTRIC" in u:
        return {
            "group": "ELECTRICAL",
            "description": "Electrical installations and modifications",
        }

    # 9. Plumbing
    if "PLUMB" in u:
        return {
            "group": "PLUMBING",
            "description": "Plumbing systems and piping",
        }

    # 10. Solar & Energy
    if "SOLAR" in u or "PHOTOVOLTAIC" in u or "RADON" in u:
        return {
            "group": "SOLAR_ENERGY",
            "description": "Solar panels and energy-related systems",
        }

    # 11. Windows & Doors
    if "WINDOW" in u or "DOOR" in u or "SHUTTER" in u:
        return {
            "group": "WINDOWS_DOORS",
            "description": "Windows, doors, shutters, and openings",
        }

    # 12. Accessory Structures
    if "SHED" in u or "GAZEBO" in u or "SCREEN ENCLOSURE" in u or "AWNING" in u:
        return {
            "group": "ACCESSORY_STRUCTURE",
            "description": "Accessory and detached structures",
        }

    # 13. Site Work / Civil
    if "SITE" in u or "DRAINAGE" in u or "STREET" in u or "UTILITY" in u:
        return {
            "group": "SITE_WORK",
            "description": "Site work, civil, and public works",
        }

    # 14. Zoning & Land Use
    if "ZONING" in u or "LAND USE" in u or "REZON" in u:
        return {
            "group": "ZONING",
            "description": "Zoning and land use permits",
        }

    # 15. Revisions
    if "REVISION" in u or "CHANGE" in u:
        return {
            "group": "REVISION",
            "description": "Permit revisions and plan changes",
        }

    # 16. Trade Sub-Permits
    if "SUB" in u or "TRADE" in u:
        return {
            "group": "SUB_PERMIT",
            "description": "Trade and sub-permits",
        }

    # 17. Specialty / Commercial
    if "RESTAURANT" in u or "COMMERCIAL" in u or "RESEARCH" in u:
        return {
            "group": "SPECIALTY_COMMERCIAL",
            "description": "Specialty and commercial use permits",
        }

    # 18. Administrative
    if "STOP WORK" in u or "LEGACY" in u or "ADMIN" in u:
        return {
            "group": "ADMINISTRATIVE",
            "description": "Administrative and legacy permits",
        }

    # Fallback
    return {
        "group": "OTHER",
        "description": "Other or uncategorized permit types",
    }


def run(conn) -> None:
    # id = hash(type || '|' || sub_type) por linha (igual à fact_permit.permit_type_id)
    sql = """
        SELECT DISTINCT
            trim(u.p) AS permit_type,
            r.SubType AS sub_type
        FROM marteloai.bronze.roofing r,
             unnest(split(coalesce(r."Type", ''), ';')) AS u(p)
        WHERE trim(u.p) != '' OR r.SubType IS NOT NULL
        ORDER BY 1, 2
    """
    df = conn.execute(sql).fetch_df()
    df["group"] = df["permit_type"].apply(
        lambda x: fc_normalize_permit_type(x)["group"]
    )
    df["type"] = df["permit_type"]
    df_final = df[["type", "sub_type", "group"]]
    conn.register("dim_pt_df", df_final)
    conn.execute(
        "CREATE OR REPLACE TABLE marteloai.silver.dim_permit_type AS "
        "SELECT hash(concat(coalesce(type, ''), '|', coalesce(cast(sub_type AS varchar), ''))) AS id, "
        'type, sub_type, "group" FROM dim_pt_df'
    )
    logger.info("Tabela silver.dim_permit_type criada com %d linhas", len(df_final))
