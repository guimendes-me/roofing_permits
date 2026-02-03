--Extensions
INSTALL spatial;
LOAD spatial;

--Schemas
CREATE SCHEMA IF NOT EXISTS bronze;
CREATE SCHEMA IF NOT EXISTS silver;
CREATE SCHEMA IF NOT EXISTS gold;

--Functions
CREATE OR REPLACE FUNCTION marteloai.silver.fc_get_business_license(business_name) AS 
  trim(regexp_extract(ucase(business_name), '(C[CMARBG]C[0-9]+)'))
  ;

CREATE OR REPLACE FUNCTION marteloai.silver.fc_get_business_structure(business_name) AS 
trim(regexp_extract(ucase(business_name) || ' ', ' (IN|INC|LLC|LTD|CORP|CO) '))
;

CREATE OR REPLACE FUNCTION marteloai.silver.fc_normalize_business_name(business_name) AS 
trim(
  replace(
    replace(ucase(business_name) || ' ', silver.fc_get_business_structure(ucase(business_name)), ''),
    silver.fc_get_business_license(ucase(business_name)),
    ''
  )
)   
;

-- -----------------------------------------------------------------------------
-- Tabelas silver (estrutura vazia para cargas incrementais; dim_business full no Python)
-- -----------------------------------------------------------------------------

-- fact_permit: fato por permit (id + effective_date para incremental)
CREATE TABLE IF NOT EXISTS marteloai.silver.fact_permit (
    business_id BIGINT,
    property_id VARCHAR,
    owner_id BIGINT,
    permit_id VARCHAR,
    date_id INTEGER,
    building_permit_id VARCHAR,
    permit_number VARCHAR,
    effective_date DATE,
    zipcode VARCHAR,
    assessor_last_sale_amount DOUBLE,
    units_count INTEGER,
    stories_count INTEGER,
    roof_material VARCHAR,
    roof_construction VARCHAR,
    construction VARCHAR,
    structure_style VARCHAR,
    job_value DOUBLE,
    fees DOUBLE
);

-- dim_property: uma linha por propriedade (id para incremental)
CREATE TABLE IF NOT EXISTS marteloai.silver.dim_property (
    id VARCHAR PRIMARY KEY,
    address_full VARCHAR,
    city VARCHAR,
    state VARCHAR,
    zip VARCHAR,
    county_name VARCHAR,
    state_county_fips VARCHAR,
    property_use_group VARCHAR,
    property_use_standardized VARCHAR,
    property_use_muni VARCHAR,
    area_building DOUBLE,
    area_1st_floor DOUBLE,
    units_count INTEGER,
    stories_count INTEGER,
    assessor_last_sale_amount DOUBLE,
    construction VARCHAR,
    structure_style VARCHAR,
    exterior_1_code VARCHAR,
    legal_description VARCHAR,
    roof_material VARCHAR,
    roof_construction VARCHAR,
    zoned_code_local VARCHAR,
    geo_stusps_code VARCHAR,
    geo_ste_name VARCHAR,
    geo_zcta VARCHAR,
    geo_primary_coty_code VARCHAR,
    geo_primary_coty_name VARCHAR,
    geo_population INTEGER,
    geo_density DOUBLE,
    geo_timezone VARCHAR,
    geo_point_2d GEOMETRY
);

-- dim_owner: uma linha por proprietário (id para incremental)
CREATE TABLE IF NOT EXISTS marteloai.silver.dim_owner (
    id BIGINT PRIMARY KEY,
    full_name VARCHAR,
    first_name VARCHAR,
    middle_name VARCHAR,
    last_name VARCHAR,
    trust_description VARCHAR,
    owner_type_description VARCHAR,
    mail_address_full VARCHAR,
    mail_zip VARCHAR,
    mail_city VARCHAR,
    mail_state VARCHAR,
    mail_county VARCHAR,
    mail_fips VARCHAR,
    stusps_code VARCHAR,
    ste_name VARCHAR,
    zcta VARCHAR,
    parent_zcta VARCHAR,
    population INTEGER,
    density DOUBLE,
    primary_coty_code VARCHAR,
    primary_coty_name VARCHAR,
    county_weights VARCHAR,
    coty_name VARCHAR,
    cty_code VARCHAR,
    imprecise VARCHAR,
    military VARCHAR,
    timezone VARCHAR,
    geo_point_2d GEOMETRY
);

-- dim_address: referência geográfica por ZCTA (id para incremental)
CREATE TABLE IF NOT EXISTS marteloai.silver.dim_address (
    id BIGINT PRIMARY KEY,
    stusps_code VARCHAR,
    ste_name VARCHAR,
    zcta VARCHAR,
    parent_zcta VARCHAR,
    population INTEGER,
    density DOUBLE,
    primary_coty_code VARCHAR,
    primary_coty_name VARCHAR,
    county_weights VARCHAR,
    coty_name VARCHAR,
    cty_code VARCHAR,
    imprecise VARCHAR,
    military VARCHAR,
    timezone VARCHAR,
    geo_point_2d GEOMETRY
);

-- dim_permit: uma linha por permit (id = BuildingPermitID; incremental por id + EffectiveDate)
CREATE TABLE IF NOT EXISTS marteloai.silver.dim_permit (
    id VARCHAR PRIMARY KEY,
    permit_number VARCHAR,
    status VARCHAR,
    type VARCHAR,
    subtype VARCHAR,
    description VARCHAR,
    "group" VARCHAR
);

-- dim_date: espinha de datas (full replace no Python; estrutura para compatibilidade)
CREATE TABLE IF NOT EXISTS marteloai.silver.dim_date (
    id INTEGER PRIMARY KEY,
    date_key INTEGER,
    full_date DATE,
    year INTEGER,
    month INTEGER,
    day INTEGER,
    day_of_week INTEGER,
    day_of_week_name VARCHAR,
    week_of_year INTEGER,
    quarter INTEGER,
    is_weekend BOOLEAN,
    is_holiday BOOLEAN,
    holiday_name VARCHAR
);