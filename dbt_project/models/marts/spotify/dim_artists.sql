{{ config(materialized='table') }}

with unnested_artists as (
    select unnest(artists) as artist_struct
    from {{ ref('stg_spotify_tracks') }}
)

select distinct
    md5(artist_struct.artist_id) as artist_key,
    artist_struct.artist_id as artist_id,
    artist_struct.artist_name as artist_name
from unnested_artists
