# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

**MyMusic** — a Spotify-like music streaming web app built as a Data Structures (Struktur Data) semester project. The data-structure implementations are intentional academic requirements: a **doubly linked list** powers the audio queue (frontend), and **hashmaps** (`defaultdict`) power the recommendation engine (backend).

## Running the App

```powershell
# Activate venv (Windows PowerShell)
.\venv\Scripts\Activate.ps1

# Start the Flask dev server
python app.py
```

The app runs on `http://127.0.0.1:5000`. Default admin credentials: `admin@example.com` / `admin123`.

The AI chatbot (`/api/bot/chat`) requires **Ollama** running locally at `http://localhost:11434` with the `qwen3:8b` model pulled. It is optional — the app degrades gracefully if `bot.py`'s `openai` import fails.

## Environment Variables

Copy `.env` and set:
- `GENIUS_API_KEY` — Genius API key for automatic lyrics fetching on song upload (optional; falls back to ID3 tags)

## Architecture

Everything lives in `app.py` (single-file Flask app, ~3100 lines):

| Section | What it does |
|---|---|
| **Models** (line ~52) | SQLAlchemy ORM: `User`, `Folder`, `Playlist`, `Song`, `ArtistProfile`, plus analytics log tables (`PlayHistory`, `SearchLog`, `BotLog`, `PlaylistLog`, `SearchClickLog`, `UserSession`, `HomeClickLog`) |
| **Recommendation engine** (line ~346) | `get_recommended_songs_for_user` / `get_recommended_songs_for_playlist` — scores candidate songs using artist+genre hashmaps built from the user's playlists |
| **Bot tools** (line ~723) | `execute_bot_tool` dispatches tool calls from the LLM to the database (play_songs, get_recommendations, manage_playlist, get_library_info, control_player, search_by_language, get_lyrics) |
| **Routes** (line ~1187) | All HTTP routes: auth, home, search, playlist/folder CRUD, song detail, artist profile, admin panel, analytics |
| **API routes** | `/api/bot/chat`, `/api/songs`, `/api/search_songs`, `/api/track/*` (play/complete/search-click/home-click), `/api/library/folders`, `/api/library/playlists` |

`bot.py` — standalone module that calls Ollama via the OpenAI-compatible API. `chat()` runs a tool-use loop (max 6 iterations) and returns a structured dict with `reply`, `songs`, `action`, `player_command`, `playlist_info`, `lyrics`. **See `DESIGN_BOT.md` for the full chatbot design** (tool roster, response contract, how to add a tool).

### Frontend

`templates/base_shell.html` — shared layout shell (sidebar + main content area + fixed bottom player). All pages extend this.

`static/js/global_player.js` — the entire audio player logic:
- **`DoublyLinkedList`** class manages the playback queue (nodes hold track objects)
- Handles play, pause, next/prev, shuffle, queue management
- Tracks play events to `/api/track/play` and completion to `/api/track/complete`
- Listens for bot commands dispatched via `window.dispatchEvent(new CustomEvent('bot-action', ...))`

### File Storage

| Type | Directory | Served via |
|---|---|---|
| Audio | `audio/` | `/audio/<filename>` |
| Song covers | `covers/` | `/covers/<filename>` |
| User avatars | `static/avatars/` | `/static/avatars/<filename>` |
| Artist avatars | `static/artist_avatars/` | `/static/artist_avatars/<filename>` |

### Auth & Roles

Session-based auth (`session["user_email"]`). Two roles: `"user"` and `"admin"`. All admin routes (`/admin/*`) check `user.role != "admin"`. Passwords are stored in plaintext (known issue, marked TODO in the code).

### Database

SQLite file `app.db` in the project root. Schema is auto-created on first run via `db.create_all()` inside `if __name__ == "__main__"`. The `playlist_song` association table implements the many-to-many Song↔Playlist relationship; the `lazy="dynamic"` on `Playlist.songs` means it returns a query object, so use `.filter_by()` for membership checks rather than `in` operator.

## Design Reference

`DESIGN.md` at the project root is the living design document for this project. Always read it before starting any task. It contains:
- UI/UX design decisions and component behaviour
- Known issues (in progress) with root causes documented
- To-do list for upcoming features
- Architecture notes specific to the frontend SPA (`base_shell.html`)

Companion design docs (read the one matching your task):
- `DESIGN_ADMIN.md` — admin panel, analytics, and the data-science roadmap.
- `DESIGN_BOT.md` — the MusicAI chatbot (architecture, 11-tool roster, response contract, how to add a tool).

When running skills like `/diagnose`, `/grill-with-docs`, or `/improve-codebase-architecture`, treat `DESIGN.md` as the primary design reference alongside any `CONTEXT.md`, and the companion docs above for admin/bot work.

## IMPORTANT

This user wants to learn english as well, so if the user asked you to record all of his english speaking, go to `D:\Test_vault\test\English Learning.md` and correct him and also write his mistakes in mistakes folder, read everything that folder has and write it in the relevant stuff, always adds it everytime the user prompts 