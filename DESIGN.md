# MyMusic — Design Reference

---

## To-Do

### ⏭️ NEXT UP — active plan (post-compaction handoff, 2026-06-08)

Everything in the "DONE" sections below is finished & verified (`app.py` compiles, templates parse via Jinja, `global_player.js` passes `node --check`, and the playlist **queue Mirror** was confirmed working in-browser). Line numbers are approximate (`~L`) — many edits have shifted them; grep by symbol name. Remaining work, in priority order:

**1. Playlist page UI/UX redesign — DONE (2026-06-08, full visual refresh; needs browser test).** User asked for a *full* visual refresh ("kinda ugly"). All class names/IDs the page-init JS depends on were preserved; only CSS + header/control markup + `updatePlayButton` changed. What landed:
- [x] **Play button → inline play/pause SVG + `.is-playing` toggle** — `playBtn.textContent = '▶'/'⏸'` replaced. Button now holds `<svg class="ic-play">` + `<svg class="ic-pause">`; CSS swaps them via `.play-btn.is-playing`. `updatePlayButton()` now does `playBtn.classList.toggle('is-playing', playlistActive && !audioEl.paused)` (stricter than the old "any audio playing" check — only shows pause when THIS playlist is the active source). Hover scale + brightness.
- [x] **Header rebuilt** — eyebrow `"PUBLIC PLAYLIST"` → `"Playlist"`; `"By MyMusic"` → real `current_user.display_name` with a 24px avatar circle (`/static/{{ avatar_url }}` or first-initial fallback). Song count pluralizes; duration hidden when `0 min`. Bigger blurred cover-wash, 8px-radius cover, larger title clamp.
- [x] **Row remove (×) hover-only** — `.playlist-remove-btn { opacity:0 }` → `tr:hover` shows it. Also: index column now swaps `.row-num` → `.row-play-btn` triangle on hover (Spotify-style), now-playing row tints title + number with `--accent`.
- [x] **Recommended restyled** — rows get rounded hover background, 50px cover, ghost-pill Add button (scale on hover, `:disabled` dimmed). Bigger section title.
- [x] **Control bar + table polish** — segmented List/Compact pill toggle (was underlined text), ghost icon buttons scale on hover, `⏱` → `clock-3` lucide icon, borderless rows w/ rounded hover, sticky thead.
- [x] **Compact mode** — verified still works (`.is-compact` hides cover+artist, tighter padding).
- [x] **Remove-song confirm → styled modal** — the native `confirm('Remove this song…')` replaced with `window._cmShowModal({ title, confirmLabel:'Remove', noInput:true })` (same red-button modal the More-menu Delete uses; resolves `true`/`null`). Delete click handler made `async`. The two failure `alert()`s (add/remove) also swapped to `window.showToast(…, 'error')`. All three keep native `confirm`/`alert` as fallbacks if the helpers aren't loaded.
- Verified: Jinja parses (`Environment().parse` OK). **Still needs an in-browser look.** Note the AJAX-added-row template string in the add handler already matches the new row markup (same classes), so optimistic inserts render identically.

**1b. Profile page (`profile.html`) refresh — DONE (2026-06-08).**
- [x] **Bug: Public Playlists showed no cover** — root cause: the route passed raw `Playlist` rows and the template used `pl.cover_url` directly, which is `None` for most playlists (the real cover is derived from the first song, like `playlist_page_by_id` does). Fix: `profile_page` (app.py ~L3311) now loops `user_playlists` and stashes transient `pl.display_cover` (explicit cover_url → first song's cover → None) and `pl.song_count`; template uses `pl.display_cover or default_cover`. *(N+1 over a user's playlists — fine at this scale.)*
- [x] **Card subtitle** — `"By {name}"` → `"Playlist • N songs"` (more informative, pluralized).
- [x] **Visual refresh** — aligned tone to the new playlist page: backgrounds `#121212`/`#000` → `#0c0c0c`, bigger blurred avatar-wash header (blur 64px, scale 1.4), avatar got a subtle white ring + purple gradient fallback, stat cards `#1a1a1a` → `#181818` with hover lift, rounded 10–12px. Edit modal / SPA-nav JS untouched (IDs preserved).

