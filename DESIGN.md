# MyMusic — Design Reference

---

## To-Do

- [x] **Global Pin System redesign** — two-container model implemented: `#pinnedList` (always top) + `#libraryList` (below). Pinned items moved to `#pinnedList`; `#savedSongsSection` moved to last in `#libraryList`. Both containers independently drag-sortable.
- [x] **Unified library list** — `#albumList` / `#artistList` as separate `<ul>` elements eliminated. Albums and artists now load as flat `<li>` items directly into `#libraryList` (and `#pinnedList` for pinned ones). Filter chips add CSS class to both containers (`filter-playlists-only`, `filter-albums-only`, `filter-artists-only`). Pin/unpin DOM-moves item between containers without re-fetch.
- [x] **Per-user drag order** — `User.sidebar_pinned_order` + `User.sidebar_library_order` TEXT columns store JSON order arrays. `saveOrder()` POSTs to `POST /api/sidebar/order`. `restoreOrder()` reads from server-injected `window._sidebarOrder` (falls back to localStorage). Default type-priority order in both containers: artists → playlists/folders → albums → songs.
- [x] **Fix sidebar album/artist cover images** — Root cause: `Song.cover_url` for some albums is stored as a `data:image/jpeg;base64,...` data URI. `makeAlbumLi` only checked `startsWith('http')` and `startsWith('/')`, so data URIs fell through to the wrong branch and got prefixed with `/covers/`, creating a broken URL. Fixed by adding `|| alb.cover_url.startsWith('data:')` to the passthrough check in both `makeAlbumLi` and `makeArtistLi`.
- [x] **Album page cover clipping** — `.album-header` had no `min-height`, so when the album title is short the flex container sized to the text (~120px) and `overflow: hidden` clipped the bottom of the 230px cover. Fixed by adding `min-height: 294px` (230px cover + 32px top-pad + 28px bottom-pad + 4px border) to `.album-header`. Also added `object-position: top center` to `.album-cover` so portrait album art shows from the top rather than the center.
- [x] **Hide pin icon in collapsed sidebar** — The `lib-pin-icon` span was visible in 80px collapsed mode, wasting the limited width. Fixed by adding `.sidebar--collapsed .lib-pin-icon { display: none; }` to the collapsed-state hide block alongside the other hidden elements.
- [x] **Sidebar artist play button stale context** — Two bugs sharing the same root cause: `_playContext` was set to `{ type: 'artist', name: 'X' }` and never reset when a different source started playing. This caused (1) the artist's play button to show PAUSE even when a different artist's song was playing, and (2) clicking the artist play button to toggle the wrong song instead of fetching the artist's songs. Fixes: (a) `syncSidebarIcons` now cross-checks `currentArtist === name` before marking an artist as playing; (b) `isCurrentContext` for `'artist'` type also validates that the currently playing song's artist matches; (c) playing a pinned sidebar song resets `_playContext = { type: 'song' }`; (d) exposed `window._setPlayContext(ctx)` so artist/album page scripts can update the context when they trigger playback.
- [x] **Controls bar redesign — song detail, album, playlist** — All three pages now share a consistent icon-button row. Song detail: `▶ ❤ ↓ ···`. Album: `▶ ❤ ↓ ···`. Playlist: `▶ ↓ ··· [List | Compact]`. Heart on song detail toggles liked-songs state (`UserSongLike`). Download (↓) on song detail serves the single MP3 via `GET /api/songs/<id>/download`. Download on album and playlist streams a ZIP of all songs via `GET /api/albums/download?artist=&album=` and `GET /api/playlists/<id>/download`. Playlist view toggle (List/Compact) is now functional, persists to `localStorage`. Each `···` opens a page-specific `_cmShowCtxMenu` (see specs in Context Menu section).
- [x] **Skeleton loaders** — CSS-only pulsing placeholder cards on home page sections while data loads (do last)
- [x] **Queue system redesign** — `addToQueue` now inserts after `currentNode` instead of appending to tail. Queue rows in "Next up" are drag-sortable via `AppPlayer.reorderQueue`. Right-click on any "Next up" row opens the full song context menu.
- [x] **Context menu submenu flip** — Both `.sctx-submenu` and `.cm-ctx-submenu` auto-flip to open leftward when the right viewport edge has insufficient space.
- [x] **Context menus — full page coverage** — Right-click song context menus wired to all user-facing pages. Per-page item spec:
  - `home.html` song cards: covered by `base_shell.html` global `.card` handler
  - `home.html` playlist cards: covered by `attachPlaylistCardCtx` (Add to queue · Rename · Delete)
  - `artist_profile.html` popular rows + song cards: page-level handler, `_openSongCtxMenu`
  - `album.html` song rows: page-level handler, `_openSongCtxMenu` *(no "Go to album" — already on album page)*
  - `playlist.html` song rows: covered by `base_shell.html` global `.playlist-row` handler; "Remove from this playlist" auto-shown via `window.__playlistAjaxCtx.playlistId`
  - `liked_songs.html` song rows: page-level handler, `_openSongCtxMenu`
  - `search_results.html` song rows: page-level handler, `_openSongCtxMenu`
  - `search_results.html` top result card (song): page-level handler via `data-track-song-id`
  - `search_results.html` artist cards: page-level `_cmShowCtxMenu` — Play all · Go to artist
  - `genre.html` song cards: covered by `base_shell.html` global `.card` handler
  - `song_library.html` song cards: covered by `base_shell.html` global `.card` handler
  - `song_detail.html` `···` button: implemented
  - Queue panel "Next up" rows (`.qp-row`): implemented via `_setupQueueDrag`
  - NP panel "Next in queue" rows (`.np-queue-row`): `bindQueueEvents` contextmenu handler
  - NP panel currently playing row (`.np-song-row`): `bindEvents` contextmenu handler
  - NP panel `···` topbar button (`#npTopbarMore`): opens `_openSongCtxMenu` for current song
