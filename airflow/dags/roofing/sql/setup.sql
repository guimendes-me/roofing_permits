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