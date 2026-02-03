-- dim_property: carga INCREMENTAL por EffectiveDate (apenas bronze com EffectiveDate > max da fato) e id (só novos ids).
INSERT INTO marteloai.silver.dim_property
WITH max_date AS (
    SELECT coalesce(max(effective_date), '1900-01-01'::date) AS md FROM marteloai.silver.fact_permit
),
new_bronze AS (
    SELECT r.* FROM marteloai.bronze.roofing r CROSS JOIN max_date WHERE r.EffectiveDate > max_date.md
),
dedup AS (
    SELECT
        coalesce(ATTOMID::varchar, hash(PropertyAddressFull || '|' || PropertyAddressCity || '|' || PropertyAddressZIP)::varchar) AS id,
        PropertyAddressFull   AS address_full,
        PropertyAddressCity   AS city,
        PropertyAddressState  AS state,
        PropertyAddressZIP    AS zip,
        CountyName            AS county_name,
        StateCountyFIPS       AS state_county_fips,
        PropertyUseGroup      AS property_use_group,
        PropertyUseStandardized AS property_use_standardized,
        PropertyUseMuni       AS property_use_muni,
        AreaBuilding         AS area_building,
        Area1stFloor         AS area_1st_floor,
        UnitsCount           AS units_count,
        StoriesCount         AS stories_count,
        AssessorLastSaleAmount AS assessor_last_sale_amount,
        Construction         AS construction,
        StructureStyle       AS structure_style,
        Exterior1Code        AS exterior_1_code,
        LegalDescription     AS legal_description,
        RoofMaterial         AS roof_material,
        RoofConstruction     AS roof_construction,
        ZonedCodeLocal       AS zoned_code_local,
        ROW_NUMBER() OVER (
            PARTITION BY coalesce(ATTOMID::varchar, hash(PropertyAddressFull || '|' || PropertyAddressCity || '|' || PropertyAddressZIP)::varchar)
            ORDER BY EffectiveDate DESC NULLS LAST
        ) AS rn
    FROM new_bronze
    WHERE (ATTOMID IS NOT NULL) OR (PropertyAddressFull IS NOT NULL AND trim(PropertyAddressFull) != '')
),
property AS (
    SELECT
        id, address_full, city, state, zip, county_name, state_county_fips,
        property_use_group, property_use_standardized, property_use_muni,
        area_building, area_1st_floor, units_count, stories_count, assessor_last_sale_amount,
        construction, structure_style, exterior_1_code, legal_description,
        roof_material, roof_construction, zoned_code_local
    FROM dedup
    WHERE rn = 1
),
enriched AS (
    SELECT
        p.id,
        p.address_full,
        coalesce(ucase(trim(geo.ste_name)), p.city)     AS city,
        coalesce(ucase(trim(geo.stusps_code)), p.state) AS state,
        p.zip,
        coalesce(ucase(trim(geo.primary_coty_name)), p.county_name) AS county_name,
        p.state_county_fips,
        p.property_use_group,
        p.property_use_standardized,
        p.property_use_muni,
        p.area_building,
        p.area_1st_floor,
        p.units_count,
        p.stories_count,
        p.assessor_last_sale_amount,
        p.construction,
        p.structure_style,
        p.exterior_1_code,
        p.legal_description,
        p.roof_material,
        p.roof_construction,
        p.zoned_code_local,
        ucase(trim(geo.stusps_code))     AS geo_stusps_code,
        ucase(trim(geo.ste_name))        AS geo_ste_name,
        ucase(trim(geo.zcta))            AS geo_zcta,
        ucase(trim(geo.primary_coty_code))   AS geo_primary_coty_code,
        ucase(trim(geo.primary_coty_name))   AS geo_primary_coty_name,
        geo.population                   AS geo_population,
        geo.density                      AS geo_density,
        ucase(trim(geo.timezone))        AS geo_timezone,
        geo.geo_point_2d                 AS geo_point_2d
    FROM property p
    LEFT JOIN marteloai.bronze.usa_geo_ref geo ON ucase(trim(p.zip::varchar)) = ucase(trim(geo.zcta))
    QUALIFY ROW_NUMBER() OVER (PARTITION BY p.id ORDER BY geo.primary_coty_code NULLS LAST) = 1
)
SELECT e.* FROM enriched e
WHERE e.id NOT IN (SELECT id FROM marteloai.silver.dim_property);