- [x] **Home page UI refresh — Your Playlist + Preferred Songs** — Both sections now always render as a horizontal drag-to-scroll row (same as Listening History, Random Songs, etc.) regardless of item count. Fixed by adding `ALWAYS_SCROLL_IDS = {'yourPlaylistRow', 'preferredSongsRow'}` to `applyScrollModes()` so these rows always get `card-row--scroll` + arrow buttons instead of falling back to the multi-row auto-fill grid when item count ≤ 5. `id="preferredSongsRow"` added to the Preferred Songs card-row div.
- [x] **Remove sidebar shuffle button** — `.library-item__shuffle-btn` fully removed: CSS block deleted, server-rendered HTML button deleted (pinned artist row), JS `makeArtistLi` no longer creates it, the `SIDEBAR ARTIST SHUFFLE BUTTONS` click handler deleted, and both `.library-item__shuffle-btn` guards removed from artist `click` handlers.
- [x] **Adaptive title size — song detail header** — JS length check in `data-page-init` sets inline `font-size` on `.song-detail-title`: `≤30 → 64px`, `31–50 → 48px`, `51–80 → 36px`, `>80 → 28px`. CSS `font-size: 64px` kept as no-JS fallback.

---

## Color Palette

| Token | Value | Usage |
|---|---|---|
| `--bg-page` | `#000000` | True black — outermost page background |
| `--bg-main` | `#111111` | Main content area background |
| `--bg-card` | `#151515` | Cards, create menu |
| `--bg-panel` | `#000000` | Sidebar, player bar |
| `--bg-panel-soft` | `#1b1b1b` | Library item icons, subtle surfaces |
| `--accent` | `#ffffff` | Primary action color — buttons, active states, progress fills |
| `--text-main` | `#f5f5f5` | Body text |
| `--text-muted` | `#9a9a9a` | Subtitles, timestamps, secondary labels |
| `--border-subtle` | `rgba(255,255,255,0.18)` | Dividers, player border-top |
| `--radius-card` | `8px` | Standard card corner radius |

### Accent Gradients (detail page headers)

| Context | Color |
|---|---|
| Song, Playlist, Album, Folder headers | `#b32627` (dark red) |
| Artist profile, User profile headers | `#b38b3b` (gold/brown) |
| Settings, root page backgrounds | `#3b1116` (deep burgundy) |
| Liked Songs header | `#1a1a1a` linear |

These gradients always fade into `#121212` then `#000000`.

---

## Typography

- **Font stack:** `system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif`
- No external font loaded — uses the OS native font

| Size | Weight | Usage |
|---|---|---|
| 10–11px | 400 | Micro labels, timestamps, track source |
| 12px | 400–600 | Subtitles, chips, footer text |
| 13px | 500–600 | Body, library items, buttons |
| 14px | 600 | Card titles, standard labels |
| 18px | 700 | Section headings |
| 28–52px | 800–900 | Page hero titles (playlist name, liked songs) |

---

## Layout

```
┌──────────────┬──────────────────────────┬─────────────────────┐
│ Sidebar 320px│ Main content (flex: 1)   │ .right-sidebar-wrap │
│  (sticky,    │  (height:100vh,          │  36px (closed) or   │
│  calc(100vh  │   overflow-y:auto)       │  280px (open)       │
│   - 58px))   │                          │                     │
└──────────────┴──────────────────────────┴─────────────────────┘
┌──────────────────────────────────────────────────────────────────┐
│  Player bar (position:fixed, bottom:0, ~58px tall)               │
└──────────────────────────────────────────────────────────────────┘
```

