# DESIGN_BOT.md — MusicAI Chatbot

Living design doc for **MusicAI**, the in-app AI assistant. Read this before touching
`bot.py`, the `/api/bot/chat` route, or any `execute_bot_tool` handler.

Companion docs: `DESIGN.md` (frontend/SPA) · `DESIGN_ADMIN.md` (admin + analytics + data science).

---

## 1. What it is

MusicAI is a tool-using LLM agent that lets users control the app in natural language
(Indonesian or English): play music, build playlists, get recommendations, see their
listening stats, fetch lyrics, and control the player. It runs on a **local** Ollama model
(`qwen3:8b`) via the OpenAI-compatible API, so no data leaves the machine and there is no
API cost.

The app **degrades gracefully**: if the `openai` package isn't installed, `/api/bot/chat`
returns `503` and the rest of the app is unaffected (`_bot_available` guard).

---

## 2. Architecture & data flow

```
Browser chat UI
    │  POST /api/bot/chat  { message, history[], current_song_id }
    ▼
app.py  bot_chat()                         ← auth, history cap (20), BotLog write
    │  calls bot.chat(msg, history, tool_executor_logged)
    ▼
bot.py  chat()                             ← the tool-use loop (max 6 iterations)
    │  client.chat.completions.create(model="qwen3:8b", tools=TOOLS)
    │  ├─ LLM returns tool_calls ──► tool_executor(name, input)
    │  │                                   ▼
    │  │                          app.py  execute_bot_tool(name, input, user)
    │  │                                   ↳ reads/writes the SQLite DB, returns a dict
    │  │  (loop: feed tool result back to the LLM, repeat until it stops)
    │  └─ LLM returns final text ──► result["reply"]
    ▼
result dict (reply, songs, action, player_command, playlist_info, lyrics, …)
    ▼
Browser: render reply + dispatch player/playlist actions
```

Key files:
- `bot.py` — `TOOLS` (schemas), `SYSTEM_PROMPT`, `chat()` loop, `_get_client()` (points at `http://localhost:11434/v1`).
- `app.py` — `execute_bot_tool()` (~L1314, the dispatch), `bot_chat()` route (~L2165), `BotLog` model (~L220).

**Separation of concerns:** `bot.py` knows *nothing* about the database. It only knows the
tool *schemas* and runs the LLM loop. All DB work happens in `execute_bot_tool` (in app.py),
which `bot.py` receives as an injected `tool_executor` callback. Keep it that way.

---

## 3. Setup / requirements

| Requirement | Detail |
|---|---|
| **Ollama** running | `http://localhost:11434` |
| **Model pulled** | `ollama pull qwen3:8b` |
| **Python package** | `pip install openai` (only the SDK; it talks to Ollama, not OpenAI) |

If any of these is missing the bot is disabled but the app still runs.

---

## 4. Tool roster (11 tools)

Each tool is a schema in `bot.py` `TOOLS` + a handler branch in `execute_bot_tool`.
The **Data** column is what makes each tool tick — note the bot reads both the *library*
and the user's *behavior logs*.

| Tool | What it does | Data source | Example ask |
|---|---|---|---|
| `play_songs` | Find & play/queue songs by genre/artist/title | `Song` | "putar lagu rock" |
| `get_recommendations` | Personal recs (content-based hashmap) | playlists → `get_recommended_songs_for_user` | "rekomendasiin lagu" |
| `get_recommendation_history` | Past **Daily Recommendations** snapshots | `DailyRecommendation` | "rekomendasi kemarin apa?" |
| `get_listening_stats` | Recap: top songs/artists/genres, listen hours, listen-through | `PlayHistory` + `duration_played_ms` | "artis favoritku bulan ini?" |
| `get_liked_songs` | Show/play the user's liked songs | `UserSongLike` | "putar lagu yang aku suka" |
| `get_user_taste` | Taste profile (genre/artist prefs) | playlists + `ListeningHistory` | (internal: called before recs) |
| `manage_playlist` | Create/fill playlist by genre/artist/language **or** behavior (`from_history`) | `Song`, `PlayHistory`, `UserSongLike` | "buat playlist lagu yang sering kuputar" |
| `get_library_info` | Catalog summary (genres, top artists, playlists) | `Song`, `Playlist` | "ada genre apa aja?" |
| `control_player` | pause / resume / next / prev / stop | — (emits `player_command`) | "next" |
| `search_by_language` | Find songs by script/origin (japanese, korean…) | `Song` + `_LANG_SCRIPTS` | "lagu jepang" |
| `get_lyrics` | Lyrics for a song or the currently-playing track | `Song.lyrics` (+ Genius/ID3 fallback) | "liriknya apa?" |

### Behavior-aware tools (the logging → analytics → action loop)

`get_listening_stats`, `get_liked_songs`, and `manage_playlist(from_history=…)` were added so
the bot can act on **what the user actually does**, not just what's in the catalog. They read
the same event logs that power the admin analytics panels (see `DESIGN_ADMIN.md`), closing the
loop: *logging → analytics → LLM action*.

