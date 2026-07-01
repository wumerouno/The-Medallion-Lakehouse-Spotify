{{ config(materialized='table') }}

with unnested_artists as (
    select unnest(artists) as artist_struct
    from {{ ref('stg_spotify_tracks') }}
),

unnested_genres as (
    select unnest(artist_struct.genres) as genre_name
    from unnested_artists
)

select distinct
    md5(genre_name) as genre_key,
    genre_name
from unnested_genres
where genre_name is not null
