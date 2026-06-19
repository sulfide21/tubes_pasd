# MyMusic — Admin Panel Design

---

## 🔬 Data Science Roadmap & Analytics Deep-Dive (2026-06-08)

### 🧭 Analytics UI — tabbed navigation (2026-06-08, DONE)
The page was one endless scroll (~30 panels). Reorganized `admin_analytics.html` into a **sticky tab bar** with 6 categories — **Search · Home & Pages · Playback · Engagement · Bot · Users** — each a `.atab-panel` (show one at a time). Tab choice persists in `localStorage` (`adm_analytics_tab`) and supports a `#hash` deep-link; switching tabs scrolls content to top. Also **untangled the broken nested `grid-2`** (old lines 205/294 — Home grid wrapped a second grid containing Visited-Pages/Play-Source/Zero-Result); panels are now in clean per-tab groups (Zero-Result → Search tab, Play-Source → Playback tab). No backend/query change — purely template restructure; all panels/vars preserved.

### ⚠️ Deep-dive: the analytics is thinner than it looks
Diagnostics on `app.db` show the current panels are *technically correct but largely non-insightful* with present data:
- **Single-user concentration — 96% of all 1,463 plays are from ONE user (user 11).** user 1 = 4%, user 10 = 1 play. So every "Top Played / Most Skipped / Power Users / Play Trends" panel is essentially **one person's test log**, not population insight. (Searches are more even: user 1 = 38, user 11 = 35.)
- **~94% global skip baseline (6.2% completion)** — real (validated below), but it means skip-based panels can't discriminate; *every* song sits near 100% skip.
- **"Most Skipped Songs" panel is misleading** — `min 3 plays` threshold rewards tiny samples: a `3/3=100%` song outranks the 152-play/90% song that actually matters. Also AN5 (completed=NULL counted in denominator).
- **Only 17–36 songs have ≥3–20 plays** — "top N" panels cover a sliver of 113 songs.
- **Play count overcounts engagement** — median *skipped* play listened **1%** of the song → "plays" mostly count 1-second samples. "Top Played" ≈ "what the power user clicked through," not popularity.

**Recommendations (not yet applied):**
- Flip "Most Skipped" → **"Most Completed / Best Retained"** (rare finishes are the real signal under 94% skip), or rank by **deviation from the 94% baseline** with a confidence-adjusted score (Wilson lower bound) + a much higher min-play threshold.
- Weight "popularity" by **listen-time / completion**, not raw play count.
- Add a **data-coverage caveat** on the page (active users, songs-with-enough-plays) so panels self-disclose when statistically thin; gate population panels behind a min-data guard.

### ✅ `completed` label validated (not a logging artifact)
94% skip is real, confirmed two ways: (1) **mechanism** — `/api/track/play` inserts `completed=NULL`; `/api/track/complete` sends `completed:false` only when a NEW song starts before the current ends (skip, global_player.js ~L639), `true` on the audio `ended` event (~L875). (2) **data** — completed=1 plays listened median **100%**, completed=0 median **1%** (only ~2% disagree). Caveat: `duration_played_ms` ≈ wall-clock elapsed (includes pause) → slight over-estimate. Label is trustworthy; no need to re-derive it.

