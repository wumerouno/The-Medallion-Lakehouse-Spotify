import os
import duckdb

# Directory Configuration
BASE_DIR = os.path.abspath(os.path.dirname(__file__))
DB_PATH = os.path.join(BASE_DIR, "data", "gold", "lakehouse.duckdb")

def query_lakehouse():
    print(f"Connecting to DuckDB Lakehouse at: {DB_PATH}\n")
    con = duckdb.connect(DB_PATH, read_only=True)
    
    # 1. List Tables
    print("=== Lakehouse Tables ===")
    tables = con.execute("SHOW TABLES").fetchall()
    for t in tables:
        print(f" - {t[0]}")
    print()
    
    # 2. Preview dim_tracks
    print("=== dim_tracks Preview (First 5 Rows) ===")
    tracks_df = con.execute("SELECT track_id, track_name, duration_ms, album_name, release_date FROM dim_tracks LIMIT 5").df()
    print(tracks_df.to_string(index=False))
    print()
    
    # 3. Preview dim_artists
    print("=== dim_artists Preview (First 5 Rows) ===")
    artists_df = con.execute("SELECT artist_id, artist_name FROM dim_artists LIMIT 5").df()
    print(artists_df.to_string(index=False))
    print()

    # 4. Preview dim_genres
    print("=== dim_genres Preview (First 5 Rows) ===")
    genres_df = con.execute("SELECT genre_name FROM dim_genres LIMIT 5").df()
    print(genres_df.to_string(index=False))
    print()

    # 5. Advanced 5-Table Join: Average Popularity by Genre
    print("=== Lakehouse Analytics: Average Popularity by Genre (Many-to-Many Join) ===")
    analytics_query = """
        SELECT 
            g.genre_name,
            count(distinct t.track_id) as total_tracks,
            round(avg(f.popularity), 2) as avg_popularity
        FROM fact_track_popularity f
        JOIN dim_tracks t ON f.track_key = t.track_key
        JOIN bridge_track_artists bta ON t.track_key = bta.track_key
        JOIN dim_artists a ON bta.artist_key = a.artist_key
        JOIN bridge_artist_genres bag ON a.artist_key = bag.artist_key
        JOIN dim_genres g ON bag.genre_key = g.genre_key
        GROUP BY g.genre_name
        ORDER BY avg_popularity DESC
        LIMIT 10
    """
    analytics_df = con.execute(analytics_query).df()
    print(analytics_df.to_string(index=False))
    print()
    
    # 6. Analytics: Multi-Artist Tracks (Collaborations)
    print("=== Lakehouse Analytics: Collaboration Tracks (Multi-Artist) ===")
    collab_query = """
        SELECT 
            t.track_name,
            string_agg(a.artist_name, ', ' ORDER BY bta.artist_order) as artist_credits,
            f.popularity
        FROM dim_tracks t
        JOIN bridge_track_artists bta ON t.track_key = bta.track_key
        JOIN dim_artists a ON bta.artist_key = a.artist_key
        JOIN fact_track_popularity f ON t.track_key = f.track_key
        GROUP BY t.track_id, t.track_name, f.popularity
        HAVING count(a.artist_id) > 1
        ORDER BY f.popularity DESC
        LIMIT 5
    """
    collab_df = con.execute(collab_query).df()
    print(collab_df.to_string(index=False))
    print()

    con.close()

if __name__ == "__main__":
    query_lakehouse()
