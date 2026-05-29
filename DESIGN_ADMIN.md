# MyMusic — Admin Panel Design

---

## Status

- [ ] Build `base_admin.html` (shell, sidebar, topbar, tokens)
- [ ] Rebuild `admin_home.html` (most complex — stats, charts, table)
- [ ] Rebuild list/table pages (`songs`, `artists`, `users`, `analytics`, `library_health`)
- [ ] Rebuild form pages (`add_song`, `edit_song`, `edit_artist`)

---

## Why It Needs a Full Rebuild

- Every page has **full CSS duplicated** — no shared base template. Any change requires editing 9 files.
- **Emoji icons** (📊🎵🎤) instead of Lucide — breaks icon consistency.
- **Blue-tinted accents** (`#60a5fa` chart bars, `#f97316` orange avatar, `radial-gradient(#0f172a, #020617)` background) that clash with the monochrome design system.
- **Static player mockup** in `admin_home.html` — non-functional dead HTML.
- No `<a>` links — all navigation uses `onclick="window.location.href=..."`.

---

## Layout

```
┌──────────────┬──────────────────────────────────────┐
│ Sidebar 220px│ .admin-main                          │
│ (sticky,     │  ┌─ Topbar 56px (sticky)             │
│  100vh)      │  └─ .admin-content (overflow-y auto) │
└──────────────┴──────────────────────────────────────┘
```

No player bar in admin.

---

## Shared Base Template: `base_admin.html`

All 9 pages extend this single template. Contains:
- CSS variable definitions (reuse main app tokens — no divergence)
- Lucide CDN script
- Sidebar HTML
- Topbar HTML with `{% block page_title %}` and `{% block page_badge %}`
- Content wrapper with `{% block content %}`
- Avatar dropdown JS

---

## CSS Tokens

Same as main app — copy exactly, no new values:

```css
--bg-page: #000000
--bg-main: #111111
--bg-card: #151515
--bg-panel: #000000
--accent: #ffffff
--text-main: #f5f5f5
--text-muted: #9a9a9a
--border-subtle: rgba(255,255,255,0.18)
--radius-card: 8px
```

No blue. No orange. All charts use `#ffffff` or `rgba(255,255,255,.15)` fills.

---

## Sidebar (220px)

- Logo row: white circle ♪ + "MyMusic Admin" text
- Nav `<a>` tags (not `<div onclick>`), Lucide icons, muted by default, white on hover/active
- Active item: `background: rgba(255,255,255,.06)` + `border-left: 2px solid #fff`
- Back-to-app pill button at the bottom → `href="/home"`

| Page | Icon |
|---|---|
| Dashboard | `layout-dashboard` |
| Songs | `music-2` |
| Artists | `user` |
| Users | `users` |
| Analytics | `bar-chart-2` |
| Library Health | `shield-check` |

---

## Topbar (56px)

```
[Page title (16px bold)]  [Page badge pill]    →    [Avatar button]
```

- Background `#000`, `border-bottom: 1px solid var(--border-subtle)`
- Avatar: white circle with user initial, `background: #151515`, `border: 1px solid var(--border-subtle)` — **no orange**
- Avatar dropdown: same style as main app's `.profile-menu`

---

## Content Area

- `padding: 24px 28px`
- `background: var(--bg-main)` — **no blue gradient**

---

## Components

### Stat cards

```
┌─────────────────────────┐
│ LABEL (11px muted caps) │
│ Value (24px bold white) │
│ footer note (11px muted)│
└─────────────────────────┘
```

- `background: #151515`, `border: 1px solid var(--border-subtle)`, `border-radius: 10px`
- Grid: `repeat(auto-fit, minmax(160px, 1fr))`
- No colored highlights — all white

### Bar charts

- Empty bar: `background: rgba(255,255,255,.18)`
- Filled bar: `background: #ffffff`
- Peak/today emphasis: `rgba(255,255,255,.6)`
- Labels: 10px muted above and below bars

### Tables

- `border-collapse: collapse`, `width: 100%`
- `th`: 11px muted uppercase, `border-bottom: 1px solid var(--border-subtle)`, `padding: 10px 12px`
- `td`: 13px, `padding: 9px 12px`
- Row hover: `background: rgba(255,255,255,.03)`
- No zebra striping
- Action buttons: `.btn-small` (transparent, pill, subtle border), `.btn-small--danger` (red border + text)

### Forms

- Input: `background: #121212`, `border: 1px solid #2a2a2a`, `border-radius: 6px`, `color: #fff`
- Focus border: `rgba(255,255,255,.4)`
- Labels: 12px muted
- Submit: `.btn-pill` (white, black text, pill)
- Cancel: `.btn-secondary` (transparent, subtle border, white text)
- Group related fields in `.form-section` with thin top border separator

---

## Pages to Rebuild

