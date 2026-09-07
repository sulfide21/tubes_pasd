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

No database setup is needed. The schema, an admin account, and a starter playlist are all created the first time you run the app.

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

Open http://127.0.0.1:5000

## Your first run

The app starts with an empty library. That is expected: **no music ships with this repository.**

1. Sign in with the admin account created on first run — `admin@example.com` / `admin123` by default, or whatever you set in `.env`.
2. Open the admin panel and upload your own MP3 files.
3. Play one. The queue, recommendations and analytics only have something to show once songs exist.

Uploaded audio lands in `audio/` and cover art in `covers/`. Both directories are ignored by git, so your library stays on your machine.

Lyrics are read from each file's ID3 tags. Set `GENIUS_API_KEY` in `.env` if you would rather fetch them from Genius on upload.

## Notes

- **No database is included.** `app.db` is created on first run and ignored by git, because a real one holds real accounts and listening history. Delete the file and restart to get a clean slate.
- **No audio or cover files are included.** They are large, and they are not mine to redistribute.
- **Change the admin password** before running this anywhere other than your own machine. `debug=True` is set in `app.py`, which is correct for coursework and unsafe on a public network.
- The AI chatbot is optional. Without Ollama running, the app degrades gracefully and everything else still works.

## Environment Variables

| Variable | Purpose |
|---|---|
| `GENIUS_API_KEY` | Genius API key for auto-fetching lyrics on upload (optional; falls back to ID3 tags) |
| `ADMIN_EMAIL` | Default admin email, used only on first run |
| `ADMIN_PASSWORD` | Default admin password, used only on first run |