### 📊 Data Science shortlist (DS-course component) — TO BUILD
Built on existing event logs; scikit-learn/numpy/scipy already installed. Small-data caveats noted — methodology is what's graded.
1. **Listening Engagement / Skip model (reworked).** Predict skip vs engaged per play. Label = `completed` (validated). Features: `source`, hour/weekday from `played_at`, `replayed`, song duration/genre/year, artist mean-skip, user mean-skip, user×artist/genre affinity, is_recommendation. **Core challenge = 94% class imbalance** → class_weight/resampling; report **ROC-AUC, PR-AUC, confusion matrix, minority precision/recall** vs majority-class baseline. Output: per-play skip-risk score → could reorder the queue (analytics→product loop). [supervised ML + imbalance + interpretability]
2. **Recommender evaluation.** Offline eval of the existing SVD recommender via **temporal** train/test split (hide each user's recent ~20% of plays). Metrics: Precision@K, Recall@K, Hit-rate@K, NDCG@K vs a popularity baseline — proves SVD beats naive popularity.
3. **K-Means user personas + PCA.** Cluster users by [plays, skip rate, genre diversity, playlists, bot use] → personas; PCA scatter. (Thin at n≈11 — demonstrates method.)
4. **Engagement funnel + Long-tail/Pareto.** Pareto: cumulative play share vs song share + **Gini coefficient**. Funnel: search→click→play→complete→add counts (aggregate; label honestly — stages aren't session-linked). Pure stats, robust, readable.
5. **Listen-through / skip-survival curve (new).** % of plays surviving past 10/25/50/90% of the song (video-retention style) from reliable `duration_played_ms`; split instant skips (<few s) vs considered skips. Free, attractive visual + a model feature.

---

## 🔍 Audit findings (2026-06-08) — WON'T FIX (by user decision)

Bug audit of the admin routes + templates. **User decided not to fix these** — the project is a learning sandbox for practicing data-engineering / infrastructure, and H1/H2 are exactly the class of problem that *proper* infra (referential integrity, surrogate keys, immutable fact tables) solves structurally rather than per-route patching. Kept here as learning notes, not a TODO.

**🔴 High (data integrity)**
- **H1 — `admin_delete_song` (app.py ~L2673) orphans 9 tables.** Only the `playlist_song` M2M is unlinked; deleting the `Song` leaves rows in PlayHistory, UserSongLike, PinnedSong, ListeningHistory, DownloadLog, SearchClickLog, HomeClickLog, PlaylistLog (all FK `song.id`, no cascade). SQLite FK enforcement is off → no crash, but orphans accumulate and `Song.query.get(orphan_id)` → None can blank/break the sidebar (pinned song), Liked Songs, etc. **Fix:** delete dependent rows before `db.session.delete(song)` (or add cascade).
- **H2 — Artist rename (`admin_edit_artist_by_id` ~L2824) only updates `Song.artist`.** Name-keyed tables left stale: `UserFollowedArtist.artist_name`, `ArtistFollowLog.artist_name`, `UserSavedAlbum.artist`, sidebar pinned-artist key → followers/savers lose the link on rename. **Fix:** bulk-update those `artist_name`/`artist` columns in the same `old_name != name` block.

**📈 admin_analytics audit (2026-06-08) — data sources mapped + bugs found**
Reads 9 event-log tables: `PlayHistory` (track_play), `PageView` (track_pageview), `SearchLog` (api_search_songs/search_results_page), `SearchClickLog` (track_search_click), `HomeClickLog` (track_home_click), `DownloadLog` (download_*), `ArtistFollowLog` (api_artist_follow), `BotLog` (bot_chat), `playlist_song` (membership). ~22 aggregate queries/load. Bugs:
- **AN1 🟡 → ✅ FIXED** — Top Visited Artist/Genre panels showed **URL-encoded** names. Now `admin_analytics()` aggregates these in Python via a `_page_name()` helper that strips the prefix + `#fragment`/`?query` and `urllib.parse.unquote()`s the name. Template drops the old `replace()` filter. Verified: `Osama llama`, `ツユ` render correctly.
- **AN2 🟡 → ✅ FIXED** — Path fragments split counts. Same `_page_name()` normalization merges them: `BCC Gaming` now 22 (was 18 + `BCC Gaming#albums` 3 + 1). Unique-visitor count recomputed as a `set` per normalized name (can't sum across merged paths).
- **AN3 🟢** — `search_click_summary` orders queries by sum of only the kept top-5 clicks (slight undercount).
- **AN4 🟢** — `zero_result_searches` can't match pre-`result_count` rows (NULL); expected.
- **AN5 🟢** — skip-rate: `completed IS NULL` plays count in denominator, never as skipped → dilutes %.
- **AN6 🟢** — ~22 uncached aggregate queries/load; fine at scale now.
- **AN7 🟢** — INNER JOINs drop deleted-song rows from rankings (ties to H1 orphans).

**🩺 Library Health rebuilt (2026-06-08)**
- Was 3 hardcoded checks (cover/lyrics/duration) in 3 repeated panels. Now checks **every Song attribute** (`audio_url`, `title`, `artist`, `cover_url`, `duration_ms`, `album`, `genre`, `year`, `description`, `lyrics`), treating `None` *and* blank/whitespace strings as missing. `audio_url`/`title`/`artist` flagged **critical** (breaks playback/identity). Route fetches all songs once, computes counts + a per-song `flagged` list in Python (no N queries).
- **Redesigned UI:** 4 stat cards (Total / Clean / With Issues / Critical), an **Attribute Coverage** overview table (per-field missing count + coverage bar, green/orange/red by severity), and a single **Flagged Songs** table — one row per problem song with issue **badges** (critical badges red), a red left-edge marker on critical rows, **search + "Critical only" toggle + pagination** (15/page). Live data: 113 songs, 2 clean, 111 with issues, 0 critical (top gaps: Description 101, Year 35, Lyrics 18).
- **Per-attribute filter chips** — a chip per field (with its missing count) under the search; clicking shows only songs missing that field (multi-select = union, e.g. Genre+Year shows songs missing either). Critical chips highlight red; a ✕ Clear chip appears when any are active. Rows carry `data-issues="<attr keys>"`; `checks`/`flagged` now expose `attr`/`keys` from the route.

**🔵 Users page audit (2026-06-08)**
- **U1 🔴 → ✅ FIXED. "Online Now" overcounted (broken presence).** Was: `login()` inserts a new `UserSession` each login; `logout()` closes only the *latest* open one (app.py ~L4362); browser-close/idle never closes a session → 31/33 sessions open (user 11 had 25) → "Online Now" + green ● Online badges ~permanent. **Fix:** `admin_users()` now derives `online_user_ids` from **`PageView` recency** — distinct `user_id` with `viewed_at >= now-15min` (UTC; ORM binds consistently with stored UTC wall-clock). Verified: old=3 stale, new=0 (no recent pageviews). Stat-card footer → "Active in the last 15 min". UserSession session-open logic untouched (still used by login/logout; just no longer the presence source).
- **📊 User analytics moved to `admin_analytics`** — the **New Registrations** chart (`reg_days`) + the 3 segmentation panels (Power Users / Most Playlists / Top MusicAI Users) moved out of `admin_users` into a new **"User Analytics"** section on the Analytics page (that's where the data-science stuff lives). Queries relocated `admin_users()` → `admin_analytics()`; Users page now = KPI stat cards + the user table only. Removed the now-dead `_date` import from `admin_users`.
- **🎨 Users table redesigned to the Songs/Artists pattern** — dropped the toolbar show/hide search for a filter-bar (search + sort dropdown + Reset), `.table-card`, client-side **merge sort** (Newest/Oldest joined, Name A–Z/Z–A, Plays, Playlists) + **pagination** (15/page) + a **no-results row**. Rows carry `data-name/email/joined/plays/playlists`; the `#` column renumbers per page. Stats / registration chart / segmentation panels unchanged.
- **U2 🟡** — TZ: `admin_users` (~L3143) naive `datetime.now()` cutoffs vs tz-aware `created_at`; `cutoff_7d` dead; `reg_days` naive day-boundaries. `new_this_month` patched via `naive()` helper but cutoff still local-naive.
- **U3 🟡** — N+1: `user_stats` loop runs 2 queries/user (play_count, playlist_count). Collapsible to 2 group-by queries.
- **U4 🟢** — Read-only page; role mgmt is CLI-only (`manage_roles.py` cmd_promote/demote). No moderation in UI (in "needs discussion" list).
- **U5 🟢** — User table search = simple show/hide, no "no results" row, no pagination (inconsistent with Songs/Artists pages; fine at current scale).

**🟡 Medium**
- **M1** — `admin_artists` (~L2699) mutates DB on GET (auto-creates ArtistProfile + commits every load/search). Read endpoint with side effects.
- **M2** — TZ mismatch: `admin_users` uses naive `datetime.now()` (~L3143); `admin_page` uses `datetime.now(timezone.utc)` (~L2240). Skews "new this month"/"active 7d" by UTC offset.
- **M3** — `cutoff_7d` (~L3143) computed but unused (dead code).

**🔧 Artists page reorg (2026-06-08)**
- **Moved "Top Played Artists" → Analytics.** Removed the panel + its `top_played` query from `admin_artists`/`admin_artist.html`. Added a `top_played_artists` query (top 10 by PlayHistory, `admin_analytics()`) and a new **"ARTIST PERFORMANCE"** `grid-2` on `admin_analytics.html` pairing **Top Played Artists** with the existing **Artist Follow Activity** (foundation for planned artist-analytics expansion).
- **Redesigned the All Artists table to the Songs-page pattern.** Dropped the server-side `?q=` GET search form; the route now renders *all* artists and the table does **client-side search + sort + pagination** (merge sort, 15/page) like `admin_view_all_song.html`. Sort modes: Name A–Z/Z–A, Songs Most/Fewest (rows carry `data-name`/`data-songs`). Added `onerror` avatar fallback (was missing — audit A5). Stat cards kept.

**🐞 Fixed — Edit Artist crashed: `current_user is undefined` (2026-06-08)**
- `admin_edit_artist_by_id` rendered `edit_artist.html` without `current_user=user` in all 4 `render_template` calls, but `base_admin.html`'s topbar needs it → Jinja UndefinedError on the Edit Artist page. Every other admin route passed it; this was the lone omission. Fixed by adding `current_user=user` to all four renders.

**🧹 Done — one-time ghost cleanup (2026-06-08)**
- Deleted 10 fully-unreferenced `ArtistProfile` husks (0 songs / 0 follows / 0 saved / 0 follow-log rows): `-S`, `Basshunter`, `Red Army choir`, `Red army choir`, `TUYU`, `Tuyu`, `asd`, `asep`, `awdsfe`, `ツユ (TUYU)`. `artist_profiles` 84 → 74 (= distinct `Song.artist`). Backup at `app.db.bak_20260608140337`.
- **Root causes NOT fixed (by-design, see above):** `get_or_create_artist_profile()` (app.py ~L506) matches `name` **case-sensitively/exact** → casing variants mint new rows; renames in BOTH `admin_edit_artist_by_id` *and* the public `artist_profile_page()` POST (app.py ~L537) move songs but never delete the old profile → new husks. So ghosts can re-accumulate; re-run the cleanup query when needed:
  `DELETE FROM artist_profiles WHERE name NOT IN (SELECT DISTINCT artist FROM song WHERE artist IS NOT NULL AND artist != '');`

**🟢 Low / polish**
- **L1** — `base_admin.html` still on OLD low-contrast tokens (border `0.14`, muted `#9a9a9a`) — duller than the redesigned main shell (`base_shell.html` now uses `--surface`, `--border-region #2a2a2a`, text `#fff`/`#b3b3b3`).
- **L2** — admin uses orange `#fb923c` + green status colors despite doc saying "No orange."
- **L3** — song-list Reset button (admin_view_all_song.html ~L312) doesn't reset the Sort dropdown.
- **L4** — YouTube quick-add stores YT thumbnail as external hotlink `cover_url` (can rot).

---

## Status

### ✅ Done
- `base_admin.html` — shared shell (sidebar, topbar, CSS tokens, avatar dropdown, toast system)
- All 9 templates extend it: `admin_home`, `admin_view_all_song`, `admin_add_song`, `admin_edit_song`, `admin_artist`, `edit_artist`, `admin_users`, `admin_analytics`, `admin_library_health`
- No emoji icons, no blue/orange accents, no duplicate CSS, no `onclick` nav — all clean
- Toast notification system — `base_admin.html` renders Flask `get_flashed_messages()`; slide-up, auto-dismiss after 3s; green border for success, red for error
- Flash calls added to `app.py` for: add song, edit song, delete song, edit artist
- Analytics page — updated subtitle; 4 T2-3 panels now in `grid-2` pairs (Artist Pages + Genre Pages, Play Source + Zero-Result Searches)

#### `admin_view_all_song` redesign ✅
- Columns: Cover (32×32 thumbnail), Title, Artist, Album, Genre, Year, Duration, Downloads, Date Added, Actions
- Genre dropdown is dynamic — pulled from distinct `Song.genre` values in DB (no longer hardcoded)
- Default sort: newest first (`Song.created_at DESC`)
- Client-side pagination: 15 per page; JS filter/sort works across all songs, pagination re-renders on filter change
- Analytics panels removed — moved to `admin_analytics`
- Backend: passes `download_counts` dict (from `DownloadLog`) and `genres` list to template

#### `admin_analytics` additions ✅
- "Top 10 Most Played" + "Top 10 Added to Playlists" panels added in a `grid-2` at the bottom (relocated from songs page)
- Backend: `admin_analytics()` now queries and passes `top_songs`, `top_playlist_songs`

#### YouTube Quick Add (`admin_add_song`) ✅
- New route `POST /admin/extract-youtube` — extracts metadata + downloads audio via yt-dlp + ffmpeg
- Auto-fills: title, artist (channel), album (=artist), genre (="Other"), year, cover (thumbnail URL), audio (mp3), description, duration, lyrics (Genius)
- `admin_add_song.html`: "Quick Add from YouTube" card at top + "or add manually" divider
- Full-page loading overlay — spinner + cycling status messages (0s / 4s / 20s / 50s / 90s marks)
- yt-dlp installed in correct venv via `.\venv\Scripts\python.exe -m pip install yt-dlp` (not `pip install`)
- Windows charmap fix: `sys.stdout`/`sys.stderr` redirected to `io.StringIO()` during all yt-dlp calls; `_SilentLogger` suppresses yt-dlp console output
- Genius fix: removed `print()` calls from `fetch_lyrics_genius` (charmap source); added `verbose=False`; title cleaning strips `(Official Video)`, `[MV]`, etc. and `Artist - ` prefix before searching

### 📋 Ready to implement (data exists)
- [x] Skip rate — panel on `/admin/analytics` (most-skipped songs, min 3 plays)
- [x] Artist follow activity — panel on `/admin/analytics` (follows/unfollows/net per artist)
- [x] Play trends over time — panel on `/admin/analytics` (daily plays, last 30 days)
- [x] Song discovery path — panel on `/admin/analytics` (source + completion rate)
- [x] Download analytics — panel on `/admin/analytics` (by type + top downloaded songs)
- [x] `tools_called` → JSON array in `BotLog` (was comma-separated string)
- [x] Log bot reply text + play conversion in `BotLog` (`bot_reply`, `songs_played` columns added)

### 💬 Needs more discussion before implementing
- Dashboard layout enhancement
- User detail page (`/admin/users/<id>`)
- User moderation (force-logout, suspend, reset password)
- Audit & logging
- Bot analytics page (`/admin/analytics/bot`)
- Genre popularity breakdown

---

## Machine Learning — SVD Recommendation Engine

### Status: ✅ Implemented

### What it is
A **collaborative filtering** upgrade layered on top of the existing hashmap recommender. Uses `TruncatedSVD` (scikit-learn) to learn latent taste vectors from user–song interaction history, then recommends songs that users with similar patterns listened to.

The existing hashmap recommender (`get_recommended_songs_for_user`, `get_recommended_songs_for_playlist`) is **unchanged** — it's the academic requirement (doubly linked list + hashmap). The SVD engine is a separate layer exposed only through the new **Daily Recommendations** section on home.

### Architecture

```
PlayHistory  ─┐
               ├─→ interaction matrix (user × song) ─→ TruncatedSVD ─→ U (users) + V (songs)
PlaylistLog  ─┘                                                          ↓
                                                           cosine similarity scores
                                                                         ↓
                                                       get_daily_recommendations(user)
                                                                         ↓
                                                        home.html "Daily Recommendations"
```

### Interaction weights

| Event | Weight |
|---|---|
| Song played | +1.0 |
| Play completed (not skipped) | +1.0 |
| Replay | +0.5 |
| Added to playlist | +3.0 |
| Removed from playlist | −1.0 |

`PlaylistLog` is weighted heaviest because it's a deliberate curation decision, not passive listening.

### Key functions (`app.py`)

| Function | Purpose |
|---|---|
| `_build_rec_model()` | Builds sparse matrix, fits SVD, caches result for 2 hours |
| `_svd_scores_for_user(user_id, exclude_ids)` | Returns `(song_id, score)` list via user latent vector × song matrix |
| `_svd_scores_for_songs(seed_ids, exclude_ids)` | Returns scores via centroid of seed song vectors (item-based CF) — used by playlist recommender |
| `get_daily_recommendations(user, limit)` | Pure SVD. Returns empty list if user has no signal yet |
| `invalidate_rec_cache()` | Forces model rebuild on next request |

### Model cache
- Rebuilt every **2 hours** automatically (TTL in `_REC_CACHE_TTL`)
- Force-invalidated immediately when user clears their listening history
- Stored in module-level `_rec_cache` dict — lost on server restart (intentional, cheap to rebuild)
- Requires ≥ 2 users and ≥ 2 songs with interactions to build; otherwise returns empty gracefully

### n_components
Capped at `min(20, n_users − 1, n_songs − 1)`. With the current dataset (3 users, 59 songs) this is 2 — very low-dimensional. As users grow, the model automatically gets richer without any code changes.

### History clear behavior
- `clear_listening_history` sets `User.rec_cutoff_at = now` and calls `invalidate_rec_cache()`
- `_build_rec_model` skips any `PlayHistory` entry older than the user's `rec_cutoff_at`
- `PlaylistLog` is **not** reset — playlists still reflect the user's taste
- Analytics data (`PlayHistory` rows) are preserved, just ignored by the recommender

### Frontend
- Section: **"Daily Recommendations"** on `home.html`, between Preferred Songs and Listening History
- Only renders when `daily_recommendations` is non-empty (hidden for new users with no signal)
- Hooks into `trackHomeClick` with `section:'Daily Recommendations'` — already tracked in analytics

### Known limitations / future ideas
- **Cold start**: New users with no play/playlist history get no daily recommendations. Could seed from globally popular songs filtered by their stated genre preference.
- **Skip prediction** (not yet built): `PlayHistory.completed` is a binary skip label. A logistic regression on genre + artist + source could deprioritize likely-skipped songs in queue. Data exists, just not wired up.
- **Lyrics mood tagging** (rejected for now): TF-IDF on lyrics can't capture musical feel — a sad-lyric song can have a happy-sounding track. Would need audio features (MFCCs via librosa) or a pretrained embedding.
- **Item-based CF for playlist page**: `_svd_scores_for_songs` is already implemented and wired into the playlist recommender's internal logic, but currently unused in the UI outside of that function.

---

## Layout

```
┌──────────────┬──────────────────────────────────────┐
│ Sidebar 220px│ .adm-main                            │
│ (sticky,     │  ┌─ Topbar 56px (sticky)             │
│  100vh)      │  └─ .adm-content (overflow-y auto)   │
└──────────────┴──────────────────────────────────────┘
```

No player bar in admin.

---

## Design Tokens

Same as main app — no divergence:

```css
--bg-page:       #000000
--bg-main:       #111111
--bg-card:       #151515
--bg-panel:      #000000
--accent:        #ffffff
--text-main:     #f5f5f5
--text-muted:    #9a9a9a
--border-subtle: rgba(255,255,255,0.14)
--radius-card:   8px
```

No blue. No orange. All charts use `#ffffff` / `rgba(255,255,255,.08)` fills.

---

## Sidebar (220px)

- Logo: white circle `music-2` icon + "MyMusic Admin" text
- Nav `<a>` links, Lucide icons, muted by default, white on hover/active
- Active state: `background: rgba(255,255,255,.06)` + `border-left: 2px solid #fff`
- Footer: pill "Back to app" button → `/home`

| Page | Route | Icon |
|---|---|---|
| Dashboard | `/admin` | `layout-dashboard` |
| Songs | `/admin/songs` | `music-2` |
| Artists | `/admin/artists` | `mic-2` |
| Users | `/admin/users` | `users` |
| Analytics | `/admin/analytics` | `bar-chart-2` |
| Library Health | `/admin/library-health` | `shield-check` |

---

## Topbar (56px)

```
[Page title (15px 600)]  [Page badge pill]    →    [Avatar button]
```

- `background: #000`, `border-bottom: 1px solid var(--border-subtle)`
- Avatar: user initial, `background: #151515`, `border: 1px solid var(--border-subtle)` — no orange
- Avatar dropdown: display name + email label, Profile, Settings, Log out (danger)

---

## Tracking Fixes & New Data Collection

### Tier 1 — Fix Broken/Missing Source Data (frontend-only, no new models)

> **Status: ✅ Verified**

**T1-1: Bot play source always writes wrong value** ✅ verified
- Root cause: `_deriveSource()` in `global_player.js` reads `window.location.pathname`. When the bot plays songs from the chat panel, the user is on `/home`, so `PlayHistory.source` is written as `'home'` — not `'bot'`. The `'bot'` value in the source comment is never actually written.
- Fix: `base_shell.html` now passes `source: 'bot'` in opts → `loadQueueFromTracks` stores it as `_sourceOverride` → `playNode` uses it instead of `_deriveSource()`.
- Impact: `PlayHistory.source = 'bot'` will work for the first time, enabling bot-to-play conversion analytics.
- ~~⚠️ Known gap: only the `action === 'play'` bot path passed `source: 'bot'`. The `action === 'queue'` path called `addToQueue` with no source.~~ Fixed: `addToQueue` now accepts `opts = {}` and sets `_sourceOverride` when `opts.source` is provided; `base_shell.html` now passes `{ source: 'bot' }` on the queue path.

**T1-2: Recommendation play source untracked** ✅ verified
- Root cause: Songs auto-appended by the recommendation engine have `_isRec: true` on their track object but `_deriveSource()` still reads the URL when they play.
- Fix: `playNode()` now checks `t._isRec` first — if true, sends `source: 'recommendation'`.
- Impact: Measures actual recommendation engine effectiveness for the first time.

**T1-3: Song Library page plays log as `'other'`** ✅ verified
- Root cause: `_deriveSource()` had no case for `/songs*`, falling through to `return "other"`.
- Fix: Added `if (p.startsWith("/songs")) return "library";` to `_deriveSource()`.
- Impact: Cleans up the `'other'` bucket; "discovered via library browse" becomes a real source.

---

### Tier 2 — New Models & Data Collection (backend + frontend)

> **Status: ✅ Verified (all)**

**T2-1: Download tracking** ✅ verified
- New model: `DownloadLog` — `id`, `user_id` (FK user), `song_id` (FK song, nullable for playlist/album downloads), `download_type` (`'song'|'playlist'|'album'`), `item_id` (song_id, playlist_id, or None for album), `downloaded_at`
- Backend: `DownloadLog` row written in all three download routes: `download_song`, `download_playlist`, `download_album`.

**T2-2: Artist follow/unfollow event log** ✅ verified
- New model: `ArtistFollowLog` — `id`, `user_id` (FK user), `artist_name`, `action` (`'follow'|'unfollow'`), `acted_at`
- Backend: `ArtistFollowLog` row written in both POST and DELETE branches of `api_artist_follow`.

**T2-3: Surface existing PageView data in admin** ✅ verified
- Backend: `admin_analytics()` queries and passes `top_visited_artists`, `top_visited_genre_pages`, `play_source_breakdown`, `zero_result_searches` to the template.
- Template: `admin_analytics.html` renders all four panels.

**T2-4: Zero-result search tracking** ✅ verified
- Model change: `result_count` INTEGER column (nullable) added to `SearchLog`.
- Backend: `search_results_page()` writes `result_count = len(song_results) + len(artist_results)`.

**T2-5: Playlist add source context** ✅ verified
- Model change: `source` VARCHAR(30) column (nullable) added to `PlaylistLog`.
- Frontend: All 4 context menu call sites pass `source: 'context_menu'`. Bot handler writes `source='bot'`.
