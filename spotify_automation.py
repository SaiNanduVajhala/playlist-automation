#!/usr/bin/env python3
"""
Spotify Playlist Automation Script
Reads songs from playlist.csv and adds them to a Spotify playlist.
"""

import csv
import os
import sys
import time
import urllib.parse
import webbrowser
from http.server import HTTPServer, BaseHTTPRequestHandler
import threading
import requests
from datetime import datetime
import json

# Load environment variables from .env file
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass  # python-dotenv not installed, use hardcoded values or env vars directly

# ============== CONFIGURATION ==============
# Load from environment variables or .env file, fallback to placeholder values
# Create a .env file (copy from .env.example) for secure credential storage

CLIENT_ID = os.getenv("SPOTIFY_CLIENT_ID", "YOUR_CLIENT_ID")
CLIENT_SECRET = os.getenv("SPOTIFY_CLIENT_SECRET", "YOUR_CLIENT_SECRET")
PLAYLIST_ID = os.getenv("SPOTIFY_PLAYLIST_ID", "YOUR_PLAYLIST_ID")
REDIRECT_URI = os.getenv("SPOTIFY_REDIRECT_URI", "http://127.0.0.1:8888/callback")

# CSV file path
CSV_FILE = os.getenv("SPOTIFY_CSV_FILE", "playlist.csv")

# Log file path
LOG_FILE = os.getenv("SPOTIFY_LOG_FILE", "spotify_insertion_log.txt")

# ===========================================

AUTH_CODE = None


class CallbackHandler(BaseHTTPRequestHandler):
    """Handle OAuth callback."""

    def do_GET(self):
        global AUTH_CODE
        self.send_response(200)
        self.send_header("Content-type", "text/html")
        self.end_headers()

        if "/callback" in self.path:
            query = urllib.parse.urlparse(self.path).query
            params = urllib.parse.parse_qs(query)

            if "code" in params:
                AUTH_CODE = params["code"][0]
                self.wfile.write(b"""
                    <html><body>
                    <h2>Authorization successful!</h2>
                    <p>You can close this window and return to the terminal.</p>
                    </body></html>
                """)
            elif "error" in params:
                error = params["error"][0]
                self.wfile.write(f"""
                    <html><body>
                    <h2>Authorization failed: {error}</h2>
                    <p>Please check your credentials and try again.</p>
                    </body></html>
                """.encode())

    def log_message(self, format, *args):
        pass  # Suppress log messages


def start_callback_server():
    """Start the callback server for OAuth."""
    server = HTTPServer(("localhost", 8888), CallbackHandler)
    thread = threading.Thread(target=server.serve_forever)
    thread.daemon = True
    thread.start()
    return server


def get_access_token():
    """Get access token using OAuth flow."""
    global AUTH_CODE

    # Step 1: Get authorization code
    auth_url = (
        "https://accounts.spotify.com/authorize?"
        f"client_id={CLIENT_ID}"
        f"&response_type=code"
        f"&redirect_uri={urllib.parse.quote(REDIRECT_URI)}"
        f"&scope=playlist-modify-public playlist-modify-private"
    )

    print("Opening browser for authorization...")
    print(f"If browser doesn't open, visit: {auth_url}")
    webbrowser.open(auth_url)

    # Start callback server
    server = start_callback_server()

    print("Waiting for authorization...")
    while AUTH_CODE is None:
        time.sleep(0.5)

    server.shutdown()

    # Step 2: Exchange code for access token
    token_url = "https://accounts.spotify.com/api/token"
    data = {
        "grant_type": "authorization_code",
        "code": AUTH_CODE,
        "redirect_uri": REDIRECT_URI,
        "client_id": CLIENT_ID,
        "client_secret": CLIENT_SECRET,
    }

    response = requests.post(token_url, data=data)
    if response.status_code != 200:
        print(f"Error getting access token: {response.text}")
        sys.exit(1)

    return response.json()["access_token"]


