# Data Engineer Challenge

## Introduction
This challenge is designed to evaluate your ability to work with real-world data pipelines, including ingestion, cleaning, deduplication, enrichment, and data modeling. You will start from a Parquet dataset representing **roofing building permits issued since 2022**, enriched with property assessor attributes.

The final goal is to model this raw data, generating/using unique IDs for different permits, business, owners and properties, implementing a **reproducible and incremental pipeline** to generate tables, following best practices in modern data engineering. Notice that the same business can be spelled in different ways

---

## Parquet File Data Description
The dataset represents  **roofing building permits (2022+)** in the selected counties, with

- **Permit-level info:** ID, type, subtype, status, effective date, description, job value, fees, contractor.  
- **Assessor-level info (if available):** property size, use, owner names, ownership type, assessed value, construction/roof details, zoning, etc.  

The dataset combines recent roofing permits with property attributes, enabling market analysis, contractor profiling, and comparisons between declared job values and assessed values.

---

## Parquet File Structure
Below is the table structure with field descriptions:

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

## Fontes de dados

- **Permits (roofing):** Parquet de alvarás de cobertura (2022+), fornecido no desafio.
- **Referência geográfica (USA Zip Codes):** tabela `bronze.usa_geo_ref`, carregada a partir do arquivo `georef-united-states-of-america-zc-point.parquet`.  
  **Fonte:** [US Zip Codes Points - United States of America](https://public.opendatasoft.com/explore/dataset/georef-united-states-of-america-zc-point/export/?flg=en-us), repositório geográfico Opendatasoft. Contém a maioria dos códigos postais USPS com coordenadas (lat/long), construído a partir de U.S. Postal Service™, U.S. Census Bureau, National Weather Service, American Community Survey e IRS.  
  **Identificador do dataset:** `georef-united-states-of-america-zc-point`.

---

## Data model (Silver – modelagem dimensional)

O modelo identifica as entidades do case: **permits**, **properties**, **property owners** e **businesses**, em formato estrela para análises (market analysis, contractor profiling, job value vs assessed value).

| Entidade | Tabela Silver | Descrição |
|----------|----------------|-----------|
| **Business** | `dim_business` | Contratante/aplicante (nome normalizado, cluster, license, structure). |
| **Property** | `dim_property` | Propriedade (endereço, uso, área, construção, teto, zoning, valor assessor). |
| **Owner** | `dim_owner` | Proprietário (nome, tipo) e endereço de correspondência (mail_*). |
| **Permit type** | `dim_permit_type` | Tipo de permissão (type, subtype, status). |
| **Fact** | `fact_permit` | Uma linha por permit×propriedade: FKs (`business_id`, `property_id`, `owner_id`, `permit_type_id`), chaves degeneradas (`building_permit_id`, `permit_number`, `effective_date`) e medidas (`job_value`, `fees`). |

As análises são feitas por JOIN da fato com as dimensões (ex.: soma de `job_value` por negócio, por propriedade, por tipo de permissão).

---

## What You Must Do
1. **Read the base Parquet file.**
2. **Create a data model** that identifies permits, properties, property owners and businesses.
3. **Run deduplication and cleaning** on roofing activity linked to property attributes.  
4. **Build a pipeline** that performs:
   - Cleaning  
   - Deduplication  
   - Incremental processing (both in data ingestion and data transformations)  
   - Reproducibility in any platform
5. **Apply the medallion architecture**:
   - Bronze layer (raw curated)  
   - Silver layer (cleaned and deduplicated)  

You are free to use any platform, framework, or programming language you prefer to address this challenge. Choose the tools that make you most productive and comfortable.

---

## Bonus Tasks
- Build basic **analytics or a dashboard** (your choice of tool) to visualize results.  
- Identify permits that represent **new constructions** (not additions or remodels).  

---

## Deliverables
- A **reproducible project** (code, pipeline, instructions).  
- Documentation explaining:
  - Data model  
  - Pipeline design  
  - Cleaning and deduplication strategies  
  - Incremental logic  
  - How to run the project  
- Optional: a lightweight dashboard or notebook with KPIs.

---

Presentation
- You will present the result in a 1-hour session within 5 business days after receiving this challenge.
- During the presentation you should demonstrate:
- The pipeline execution and outputs
- The data model and transformations
- Your reasoning and design choices
- Suggested next step improvements

---

Evaluation Criteria
- Technical clarity and communication
- Problem understanding and ability to justify decisions
- Validation of deliverables (pipeline runs, correct deduplication, reproducibility)
- Documentation quality and project organization

---

## Apache Airflow (Docker)

O pipeline pode ser orquestrado com Apache Airflow via Docker Compose. Usa a **imagem customizada** `airflow-marteloai` (build a partir de `airflow/Dockerfile`). Todas as pastas do Airflow ficam em **`./airflow`**.

### Pré-requisitos
- Docker e Docker Compose
- Estrutura em `airflow/`: `dags/`, `logs/`, `config/`, `plugins/`, `data/`, `duckdb/` (banco DuckDB em `airflow/duckdb/marteloai.db`)

### Volumes montados nos containers (todos sob `./airflow`)
- `./airflow/dags` → `/opt/airflow/dags` (DAGs)
- `./airflow/logs` → `/opt/airflow/logs` (logs do Airflow)
- `./airflow/config` → `/opt/airflow/config` (configuração)
- `./airflow/plugins` → `/opt/airflow/plugins` (plugins)
- `./airflow/data` → `/opt/airflow/data` (arquivos de dados, ex.: parquet)
- `./airflow/duckdb` → `/opt/airflow/duckdb` (banco DuckDB)

### DuckDB UI
O container **duckdb-ui** expõe a [DuckDB UI](https://duckdb.org/docs/stable/core_extensions/ui) na porta **4213**. Após `docker compose up -d`, acesse **http://localhost:4213** para explorar o banco `marteloai.db`. A UI usa `CALL start_ui_server();` (servidor HTTP sem abrir browser) e `SET ui_local_port = 4213` (porta padrão: 4=D, 21=U, 3=C).

Nos DAGs/tasks, use os caminhos **dentro do container**:
- Banco DuckDB: `/opt/airflow/duckdb/marteloai.db`
- Dados: `/opt/airflow/data/`

### Subir o Airflow
```bash
# Build da imagem customizada airflow-marteloai (airflow/Dockerfile)
docker compose build

# Opcional: criar .env com AIRFLOW_UID (Linux/Mac: echo "AIRFLOW_UID=$(id -u)" >> .env)
docker compose up -d
```
- **Imagem:** `airflow-marteloai` (base: apache/airflow:3.1.6 + airflow-provider-duckdb)
- **Airflow UI:** http://localhost:8085 (usuário `admin`, senha `admin`)
- **DuckDB UI:** http://localhost:4213 (explorar o banco em `airflow/duckdb/marteloai.db`)

---

✨ Good luck on this challenge! We’re excited to see your creativity, problem-solving, and technical skills shine through. Remember, clarity and thoughtful decisions matter as much as the code itself. You’ve got this 🚀💡💪