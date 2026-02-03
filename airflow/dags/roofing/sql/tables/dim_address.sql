-- dim_address: carga INCREMENTAL por id (apenas registros de usa_geo_ref que ainda não existem em silver).
INSERT INTO marteloai.silver.dim_address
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
    ucase(trim(cty_code))            AS cty_code,
    ucase(trim(imprecise))           AS imprecise,
    ucase(trim(military))            AS military,
    ucase(trim(timezone))           AS timezone,
    geo_point_2d
FROM marteloai.bronze.usa_geo_ref g
WHERE hash(
    coalesce(ucase(trim(g.stusps_code)), '') || '|' ||
    coalesce(ucase(trim(g.zcta)), '') || '|' ||
    coalesce(ucase(trim(g.primary_coty_code)), '')
) NOT IN (SELECT id FROM marteloai.silver.dim_address);
