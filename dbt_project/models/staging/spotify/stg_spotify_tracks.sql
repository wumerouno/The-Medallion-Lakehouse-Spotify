select
    track_id,
    track_name,
    duration_ms,
    popularity,
    artists, -- list of structs containing artist_id, artist_name, and genres list
    album,   -- struct containing album_id, album_name, and release_date
    ingestion_timestamp
from {{ source('silver_spotify', 'tracks') }}
