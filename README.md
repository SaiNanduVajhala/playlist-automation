# Spotify Playlist Automation

A Python script that reads songs from a CSV file and automatically adds them to a Spotify playlist using the Spotify Web API.

## Features

- **Batch Processing**: Add multiple songs to Spotify playlists automatically
- **Smart Search**: Flexible track matching with fallback strategies
- **Detailed Logging**: Tracks which songs were found/missed with timestamped logs
- **Environment Configuration**: Secure credential management via `.env` file
- **Rate Limiting**: Respects Spotify API limits to avoid throttling

---

## Table of Contents

1. [Prerequisites](#prerequisites)
2. [Installation](#installation)
3. [Spotify App Setup](#spotify-app-setup)
4. [Environment Configuration](#environment-configuration)
5. [CSV File Format](#csv-file-format)
6. [Usage](#usage)
7. [Output & Logging](#output--logging)
8. [Troubleshooting](#troubleshooting)
9. [Project Structure](#project-structure)
10. [API Limitations](#api-limitations)

---

## Prerequisites

### Required Accounts
- **Spotify Account** (Free or Premium)
  - Note: The account that creates the Spotify app needs Premium for search/add operations
  - Free accounts can use the script for read-only operations

### Required Software
- Python 3.7 or higher
- pip (Python package manager)

---

## Installation

### Step 1: Clone or Download the Project

```bash
cd <folder_name>
```

### Step 2: Install Dependencies

```bash
pip install -r requirements.txt
```

**Required packages:**
- `requests>=2.28.0` - HTTP requests to Spotify API
- `python-dotenv>=1.0.0` - Environment variable management

### Step 3: Verify Installation

```bash
python --version
pip list | grep -E "(requests|python-dotenv)"
```

---

## Spotify App Setup

You need to create a Spotify Developer application to get API credentials.

### Step 1: Create Developer Account

1. Visit [Spotify Developer Dashboard](https://developer.spotify.com/dashboard)
2. Log in with your Spotify account
3. Accept the Developer Terms of Service

### Step 2: Create a New App

1. Click **"Create App"**
2. Fill in the details:

| Field | Value |
|-------|-------|
| **App name** | `Playlist Automation` (or any name) |
| **App description** | `Automated playlist manager` |
| **Redirect URIs** | `http://127.0.0.1:8888/callback` |
| **Which API/SDKs are you planning to use?** | `Web API` |

3. Check **"I understand and agree with Spotify's Developer Terms of Service"**
4. Click **"Save"**

⚠️ **Note:** You may see a warning: *"This redirect URI is not secure"* - this is normal for localhost development and can be ignored.

### Step 3: Get Your Credentials

After creating the app:

1. Go to **Settings** → **Basic Information**
2. Note down:
   - **Client ID** (32-character string)
   - **Client Secret** - Click **"View"** to reveal

⚠️ **Important:** Keep these credentials secret. Never commit them to version control.

### Step 4: Get Your Playlist ID

1. Open Spotify (Web or Desktop)
2. Navigate to the playlist you want to add songs to
3. Click **Share** → **Copy Link**
4. Extract the ID from the URL:

```
Full URL:  https://open.spotify.com/playlist/3Vt7B8b8cKwgOXzAtbyzKX?si=xxx
Playlist ID: 3Vt7B8b8cKwgOXzAtbyzKX
```

The playlist ID is the string between `/playlist/` and `?` (or end of URL).

---

## Environment Configuration

This project uses a `.env` file for secure credential management. The `.env` file is excluded from git via `.gitignore`.

### Step 1: Create the .env File

Copy the example file:

```bash
# Windows (CMD)
copy .env.example .env

# Windows (PowerShell)
Copy-Item .env.example .env

# Linux/Mac
cp .env.example .env
```

### Step 2: Edit .env File

Open `.env` in your text editor and fill in your credentials:

```env
# ================================================
# SPOTIFY API CREDENTIALS
# Get these from https://developer.spotify.com/dashboard
# ================================================

SPOTIFY_CLIENT_ID=your_32_character_client_id_here
SPOTIFY_CLIENT_SECRET=your_32_character_client_secret_here

# ================================================
# SPOTIFY PLAYLIST CONFIGURATION
# Get playlist ID from your playlist URL
# ================================================

SPOTIFY_PLAYLIST_ID=your_playlist_id_here

# ================================================
# OPTIONAL: ADVANCED SETTINGS
# Uncomment and modify if needed
# ================================================

# Redirect URI (must match your Spotify app settings)
# SPOTIFY_REDIRECT_URI=http://127.0.0.1:8888/callback

# CSV file path (default: playlist.csv)
# SPOTIFY_CSV_FILE=playlist.csv

# Log file path (default: spotify_insertion_log.txt)
# SPOTIFY_LOG_FILE=spotify_insertion_log.txt
```

### Environment Variables Reference

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `SPOTIFY_CLIENT_ID` | ✅ Yes | - | Your Spotify app's Client ID |
| `SPOTIFY_CLIENT_SECRET` | ✅ Yes | - | Your Spotify app's Client Secret |
| `SPOTIFY_PLAYLIST_ID` | ✅ Yes | - | Target playlist ID |
| `SPOTIFY_REDIRECT_URI` | ❌ No | `http://127.0.0.1:8888/callback` | OAuth callback URL |
| `SPOTIFY_CSV_FILE` | ❌ No | `playlist.csv` | Input CSV file path |
| `SPOTIFY_LOG_FILE` | ❌ No | `spotify_insertion_log.txt` | Output log file path |

### Security Best Practices

1. **Never commit `.env` to version control**
   - Already handled by `.gitignore`
   - Verify: `git check-ignore -v .env` should return a match

2. **Don't share your credentials**
   - Client ID and Secret are sensitive
   - If compromised, regenerate them in the Spotify Dashboard

3. **Use environment variables in production**
   - `.env` is for local development
   - In production, use actual environment variables or secrets manager

---

## CSV File Format

The script expects a CSV file with song information.

### Expected Format

```csv
Song Name,Artist,,
Girl You Loud,Chris Brown X Tyga,,
Favorite,Isabel LaRosa,,
older,Isabel LaRosa,,
Muse,Isabel LaRosa,,
```

### Format Requirements

- **Header row**: First row should contain column names (ignored)
- **Column 1**: Song Name
- **Column 2**: Artist Name
- **Columns 3+**: Ignored (can be empty or contain other data)

### Tips for CSV Preparation

1. **Artist names with special characters**:
   - Works fine: `Tyler, The Creator` (commas are handled)
   - Works fine: `FLVCKKA, Sleezy O & Maury`

2. **Featured artists**:
   - The script automatically simplifies: `Chris Brown X Tyga` → `Chris Brown`
   - `Artist1 & Artist2` → `Artist1`

3. **Song name variations**:
   - Special characters like `+`, `?`, `'` are handled automatically
   - Examples: `Pink + White`, `Do I Wanna Know?`, `eyes don't lie`

4. **Empty rows**:
   - Automatically skipped by the script

### Creating/Editing the CSV

You can use:
- Microsoft Excel (save as CSV)
- Google Sheets (Download → CSV)
- Any text editor
- The provided `playlist.csv` as a template

---

## Usage

### Basic Usage

Once configured, run the script:

```bash
python spotify_automation.py
```

### What Happens During Execution

1. **Authentication (Browser opens)**
   ```
   Opening browser for authorization...
   Waiting for authorization...
   ```
   - A browser window opens to Spotify login
   - Log in and authorize the app
   - Browser shows "Authorization successful!"

2. **API Testing**
   ```
   Testing API access...
   ✓ API access working
   ```

3. **Reading CSV**
   ```
   2. Reading playlist.csv...
   Loaded 91 songs from playlist.csv
   ```

4. **Searching Tracks**
   ```
   3. Searching for tracks on Spotify...
   [1/91] Searching: Girl You Loud - Chris Brown X Tyga
     ✓ Found: spotify:track:xxxxx
   [2/91] Searching: Favorite - Isabel LaRosa
     ✓ Found: spotify:track:xxxxx
   ```

5. **Logging**
   ```
   4. Writing log file...
   ✓ Log file saved: spotify_insertion_log.txt
   ```

6. **Confirmation**
   ```
   5. Ready to add 85 tracks to playlist.
   Proceed? (y/n): 
   ```
   - Type `y` to add songs
   - Type `n` to cancel

7. **Adding to Playlist**
   ```
   6. Adding tracks to playlist...
     Added batch 1: 85 tracks
   ✓ Done! Check your Spotify playlist.
   ```

---

## Output & Logging

### Log File (`spotify_insertion_log.txt`)

The script generates a detailed log file:

```
============================================================
SPOTIFY PLAYLIST INSERTION LOG
============================================================

Timestamp: 2026-05-04 17:34:59
Playlist ID: 3Vt7B8b8cKwgOXzAtbyzKX

------------------------------------------------------------
SUMMARY
------------------------------------------------------------
Total songs in CSV:    91
Successfully found:    85
Not found on Spotify:  6
Success rate:          93.4%

------------------------------------------------------------
SONGS NOT FOUND ON SPOTIFY (6 items)
------------------------------------------------------------

1. "prayer1" by Apr-27
   Suggested search: https://open.spotify.com/search/prayer1%20Apr-27

2. "KALYANI" by ARJN
   Suggested search: https://open.spotify.com/search/KALYANI%20ARJN
...
```

### Log Contents

- **Timestamp**: When the script ran
- **Summary**: Statistics (total, found, not found, success rate)
- **Missing songs**: Complete list with direct search links
- **Suggested search URLs**: Click to manually verify on Spotify

---

## Troubleshooting

### Common Issues

#### 1. "redirect_uri: Not matching configuration"

**Cause:** The redirect URI in the script doesn't match your Spotify app settings.

**Fix:**
1. Check your Spotify app settings → Redirect URIs
2. Ensure `.env` has the exact same URI:
   ```env
   SPOTIFY_REDIRECT_URI=http://127.0.0.1:8888/callback
   ```
3. Must match **exactly** (including `127.0.0.1` vs `localhost`)

#### 2. "Active premium subscription required"

**Cause:** Spotify Free accounts cannot use the Search API.

**Fix:**
- Option A: Upgrade to Spotify Premium
- Option B: Have someone with Premium create the app and share credentials
- Option C: Use the generated log to manually add songs

#### 3. "No module named 'requests'"

**Cause:** Dependencies not installed.

**Fix:**
```bash
pip install -r requirements.txt
```

#### 4. "Error: playlist.csv not found!"

**Cause:** CSV file is missing or in wrong location.

**Fix:**
- Ensure `playlist.csv` is in the same directory as the script
- Or set custom path in `.env`:
  ```env
  SPOTIFY_CSV_FILE=path/to/your/playlist.csv
  ```

#### 5. All songs show "Not found" (0% success rate)

**Possible causes:**
- Invalid/expired access token (re-run the script)
- API rate limiting (wait a few minutes)
- Spotify Premium requirement not met
- Network connectivity issues

**Check:** Look at the log file for specific error messages.

#### 6. Browser doesn't open for authentication

**Fix:**
1. Manually visit the URL shown in terminal
2. Or copy the authorization URL from terminal output
3. Complete authorization and return to terminal

---

## Project Structure

```
data_ex/
│
├── spotify_automation.py      # Main script
├── playlist.csv               # Input song list (you provide this)
├── spotify_insertion_log.txt  # Generated log (created on run)
│
├── .env                       # Your credentials (NEVER commit this)
├── .env.example               # Template for .env
├── .gitignore                 # Excludes .env and logs from git
│
├── requirements.txt           # Python dependencies
└── README.md                  # This file
```

---

## API Limitations

### Spotify Web API Quotas

| Endpoint | Limit |
|----------|-------|
| Search | Rate limited (script includes delays) |
| Add to Playlist | No limit, but 100 tracks per request (handled) |

### Account Requirements

| Feature | Free Account | Premium Account |
|---------|-------------|-----------------|
| Read playlists | ✅ Yes | ✅ Yes |
| Search tracks | ❌ No | ✅ Yes |
| Add to playlist | ❌ No | ✅ Yes |

### Known Limitations

1. **Song availability**: Some songs in your CSV may not be on Spotify
   - Log file will list these with search links
   
2. **Regional restrictions**: Songs available in one country may not be in another
   
3. **API Rate limits**: Excessive use may trigger temporary throttling
   - Script includes `time.sleep()` to prevent this

---

## Development

### Modifying the Script

Key functions in `spotify_automation.py`:

| Function | Purpose |
|----------|---------|
| `get_access_token()` | OAuth flow, opens browser |
| `read_playlist_csv()` | Parses CSV file |
| `search_track_flexible()` | Searches Spotify with fallbacks |
| `add_tracks_to_playlist()` | Adds tracks in batches |
| `write_log_file()` | Generates log report |

### Adding Debug Output

Uncomment or add print statements:

```python
# In search_track()
print(f"  Search URL: {url}")
print(f"  Response: {response.status_code}")
```

---

## License & Legal

- This project is for personal use
- Follow [Spotify's Developer Terms](https://developer.spotify.com/terms)
- Respect copyright and licensing
- Do not use for commercial purposes without proper licensing

---

## Support

If you encounter issues:

1. Check the log file (`spotify_insertion_log.txt`)
2. Verify your `.env` configuration
3. Ensure your Spotify app settings match
4. Check your Spotify account has required permissions

---

**Last Updated:** May 2026
