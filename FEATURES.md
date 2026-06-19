# Features

## Legend
- ✅ Done
- 🔧 Partially done / needs polish
- 📋 Planned

---

## Auth & Accounts

| Status | Feature |
|--------|---------|
| ✅ | Login / register with session-based auth |
| ✅ | Admin role (`role = "admin"`) with separate admin panel |
| ✅ | Password stored as bcrypt hash |
| ✅ | `last_login` + `last_device` (user-agent parsed) tracked on login |
| ✅ | `UserSession` table — login/logout timestamps |
| ✅ | Password change in settings (current + new + confirm, bcrypt hashed) |
| 📋 | Password reset flow — reset token + expiry, email-based recovery |

---

## User Profile & Settings

| Status | Feature |
|--------|---------|
| ✅ | Display name editable (settings) |
| ✅ | Avatar upload (profile modal) |
| ✅ | Settings page — single scrollable page (Profile, Password, Privacy, Danger Zone cards) |
| ✅ | Profile bio, gender, birthday editable in settings |
| ✅ | Member-since date displayed (read-only) |
| ✅ | Password change in settings (current + new + confirm, bcrypt hashed) |
| ✅ | Privacy section — clear history, unlike all |
| ✅ | Danger Zone — delete account with password confirmation |
| 📋 | Profile/settings edit audit log |

---

## Music Library

| Status | Feature |
|--------|---------|
| ✅ | Songs with title, artist, album, genre, year, duration |
| ✅ | Cover image + audio file upload |
| ✅ | Lyrics (ID3 tags + Genius API fallback) |
| ✅ | Albums view (grouped by artist + album) |
| ✅ | Genres view + genre page |
| ✅ | Artist profiles (bio, avatar, song list) |
| ✅ | Song detail page |

---

## Playlists & Folders

| Status | Feature |
|--------|---------|
| ✅ | Create / delete / rename playlists |
| ✅ | Add / remove songs from playlists |
| ✅ | Folders — group playlists inside folders |
| ✅ | Playlist song add/remove logged (`PlaylistLog`) |
| 📋 | Playlist lifecycle log (create / delete / rename) |
| 📋 | Folder lifecycle log (create / delete / rename) |
| ✅ | Harvest user preference data from playlists + history → `get_user_taste` bot tool |

---

## Liked Songs

| Status | Feature |
|--------|---------|
| ✅ | `UserSongLike` table (user_id, song_id, liked_at) |
| ✅ | Like/unlike toggle — `POST /api/songs/<id>/like` |
| ✅ | Like button in global player bar |
| ✅ | Liked Songs page (`/liked-songs`) — full song list, play all, unlike |
| ✅ | "Preferred Songs" section on home page |
| ✅ | Sidebar "Liked Songs" entry |
| ✅ | Like count per song (`Song.like_count`) |
| ✅ | Like/unlike history logged (`SongLikeLog`) |
| ✅ | Like state syncs between player and liked songs page |

---

## Listening History

| Status | Feature |
|--------|---------|
| ✅ | `ListeningHistory` table — one row per user+song, with `play_count`, `first_listened_at`, `last_listened_at`, `is_hidden` |
| ✅ | Upserted on every play via `POST /api/track/play` |
| ✅ | `GET /api/history` — returns visible history, newest first |
| ✅ | Soft-delete one entry — `POST /api/history/<id>/remove` |
| ✅ | Clear all history — `POST /api/history/clear` |
| ✅ | Home page "Listening History" section fetches from backend |
| ✅ | Song Library history view fetches from backend |
| ✅ | "Clear history" button on library history page |

---

## Global Player

| Status | Feature |
|--------|---------|
| ✅ | DoublyLinkedList-based playback queue |
| ✅ | Play / pause / next / prev |
| ✅ | Shuffle mode |
| ✅ | Progress bar + seek |
| ✅ | Queue panel (add / remove songs) |
| ✅ | Queue operations logged (`QueueLog`) — explicit add/remove only |
| ✅ | Bulk play logging — `playPlaylist` (Play all) now logs all queued songs to `QueueLog` |
| ✅ | "Now Playing" source label (e.g. "Playing from: Playlist X") |

---

## Data Tracking & Analytics

| Status | Feature |
|--------|---------|
| ✅ | `PlayHistory` — every play event, with `source`, `replayed`, `completed`, `duration_played_ms` |
| ✅ | Play source auto-derived from URL path (`_deriveSource()`) |
| ✅ | `Song.play_count` incremented on every play |
| ✅ | `SearchLog` — every search query |
| ✅ | `SearchClickLog` — clicks on search results (song or artist) |
| ✅ | `HomeClickLog` — clicks on home page sections |
| ✅ | `PageView` — every SPA navigation + full page load |
| ✅ | `QueueLog` — queue add/remove events |
| ✅ | `SongLikeLog` — like/unlike events |
| ✅ | `BotLog` — AI chatbot interactions |
| ✅ | `PlaylistLog` — playlist song add/remove |
| 📋 | Profile/settings edit log |
| 📋 | Playlist lifecycle log (create/delete/rename) |
| 📋 | Folder lifecycle log |
| 📋 | Admin action log |
| 📋 | `BotLog.tools_called` → convert from CSV to JSON for proper querying |

---

## Recommendations & Home

| Status | Feature |
|--------|---------|
| ✅ | `get_recommended_songs_for_user` — hashmap-based scoring by artist + genre |
| ✅ | `get_recommended_songs_for_playlist` — same, scoped to a playlist |
| ✅ | "Preferred Songs" on home (liked songs preview) |
| ✅ | "Listening History" section on home |
| ✅ | "New Releases" section |
| ✅ | "Random Songs" section (shuffled on each load) |
| ✅ | "Albums" section |
| ✅ | "Browse by Genres" section |
| ✅ | "Your Playlist" section |

---

## Search

| Status | Feature |
|--------|---------|
| ✅ | Full-text search across songs, artists, albums, genres |
| ✅ | Search history (localStorage) with clear + remove per item |
| ✅ | Search queries logged (`SearchLog`) |
| ✅ | Search result clicks logged (`SearchClickLog`) |

---

## AI Chatbot

| Status | Feature |
|--------|---------|
| ✅ | Ollama-backed chatbot (`qwen3:8b`) via OpenAI-compatible API |
| ✅ | Tool use loop (max 6 iterations) — play songs, get recommendations, manage playlist, search, lyrics, player control |
| ✅ | `get_user_taste` tool — builds taste profile (top genres, top artists) from playlists + listening history before recommending |
| ✅ | Bot interactions logged (`BotLog`) |
| 📋 | `tools_called` stored as JSON instead of CSV |

---

## Artists

| Status | Feature |
|--------|---------|
| ✅ | Artist profile page (bio, avatar, song list) |
| ✅ | Artist profile editable from admin |
| 📋 | Follow artists — `user_artist_follow` table |
| 📋 | Follow button on artist profile page |