| File | Issues |
|---|---|
| `admin_home.html` | Blue gradient BG, orange avatar, emoji icons, dead player bar |
| `admin_view_all_song.html` | Duplicated CSS, emoji icons, `onclick` nav |
| `admin_add_song.html` | Check for form style consistency |
| `admin_edit_song.html` | Check for form style consistency |
| `admin_artist.html` | Duplicated CSS, emoji icons |
| `edit_artist.html` | Check for form style consistency |
| `admin_users.html` | Duplicated CSS, emoji icons |
| `admin_analytics.html` | Blue-tinted charts, duplicated CSS |
| `admin_library_health.html` | Duplicated CSS |

---

## Features

### Dashboard (`/admin`)
| Status | Feature |
|--------|---------|
| ✅ | KPI cards — total songs, total plays, users, avg listen time, searches, bot chats |
| ✅ | Completion vs skip breakdown on total plays card |
| ✅ | Active users (last 7 days) on users card |
| ✅ | 7-day registrations bar chart |
| ✅ | Recently added songs table |

### Content Management
| Status | Feature |
|--------|---------|
| ✅ | View all songs (`/admin/songs`) with play count + like count columns |
| ✅ | Add song — upload audio + cover, fill metadata (`/admin/add-song`) |
| ✅ | Edit song — update metadata, replace audio/cover (`/admin/edit-song/<id>`) |
| ✅ | Delete song (`/admin/delete-song/<id>`) |
| ✅ | Artist profile management — edit name, bio, avatar (`/admin/artists`) |
| ✅ | Library health check — missing audio/cover, zero plays, orphaned files (`/admin/library-health`) |

### Per-song analytics (on `/admin/songs`)
| Status | Feature |
|--------|---------|
| ✅ | Play count + like count columns in song list |
| ✅ | Top 10 most played songs panel |
| ✅ | Top 10 songs most added to playlists panel |
| 📋 | Skip rate per song (completed=false / total plays) |
| 📋 | Download count per song — requires `DownloadLog` (see Tracking Fixes) |

### Per-artist analytics (on `/admin/artists`)
| Status | Feature |
|--------|---------|
| ✅ | Song count per artist in artist table |
| ✅ | Top 5 most played artists bar chart |
| 📋 | Total likes across all songs per artist |
| 📋 | Search click count per artist |
| 📋 | Top visited artist pages — query `PageView` where `path LIKE '/artist/%'` (data already collected, no new tracking needed) |
| 📋 | Follow/unfollow trend over time per artist — requires `ArtistFollowLog` (see Tracking Fixes) |

### Behavior Analytics (`/admin/analytics`)
| Status | Feature |
|--------|---------|
| ✅ | Top 10 search queries |
| ✅ | Search click-through — top clicked results per query |
| ✅ | Top searched songs, artists, genres |
| ✅ | Home page section click counts |
| ✅ | Top songs/albums/genres clicked from home |
| 📋 | Play trends over time (daily/weekly chart) |
| 📋 | Genre popularity breakdown |
| 📋 | Zero-result searches list — requires `result_count` on `SearchLog` (see Tracking Fixes) |
| 📋 | Play source breakdown chart — bot/recommendation/search/home/playlist/album/artist (requires Tracking Fixes T1) |
| 📋 | Top visited genres — query `PageView` where `path LIKE '/genre/%'` (data already collected) |
| 📋 | Song discovery path — playlist add source breakdown — requires `source` on `PlaylistLog` (see Tracking Fixes) |
| 📋 | Download analytics — top downloaded songs/albums/playlists — requires `DownloadLog` (see Tracking Fixes) |

### User Management (`/admin/users`)
| Status | Feature |
|--------|---------|
| ✅ | User list — play count, playlist count, online status per user |
| ✅ | User segmentation — power users, top playlist builders, top bot users |
| ✅ | 7-day registrations bar chart |
| 📋 | Individual user detail page (`/admin/users/<id>`) — overview, top songs, playlists, search history, sessions, bot chats |
| 📋 | Force-logout user (invalidate active session) |
| 📋 | Reset user password (admin sets temporary password) |
| 📋 | Suspend / ban user (block login without deleting account) |

### Audit & Logging
| Status | Feature |
|--------|---------|
| 📋 | Admin action log — who added/edited/deleted what and when |
| 📋 | Role management UI (currently CLI-only via `manage_roles.py`) |

### AI Analytics — Data & Logging
| Status | Feature |
|--------|---------|
| ✅ | `BotLog` — logs every conversation (user_id, message, tools_called, replied_at) |
| 📋 | `tools_called` stored as JSON array instead of CSV string |
| 📋 | Log bot reply text (to analyze response quality) |
| 📋 | Log whether bot conversation resulted in a play event (conversion tracking) |

