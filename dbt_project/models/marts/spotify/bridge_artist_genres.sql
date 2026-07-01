{{ config(materialized='table') }}

with unnested_artists as (
    select distinct
        unnest(artists) as artist_struct
    from {{ ref('stg_spotify_tracks') }}
),

unnested_genres as (
    select distinct
        artist_struct.artist_id as artist_id,
        unnest(artist_struct.genres) as genre_name
    from unnested_artists
)

select distinct
    md5(artist_id) as artist_key,
    md5(genre_name) as genre_key
from unnested_genres
where genre_name is not null
