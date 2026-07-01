import os
import json
import logging
from datetime import datetime, timezone
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[logging.StreamHandler()]
)
logger = logging.getLogger("clean_spotify")

# Directory Configuration
BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
BRONZE_FILE = os.path.join(BASE_DIR, "data", "bronze", "spotify", "raw_tracks.json")
SILVER_DIR = os.path.join(BASE_DIR, "data", "silver", "spotify")
QUARANTINE_DIR = os.path.join(BASE_DIR, "data", "quarantine", "spotify")


def run_clean_pipeline():
    logger.info("Starting Spotify Cleaning & Conforming (Bronze -> Silver)...")
    
    # Ensure folders exist
    os.makedirs(SILVER_DIR, exist_ok=True)
    os.makedirs(QUARANTINE_DIR, exist_ok=True)
    
    if not os.path.exists(BRONZE_FILE):
        logger.error(f"Bronze JSON file not found at: {BRONZE_FILE}")
        raise FileNotFoundError(BRONZE_FILE)
        
    logger.info(f"Loading raw JSON data from {BRONZE_FILE}...")
    with open(BRONZE_FILE, "r") as f:
        raw_data = json.load(f)
        
    logger.info(f"Loaded {len(raw_data)} raw track records. Beginning validation & extraction...")
    
    valid_records = []
    invalid_records = []
    
    ingestion_time = datetime.now(timezone.utc).isoformat()
    
    for record in raw_data:
        track_id = record.get("track_id")
        duration_ms = record.get("duration_ms")
        popularity = record.get("popularity")
        
        # Validation checks:
        # Rule A: track_id must be non-null and non-empty
        # Rule B: duration_ms must be positive
        # Rule C: popularity must be non-negative
        is_valid = (
            track_id is not None and len(str(track_id).strip()) > 0 and
            duration_ms is not None and duration_ms > 0 and
            popularity is not None and popularity >= 0
        )
        
        # Add metadata ingestion timestamp
        record["ingestion_timestamp"] = ingestion_time
        
        if is_valid:
            valid_records.append(record)
        else:
            logger.warning(f"Invalid record detected: track_id={track_id}, duration_ms={duration_ms}, popularity={popularity}. Routing to quarantine.")
            invalid_records.append(record)
            
    logger.info(f"Validation complete. Valid: {len(valid_records)}, Invalid: {len(invalid_records)}")
    
    # 1. Write Quarantine Records
    if invalid_records:
        quarantine_file = os.path.join(QUARANTINE_DIR, f"invalid_tracks_{int(datetime.now().timestamp())}.parquet")
        logger.info(f"Writing quarantined records to: {quarantine_file}")
        # Flatten slightly for simple quarantine parquet (just serialization)
        df_invalid = pd.DataFrame(invalid_records)
        df_invalid["artists"] = df_invalid["artists"].apply(json.dumps)
        df_invalid["album"] = df_invalid["album"].apply(json.dumps)
        df_invalid.to_parquet(quarantine_file, index=False)
        
    # 2. Write Valid Records to Silver as rich Parquet with PyArrow Schema
    if valid_records:
        silver_file = os.path.join(SILVER_DIR, "tracks.parquet")
        logger.info(f"Writing clean conformed records to: {silver_file}")
        
        # Structure the PyArrow Schema to support nested structures natively in Parquet!
        # This is a very clean way to pass nested JSON objects directly into dbt/DuckDB.
        artist_struct = pa.struct([
            pa.field("artist_id", pa.string()),
            pa.field("artist_name", pa.string()),
            pa.field("genres", pa.list_(pa.string()))
        ])
        
        album_struct = pa.struct([
            pa.field("album_id", pa.string()),
            pa.field("album_name", pa.string()),
            pa.field("release_date", pa.string())
        ])
        
        arrow_schema = pa.schema([
            pa.field("track_id", pa.string()),
            pa.field("track_name", pa.string()),
            pa.field("duration_ms", pa.int64()),
            pa.field("popularity", pa.int64()),
            pa.field("ingestion_timestamp", pa.string()),
            pa.field("artists", pa.list_(artist_struct)),
            pa.field("album", album_struct)
        ])
        
        # Build Arrow Table from valid records matching the schema
        table = pa.Table.from_pylist(valid_records, schema=arrow_schema)
        
        # Write to Parquet
        pq.write_table(table, silver_file)
        logger.info("Silver Parquet file written successfully.")
    else:
        logger.warning("No valid records found to write to Silver.")
        
    logger.info("Finished Spotify Transformation")


if __name__ == "__main__":
    run_clean_pipeline()