**1c. Artist profile (`artist_profile.html`) Popular list tweak — DONE (2026-06-08).**
- [x] **Removed the play-count column** — `.popular-row__plays` span + its CSS deleted; grid went `32px 40px 1fr auto auto` → `32px 40px 1fr auto` (rank · cover · info · duration).
- [x] **Added a clock header** — a `.popular-list-head` row (same grid) places a `clock-3` lucide icon above the duration column, matching the playlist-table header. (No per-page `lucide.createIcons` here, but the global post-nav pass renders it — other `<i data-lucide>` on this page already work.)

**1d. Topbar search popover refresh — DONE (2026-06-08).**
- [x] **Empty-circle remove button fixed** — recent-search rows are injected by `renderSearchHistorySection` (base_shell.html ~L5949) which never ran `lucide.createIcons`, so the `<i data-lucide="x">` rendered as an empty circle. Swapped to an **inline SVG ✕** (always renders). Button is now borderless + **hover-only** (`opacity:0` → `1` on row hover), Spotify-style.
- [x] **Empty thumb square fixed** — `.topbar__search-thumb` was a blank gray box; recent-search thumbs now show a centered **history (clock-rewind) icon** via `.topbar__search-thumb--history` (also inline SVG), tinted brighter on hover.
- [x] **Dangling "Search results" header** — it was static markup, always visible even with zero results. Gave it `id="topbarSearchResultsHeader"`, default `display:none`, and `renderTopbarResults`/`clearTopbarResults` toggle it so it only shows when there are results.