- Left sidebar collapses to **80px** (icon-only mode), toggle `#btnToggle`
- Sidebar height is `calc(100vh - 58px)` — accounts for the fixed player bar so the last items are always reachable
- Right sidebar: `.right-sidebar-wrap` snaps width instantly — no CSS transition to avoid per-frame reflow. Inner `.artist-panel` animates via `opacity + translateX` only (GPU composited)
- Right sidebar toggle: `#btnRightToggle`, a 36px strip on the left edge of the wrap
- Main content scrolls independently; `body` is `overflow: hidden`

---

## Right Sidebar — Context-Aware Panel System

**Right sidebar = Now Playing only.** No tabs. Default **closed** on login. When open shows: topbar → album cover → song row + like → artist card → queue preview.

**`#btnQueuePanel` and `#musicAiBtn` have 2 modes based on sidebar state:**

| Sidebar state | Click Queue or AI | Result |
|---|---|---|
| **Closed** | Click | Sidebar wrap expands to 280px (column mode). Queue/AI fills the panel. Toggle strip hidden. |
| **Open** (NP visible) | Click | `#npOverlay` slides up from bottom inside `.artist-panel`. |
| Column open → X | Click X | Wrap collapses back to 36px. Toggle strip shown again. |
| Overlay open → X | Click X | Overlay slides back down. NP content visible again. |
| Overlay open → collapse sidebar | Click toggle | Overlay closes with the panel. |

### Widths

| State | `.right-sidebar-wrap` | `.rsp-toggle` |
|---|---|---|
| Closed | `36px` | `36px` visible |
| Open (NP or column) | `280px` | `width: 0; border: none` — fully hidden |

### NP Panel structure (top → bottom)

```
#npTopbar           ← topbar: collapse btn + artist name + more btn
#artistPanelBody    ← scrollable NP content:
  .np-cover         ← full-width album art, clicking navigates to song detail
  .np-song-row      ← song title (marquee) + artist name + like button
  .np-artist-card   ← about the artist card
  #npQueueSection   ← "Next in queue" header + queue preview rows
#npOverlay          ← absolute, slides up from bottom (queue / AI overlay)
```

### Topbar (`#npTopbar`)

- `#npTopbarBack` (collapse) + `#npTopbarLabel` (artist name) + `#npTopbarMore` (···)
- **Default**: buttons are `width: 0; opacity: 0` — take no space, artist name sits at left edge
- **`.artist-panel:hover`**: both buttons expand to `28px` + fade in (`transition: width .2s, opacity .2s`)
- `#npTopbarBack` calls `closePanel()`; `#npTopbarMore` navigates to `/song/<id>` (placeholder)
- Hidden entirely (`display: none`) in column mode; restored on `closeColumn()`
- Label text updated by `renderAll()` and `player-song-changed` event

### Cover art (`.np-cover`)

- Full-width square, `aspect-ratio: 1/1`, `background-image`, `border-radius: 8px`, `overflow: hidden`
- No hover overlay — clean image only
- Clicking anywhere on the cover navigates to `/song/<id>` via `shellNavigate` (id = `#npCoverLink`)

### Song row (`.np-song-row`)

- **Title** (`.np-song-title`): ping-pong marquee when text overflows container
  - Measures `scrollWidth - clientWidth` → sets `--marquee-dist: -Xpx` on the inner `<span>`
  - `animation: np-marquee-bounce 4s ease-in-out infinite alternate`
  - Only activates when `dist > 0`
- **Like button** (`#npLikeBtn`): `opacity: 0` default, `opacity: 1` on `.artist-panel:hover` or `.is-liked`
- No more-options button — triple dot was removed
- Hovering anywhere on `.artist-panel` reveals the like button

### "Next in queue" section

- Header has **"Open queue"** button (`#npOpenQueueBtn`) → calls `_openRightPanel('queue')`
- Shows 3 upcoming tracks as clickable rows (click → `AppPlayer.jumpToIndex`)

### Column mode (sidebar closed)

- Reuses `.right-sidebar-wrap` expand — 280px width (same as NP panel)
- `#artistPanelBody` inline style: `display:flex; flex-direction:column; overflow:hidden; padding-bottom:72px; min-height:0; flex:1` — `padding-bottom:72px` clears the fixed player bar
- `.artist-panel` body overridden with `.rf-header` (title + X) + `#colBody`
- `#npTopbar` hidden; `#btnRightToggle` hidden via CSS (wrap has `.is-open`)
- `isOpen` stays `false` — NP content never renders
- Queue body uses `.qp-list`; AI body uses `.rf-body` (flex column for chat)
- `#musicAiPane` has `overflow: hidden` to keep messages from pushing the input row off-screen
- `#musicAiPane` DOM node physically moved in via `appendChild`, returned to `#aiPaneStorage` on close
- **Switching modes in-place**: calling `_openRightPanel` while column is already open swaps `#colBody` content without closing/reopening the sidebar

