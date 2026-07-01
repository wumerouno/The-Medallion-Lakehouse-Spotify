# Spotify Music Medallion Lakehouse (Complex JSON & modeling)

An end-to-end data platform that processes semi-structured JSON track metadata, parses nested structures (artists and genre lists) using PyArrow, and models a conformed Star Schema featuring many-to-many bridge tables in dbt.

---

## 1. Project Overview & Objective
This project was built to address **complex nested JSON schemas** and **many-to-many relationships**. It parses lists of structs (artists) containing lists of strings (genres), writes native complex type Parquet files, and implements Kimball bridge tables to resolve many-to-many connections without duplicate record expansion.

### Key Features
*   **Complex JSON Extraction**: Extracts nested lists of artists and genres without flattening them into duplicate rows at the ingestion stage.
*   **Native Parquet Complex Types**: Leverages PyArrow to write native Parquet lists (`pa.list_`) and structs (`pa.struct`).
*   **Kimball Many-to-Many Bridges**: Implements bridge tables (`bridge_track_artists`, `bridge_artist_genres`) resolving array relationships recursively in dbt.
*   **31 DQ Asserts**: Enforces unique, non-null, and foreign key relationships across bridge and dimensional tables.

---

## 2. Architecture Diagram

```
                     +---------------------------------------+
                     |          Spotify API Payload          |
                     |   (Raw tracks JSON with nested lists) |
                     +-------------------+-------------------+
                                         |
                                         v [download_spotify.py]
                     +-------------------+-------------------+
                     |         Bronze Ingestion Layer        |
                     |          (Raw JSON file)              |
                     +-------------------+-------------------+
                                         |
                                         v [clean_spotify.py - PyArrow Exporter]
                     +-------------------+-------------------+
                     |         Silver Conformed Layer        |
                     |  (Native List/Struct Parquet Schema)  |
                     +-------------------+-------------------+
                                         |
                                         v [dbt run - DuckDB SQL Unnesting]
                     +-------------------+-------------------+
                     |          Gold Warehouse Layer         |
                     |      (Star Schema & Bridge Tables)    |
                     +-------------------+-------------------+
                                         |
                                         v [dbt post-hook]
                     +-------------------+-------------------+
                     |           CSV Gold Exports            |
                     |   (dim_tracks, bridge_artists, etc.)   |
                     +---------------------------------------+
```

---

## 3. Design Document & Technical Decisions

### Why Native Parquet List/Struct Types?
*   **Schema Preservation**: Rather than stringifying or flattening JSON arrays immediately (which loses structure and leads to data duplication in Silver), writing native Parquet complex types preserves lists and structs. This allows downstream analytical engines to read structured data cleanly.

### Why Kimball Many-to-Many Bridge Tables?
*   **Eliminating Duplication**: A track can have multiple artists, and an artist can have multiple genres. If we model them as a single flat table, a track with 3 artists and 5 genres would explode into 15 rows in the database, breaking simple aggregate metrics like average price or counts.
*   **Dimensional Modularity**: Placing tracks, artists, and genres in distinct conformed dimensions (`dim_tracks`, `dim_artists`, `dim_genres`) and linking them through bridge tables (`bridge_track_artists`, `bridge_artist_genres`) keeps the fact table (`fact_track_popularity`) normalized and avoids row-duplication issues.

### Alternatives Considered
*   *Alternative 1: Stringified JSON*: Storing JSON arrays as strings in database columns is hard to query, slow (requires parsing on every read), and lacks validation.
*   *Alternative 2: Full flattening in Python*: Flattening JSON in Python before writing to Parquet means the Silver layer is no longer conformed to the source schema, making schema evolution difficult.

---

## 4. Lessons Learned & Troubleshooting

### What Went Wrong & How It Was Solved
*   **Challenge: SQL Unnesting Syntax Differences**:
    *   *Symptom*: Converting nested Parquet lists into distinct rows inside dbt SQL was highly dependent on database syntax. Standard SQL `CROSS JOIN UNNEST` syntax varies significantly between Snowflake, BigQuery, and DuckDB.
    *   *Solution*: Mastered DuckDB's native `UNNEST()` function and dot-notation for struct fields (e.g. `artist.artist_id`), writing clean and compatible staging models that compile seamlessly in dbt.
*   **Challenge: PyArrow Data Type Mapping**:
    *   *Symptom*: DuckDB occasionally failed to read PyArrow list-of-struct columns when struct fields had mismatched nullability settings.
    *   *Solution*: Explicitly defined the PyArrow schema with nested types (`pa.struct([('field', pa.string())])`) ensuring consistent field types during Silver parquet exports.

---

## 5. Execution Instructions

### Prerequisites
- Python 3.8+ installed.

### Setup & Run
```bash
# 1. Initialize environment
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt

# 2. Run the orchestrator
.venv\Scripts\python orchestrator.py
```
