# Spotify Music Lakehouse (Complex JSON & Modeling)

A production-grade, local Medallion Lakehouse platform processing semi-structured JSON track metadata from Spotify. This project demonstrates how to parse nested JSON arrays/objects, write native complex types in Parquet (lists and structs), and model an advanced Kimball Star Schema using many-to-many bridge tables in dbt.

## Architecture

This pipeline follows the **Medallion Lakehouse Architecture** (Bronze $\rightarrow$ Silver $\rightarrow$ Gold):

```
                     +---------------------------------------+
                     |          Spotify API Payload          |
                     |     (Raw nested tracks/artists JSON)  |
                     +-------------------+-------------------+
                                         |
                                         v [download_spotify.py]
                     +-------------------+-------------------+
                     |           Bronze Layer                |
                     |          (Raw JSON File)              |
                     +-------------------+-------------------+
                                         |
                                         v [clean_spotify.py]
                     +-------------------+-------------------+
                     |           Silver Layer                |
                     |     (Clean Nested Struct Parquet)     |
                     +-------------------+-------------------+
                                         |
                                         v [dbt run]
                     +-------------------+-------------------+
                     |            Gold Layer                 |
                     |   (DuckDB Database & CSV Star Schema) |
                     +---------------------------------------+
```

### Data Layers
1. **Bronze (Raw Ingestion)**: Ingests raw track metadata containing nested artist profiles (with arrays of genres) and nested album information in JSON format.
2. **Silver (Conformed & Validated)**: 
   - Runs schema validation (checking for positive track durations and non-empty IDs).
   - Quarantines invalid records into `data/quarantine/` in Parquet format.
   - Outputs valid conformed records to `data/silver/` as a single rich Parquet file utilizing PyArrow schemas to define native Parquet list and struct fields.
3. **Gold (Analytics Warehouse)**: Builds an advanced Kimball Star Schema resolving nested attributes into:
   - `dim_tracks`: Unique tracks with flattened album attributes.
   - `dim_artists`: Unique artists extracted from contributing arrays.
   - `dim_genres`: Unique genres extracted from nested artist genre lists.
   - `bridge_track_artists`: Bridge table representing track artist credits with ordinality (primary vs. featured artist).
   - `bridge_artist_genres`: Bridge table representing artist genre associations.
   - `fact_track_popularity`: Fact table containing popularity snapshots.

---

## Folder Structure

```
project3_spotify/
├── .venv/                   # Local Python Virtual Environment
├── data/                    # Lakehouse Storage
│   ├── bronze/              # Raw ingested JSON
│   ├── silver/              # Nested conformed Parquet
│   ├── gold/                # DuckDB file & conformed CSVs
│   └── quarantine/          # Quarantined invalid records
├── dbt_project/             # dbt Modeling Project
│   ├── models/
│   │   ├── staging/         # View models & source validation
│   │   └── marts/           # Gold Star Schema & Bridge Tables
│   ├── dbt_project.yml
│   └── profiles.yml
├── pipelines/               # Ingestion & Transformation Scripts
│   ├── download_spotify.py  # Ingests raw JSON data
│   └── clean_spotify.py     # Validates & writes Arrow Struct Parquet
├── query_gold.py            # Analytics runner and preview script
└── requirements.txt         # Project Dependencies
```

---

## Skills & Engineering Patterns Demonstrated

* **Complex JSON Parsing**: Processes nested lists of structs (artists) containing nested lists of strings (genres) and sub-objects (albums) without manual dictionary flattening, preserving structure for downstream SQL.
* **Native Parquet Complex Types**: Leverages PyArrow to define `pa.struct` and `pa.list_` fields, demonstrating proper modern Parquet layouts.
* **Kimball Many-to-Many Bridge Modeling**: Implements bridge tables in dbt to resolve track-to-artist and artist-to-genre relationships. Hashed surrogate keys link them in a highly queryable, normalized schema.
* **Recursive Array Unnesting**: Uses DuckDB's SQL unnesting functions (`UNNEST`) to project arrays and lists into distinct relational rows.
* **star Schema Data Quality Testing**: Enforces 31 tests checking for primary key uniqueness, referential integrity across bridge tables, and non-null constraints.

---

## Execution Guide

### Prerequisites
- Python 3.8 to 3.14 installed.

### Setup
Create the virtual environment and install dependencies:
```bash
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
.venv\Scripts\pip install --upgrade mashumaro
```

### Run the Pipeline
All commands must be run from the `project3_spotify/` folder.

1. **Step 1: Download Bronze Data**
   Generates/downloads raw nested JSON track listings:
   ```bash
   .venv\Scripts\python pipelines/download_spotify.py
   ```

2. **Step 2: Run Silver Transformation**
   Conforms and cleans records, routing failures to quarantine:
   ```bash
   .venv\Scripts\python pipelines/clean_spotify.py
   ```

3. **Step 3: Run Gold Models (dbt)**
   Compiles and runs dbt transformations to build the Gold warehouse and export CSV files:
   ```bash
   .venv\Scripts\dbt run --project-dir dbt_project --profiles-dir dbt_project
   ```

4. **Step 4: Run Data Quality Tests**
   Validates primary keys and referential integrity relationships across the bridge tables:
   ```bash
   .venv\Scripts\dbt test --project-dir dbt_project --profiles-dir dbt_project
   ```

5. **Step 5: Query Analytics**
   Runs analytical queries on the Gold database to preview metrics (e.g. average popularity per genre through many-to-many joins):
   ```bash
   .venv\Scripts\python query_gold.py
   ```