**2. Sidebar Commit 4 — persist pin/unpin moves** *(bug #5 — the ONE remaining sidebar fix)* — call `saveOrder()` after the live DOM move in all 3 pin actions (playlist ~L5014, folder ~L5132, artist ~L4052 in `base_shell.html`); extract a `moveAndPersist()` helper. **Decision already made: unpinned item lands at TOP of library list (option a).** Depends on Commit 3 (done) so reload order matches.

**3. Sidebar re-test (needs a browser pass)** — the "NEEDS RE-TEST" row in "Known Issues — Left Sidebar": (a) **Liked Songs** play icon should now toggle play↔pause; (b) **pinned-song** play icon that was "gone" — confirm the `syncSidebarIcons` song/album case (bug #14) fixed both. If still broken, diagnose live (likely a lucide render gap on the injected element).

---

### Playlist backend cleanup (2026-06-07 — DONE)

- [x] **Playlist ordering → `Song.id ASC`** — both `playlist_page_by_id` and `api_playlist_songs` order by `Song.id.asc()` (≈ upload order, but stable & already in the DOM as `data-id`). This enables the no-jump optimistic insert below. *(`playlist_song.added_at` still unused; true add-order is a separate future option.)*
- [x] **No-jump optimistic add (insert-in-place trick)** — instead of appending a newly-added recommended song at the end (then having it jump to its sorted slot on refresh), the AJAX add inserts the row at its **id-sorted position** by reusing each row's `data-id` (drop in before the first row with a larger id). `onSongAdded` splices `rows`/`tracks` at that same index (keeping them in lockstep with the DOM), bumps `currentIndex` if inserted before the playing track, and row play-handlers now use a **dynamic `rows.indexOf(row)`** so inserts/removes never leave a stale captured index. **Queue MIRROR model (revised 2026-06-08 — supersedes "decouple" and "insert"):** when this playlist is the active source (`playlistActive`), editing it rebuilds the live queue to **exactly mirror the playlist** (`B,C` → `D,B,C`, NOT an insert-after-current `B,D,C`). `onSongAdded` calls the new **`AppPlayer.syncQueue(tracks)`** (global_player.js) with the whole updated id-ordered list; it `queue.clear()`s and rebuilds, **re-pointing the now-playing node to its match so audio never restarts**, and wipes any drift (stray recs / removed songs) so queue == playlist. `onSongRemoved` keeps using `removeFromQueueById` (removing one song from a mirror leaves a mirror, and it safely advances playback if the playing song is removed — `syncQueue` can't). **Cursor caveat:** a song sorting *before* the now-playing node sits in the already-played portion, so it shows in "Next Up" only after the queue wraps / on replay (you can't play something before the playhead). If the playlist isn't the active source, the queue is untouched. **Trade-off:** because the queue is rebuilt purely from the playlist, a manually "Add to queue"'d non-playlist song is wiped when you next edit the playlist (consistent with "queue == playlist").*
- [x] **Finite playlist queue (decided 2026-06-07)** — `_fetchAndAppendRecs` (base_shell.html, the queue panel's endless-autoplay rec loader) now **early-returns when `_getPlayContext().type === 'playlist'`**, so playing a playlist gives a queue of *exactly* the playlist's songs (no auto-appended `_isRec` recommendations). NOTE: two unrelated "recommendation" systems exist — (1) the playlist page's **Recommended** section (`get_recommended_songs_for_playlist`, Add buttons → edits the playlist), and (2) this queue **endless-autoplay** (`/api/queue/recommendations` → `addToQueue` w/ `_isRec`, on scroll). Only (2) is suppressed for playlists. Manual **"Add to queue"** is unaffected — `addToQueue` inserts after the now-playing node (top of Next Up) and never mutates the saved playlist (queue = transient session; playlist = saved truth).
- [x] **Orphan logs disposed on delete** — `api_playlist_detail` DELETE now does `PlaylistLog.query.filter_by(playlist_id=...).delete()` before deleting the playlist (the FK had no cascade → orphans). `playlist_song` links auto-cleaned by SQLAlchemy.
- [x] **Killed fragile name-based routes** — playlist names aren't stable across renames, so server-rendered forms keyed on name broke the table-row "×" / cover upload after an in-session rename. `playlist.html` now uses ID-based endpoints everywhere (`remove_song_from_playlist_by_id`, `upload_playlist_cover_by_id`, `playlist_page_by_id`; JS AJAX row uses `playlistId`). The dead name-based mutation routes `remove_song_from_playlist` + `upload_playlist_cover` were **deleted** (breadcrumb comments left). `playlist_page` (name render → redirects to ID) **kept** for old bookmarks.

### Playlist frontend AJAX redesign (2026-06-07 — DONE, needs browser test)

Interface contract preserved (verified via grep — other files depend on these): `window.__playlistAjaxCtx.playlistId` (read by base_shell L6715), `window.PlaylistPage.onSongRemoved/onSongAdded` (base_shell L6899 calls onSongRemoved).
- [x] **Fixed broken Add rollback** — the recommended item was `remove()`d *before* the network call, so a failed add lost it from both table AND recommendations. Now: hide (`display:none`) on optimistic add → `remove()` only on success → restore (`display:''`) on failure. Failure also calls `onSongRemoved(song.id)` to undo the player-side `tracks`/queue add. Success patches the row's duration from server-canonical data.
- [x] **Killed listener leak** — one page-level `window.__playlistAbortCtrl` hoisted to the top of `data-page-init`; ALL listeners on persistent elements (`#globalAudio` play/pause/ended, `#btnPrev`/`#btnNext`, the document AJAX handlers) now register with its `signal`. Re-navigating to a playlist tears them all down instead of stacking handlers on the global player every visit.
- [x] **Dead code removed** — `window._plTracks` (never set) and `PLAYLIST_NAME` (unused after the ID switch).
- [x] **Fixed duplicated `<section class="playlist-recommend">`** — nested section + double divider collapsed to one.
- [ ] **UI/UX redesign of playlist page** — pending; user wants to redesign the visuals (table layout, ▶/⏸ text buttons, header, recommended list). Direction TBD.

### Left Sidebar bug-fix pass (diagnosed 2026-06-07 — fix pending, see "Known Issues — Left Sidebar" below)

Priority order (best-value-first). Commits 1+2 are zero-behavior-change/perf and land first; **Commit 3 is the keystone** that 4 and the consistency of 5 depend on.

- [x] **1. Liked/Saved not draggable** *(bug #1, very low risk)* — DONE (code, needs in-browser drag-test). Excluded `[data-type="liked"]` + `#savedSongsSection` from the draggable sweep (`base_shell.html` L3774), early-return in `dragstart` (L3633), clamp drop so nothing inserts above Liked Songs (L3766).
- [x] **2. Lazy context processor** *(bug #3, partial — DONE)* — `_inject_sidebar()` (app.py L418) now returns a **memoized lazy callable** for `library_items`; the template resolves it once via `{% set library_items = library_items() %}` (base_shell.html, before `#pinnedList`). JSON/`/api/` routes never iterate it, so they pay zero sidebar queries. **N+1 batching intentionally skipped** — at this project's scale (few pinned albums/artists per user) the per-row `.first()` cost is negligible; not worth the complexity. `get_root_playlists()` left untouched.
- [x] **3. Server = source of truth for order** *(bug #2 + #7, KEYSTONE — DONE)* — `get_library_items()` (app.py) now sorts by the parsed `sidebar_pinned_order` / `sidebar_library_order` key lists; items not in a list fall back to type-rank + pin timestamp. Python `_item_key()` mirrors JS `getItemKey()` exactly (`pl-`/`fo-`/`ar-`/`al-<artist>-<album>`/`so-`). Sort key tuple `(bucket, in-saved?, order-value, ts)`. Kills the FOUC; `restoreOrder()` is now a confirming no-op for server-rendered items. `get_root_playlists()` untouched.
- [ ] **4. Persist pin/unpin moves** *(bug #5, low)* — call `saveOrder()` after the live DOM move in all three pin actions (playlist L5014, folder L5132, artist L4052); extract a `moveAndPersist()` helper. Depends on #3 for reload to match. **Decision: unpinned item lands at top of library list (option a).**
- [x] **5. Unified search incl. pinned** *(bug #4 + #8 — DONE)* — the two duplicate `input` listeners merged into one handler that scans both `#libraryList` and `#pinnedList`, all types (playlist/folder/album/artist/song) + the saved-songs section; Liked Songs always visible. Second listener removed.
- [x] **6. Sort menu** *(bug #6 — DONE, redesigned per user)* — now **two modes only: Default + Alphabetical** (Recents/Custom removed). **Default** = free-reorder (draggable, reapplies saved custom order). **Alphabetical** = locked A–Z, dragging disabled via `window._sortLocked` (checked in `dragstart`). Old localStorage modes (recents/custom) migrate → default. `applySort('default')` reapplies saved order on both lists; alpha sort skips Liked + `#savedSongsSection`. Async loaders call `window._reapplyLibraryView()` so albums/artists respect the active mode on load.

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

**Shell contrast redesign (2026-06-08)** — base_shell was monochrome already, but every region sat at near-identical darkness with `0.18`-alpha borders, so the sidebar/topbar/player melted into the content and buttons were hard to see. Chosen direction (asked the user): **flat regions + clear 1px borders** (no elevated floating panels) and **filled-grey buttons that invert to white on hover/active**. Changes:
- Brighter text: `--text-main #f5f5f5 → #ffffff`, `--text-muted #9a9a9a → #b3b3b3`.
- New tokens: `--surface #242424` (button fill), `--surface-hover #333`, `--border-region #2a2a2a` (solid region divider). New `.btn-fill` helper class (filled grey → invert).
- Region borders: sidebar `border-right`, topbar `border-bottom`, player `border-top` all → `--border-region`.
- Buttons made filled-grey/bordered & invert on hover: `.sidebar__icon-btn`, `.topbar__home-btn` (now round), `.topbar__avatar`, `.player__btn` (transport; primary stays solid white), `.chip-lib`. `.player__btn--ghost` stays transparent but brighter + hover fill.
- Search box: `#161616` → `--bg-panel-soft` with `--border-region`, brighter icon/placeholder, hover/focus lighten.
- `.library-item--active` gets a 3px accent left-bar; hover `#1a1a1a → #1f1f1f`.

| Token | Value | Usage |
|---|---|---|
| `--bg-page` | `#000000` | True black — outermost page background |
| `--bg-main` | `#000000` | Main content area background (flat black, separation via borders) |
| `--bg-card` | `#181818` | Cards, create menu |
| `--bg-panel` | `#000000` | Sidebar, player bar |
| `--bg-panel-soft` | `#1f1f1f` | Library item icons, search box, subtle surfaces |
| `--surface` | `#242424` | Filled-grey button background (inverts to white on hover) |
| `--surface-hover` | `#333333` | Hover for non-inverting surfaces (chips) |
| `--accent` | `#ffffff` | Primary action color — buttons, active states, progress fills |
| `--text-main` | `#ffffff` | Body text |
| `--text-muted` | `#b3b3b3` | Subtitles, timestamps, secondary labels |
| `--border-subtle` | `rgba(255,255,255,0.10)` | Faint dividers |
| `--border-region` | `#2a2a2a` | Solid 1px divider between shell regions + button borders |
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

### Known Issues — Left Sidebar (diagnosed 2026-06-07, fix pending)

Diagnosed via graphify (`graphify-out/`) + source read. **Root cause tying most of these together:** ordering state lives in three places that don't agree — the server's pin-rank sort (`get_library_items`), the persisted `sidebar_*_order` DB columns, and ad-hoc DOM moves — and only *some* code paths call `saveOrder()`. The real fix is to make the **server the single source of truth** (Commit 3) and have every client move write back through `saveOrder()` (Commit 4). Fix plan + priority in the To-Do block at top.

**Blast radius (from graphify — verify before editing):**
- `get_library_items()` (app.py L344) — degree 3, **only caller is `_inject_sidebar()`**. Safe to rewrite internals as long as the returned item shape (`{type, obj, cover_url/avatar_url/pin}`) is preserved.
- `_inject_sidebar()` (app.py L418, `@app.context_processor`) — output consumed by every template (via `base_shell.html`), but no Python depends on it. Runs on *every* request including `/api/` JSON routes.
- ⚠️ `get_root_playlists()` (app.py L330) — degree 14, **called by 12 route handlers** (album/albums/folder/genre/home/liked_songs/playlist_by_id/profile/search_results/settings/song_library/song_page). Near-identical twin of `get_library_items()` — **do NOT refactor them together** or you change 12 pages.
- `api_sidebar_order()` (app.py L3674) — degree 2, isolated endpoint; extra POSTs to it are zero-contract-change.
- Frontend caveat: all sidebar JS lives inside the single `base_shell.html` doc-node, so the graph can't show intra-file JS deps — those were verified by reading source. Changing the sidebar IIFEs only affects `base_shell` itself (the 14 child templates just inherit rendered output).

| # | Bug | Root cause | Location |
|---|-----|-----------|----------|
| 1 | **Liked Songs / Saved Songs become draggable & can be knocked out of place** | The "make everything draggable" sweep overrides the intentionally-fixed Liked row; `getItemKey()` returns null for it so the moved position is never persisted → snaps back on reload | sweep L3774, `getItemKey` L3577 |
| 2 | **Custom order never applied server-side (FOUC)** | `get_library_items()` sorts only by pin-rank and ignores `sidebar_*_order`; order is patched in client-side by `restoreOrder()` after paint → visible reshuffle on every load | app.py L402-414, JS L3603 |
| 3 | **`get_library_items()` N+1 on every request** | It's a context processor (every page) and does per-album `Song.query…first()` + per-artist `ArtistProfile.query…first()` in loops | app.py L368, L376 |
| 4 | **Sidebar search ignores pinned items** | The playlist/folder search handler only targets `#libraryList` direct children; two separate `input` listeners exist, neither covers pinned playlists/folders/songs | L3952, L3960, L4306 |
| 5 | **Pin/unpin live-move not persisted & disagrees with reload** | DOM moves to `likedItem.after()` but never calls `saveOrder()`; server reorders unpinned by id-order → item jumps on reload | L5014, L5132, L4052 |
| 6 | **Sort menu fights drag-order** | "Recents" doesn't sort by recency (just restores captured DOM order); "Custom" no-ops so doesn't restore saved order; alpha re-appends without persisting and sorts the Saved-songs slot to top | L4341-4360, L4352, L4336 |
| 7 | **New items get no defined position** | `restoreOrder` leaves items not in the saved-order array wherever they were rendered — resolved by Commit 3 (server sort defines the fallback slot) | L3610-3612 |
| 8 | **Two `input` listeners on one search box** | Fragile duplication — resolved by the Commit 5 merge | L3952, L4306 |
| 9 | **FIXED 2026-06-07 — can't drop an item at the very bottom of `#libraryList`** | `dragover` only registers a drop when the cursor is over another item; in the empty space below the last item `findDirectChild()` returns null → no insert indicator, drop is a no-op → snaps back. Most visible when sending the top item all the way down. Fix: when `findDirectChild` is null and cursor is below the last draggable child, target that child with insert-below. | dragover ~L3683 |
| 10 | **FIXED 2026-06-07 — album/artist drag order lost on full refresh** | Precise mechanism behind bug #2's album/artist facet: `restoreOrder(libraryList)` runs once (L3788) before `loadAlbums()`/`loadArtists()` async-append their items, and those loaders never re-call restore → albums/artists snap to default API order on every refresh. (Server-source-of-truth Commit 3 does NOT cover these — they're client-loaded, not server-rendered.) Fix: call `window._restoreLibraryOrder?.(libraryUl)` at the end of `loadAlbums` (L4242) and `loadArtists` (L4263). Keys match: `makeAlbumLi` sets `albumArtist`/`albumName`, `makeArtistLi` sets `artistName`, matching `getItemKey` (L3581). | loadAlbums L4229, loadArtists L4248 |
| 11 | **FIXED 2026-06-07 — pin icon doesn't appear when pinning an album/artist** | The playlist (L5025) and folder (L5142) live-pin actions insert a `.lib-pin-icon` span, but the **album** (`makeAlbumLi` ctx handler) and **artist** (`makeArtistLi` ctx handler) actions only set `dataset.pinned='1'` + move the `li` to `#pinnedList` — no icon. So live-pinned albums/artists showed no pin badge until a full reload (where the server renders it). Fix: insert `.lib-pin-icon` before the play button on pin, and remove it on unpin, in both handlers — mirroring the playlist pattern. | makeAlbumLi ~L4198, makeArtistLi ~L4066 |
| 12 | **FIXED 2026-06-07 — play button covers the pin icon on hover** | `.lib-pin-icon` sits at the row's right edge (`margin-left:auto`), and `.library-item__play-btn` is `position:absolute; right:8px` (28px white circle, `opacity:0` → `1` on hover). Both occupy the same right-edge spot, so hovering hides the pin badge under the play circle. Fix (CSS): `.library-item:hover .lib-pin-icon { margin-right: 40px; }` + a `transition`, so the pin slides left of the play button on hover and both stay visible. Folders unaffected (`.library-folder` ≠ `.library-item`; folder pin sits before the chevron, no play button). | CSS L580 |
| 13 | **FIXED 2026-06-07 — can't play a pinned/saved SONG from the sidebar ("nothing happens")** | `_playContext` is a runtime var that resets to `null` on every page load (NOT restored from localStorage). The song play branch toggled on an **id-only** match (`info.id === sid`) with no context guard — so after reload the restored last-track id matched and it called `togglePlay()` on unloaded audio → silent no-op. Playlist/artist were protected by `isCurrentContext()` (needs `ctx` set). Fixes: (a) global dispatcher song branch now also requires `_playContext?.type === 'song'` before toggling, else fresh `playSingle`; (b) same guard in `makeSavedItem`'s `playSong()` via `window._getPlayContext()`; (c) **also added the missing `album` branch** to the dispatcher — albums had no play handler at all, so pinned albums couldn't play either. | dispatcher ~L4778, makeSavedItem ~L7053 |
| 14 | **FIXED 2026-06-07 — sidebar play/pause icon doesn't toggle for songs/albums + saved song double-plays** | Two issues: (1) `syncSidebarIcons()` only handled playlist/artist/liked — **no `song` or `album` case** — so pinned/saved songs and albums never got the `.is-playing` class → icon never switched play↔pause. Fix: added song (match by current `info.id`, guarded by `isPlaying` so a stale restored id doesn't show a false pause) and album (match by `ctx.key`) cases. (2) Saved songs were played by BOTH `makeSavedItem`'s own click handler AND the global dispatcher (it didn't `stopPropagation`) → double `playSingle` → restart/glitch. Fix: `e.stopPropagation()` in the saved-song play-button branch (the saved obj has `audio_url`, so its own `playSong` is reliable). | syncSidebarIcons ~L4702, makeSavedItem ~L7084 |
| ? | **NEEDS RE-TEST 2026-06-07 — Liked Songs icon not toggling + pinned-song play icon "gone"** | User reported (a) Liked Songs play button not switching to pause when playing, and (b) a pinned song showing an empty white circle (no play glyph). syncSidebarIcons DID already handle `liked` (`ctx?.type==='liked'`), so (a) may be resolved incidentally or needs live diagnosis. (b) "gone" implies the lucide `<i data-lucide>` wasn't converted to `<svg>` for that injected element — couldn't reproduce statically. Both need a hard-refresh re-test after bug #14's fix. | — |

**Structural root cause (not yet refactored):** the pin system has **6 duplicated per-type handlers** (playlist, folder, album, artist, top-pinned song, saved-song) each re-implementing pin-icon insertion + DOM move slightly differently — this is why icon bugs recur per-type. Durable fix would be a single shared `setPinState(li, pinned, {isFolder})` helper used by all paths. Deferred — current fixes make all types consistent for now.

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
- Sort: **Default** (draggable, custom saved order) / **Alphabetical** (locked A–Z, dragging disabled) — dropdown with checkmark on active
- Search: live filter across both `#pinnedList` and `#libraryList` — playlists, folders, albums, artists, songs, and saved songs (Liked Songs always visible)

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

---

## Tooling — Knowledge Graph (graphify)

The repo has a graphify knowledge graph in `graphify-out/` (`graph.html` interactive view, `graph.json` raw data, `GRAPH_REPORT.md` audit). It maps how `app.py`, `bot.py`, the templates, and `global_player.js` relate (god nodes, communities, surprising connections). Use it to understand blast radius before edits — e.g. it flagged that `get_root_playlists()` is called by 12 routes and must not be refactored together with its twin `get_library_items()`.

**Built on a filtered corpus (40 files).** Excludes `audio/`, `covers/`, images, `.agents/`, `.claude/`, `*.docx`, `app.db`. To rebuild manually, re-run detect with the same exclusions — do **not** use a naive `graphify --update`, which would re-pull all the excluded media files.

**Cost model — update sparingly:**
- **Code files** (`.py`, `.js`) → AST extraction, **free** (no LLM).
- **Docs / templates / DESIGN.md** → LLM semantic re-extraction, **costs tokens**. Only refresh these when structure changes (new file/route/model/function), not after every edit.

**Post-commit hook (installed 2026-06-07).** `graphify hook install` added `post-commit` + `post-checkout` hooks in `.git/hooks/`. After each commit they run a **background, AST-only** rebuild on changed *code* files (zero tokens, commit returns immediately; logs to `~/.cache/graphify-rebuild.log`). Doc/template changes are skipped. `PYTHONHASHSEED=0` keeps clustering deterministic.
- Skip once: `GRAPHIFY_SKIP_HOOK=1 git commit …` · Remove: `graphify hook uninstall` · Check: `graphify hook status`
- **Caveat:** auto-rebuilds revert hand-written community labels to generic "Community N" (the hook has no source for custom names). Ask Claude to relabel when you want them back — it's a free, no-LLM step.