### `#npOverlay` (sidebar open)

```
position: absolute; left: 0; right: 0; top: 0; bottom: 80px;
transform: translateY(100%) → translateY(0) on open
background: var(--bg-panel); z-index: 10
```

MusicAI: DOM node moved in first, then `requestAnimationFrame` triggers `is-open` to prevent animation jank.

### JS API

| Function | Description |
|---|---|
| `window._openRightPanel(mode)` | Opens `'queue'` or `'musicai'` — column mode if sidebar closed, overlay if open. Rescues `#musicAiPane` before any innerHTML op. Swaps column content in-place if already open. |
| `window._closeRightPanel()` | Closes whatever panel is active |

**`rsp-musicai-closed` custom event** — fired on `document` by `_openRightPanel` (when switching to queue) and `_closeRightPanel` (when closing musicai). The MusicAI IIFE listens for this to reset its `isAiTabActive` flag and stay in sync with the panel state.

### State variables (Now Playing IIFE)

| Variable | Values | Meaning |
|---|---|---|
| `isOpen` | `bool` | Whether NP panel is open (default: `false`) |
| `activeMode` | `null \| 'queue' \| 'musicai'` | What content is shown |
| `activeTarget` | `null \| 'column' \| 'overlay'` | Where it's shown |

### Known issues

