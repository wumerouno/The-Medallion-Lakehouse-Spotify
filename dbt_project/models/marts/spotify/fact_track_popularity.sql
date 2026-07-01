{{ config(materialized='table') }}

select
    md5(concat(track_id, '-', cast(ingestion_timestamp as varchar))) as fact_popularity_key,
    md5(track_id) as track_key,
    popularity,
    ingestion_timestamp
from {{ ref('stg_spotify_tracks') }}