### AI Analytics — Admin Page (`/admin/analytics/bot`)
| Status | Feature |
|--------|---------|
| 📋 | Total conversations — daily / weekly volume chart |
| 📋 | Most called tools (bar chart — which bot features users actually use) |
| 📋 | `get_user_taste` → `get_recommendations` funnel (personalized flow adoption rate) |
| 📋 | Average tools called per conversation (measures complexity of requests) |
| 📋 | Bot-to-play conversion rate (conversations that ended with a song being queued) |
| 📋 | Peak usage hours heatmap |
| 📋 | Top users by bot engagement |
| 📋 | Most requested genres / artists via bot |

---

## Tracking Fixes & New Data Collection

Items here are prerequisites for the 📋 analytics features above that depend on them. Grouped by tier.

### Tier 1 — Fix Broken/Missing Source Data (frontend-only, no new models)

> **Status: 🧪 Testing** — implemented, not yet verified in browser

These are bugs in the current tracking logic that silently misclassify events.

**T1-1: Bot play source always writes wrong value** ✅ implemented
- Root cause: `_deriveSource()` in `global_player.js` reads `window.location.pathname`. When the bot plays songs from the chat panel, the user is on `/home`, so `PlayHistory.source` is written as `'home'` — not `'bot'`. The `'bot'` value in the source comment is never actually written.
- Fix: `base_shell.html` now passes `source: 'bot'` in opts → `loadQueueFromTracks` stores it as `_sourceOverride` → `playNode` uses it instead of `_deriveSource()`.
- Impact: `PlayHistory.source = 'bot'` will work for the first time, enabling bot-to-play conversion analytics.

**T1-2: Recommendation play source untracked** ✅ implemented
- Root cause: Songs auto-appended by the recommendation engine have `_isRec: true` on their track object but `_deriveSource()` still reads the URL when they play.
- Fix: `playNode()` now checks `t._isRec` first — if true, sends `source: 'recommendation'`.
- Impact: Measures actual recommendation engine effectiveness for the first time.

**T1-3: Song Library page plays log as `'other'`** ✅ implemented
- Root cause: `_deriveSource()` had no case for `/songs*`, falling through to `return "other"`.
- Fix: Added `if (p.startsWith("/songs")) return "library";` to `_deriveSource()`.
- Impact: Cleans up the `'other'` bucket; "discovered via library browse" becomes a real source.

---

### Tier 2 — New Models & Data Collection (backend + frontend)

> **Status: 🧪 Testing** — implemented, not yet verified in browser

**T2-1: Download tracking** ✅ implemented
- New model: `DownloadLog` — `id`, `user_id` (FK user), `song_id` (FK song, nullable for playlist/album downloads), `download_type` (`'song'|'playlist'|'album'`), `item_id` (song_id, playlist_id, or None for album), `downloaded_at`
- Backend: `DownloadLog` row written in all three download routes: `download_song`, `download_playlist`, `download_album`.
- Admin surface: "Top downloaded songs" panel on `/admin/songs`; download count column in song list; "Top downloaded albums" on `/admin/analytics`.
- Note: Downloads are highest-intent user action — stronger signal than plays.

**T2-2: Artist follow/unfollow event log** ✅ implemented
- New model: `ArtistFollowLog` — `id`, `user_id` (FK user), `artist_name`, `action` (`'follow'|'unfollow'`), `acted_at`
- Backend: `ArtistFollowLog` row written in both POST and DELETE branches of `api_artist_follow`.
- `UserFollowedArtist` keeps storing current state (unchanged). `ArtistFollowLog` is the event history.
- Admin surface: Follow growth trend chart per artist on `/admin/artists`; "Recently followed artists" on dashboard.

**T2-3: Surface existing PageView data in admin** ✅ implemented
- No new model or tracking needed — `PageView` already collects every path.
- Backend: `admin_analytics()` now queries top visited artist pages, genre pages, play source breakdown, and zero-result searches.
- Admin surface: New panels on `/admin/analytics` — "Top visited artist pages", "Top visited genre pages".
- Caveat: `PageView` does not deduplicate. `COUNT(DISTINCT user_id)` used for unique visitors.

**T2-4: Zero-result search tracking** ✅ implemented
- Model change: `result_count` INTEGER column (nullable) added to `SearchLog`; migration added to `run_migrations()`.
- Backend: `search_results_page()` now writes `SearchLog` after running queries with `result_count = len(song_results) + len(artist_results)`.
- Admin surface: "Searches with zero results" table on `/admin/analytics` — direct input for what to add to the library.

**T2-5: Playlist add source context** ✅ implemented
- Model change: `source` VARCHAR(30) column (nullable) added to `PlaylistLog`; migration added to `run_migrations()`.
- Backend: `add_song_to_playlist()` reads `source` from request JSON body (defaults to `'unknown'`). Bot `manage_playlist` handler writes `source='bot'` directly.
- Frontend: All 4 context menu call sites in `base_shell.html` now pass `source: 'context_menu'` in request body.
- Admin surface: "Song discovery path" breakdown chart on `/admin/analytics` — shows where users add songs from.
