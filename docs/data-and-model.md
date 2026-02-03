# Data and Silver model

## Parquet File Data Description

The dataset represents **roofing building permits (2022+)** in the selected counties, with

- **Permit-level info:** ID, type, subtype, status, effective date, description, job value, fees, contractor.
- **Assessor-level info (if available):** property size, use, owner names, ownership type, assessed value, construction/roof details, zoning, etc.

The dataset combines recent roofing permits with property attributes, enabling market analysis, contractor profiling, and comparisons between declared job values and assessed values.

---

## Parquet File Structure

| Column | Description |
|--------|-------------|
| `BuildingPermitID` | Permit Property identifier |
| `PermitNumber` | Official permit number |
| `ATTOMID` | Property reference ID (key to join assessor data) |
| `PropertyAddressFull`, `PropertyAddressCity`, `PropertyAddressState`, `PropertyAddressZIP` | Property address fields |
| `CountyName`, `StateCountyFIPS` | County name and FIPS code |
| `Type`, `SubType` | Type and subtype of project |
| `Status` | Status (issued, finaled, etc.) |
| `EffectiveDate` | Issue or effective date |
| `Description` | Textual description of the project |
| `JobValue` | Declared job value |
| `Fees` | Associated fees |
| `BusinessName` | Contractor or applicant company |
| `roof` | Indicator if project was classified as roofing (always 1 in this dataset) |
| `AreaBuilding`, `Area1stFloor` | Building area and first floor area |
| `PropertyUseGroup`, `PropertyUseStandardized`, `PropertyUseMuni` | Property use classifications |
| `PartyOwner1*`, `PartyOwner2*` | Owner details (full name, decomposed parts) |
| `OwnerTypeDescription1`, `OwnerTypeDescription2` | Owner type (individual, trust, company, etc.) |
| `TrustDescription`, `CompanyFlag` | Indicators of trust/company ownership |
| `ContactOwnerMail*` | Mailing address of the owner |
| `AssessorLastSaleAmount` | Last sale amount recorded |
| `Construction`, `StructureStyle`, `Exterior1Code` | Construction and structure details |
| `RoofMaterial`, `RoofConstruction` | Roof materials and construction |
| `UnitsCount`, `StoriesCount` | Number of units and stories |
| `ZonedCodeLocal` | Local zoning code |
| `LegalDescription` | Legal description of the property |

---

## Data sources

