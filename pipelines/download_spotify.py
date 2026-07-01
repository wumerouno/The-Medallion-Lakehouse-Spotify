import os
import json
import random
import logging

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[logging.StreamHandler()]
)
logger = logging.getLogger("download_spotify")

# Directory Configuration
BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
BRONZE_DIR = os.path.join(BASE_DIR, "data", "bronze", "spotify")

# Rich Artist and Genre Map for realistic data generation
ARTISTS_POOL = [
    {"id": "AR01", "name": "Taylor Swift", "genres": ["pop", "synth-pop", "singer-songwriter"]},
    {"id": "AR02", "name": "The Weeknd", "genres": ["r&b", "pop", "synth-pop"]},
    {"id": "AR03", "name": "Drake", "genres": ["hip-hop", "rap", "pop"]},
    {"id": "AR04", "name": "Billie Eilish", "genres": ["art-pop", "alternative-pop", "indie"]},
    {"id": "AR05", "name": "Eminem", "genres": ["hip-hop", "detroit-hip-hop", "rap"]},
    {"id": "AR06", "name": "Ed Sheeran", "genres": ["pop", "singer-songwriter", "acoustic"]},
    {"id": "AR07", "name": "Ariana Grande", "genres": ["pop", "r&b", "dance-pop"]},
    {"id": "AR08", "name": "Coldplay", "genres": ["pop-rock", "alternative-rock", "permanent-wave"]},
    {"id": "AR09", "name": "Dua Lipa", "genres": ["pop", "dance-pop", "synth-pop"]},
    {"id": "AR10", "name": "Kendrick Lamar", "genres": ["hip-hop", "conscious-hop-hop", "rap"]},
    {"id": "AR11", "name": "Post Malone", "genres": ["pop-rap", "pop", "r&b"]},
    {"id": "AR12", "name": "Justin Bieber", "genres": ["pop", "dance-pop", "r&b"]},
    {"id": "AR13", "name": "Bruno Mars", "genres": ["pop", "funk", "soul"]},
    {"id": "AR14", "name": "Olivia Rodrigo", "genres": ["pop-punk", "pop", "alternative-pop"]},
    {"id": "AR15", "name": "Bad Bunny", "genres": ["reggaeton", "trap-latino", "urbano-latino"]}
]

TRACKS_POOL = [
    ("Cruel Summer", 178000, 95, "AR01", "Lover"),
    ("Anti-Hero", 200000, 92, "AR01", "Midnights"),
    ("Blinding Lights", 200000, 98, "AR02", "After Hours"),
    ("Save Your Tears", 215000, 94, "AR02", "After Hours"),
    ("God's Plan", 198000, 93, "AR03", "Scorpion"),
    ("One Dance", 173000, 91, "AR03", "Views"),
    ("Bad Guy", 194000, 89, "AR04", "When We All Fall Asleep"),
    ("Lunch", 180000, 91, "AR04", "Hit Me Hard and Soft"),
    ("Lose Yourself", 326000, 92, "AR05", "8 Mile"),
    ("Without Me", 290000, 90, "AR05", "The Eminem Show"),
    ("Shape of You", 233000, 91, "AR06", "Divide"),
    ("Perfect", 263000, 93, "AR06", "Divide"),
    ("7 Rings", 178000, 88, "AR07", "Thank U, Next"),
    ("We Can't Be Friends", 208000, 92, "AR07", "Eternal Sunshine"),
    ("Yellow", 269000, 90, "AR08", "Parachutes"),
    ("Viva La Vida", 242000, 89, "AR08", "Viva la Vida"),
    ("Levitating", 203000, 88, "AR09", "Future Nostalgia"),
    ("Houdini", 185000, 87, "AR09", "Radical Optimism"),
    ("HUMBLE.", 177000, 90, "AR10", "DAMN."),
    ("Not Like Us", 200000, 96, "AR10", "Not Like Us"),
    ("Sunflower", 158000, 93, "AR11", "Spider-Man: Into the Spider-Verse"),
    ("Circles", 215000, 91, "AR11", "Hollywood's Bleeding"),
    ("Stay", 141000, 91, "AR12", "Stay"),
    ("Sorry", 200000, 87, "AR12", "Purpose"),
    ("Uptown Funk", 269000, 89, "AR13", "Uptown Special"),
    ("24K Magic", 226000, 85, "AR13", "24K Magic"),
    ("Drivers License", 242000, 88, "AR14", "SOUR"),
    ("Vampire", 219000, 91, "AR14", "GUTS"),
    ("Monaco", 267000, 89, "AR15", "Nadie Sabe Lo Que Va A Pasar Manana"),
    ("Dakiti", 205000, 87, "AR15", "El Ultimo Tour Del Mundo")
]


