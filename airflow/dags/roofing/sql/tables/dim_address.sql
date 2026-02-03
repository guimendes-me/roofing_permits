-- dim_address: referência geográfica por ZCTA (Zip Code Tabulation Area).
-- Fonte: bronze.usa_geo_ref (georef-united-states-of-america-zc-point).
-- Campos texto padronizados em uppercase (ucase).
CREATE OR REPLACE TABLE silver.dim_address AS
SELECT
    hash(
        coalesce(ucase(trim(stusps_code)), '') || '|' ||
        coalesce(ucase(trim(zcta)), '') || '|' ||
        coalesce(ucase(trim(primary_coty_code)), '')
    ) AS id,
    ucase(trim(stusps_code))     AS stusps_code,
    ucase(trim(ste_name))        AS ste_name,
    ucase(trim(zcta))            AS zcta,
    ucase(trim(parent_zcta))     AS parent_zcta,
    population,
    density,
    ucase(trim(primary_coty_code))   AS primary_coty_code,
    ucase(trim(primary_coty_name))   AS primary_coty_name,
    ucase(trim(county_weights))      AS county_weights,
    ucase(trim(coty_name))           AS coty_name,
    ucase(trim(cty_code))             AS cty_code,
    ucase(trim(imprecise))            AS imprecise,
    ucase(trim(military))             AS military,
    ucase(trim(timezone))             AS timezone,
    geo_point_2d
FROM marteloai.bronze.usa_geo_ref
ORDER BY stusps_code, zcta, primary_coty_code;
