-- dim_owner: uma linha por proprietário (id = hash do nome normalizado).
-- Inclui atributos do titular e endereço de correspondência (ex-dim_address incorporado).
CREATE OR REPLACE TABLE silver.dim_owner AS
WITH base AS (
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
        ContactOwnerMailingCounty    AS mail_county,
        ContactOwnerMailingFIPS       AS mail_fips
    FROM marteloai.bronze.roofing
    WHERE PartyOwner1NameFull IS NOT NULL AND trim(PartyOwner1NameFull::varchar) != ''
),
normalized AS (
    SELECT
        hash(ucase(trim(name_full_raw::varchar))) AS id,
        ucase(trim(name_full_raw::varchar))       AS full_name,
        ucase(trim(name_first_raw::varchar))     AS first_name,
        ucase(trim(name_middle_raw::varchar))    AS middle_name,
        ucase(trim(name_last_raw::varchar))      AS last_name,
        ucase(trim(trust_description_raw::varchar))   AS trust_description,
        ucase(trim(owner_type_description_raw::varchar)) AS owner_type_description,
        if(
          regexp_matches(full_name, ' (LLC|LTD|CORP|INC) ') or ucase(trim(company_flag_raw::varchar)) = 'Y',
          true,
          false
        ) as company_flag,
        mail_address_full,
        mail_city,
        mail_state,
        mail_zip,
        mail_county,
        mail_fips
    FROM base
)
SELECT DISTINCT
    id,
    full_name,
    first_name,
    middle_name,
    last_name,
    trust_description,
    if(company_flag, 'BUSINESS', 'INDIVIDUAL') AS owner_type_description,
    mail_address_full,
    mail_zip,
    coalesce(ucase(geo_ref.usps_city), mail_city) as mail_city,
    coalesce(ucase(stusps_code), mail_state)  as mail_state,
    coalesce(ucase(geo_ref.primary_coty_name), mail_county) as mail_county,
    geo_ref.*
FROM normalized nmlzd
LEFT JOIN bronze.usa_geo_ref geo_ref
  on nmlzd.mail_zip = geo_ref.zip_code
QUALIFY ROW_NUMBER() OVER (PARTITION BY id ORDER BY full_name NULLS LAST) = 1
ORDER BY id