def read_playlist_csv(filename):
    """Read songs from CSV file."""
    songs = []
    try:
        with open(filename, "r", encoding="utf-8") as f:
            reader = csv.reader(f)
            next(reader)  # Skip header
            for row in reader:
                if len(row) >= 2 and row[0].strip() and row[1].strip():
                    song = {
                        "name": row[0].strip(),
                        "artist": row[1].strip()
                    }
                    songs.append(song)
    except FileNotFoundError:
        print(f"Error: {filename} not found!")
        sys.exit(1)

    print(f"Loaded {len(songs)} songs from {filename}")
    return songs


def search_track(access_token, song_name, artist):
    """Search for a track on Spotify."""
    # Simpler query without strict field filters
    query = f"{song_name} {artist}"
    encoded_query = urllib.parse.quote(query)

    url = f"https://api.spotify.com/v1/search?q={encoded_query}&type=track&limit=5"
    headers = {"Authorization": f"Bearer {access_token}"}

    response = requests.get(url, headers=headers)

    if response.status_code != 200:
        print(f"  Search error: {response.status_code} - {response.text[:100]}")
        return None

    data = response.json()
    tracks = data.get("tracks", {}).get("items", [])

    if tracks:
        # Return the first match's ID
        return tracks[0]["id"]
    return None


def search_track_flexible(access_token, song_name, artist):
    """Search with fallback strategies if exact match fails."""
    # Try 1: Full artist name
    track_id = search_track(access_token, song_name, artist)
    if track_id:
        return track_id

    # Try 2: Simplified artist name (remove featured artists, collaborations)
    main_artist = artist.split(" X ")[0].split(" x ")[0].split(" & ")[0].split(",")[0].strip()
    if main_artist != artist:
        track_id = search_track(access_token, song_name, main_artist)
        if track_id:
            return track_id

    # Try 3: Just song name (for cases where artist name is wrong in CSV)
    query = urllib.parse.quote(song_name)
    url = f"https://api.spotify.com/v1/search?q={query}&type=track&limit=10"
    headers = {"Authorization": f"Bearer {access_token}"}

    response = requests.get(url, headers=headers)
    if response.status_code == 200:
        tracks = response.json().get("tracks", {}).get("items", [])
        if tracks:
            return tracks[0]["id"]

    return None


def add_tracks_to_playlist(access_token, playlist_id, track_ids):
    """Add tracks to playlist in batches."""
    url = f"https://api.spotify.com/v1/playlists/{playlist_id}/tracks"
    headers = {
        "Authorization": f"Bearer {access_token}",
        "Content-Type": "application/json"
    }

    # Add in batches of 100 (Spotify limit)
    for i in range(0, len(track_ids), 100):
        batch = track_ids[i:i + 100]
        data = {"uris": [f"spotify:track:{tid}" for tid in batch]}

        response = requests.post(url, headers=headers, json=data)

        if response.status_code == 201:
            print(f"  Added batch {i//100 + 1}: {len(batch)} tracks")
        elif response.status_code == 200:
            print(f"  Updated batch {i//100 + 1}: {len(batch)} tracks")
        else:
            print(f"  Error adding batch: {response.status_code} - {response.text}")

        time.sleep(0.5)  # Rate limiting


def write_log_file(not_found_songs, total_songs, found_count, playlist_id):
    """Write detailed log file of songs not inserted."""
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    not_found_count = len(not_found_songs)
    success_rate = (found_count / total_songs * 100) if total_songs > 0 else 0

    with open(LOG_FILE, "w", encoding="utf-8") as f:
        f.write("=" * 60 + "\n")
        f.write("SPOTIFY PLAYLIST INSERTION LOG\n")
        f.write("=" * 60 + "\n\n")
        f.write(f"Timestamp: {timestamp}\n")
        f.write(f"Playlist ID: {playlist_id}\n\n")

        f.write("-" * 60 + "\n")
        f.write("SUMMARY\n")
        f.write("-" * 60 + "\n")
        f.write(f"Total songs in CSV:    {total_songs}\n")
        f.write(f"Successfully found:    {found_count}\n")
        f.write(f"Not found on Spotify:  {not_found_count}\n")
        f.write(f"Success rate:          {success_rate:.1f}%\n\n")

        f.write("-" * 60 + "\n")
        f.write(f"SONGS NOT FOUND ON SPOTIFY ({not_found_count} items)\n")
        f.write("-" * 60 + "\n\n")

        if not_found_songs:
            for i, song in enumerate(not_found_songs, 1):
                f.write(f"{i}. \"{song['name']}\" by {song['artist']}\n")
                # Create a search suggestion
                search_query = f"{song['name']} {song['artist']}".replace(" ", "+").replace("&", "%26")
                f.write(f"   Suggested search: https://open.spotify.com/search/{urllib.parse.quote(song['name'] + ' ' + song['artist'])}\n")
                f.write("\n")
        else:
            f.write("All songs were successfully found and inserted!\n\n")

        f.write("-" * 60 + "\n")
        f.write("END OF LOG\n")
        f.write("-" * 60 + "\n")

    print(f"\n✓ Log file saved: {LOG_FILE}")