def generate_spotify_data(num_tracks: int = 600) -> list:
    """Generates realistic nested Spotify track metadata payloads."""
    random.seed(42)  # For deterministic execution
    
    tracks_data = []
    
    for i in range(num_tracks):
        # Pick a base track template from the pool
        template = random.choice(TRACKS_POOL)
        title, base_duration, base_pop, primary_artist_id, album_name = template
        
        # Add random variation to popularity and duration to simulate changing API metrics
        pop = max(10, min(100, base_pop + random.randint(-5, 5)))
        duration = max(60000, base_duration + random.randint(-15000, 15000))
        
        # Retrieve primary artist
        primary_artist = next(a for a in ARTISTS_POOL if a["id"] == primary_artist_id)
        
        # Decide if there is a featured artist (30% chance)
        artists = [primary_artist]
        if random.random() < 0.3:
            featured_artist = random.choice([a for a in ARTISTS_POOL if a["id"] != primary_artist_id])
            artists.append(featured_artist)
            
        track_id = f"TRK{i:04d}"
        album_id = f"ALB{random.randint(100, 999):03d}"
        
        # Format the nested JSON payload
        track_payload = {
            "track_id": track_id,
            "track_name": f"{title} (Version {random.randint(1, 3)})" if random.random() < 0.05 else title,
            "duration_ms": duration,
            "popularity": pop,
            "artists": [
                {
                    "artist_id": a["id"],
                    "artist_name": a["name"],
                    "genres": a["genres"]
                }
                for a in artists
            ],
            "album": {
                "album_id": album_id,
                "album_name": album_name,
                "release_date": f"202{random.randint(0,4)}-{random.randint(1,12):02d}-{random.randint(1,28):02d}"
            }
        }
        
        # Introduce a few corrupt records to test our validation & quarantine (2% chance)
        if random.random() < 0.02:
            corrupt_choice = random.choice(["negative_duration", "null_track_id", "zero_popularity"])
            if corrupt_choice == "negative_duration":
                track_payload["duration_ms"] = -5000
            elif corrupt_choice == "null_track_id":
                track_payload["track_id"] = None
            elif corrupt_choice == "zero_popularity":
                track_payload["popularity"] = -1
                
        tracks_data.append(track_payload)
        
    return tracks_data


def run_download():
    """Ingests/saves the raw nested JSON files to the Bronze layer."""
    logger.info("Starting Spotify Ingestion (Bronze Layer)...")
    
    os.makedirs(BRONZE_DIR, exist_ok=True)
    dest_file = os.path.join(BRONZE_DIR, "raw_tracks.json")
    
    logger.info(f"Generating 600 nested track records representing Spotify API payloads...")
    spotify_json_payload = generate_spotify_data(num_tracks=600)
    
    with open(dest_file, "w") as f:
        json.dump(spotify_json_payload, f, indent=2)
        
    logger.info(f"Successfully saved raw nested JSON to {dest_file}")
    logger.info("Finished Spotify Ingestion")


if __name__ == "__main__":
    run_download()
