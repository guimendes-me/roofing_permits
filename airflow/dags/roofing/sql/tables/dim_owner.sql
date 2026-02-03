-- dim_owner: carga INCREMENTAL por EffectiveDate (apenas bronze com EffectiveDate > max da fato) e id (só novos ids).
INSERT INTO marteloai.silver.dim_owner (
    id, full_name, first_name, middle_name, last_name, trust_description, owner_type_description,
    mail_address_full, mail_zip, mail_city, mail_state, mail_county, mail_fips,
    stusps_code, ste_name, zcta, parent_zcta, population, density,
    primary_coty_code, primary_coty_name, county_weights, coty_name, cty_code,
    imprecise, military, timezone, geo_point_2d
)
WITH max_date AS (
    SELECT coalesce(max(effective_date), '1900-01-01'::date) AS md FROM marteloai.silver.fact_permit
),
new_bronze AS (
    SELECT r.* FROM marteloai.bronze.roofing r CROSS JOIN max_date WHERE r.EffectiveDate > max_date.md
),
base AS (
    SELECT
        PartyOwner1NameFull           AS name_full_raw,
        PartyOwner1NameFirst          AS name_first_raw,
        PartyOwner1NameMiddle         AS name_middle_raw,
        PartyOwner1NameLast           AS name_last_raw,
        TrustDescription              AS trust_description_raw,
        CompanyFlag                   AS company_flag_raw,
        OwnerTypeDescription1         AS owner_type_description_raw,
        ContactOwnerMailAddressFull   AS mail_address_full,
        ContactOwnerMailAddressCity   AS mail_city,
        ContactOwnerMailAddressState  AS mail_state,
        ContactOwnerMailAddressZIP    AS mail_zip,
        ContactOwnerMailingCounty     AS mail_county,
        ContactOwnerMailingFIPS       AS mail_fips
    FROM new_bronze
    WHERE PartyOwner1NameFull IS NOT NULL AND trim(PartyOwner1NameFull::varchar) != ''
),
normalized AS (
    SELECT
        hash(ucase(trim(name_full_raw::varchar)))::varchar AS id,
        ucase(trim(name_full_raw::varchar))       AS full_name,
        ucase(trim(name_first_raw::varchar))      AS first_name,
        ucase(trim(name_middle_raw::varchar))     AS middle_name,
        ucase(trim(name_last_raw::varchar))       AS last_name,
        ucase(trim(trust_description_raw::varchar))   AS trust_description,
        ucase(trim(owner_type_description_raw::varchar)) AS owner_type_description,
        if(
            regexp_matches(ucase(trim(name_full_raw::varchar)), ' (LLC|LTD|CORP|INC) ') OR ucase(trim(company_flag_raw::varchar)) = 'Y',
            true,
            false
        ) AS company_flag,
        mail_address_full,
        mail_city,
        mail_state,
        mail_zip,
        mail_county,
        mail_fips
    FROM base
),
with_geo AS (
    SELECT
        n.id,
        n.full_name,
        n.first_name,
        n.middle_name,
        n.last_name,
        n.trust_description,
        if(n.company_flag, 'BUSINESS', 'INDIVIDUAL') AS owner_type_description,
        n.mail_address_full,
        n.mail_zip,
        coalesce(ucase(trim(geo.ste_name)), n.mail_city)   AS mail_city,
        coalesce(ucase(trim(geo.stusps_code)), n.mail_state) AS mail_state,
        coalesce(ucase(trim(geo.primary_coty_name)), n.mail_county) AS mail_county,
        n.mail_fips,
        ucase(trim(geo.stusps_code))     AS stusps_code,
        ucase(trim(geo.ste_name))        AS ste_name,
        ucase(trim(geo.zcta))            AS zcta,
        ucase(trim(geo.parent_zcta))     AS parent_zcta,
        geo.population                   AS population,
        geo.density                      AS density,
        ucase(trim(geo.primary_coty_code))   AS primary_coty_code,
        ucase(trim(geo.primary_coty_name))   AS primary_coty_name,
        ucase(trim(geo.county_weights))      AS county_weights,
        ucase(trim(geo.coty_name))           AS coty_name,
        ucase(trim(geo.cty_code))            AS cty_code,
        ucase(trim(geo.imprecise))           AS imprecise,
        ucase(trim(geo.military))             AS military,
        ucase(trim(geo.timezone))            AS timezone,
        geo.geo_point_2d                     AS geo_point_2d
    FROM normalized n
    LEFT JOIN marteloai.bronze.usa_geo_ref geo ON n.mail_zip = geo.zcta
    QUALIFY ROW_NUMBER() OVER (PARTITION BY n.id ORDER BY n.full_name NULLS LAST) = 1
)
SELECT
    w.id,
    w.full_name,
    w.first_name,
    w.middle_name,
    w.last_name,
    w.trust_description,
    w.owner_type_description,
    w.mail_address_full,
    w.mail_zip,
    w.mail_city,
    w.mail_state,
    w.mail_county,
    w.mail_fips,
    w.stusps_code,
    w.ste_name,
    w.zcta,
    w.parent_zcta,
    w.population,
    w.density,
    w.primary_coty_code,
    w.primary_coty_name,
    w.county_weights,
    w.coty_name,
    w.cty_code,
    w.imprecise,
    w.military,
    w.timezone,
    w.geo_point_2d
FROM with_geo w
WHERE w.id NOT IN (SELECT id FROM marteloai.silver.dim_owner);
