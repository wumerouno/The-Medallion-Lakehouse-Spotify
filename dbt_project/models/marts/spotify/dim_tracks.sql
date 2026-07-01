{{ config(materialized='table') }}

select
    md5(track_id) as track_key,
    track_id,
    track_name,
    duration_ms,
    album.album_id as album_id,
    album.album_name as album_name,
    album.release_date as release_date
from {{ ref('stg_spotify_tracks') }}