- **Permits (roofing):** Parquet of roofing permits (2022+), provided in the challenge.
- **Geographic reference (USA Zip Codes):** table `bronze.usa_geo_ref`, loaded from file `georef-united-states-of-america-zc-point.parquet`.  
  **Source:** [US Zip Codes Points - United States of America](https://public.opendatasoft.com/explore/dataset/georef-united-states-of-america-zc-point/export/?flg=en-us), Opendatasoft geographic repository. Contains most USPS zip codes with coordinates (lat/long), built from U.S. Postal Service™, U.S. Census Bureau, National Weather Service, American Community Survey, and IRS.  
  **Dataset identifier:** `georef-united-states-of-america-zc-point`.

---

## Data model (Silver – dimensional)

The model identifies the case entities: **permits**, **properties**, **property owners**, and **businesses**, in star schema format for analysis (market analysis, contractor profiling, job value vs assessed value).

| Entity | Silver table | Description |
|--------|--------------|-------------|
| **Business** | `dim_business` | Contractor/applicant (normalized name, cluster, license, structure). |
| **Property** | `dim_property` | Property (address, use, area, construction, roof, zoning, assessor value). |
| **Owner** | `dim_owner` | Owner (name, type) and mailing address (mail_*). |
| **Permit** | `dim_permit` | One row per permit (permit_number, status, type, subtype, description, group). |
| **Date** | `dim_date` | Date spine (year, month, US federal holidays). |
| **Address** | `dim_address` | Geographic reference by ZCTA (stusps_code, zcta, primary_coty_code). |
| **Fact** | `fact_permit` | One row per permit×property: FKs (`business_id`, `property_id`, `owner_id`, `permit_id`, `date_id`), degenerate keys (`permit_number`, `effective_date`), and measures (`job_value`, `fees`). |

Analyses are done by JOINing the fact table with the dimensions (e.g., sum of `job_value` by business, by property, by permit type).

---

## Load type and techniques per table

For each silver table, the following describes the **load strategy** (full vs incremental), **normalization**, **deduplication**, and **techniques** applied (e.g. `QUALIFY`, fuzzy matching, `ROW_NUMBER`).

| Table | Load type | Normalization | Deduplication | Technique |
|-------|-----------|----------------|----------------|-----------|
| **dim_business** | **Full** | Business name: `fc_normalize_business_name` (UPPER, trim, remove license and structure tokens). License: `fc_get_business_license` (regex `C[CMARBG]C[0-9]+`). Structure: `fc_get_business_structure` (regex for INC, LLC, LTD, CORP, CO). | One row per normalized name; clusters merge duplicates. | **Fuzzy matching** (RapidFuzz: `token_set_ratio`, `token_sort_ratio`, `WRatio` with threshold 90) + **NetworkX** connected components to build business groups; `first_value(license)` / `first_value(structure)` per group. |
| **dim_date** | **Full** | N/A (synthetic calendar). | One row per calendar day. | **Date spine** (Python): range 2020–2030; attributes `year`, `month`, `day`, `weekday`, etc.; **US federal holidays** (e.g. MLK Day, Presidents Day, Memorial Day, Juneteenth, Independence Day, Labor Day, Thanksgiving, Christmas) via helper functions. |
| **dim_permit** | **Full** | Type/subtype: `fc_normalize_permit_type` (Python) maps raw type string to `group` and `description` (e.g. ROOFING, BUILDING_REMODEL, MECHANICAL). | One row per permit (`BuildingPermitID`). | Rule-based **classification** (keyword matching: NEW, ADDITION, REMODEL, ROOF, HVAC, etc.) to assign `group` and `description`. |
| **dim_owner** | **Incremental** (by `EffectiveDate` &gt; max fact + new ids) | UPPER + trim on name, trust, owner_type; `company_flag` from regex `(LLC|LTD|CORP|INC)` or `CompanyFlag`. Owner type set to BUSINESS/INDIVIDUAL from `company_flag`. Mail/geo enriched from `usa_geo_ref` by ZIP. | One row per owner id (hash of normalized full name). | **QUALIFY** `ROW_NUMBER() OVER (PARTITION BY n.id ORDER BY n.full_name NULLS LAST) = 1` after geo join to keep one row per id. Insert only `WHERE id NOT IN (SELECT id FROM dim_owner)`. |
| **dim_address** | **Full** (replace from `usa_geo_ref`) | UPPER + trim on `stusps_code`, `ste_name`, `zcta`, `primary_coty_code`, etc. Id = `hash(ucase(trim(zip_code)))`. | One row per geographic id (same zip/geo can appear multiple times in source). | **SELECT DISTINCT** on id and attributes so `usa_geo_ref` duplicates (same stusps_code, zcta, primary_coty_code) collapse to one row. |
| **dim_property** | **Incremental** (by `EffectiveDate` &gt; max fact + new ids) | Id = `ATTOMID` or hash of (address_full \| city \| zip). Geo enrichment: coalesce city/state/county from `usa_geo_ref` by ZIP. | One row per property id; keep latest by date when multiple bronze rows. | **ROW_NUMBER()** `OVER (PARTITION BY id ORDER BY EffectiveDate DESC)` then `WHERE rn = 1`; then **QUALIFY** `ROW_NUMBER() OVER (PARTITION BY p.id ORDER BY geo.primary_coty_code NULLS LAST) = 1` after geo join. Insert only `WHERE id NOT IN (SELECT id FROM dim_property)`. |
| **fact_permit** | **Incremental** (by `building_permit_id` + `effective_date`) | `business_id` = hash of `fc_normalize_business_name(first contractor from BusinessName)`. `owner_id` = hash of UPPER+trim full name (or NULL). | One row per permit per effective date. | **NOT EXISTS** filter: insert only when `(permit_id, effective_date)` not already in `fact_permit`. FKs from dimensions (business, property, owner, permit, date). |

- **Full load:** table is replaced or fully rebuilt from source (e.g. dim_business, dim_date, dim_permit, dim_address from `usa_geo_ref` with dedup).
- **Incremental:** only new or changed data is inserted, using a high-water mark (e.g. max `effective_date` from fact) and/or “id not in dimension” checks; deduplication and QUALIFY ensure one row per business key.