`manage_playlist`'s `from_history` modes:
- `most_played` — the user's most-played songs (`PlayHistory` count, per user).
- `completed` — songs they actually finish: highest avg listen-through (`duration_played_ms / Song.duration_ms`, min 2 plays).
- `liked` — songs in `UserSongLike`.

Playlist adds made by the bot are logged with `PlaylistLog(source="bot")`, so they show up
correctly in the **Playlist Churn** analytics panel.

---

## 5. Response contract

`bot.chat()` always returns this dict (consumed by the frontend):

```python
{
    "reply":          str,            # the LLM's natural-language answer (<think> tags stripped via _strip_think)
    "action":         "play" | "queue" | "recommend" | None,
    "songs":          list[dict],     # clickable cards: {id, title, artist, cover_url, audio_url}
    "player_command": str | None,     # 'pause'|'resume'|'next'|'prev'|'stop'
    "playlist_info":  dict | None,    # {id, name, songs_added}
    "lyrics":         str | None,     # plus song_title / song_artist when present
    "song_title":     str | None,
    "song_artist":    str | None,
}
```

**How a tool result becomes a response field** (`bot.py` chat loop): the loop only forwards
specific keys from each tool result:
- `songs` → `result["songs"]` + `action` ← `action_type`
- `player_command` → `result["player_command"]`
- `playlist_info` → `result["playlist_info"]`
- `lyrics` → `result["lyrics"]` (+ title/artist)

A tool's `description` string is fed back to the **LLM** (as the tool message), which narrates
it into `reply`. So: put machine-actionable data in the structured keys, put human-readable
context in `description`. Extra keys a tool returns (e.g. `listening_stats`, `history`,
`library_info`) are *not* forwarded to the frontend — they exist for clarity/debugging; the
`description` is what reaches the user.

---

## 6. The tool-use loop

`bot.chat()` runs up to **6 iterations** (`for _ in range(6)`):
1. Send messages + `TOOLS` to the model.
2. If the model returns `tool_calls`, execute each via `tool_executor`, append results as
   `role: "tool"` messages, loop again.
3. If the model returns plain text (or `finish_reason == "stop"`), that's the final `reply`.

Conversation history is capped at the **last 20 turns** in `bot_chat()` before being passed in.

`current_song_id` injection: if the user asks for lyrics of "this song" with no title/id, the
route injects the currently-playing `current_song_id` into the `get_lyrics` call (`bot_chat`
`tool_executor`). Translation requests (`translate`/`terjemah`/`arti`/…) suppress the raw
`lyrics` field so the model translates inline instead of dumping the original.

---

## 7. Logging & analytics

Every chat writes a `BotLog` row (`app.py` ~L2210):

| Column | Content |
|---|---|
| `user_message` | the user's message |
| `tools_called` | JSON array of tool names invoked this turn |
| `bot_reply` | reply text (truncated 2000 chars) |
| `songs_played` | count of songs returned |

Surfaced in admin analytics (**Bot tab**): total chats, play-conversion rate, and most-used
tools. The full transcripts (`user_message`/`bot_reply`) are stored but **not yet** surfaced —
a possible future panel (common intents, failed asks).

---

## 8. Known limitations

- **Local-only.** Requires Ollama + `qwen3:8b` running. No cloud fallback.
- **Small model routing.** `qwen3:8b` occasionally picks the wrong tool; the `SYSTEM_PROMPT`
  carries explicit routing rules to compensate (e.g. history vs. fresh recs, lyrics-of-this-song).
  When adding a tool, add a routing line to the prompt, don't rely on the schema description alone.
- **Data-skew in stats.** Listening-stats/recap reflect the heavy user-11 data dominance; other
  accounts look sparse (same caveat as the analytics panels).
- **No streaming.** Responses are returned whole, after the loop completes.

---

## 9. Future ideas (not built)

From the data we already log, candidate next tools:
- `get_skip_habits` — "what songs do I always skip?" (uses `completed` + listen-through).
- `get_rediscovery` — "play something I haven't heard in a while" (`ListeningHistory.last_listened_at`).
- `manage_artist_follow` — "follow Lady Gaga" (`ArtistFollowLog`).
- `manage_history` — "hide this song from my history" (`ListeningHistory.is_hidden`).
- **Bot transcript analytics panel** — mine `BotLog.user_message` for common intents / unmet asks.

---

## 10. How to add a tool (checklist)

1. **Schema** → add to `TOOLS` in `bot.py` (name, description, parameters).
2. **Handler** → add an `if tool_name == "…":` branch in `execute_bot_tool` (app.py). Return a
   dict with `description` (for the LLM) and any structured keys (`songs`+`action_type`,
   `player_command`, `playlist_info`, `lyrics`).
3. **Routing** → add a guidance line to `SYSTEM_PROMPT` so the small model picks it reliably.
4. **Test** → call `execute_bot_tool(name, input, user)` directly first (deterministic), then
   end-to-end with Ollama running.
5. **Log it here** in the tool roster.
