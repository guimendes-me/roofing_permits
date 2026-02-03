-- fact_permit: carga INCREMENTAL por (building_permit_id, effective_date).
-- permit_id = BuildingPermitID (FK para silver.dim_permit.id).
INSERT INTO marteloai.silver.fact_permit
SELECT
    hash(marteloai.silver.fc_normalize_business_name(ucase(b.BusinessName))) AS business_id,
    coalesce(b.ATTOMID::varchar, hash(b.PropertyAddressFull || '|' || b.PropertyAddressCity || '|' || b.PropertyAddressZIP)::varchar) AS property_id,
    CASE
        WHEN b.PartyOwner1NameFull IS NOT NULL AND trim(b.PartyOwner1NameFull::varchar) != ''
        THEN hash(ucase(trim(b.PartyOwner1NameFull::varchar)))
        ELSE NULL
    END AS owner_id,
    b.BuildingPermitID::varchar AS permit_id,
    cast(strftime(cast(b.EffectiveDate AS date), '%Y%m%d') AS integer) AS date_id,
    b.BuildingPermitID AS building_permit_id,
    b.PermitNumber AS permit_number,
    b.EffectiveDate AS effective_date,
    b.PropertyAddressZIP AS zipcode,
    b.AssessorLastSaleAmount AS assessor_last_sale_amount,
    b.UnitsCount AS units_count,
    b.StoriesCount AS stories_count,
    b.RoofMaterial AS roof_material,
    b.RoofConstruction AS roof_construction,
    b.Construction AS construction,
    b.StructureStyle AS structure_style,
    b.JobValue AS job_value,
    b.Fees AS fees
FROM marteloai.bronze.roofing b
WHERE NOT EXISTS (
    SELECT 1 FROM marteloai.silver.fact_permit f
    WHERE f.building_permit_id = b.BuildingPermitID AND f.effective_date = b.EffectiveDate
);
