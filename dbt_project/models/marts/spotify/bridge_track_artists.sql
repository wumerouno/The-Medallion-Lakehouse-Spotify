{{ config(materialized='table') }}

with unnested as (
    select
        track_id,
        unnest(artists) as artist_struct
    from {{ ref('stg_spotify_tracks') }}
),

with_order as (
    select
        track_id,
        artist_struct.artist_id as artist_id,
        row_number() over (partition by track_id) as artist_order
    from unnested
)

select
    md5(track_id) as track_key,
    md5(artist_id) as artist_key,
    artist_order
from with_order
