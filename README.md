# MyMusic

A Spotify-like music streaming web app built as a Data Structures (Struktur Data) semester project. The data-structure implementations are intentional academic requirements: a **doubly linked list** powers the audio queue (frontend), and **hashmaps** power the recommendation engine (backend).

## Features

- Browse, search, and stream songs
- Playlists and folders with drag-and-drop organization
- Personalized recommendations (artist + genre scoring)
- Artist profiles
- Admin panel with analytics dashboards
- Optional AI chatbot ("MusicAI") that controls the player via tool calls

## Requirements

- Python 3.11+
- (Optional) [Ollama](https://ollama.com/) running locally with the `qwen3:8b` model, for the AI chatbot

## Setup

```bash
# 1. Create and activate a virtual environment
python -m venv venv
# Windows PowerShell:
.\venv\Scripts\Activate.ps1
# macOS/Linux:
source venv/bin/activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Configure environment
cp .env.example .env   # then edit .env with your values

# 4. Run
python app.py
```

The app runs on http://127.0.0.1:5000

Default admin login (created on first run): `admin@example.com` / `admin123` — override via `.env`.

## Notes

- **Audio and cover files are not included** in this repository (they are large media files). The shipped `app.db` references songs that you will need to re-upload through the admin panel; until then, song listings appear but playback will not find the files.
- The database (`app.db`, SQLite) is created automatically on first run if absent.
- The AI chatbot is optional — the app degrades gracefully if Ollama is not running.

## Environment Variables

| Variable | Purpose |
|---|---|
| `GENIUS_API_KEY` | Genius API key for auto-fetching lyrics on upload (optional; falls back to ID3 tags) |
| `ADMIN_EMAIL` | Default admin email, used only on first run |
| `ADMIN_PASSWORD` | Default admin password, used only on first run |