- `queue-changed` fires on every `addToQueue` call — guarded by `!_recFetching`, but once the fetch settles, any subsequent `queue-changed` re-renders the queue panel and resets `_recExhausted`. Recs are not truly lost (they're in `tracks`), but the rec-loading state resets, risking a duplicate fetch on next scroll. **Low severity — not a blocker.**

### Context Menu

**Song context menu (`#songCtxMenu` / `.sctx-menu`)** — triggered by right-click on `.card` or `.playlist-row`:
- Add to queue · Like/Unlike (red state) · **Save to library / Remove from library** · Add to playlist (submenu) · Go to artist · Go to album
- **Remove from this playlist** — shown only on playlist page rows (`window.__playlistAjaxCtx.playlistId`)
- **Remove from history** — shown only when `window.location.pathname === '/songs/history'`
- Submenu populated from sidebar DOM (`#libraryList .library-item[data-type="playlist"]`)
- Save/Remove button is `#sctxSave`. Icon is `plus` (not saved) or `minus` (saved) — toggled via `setSaveIcon(bool)` which replaces `#sctxSaveIconWrap` innerHTML to avoid the Lucide element-replacement detachment bug. Saved state: white icon, label "Remove from library".
- Calls `POST /api/songs/<id>/save` on click; reloads sidebar saved section via `window.loadSavedSongs()`

**Saved-song sidebar right-click** — JS-loaded `#savedSongsSection` items use `_cmShowCtxMenu` (NOT `_openSongCtxMenu`):
- Add to queue · **Pin to top** · Go to song · Remove from library

**Top-pinned song sidebar right-click** — server-rendered `data-type="song"` items in `#libraryList`:
- Add to queue · **Unpin from top** · Go to song · Remove from library

**Library context menu (`#cmCtxMenu` / `.cm-ctx-menu`)** — generic item-array builder via `window._cmShowCtxMenu(x, y, items[])`:
- Each item: `{ type: 'item'|'separator'|'submenu', label, icon, danger, action, items[] }`
- Playlist sidebar: Add to queue · Pin to top/Unpin · Rename · Move to folder › · Delete
- Folder sidebar: **Pin to top/Unpin** · Rename · Delete
- Lucide icons rendered dynamically per item via `lucide.createIcons({ nodes: [el] })`

**Song detail page `···` context menu** *(implemented)* — triggered by `#sdMoreBtn`:
- Add to queue (`AppPlayer.addToQueue([currentTrack])`) · Add to playlist › (submenu from sidebar) · Save to library / Remove from library (`POST /api/songs/<id>/save`) · Go to artist
- No "Go to album" — song detail is treated as a single/EP
- No "Share" — not publicly hosted yet

**Album page `···` context menu** *(implemented)* — triggered by `#albumMoreBtn`:
- Add all to queue · Add to playlist › (submenu — all album songs via `/api/albums/songs`) · Save / Remove from library (mirrors `#albumSaveBtn` state) · Go to artist
- No "Share" — not publicly hosted yet

**Playlist page `···` context menu** *(implemented)* — triggered by `#plMoreBtn`:
- Add all to queue (via `/api/playlists/<id>/songs`) · Rename (`_renamePlaylistInDB` → updates visible title in-place) · Move to folder › (submenu from sidebar `[data-folder-id]` elements, `PATCH /api/library/playlists/<id>/move`) · Delete playlist (`_deletePlaylistInDB` → `shellNavigate('/')`)
- No heart/like — user owns the playlist, no save concept applies

### Save to Library — Songs

Songs can be saved to the user's library via the song context menu or song detail page.

| Concept | Stored in | Column | Behaviour |
|---|---|---|---|
| **Saved** | `PinnedSong` | `pinned_at` | Song appears in `#savedSongsSection` (JS-loaded, bottom of library) and under the Albums filter as a single |
| **Pinned to top** | `PinnedSong` | `top_pinned_at` | Song is promoted to the server-rendered top section of `#libraryList`, sorted alongside pinned albums/artists/playlists |

API endpoints:
- `GET /api/songs/<id>/saved` → `{ saved: bool }`
- `POST /api/songs/<id>/save` → toggle, returns `{ ok, saved }`
- `GET /api/songs/saved` → list of saved-but-not-top-pinned songs
- `POST /api/songs/<id>/pin-top` → toggle `top_pinned_at`, returns `{ ok, pinned, song? }`

### Download API

| Method | URL | Returns |
|---|---|---|
| GET | `/api/songs/<id>/download` | Single MP3 with `Content-Disposition: attachment` |
| GET | `/api/albums/download?artist=&album=` | ZIP of all album tracks, numbered `01 Title.mp3` … |
| GET | `/api/playlists/<id>/download` | ZIP of all playlist tracks, numbered `01 Title.mp3` … |

All download routes require login (redirect to `/login` if not). Missing audio files are silently skipped in ZIP builds rather than aborting the whole download.

`#savedSongsSection` (`<li>` in `#libraryList`) is populated by `window.loadSavedSongs()` on page load. Only shows songs where `top_pinned_at IS NULL`. Top-pinned songs are server-rendered as `<li data-type="song">` in `#libraryList`.

### Global Pin System

**Implemented — two-container model:**

The sidebar has two stacked containers that behave identically — both are draggable, both show any item type (song, album, playlist, folder, artist), both use the same library-item styles.

```
┌─────────────────────────────────┐
│  PINNED container  (#pinnedList)│  ← top, always visible
│  [any type: song/album/artist/  │
│   playlist/folder, mixed order] │
└─────────────────────────────────┘
┌─────────────────────────────────┐
│  LIBRARY container (#libraryList│  ← below pinned
│  Liked Songs (fixed)            │
│  [any type: song/album/artist/  │
│   playlist/folder, mixed order] │
└─────────────────────────────────┘
```

- **Both containers are unified flat lists** — any item type can appear next to any other type in any order within each container
- **Pin to top** moves any item from Library → Pinned container (persisted in DB)
- **Unpin** moves it back down to Library container
- Both containers are independently drag-sortable with full free reordering (drag an album next to an artist, etc.)
- No cross-container drag — items stay in their container; only context menu changes pin state
- Pinned container is hidden when empty (CSS `#pinnedList:empty { display: none }`)
- Order persisted to `localStorage`: `sidebar-pinned-order`, `sidebar-library-order`

**DOM structure (implemented):**
```
#pinnedList (hidden via CSS when empty)
  all pinned items — any type, flat list, server-rendered
#libraryList
  Liked Songs        ← always first, server-rendered
  #savedSongsSection ← always second, JS-populated
  Artists            ← JS-loaded (loadArtists), inserted after #savedSongsSection
  Playlists+Folders  ← server-rendered, unpinned
  Albums             ← JS-loaded (loadAlbums), appended last
```

Default render order within each container (before any drag customisation): artists → playlists/folders → albums → songs. Drag order saved to DB per user (`sidebar_pinned_order`, `sidebar_library_order`).

**Filter chip behaviour — unified model:**

Filter chips add a CSS class to `#libraryList` (and `#pinnedList`) that hides items by `data-type`. No more separate lists shown/hidden.

| Chip | Behaviour |
|---|---|
| All | Show all `data-type` values |
| Playlists | Show only `data-type="playlist"` and `data-type="folder"` |
| Albums | Show only `data-type="album"` and `data-type="song"` (saved songs treated as singles) |
| Artists | Show only `data-type="artist"` |

Filter applies to both `#pinnedList` and `#libraryList` — pinned items are not exempt from filtering.

### Drag-and-Drop System

Drag is handled by a single IIFE scoped to `.library-list-wrapper` (the parent div of all sidebar lists). All drag events bubble up to this wrapper via event delegation.

**How it works:**
- `dragstart` on `listWrapper`: captures `draggedEl`, `draggedType`, `sourceFolderId`
- `dragover`: shows insert indicator (white 2px line above/below target) or folder drop highlight
- `drop`: moves element in DOM, saves order to `localStorage` via `saveOrder(ul)`
- `dragend`: cleanup

**Design rules:**
- Each container (`#pinnedList`, `#libraryList`) is its own independent drag zone — free reordering of any item type within the container
- No cross-container drag — dragging a pinned item does not unpin it; pin state only changes via context menu
- Items in `#savedSongsList` (nested sub-list) cannot be dragged out to `#libraryList` root positions — known limitation; resolved when saved songs are fully merged into the flat `#libraryList`

**Fixed bug:** Non-playlist items hovering over a folder `.library-folder` previously hit an early `return` in the `dragover` handler, making it impossible to drag past a folder. Fixed by merging the `draggedType === 'playlist'` check into the folder condition.

**Order persistence:** Saved to DB per user via `POST /api/sidebar/order` on every drag-end. `User.sidebar_pinned_order` + `User.sidebar_library_order` store JSON key arrays. `restoreOrder()` reads from server-injected `window._sidebarOrder` first, falls back to `localStorage`. `savedSongsList` sub-list still uses `localStorage` only (`sidebar-saved-order`).

### Library Expansion — albums, artists, full context menus

**Core decision:** The library's purpose is saving and navigating to content the user likes. Every sidebar item type gets a context menu and global pin. Pinned items of ANY type float into `#libraryList` at the top (sorted by `pinned_at` desc). Unpinned albums stay in `#albumList`, unpinned artists stay in `#artistList`.

#### New DB table: `UserSavedAlbum`

| Column | Type | Notes |
|---|---|---|
| `user_id` | FK → user | |
| `artist` | VARCHAR(255) | Matches `Song.artist` |
| `album` | VARCHAR(255) | Matches `Song.album` |
| `saved_at` | DATETIME | When user saved it |
| `pinned_at` | DATETIME nullable | NULL = unpinned |

#### `UserFollowedArtist` changes

Add `pinned_at DATETIME` column (migration via `add_col`).

#### Sidebar loading

All saved/followed items load into `#libraryList` as flat `<li>` items via `loadAlbums()` / `loadArtists()` (JS, async). Pinned albums/artists are server-rendered into `#pinnedList`. No separate `#albumList` or `#artistList` — fully merged.

> **⚠ Known bug:** JS-generated album/artist icon images are not rendering. The `makeAlbumLi` / `makeArtistLi` builders set `background-image` on the `.library-item__icon` div using the `cover_url` from `/api/library/albums` and `avatar_url` from `/api/artists/followed`. Both `<img>` and `background-image` approaches were tried — neither shows the image. **Diagnosis needed:** open DevTools → Network tab → find the computed `background-image` URL on a `.library-item[data-type="album"]` icon div → verify it returns HTTP 200. Check whether `/api/library/albums` actually returns a non-null `cover_url` and what its exact string value is (bare filename vs `/covers/filename` vs external URL).

#### Filter chips

`All` / `Playlists` / `Albums` / `Artists` — four chips. CSS class on `#libraryList` and `#pinnedList` hides non-matching `data-type` items. "Songs" chip removed; saved songs surface under Albums filter.

#### Context menus — full spec

**Liked Songs sidebar** (always first, pin is cosmetic only — never moves):
- Add to queue · Pin to top/Unpin *(visual indicator only)*

**Playlist sidebar** *(already implemented)*:
- Add to queue · Pin to top/Unpin · Rename · Move to folder › · Delete

**Folder sidebar** *(already implemented)*:
- Pin to top/Unpin · Rename · Delete

**Saved album sidebar** (in `#libraryList` or `#pinnedList`):
- Add to queue · Pin to top/Unpin · Add to playlist › · Go to artist · Remove from library

**Followed artist sidebar** (in `#libraryList` or `#pinnedList`):
- Pin to top/Unpin · Go to artist · Go to album *(→ `/artist/<name>#albums`)* · Unfollow

**Album card** (home page / song_library albums view — right-click):
- Add to queue · Play all · Save to library / Remove from library · Add to playlist › · Go to artist

**Playlist card** (home page — currently broken: uses old `_cmShowCtxMenu({ onRename, onDelete })` API):
- Fix API call to item-array format · Rename · Delete *(expand to match sidebar menu later)*

#### New API endpoints needed

| Method | URL | Action |
|---|---|---|
| GET | `/api/library/albums` | List user's saved albums |
| POST | `/api/library/albums` | Save an album `{ artist, album }` |
| DELETE | `/api/library/albums` | Unsave `{ artist, album }` |
| POST | `/api/library/albums/pin` | Toggle pin `{ artist, album }` |
| POST | `/api/library/artists/<name>/pin` | Toggle artist pin |
| GET | `/api/album/<artist>/<album>/songs` | All songs for an album (for "add to queue" / "add to playlist") |


---

## Queue System

**Two-container model.** The playback queue is split into two independent `DoublyLinkedList` instances wrapped in a single `TwoPartQueue` class. From the player's perspective it is one continuous list — all navigation goes through `TwoPartQueue.nextNode()` / `TwoPartQueue.prevNode()`, which handle the container boundary transparently.

```
userQueue (DoublyLinkedList)    recQueue (DoublyLinkedList)
A ↔ B ↔ C                  ||  X ↔ Y ↔ Z
──────────────────────────────────────────
         single traversal via TwoPartQueue
```

### Containers

| Container | Source | Structure |
|---|---|---|
| `userQueue` | `loadQueueFromTracks`, `addToQueue`, `addToQueueNext` | `DoublyLinkedList` |
| `recQueue` | Auto-appended recommendations (`_isRec: true`) | `DoublyLinkedList` |

### Traversal rules

```
nextNode(node):
  if node.next → return node.next
  if node === userQueue.tail → return recQueue.head   // cross into recs
  return null

prevNode(node):
  if node.prev → return node.prev
  if node === recQueue.head → return userQueue.tail   // cross back to queue
  return null
```

### Add-to-queue behaviour

- `addToQueue(tracks)` — always appends to the **end of `userQueue`**, regardless of which container `currentNode` is in.
- `addToQueueNext(tracks)` — inserts immediately after `currentNode` if in `userQueue`; if `currentNode` is in `recQueue`, inserts at the **end of `userQueue`** (same as `addToQueue`).

### Decisions resolved

- `loadQueueFromTracks` clears the single flat queue entirely (two-container model was simplified away — single DLL kept, `_isRec` flag retained for identity only).
- Drag-reorder implemented for "Next up" rows via `AppPlayer.reorderQueue`.

---

## Core Components

### Buttons

| Class | Appearance | Usage |
|---|---|---|
| `.btn-pill` | White bg, black text, pill shape | Primary CTA (Play all, Save, etc.) |
| `.icon-btn` | Transparent, muted icon, circle | Toolbar icon actions |
| `.sidebar__icon-btn` | Dark card bg, 10px radius, 34×34px | Sidebar top nav |
| `.chip-lib` | `#1f1f1f` bg, pill | Library filter chips |
| `.chip-lib--active` | White bg, black text | Active filter state |

Active / hover rule: most interactive elements switch to `--accent` (#fff) background with `#000` text.

### Cards

- **Song card:** 160px wide, square cover (`aspect-ratio: 1/1`), 8px radius, title + artist below
- **Play button on card:** `.card__play-btn` — absolute bottom-right, white circle 40×40px. Shown on `.card:hover`. Toggle via `.is-playing` CSS class.
- **Horizontal scroll rows:** `grid-auto-flow: column` with `overflow-x: auto`
- **Library item:** 40×40px icon tile (8px radius), title + subtitle, 8px row radius, hover `#1a1a1a`

### Play / Pause Toggle System

```html
<button class="card__play-btn">
  <i data-lucide="play"></i>
  <i data-lucide="pause"></i>
</button>
```

```css
.card__play-btn svg[data-lucide="pause"] { display: none; }
.card__play-btn.is-playing svg[data-lucide="play"]  { display: none; }
.card__play-btn.is-playing svg[data-lucide="pause"] { display: block; }
```

Toggle by calling `btn.classList.toggle('is-playing', bool)`.

### Player Bar

Three-column grid: `260px | 1fr | 200px`
- Left: cover (42×42px) + track title/artist + like button (`#btnLike`, `.is-liked` for red fill)
- Center: loop + prev + play/pause + next, progress bar (6px, white fill), timestamps
- Right: `#musicAiBtn` → `#btnQueuePanel` → `#btnMiniPlayer` → volume btn → volume slider

Loop button: `#btnLoop`, `data-loop-mode="none|all|one"`, CSS `::after` badge shows "1" for one-shot mode.

### Sidebar

- Width: **320px** expanded, **80px** collapsed
- Height: `calc(100vh - 58px)` — stops above the fixed player bar
- 4px overlay scrollbar — transparent by default, `rgba(255,255,255,.18)` on hover
- Filter chips: **All / Playlists / Albums / Artists**
- Sort: Recents / Alphabetical — dropdown with checkmark on active
- Search: live filter across playlists, folders, artist list

### Mini Player

Triggered by `#btnMiniPlayer` in the player bar.

- Opens a **300×370px Document PiP window** (floats above all other apps)
- Layout: album art (78% height) with gradient overlay → prev/play/next → progress bar → info strip at `#161616`
- `#miniPlayer` element moved into PiP window DOM — no cloning
- Fallback (Firefox): draggable fixed panel, position saved to `localStorage`
- `.mini-player--pip` overrides positioning inside PiP (`position: static; width: 100%`)

### Detail Page Headers

Pattern reused across song, playlist, album, artist, folder pages:
1. Full-width header with gradient background
2. Blurred + scaled cover (`filter: blur(40px); transform: scale(1.1)`)
3. Dark overlay gradient for text readability
4. Cover image (230–232px square, or circle for artists) left-aligned
5. Info text (type badge, title, artist, metadata) right of cover

### Context Menu (Right-click)

`.sctx-menu` — dark `#1c1c1c` card, 8px radius, shadow.

```html
<div class="sctx-item">
  <i data-lucide="icon-name" class="sctx-icon"></i>
  <span class="sctx-label">Label</span>
</div>
```

- `.sctx-icon`: 15×15px, `opacity: .65`, `flex-shrink: 0`
- Submenu arrow: `<span class="sctx-arrow">›</span>` with `margin-left: auto`
- Liked state: `.sctx-item--liked` → icon + label turn `#f87171`
- Saved state: `.sctx-item--saved` → icon white, label "Remove from library", icon swaps to `minus`
- **Icon update pattern for dynamic sctx icons:** wrap the `<i>` in `<span class="sctx-icon" id="...Wrap">`. To change the icon, replace `wrap.innerHTML = '<i data-lucide="name"></i>'` then call `lucide.createIcons({ nodes: [wrap] })`. Never use `setAttribute('data-lucide', ...)` on a previously-rendered Lucide element — Lucide replaces `<i>` with `<svg>` during `createIcons`, detaching the original element reference.

---

## Icons

**Library:** Lucide Icons — CDN in `base_shell.html` `<head>`.

Initialize: `lucide.createIcons()` — for dynamic elements: `lucide.createIcons({ nodes: [el] })`

| Context | Icon |
|---|---|
| Home | `home` |
| Search | `search` |
| Settings | `settings` |
| Playlist | `list-music` |
| Folder | `folder`, `folder-open` |
| Liked songs | `heart` |
| Play / Pause | `play`, `pause` |
| Skip | `skip-forward`, `skip-back` |
| Loop / Shuffle | `repeat`, `shuffle` |
| Queue | `list` |
| Volume / Muted | `volume-2`, `volume-x` |
| Artist | `user` |
| Add to queue | `list-plus` |
| Save to library | `plus` |
| Remove from library | `minus` |
| Add / Remove | `plus`, `x` |
| More options | `ellipsis` |
| Rename / Delete | `pencil`, `trash-2` |
| Pin / Unpin | `pin`, `pin-off` |
| AI / Bot | `bot` |
| History | `history` |
| Check | `check` |

---

## Modals

Custom modal system (`#cmOverlay`) in `base_shell.html` replaces all native `prompt()` dialogs.

- Background: `#181818`, 12px radius, `rgba(0,0,0,0.65)` overlay
- Input: `#121212` bg, `#2a2a2a` border, focus border `rgba(255,255,255,.4)`
- Confirm: white (primary) or `#f87171` (destructive)
- Cancel: ghost with subtle border

Trigger via `window._cmShowModal({ title, defaultValue, confirmLabel, noInput })`.

For delete confirmations: use native `confirm()`.

---

## Spacing

| Token | Value |
|---|---|
| Page inset | `18px 22px` |
| Gap between sections | `24–32px` |
| Gap between cards | `16px` |
| Library item row gap | `4px` |
| Sidebar inner padding | `10px` |
| Player bar padding | `8px 16px` |

---

## SPA Navigation

`shellNavigate(url)` — fetches page HTML, swaps `#sf-page-root` innerHTML, runs `script[data-page-init]` blocks via `new Function(code)()`.

- Always call `lucide.createIcons({ nodes: [currRoot] })` after swap
- Playlist page: use `window.__playlistAbortCtrl` (AbortController) to remove stale listeners on re-navigation
- `window.PlaylistPage.onSongAdded(song, rowEl)` — appends track to queue via `AppPlayer.addToQueue()` without restarting audio
- `window.PlaylistPage.onSongRemoved(songId)` — syncs `tracks[]` and `rows[]`

---

## Key Design Principles

1. **True black base** — `#000` page background. Creates depth contrast with card surfaces.
2. **White as the only accent** — no color. Active states, buttons, progress bars are all white.
3. **Gradient headers for identity** — detail pages use muted red/gold gradient behind blurred cover art.
4. **Muted by default, white on interaction** — text and icons start at `#9a9a9a`, shift to `#fff` on hover/active.
5. **Pill-shaped primary buttons** — `border-radius: 999px`.
6. **No borders on cards** — cards defined by background color difference. Borders only for subtle separators.
7. **Optimistic UI** — mutations update DOM immediately, confirm in background, roll back on failure.
8. **Lucide icons everywhere** — no emoji, no unicode, no font-icon tricks. `font-size: 0` suppresses text fallback.
