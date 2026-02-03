-- fact_permit: tabela fato no grain BuildingPermitID (uma linha por permit×propriedade).
-- FKs alinhados às chaves das dimensões (mesma expressão de id em cada dim).
-- dim_business.id = hash(fc_normalize_business_name(ucase(BusinessName)))
-- dim_property.id = coalesce(ATTOMID::varchar, hash(PropertyAddressFull||'|'||PropertyAddressCity||'|'||PropertyAddressZIP)::varchar)
-- dim_owner.id = hash(ucase(trim(PartyOwner1NameFull))) quando nome preenchido
-- dim_permit_type.id = hash(primeiro_item(split(Type,';')) || '|' || SubType)
-- dim_date.id = date_key (YYYYMMDD inteiro)
CREATE OR REPLACE TABLE silver.fact_permit AS
SELECT
    -- business_id: igual a silver.dim_business.id
    hash(marteloai.silver.fc_normalize_business_name(ucase(BusinessName))) AS business_id,
    -- property_id: igual a silver.dim_property.id
    coalesce(ATTOMID::varchar, hash(PropertyAddressFull || '|' || PropertyAddressCity || '|' || PropertyAddressZIP)::varchar) AS property_id,
    -- owner_id: igual a silver.dim_owner.id (hash do nome normalizado; null se owner vazio)
    CASE
        WHEN PartyOwner1NameFull IS NOT NULL AND trim(PartyOwner1NameFull::varchar) != ''
        THEN hash(ucase(trim(PartyOwner1NameFull::varchar)))
        ELSE NULL
    END AS owner_id,
    -- permit_type_id: igual a silver.dim_permit_type.id (primeiro tipo do split + sub_type)
    hash(concat(coalesce(list_element(split("Type", ';'), 1), ''), '|', coalesce(SubType::varchar, ''))) AS permit_type_id,
    -- date_id: igual a silver.dim_date.id (YYYYMMDD inteiro para JOIN com dim_date)
    cast(strftime(cast(EffectiveDate AS date), '%Y%m%d') AS integer) AS date_id,
    -- Chaves degeneradas
    BuildingPermitID AS building_permit_id,
    PermitNumber     AS permit_number,
    EffectiveDate    AS effective_date,
    -- Zipcode da propriedade (para análises por CEP / cruzamento com dim_address)
    PropertyAddressZIP AS zipcode,
    -- Códigos (degenerados / atributos do permit×propriedade)
    AssessorLastSaleAmount AS assessor_last_sale_amount,
    UnitsCount              AS units_count,
    StoriesCount            AS stories_count,
    RoofMaterial            AS roof_material,
    RoofConstruction         AS roof_construction,
    Construction             AS construction,
    StructureStyle           AS structure_style,
    -- Medidas
    JobValue AS job_value,
    Fees     AS fees
FROM marteloai.bronze.roofing;