def main():
    print("=" * 50)
    print("Spotify Playlist Automation")
    print("=" * 50)

    # Check credentials
    if CLIENT_ID == "YOUR_CLIENT_ID" or CLIENT_SECRET == "YOUR_CLIENT_SECRET":
        print("\nERROR: Please configure your Spotify credentials!")
        print("\nOption 1: Using .env file (recommended)")
        print("  1. Copy .env.example to .env")
        print("  2. Fill in your credentials in .env")
        print("\nOption 2: Directly in script")
        print("  1. Go to https://developer.spotify.com/dashboard")
        print("  2. Create an app")
        print("  3. Set CLIENT_ID and CLIENT_SECRET in the script")
        print("  4. Add 'http://localhost:8888/callback' as a Redirect URI")
        sys.exit(1)

    if PLAYLIST_ID == "YOUR_PLAYLIST_ID":
        print("\nERROR: Please set your PLAYLIST_ID!")
        print("\nOption 1: Add to .env file:")
        print("  SPOTIFY_PLAYLIST_ID=your_playlist_id")
        print("\nOption 2: Set directly in script")
        print("Get it from your playlist URL: https://open.spotify.com/playlist/PLAYLIST_ID")
        sys.exit(1)

    # Get access token
    print("\n1. Authenticating with Spotify...")
    access_token = get_access_token()
    print("✓ Authentication successful!\n")

    # Test API access
    print("Testing API access...")
    test_url = "https://api.spotify.com/v1/search?q=the+beatles&type=track&limit=1"
    test_response = requests.get(test_url, headers={"Authorization": f"Bearer {access_token}"})
    if test_response.status_code != 200:
        print(f"✗ API test failed: {test_response.status_code}")
        print(f"Response: {test_response.text[:200]}")
        sys.exit(1)
    print("✓ API access working\n")

    # Read songs from CSV
    print("2. Reading playlist.csv...")
    songs = read_playlist_csv(CSV_FILE)

    # Search for tracks
    print("\n3. Searching for tracks on Spotify...")
    found_tracks = []
    not_found = []

    for i, song in enumerate(songs, 1):
        print(f"[{i}/{len(songs)}] Searching: {song['name']} - {song['artist']}")

        track_id = search_track_flexible(access_token, song["name"], song["artist"])

        if track_id:
            found_tracks.append(track_id)
            print(f"  ✓ Found: spotify:track:{track_id}")
        else:
            not_found.append(song)
            print(f"  ✗ Not found")

        time.sleep(0.2)  # Rate limiting

    # Summary
    print("\n" + "=" * 50)
    print(f"SEARCH RESULTS: {len(found_tracks)}/{len(songs)} found")
    print("=" * 50)

    if not_found:
        print("\nNot found:")
        for song in not_found:
            print(f"  - {song['name']} by {song['artist']}")

    # Write log file
    print("\n4. Writing log file...")
    write_log_file(not_found, len(songs), len(found_tracks), PLAYLIST_ID)

    if not found_tracks:
        print("\nNo tracks found. Exiting.")
        sys.exit(0)

    # Confirm before adding
    print(f"\n5. Ready to add {len(found_tracks)} tracks to playlist.")
    confirm = input("Proceed? (y/n): ").lower().strip()

    if confirm != 'y':
        print("Cancelled.")
        sys.exit(0)

    # Add tracks
    print("\n6. Adding tracks to playlist...")
    add_tracks_to_playlist(access_token, PLAYLIST_ID, found_tracks)

    print("\n✓ Done! Check your Spotify playlist.")


if __name__ == "__main__":
    main()
