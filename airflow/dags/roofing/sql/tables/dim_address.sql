-- dim_address: carga INCREMENTAL por id (apenas registros de usa_geo_ref que ainda não existem em silver).
-- Deduplica por id: usa_geo_ref pode ter várias linhas com mesmo (stusps_code, zcta, primary_coty_code).
create or replace table marteloai.silver.dim_address as
SELECT DISTINCT
    hash(ucase(trim(zip_code)))::varchar AS id,
    zip_code AS zipcode,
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