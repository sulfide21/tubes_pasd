# MusicAI — QA Report (tool routing + language)

**Date:** 2026-06-09
**Tester:** Claude (QA agent)
**Harness:** `bot_test_harness.py` — runs prompts through the real `bot.chat()` → `execute_bot_tool` against the live DB (user 11, richest data).
**Env:** Ollama up at `localhost:11434`, `qwen3:8b` pulled. Model routes via OpenAI-compatible tool-calling.

---

## Summary

| Area | Result |
|---|---|
| Tool routing (11 tools) | ✅ **21/21, 0 misroutes** — suspected misrouting did NOT reproduce |
| Reply language | 🐛 **1 real bug** → ✅ **FIXED & verified** (see Resolution) |
| Harness itself | ⚠️ **2 gaps** → ✅ **patched** (language assertion + lyrics injection) |

---

## ✅ RESOLUTION (2026-06-09, fixing agent)

**BUG #1 fixed in `bot.py`:** added `_detect_lang()` (distinctly-Indonesian token regex) and a
language *pin* — when the user's message is Indonesian, a strong Indonesian directive is
appended as the **last message on every model call** (not persisted to history), so it stays
the most-recent instruction and survives the multi-tool loop. Verified live:
`Rekomendasiin lagu dong` → routes `get_user_taste`→`get_recommendations`, **replies in
Indonesian** ("Berikut rekomendasi lagu berdasarkan selera musik kamu…"), harness language
check passes.

**Harness gaps patched:** dropped the false-positive leak logic (Gap A); the verdict now
asserts **reply language == input language** and flags `!MISMATCH` (Gap B — this is what would
have caught BUG #1 automatically); added fake `current_song_id` injection so the
lyrics-of-current-song path is testable. Added 3 Indonesian prompts to the battery.

**BUG #2 — fabricated song titles → FIXED.** Real titles now included in the
`get_recommendations`/`play_songs` tool descriptions (Fix C) + a grounding rule in
SYSTEM_PROMPT (Fix A). Titles in replies are now accurate (model still lists them
redundantly with the cards, but no longer invents). Verified live.

**BUG #3 — lyrics-language misdetection → FIXED.** `_detect_text_language()` (script-based)
now reports the actual language of stored lyrics in `get_lyrics` (Fix B), plus a recent
translation directive in `bot.py chat()` forcing the model to judge language from the TEXT,
not the title. Verified: the ツユ English-translation lyrics are correctly called English and
translated to Japanese (was: "already in Japanese"). Note: ツユ lyrics are stored as English
translations — a **data-pipeline issue** (Genius returned the translation page), not bot code.

**BUG #4 — "lyrics of this song" returns the PREVIOUS song's lyrics → FIXED.**
Root cause: the model guesses a stale title from earlier conversation and calls
`get_lyrics(title=…)`; the route only injected `current_song_id` when NO title was passed, so
the override never fired (hence intermittent). Fix (`app.py bot_chat`): detect "this song"
phrases (EN+ID) and **force `current_song_id`, dropping the model's title/artist**, when the
user clearly means the playing track. Frontend (`getCurrentInfo()` → live `currentNode.track.id`)
was correct. Verified: playing song 112 (終点) + stale title 太陽(113) → now returns 112's lyrics.

**BUG #5 — English input → Indonesian reply (mirror of #1) → FIXED.** Surfaced by the full
post-fix battery: `'Create a playlist of songs I always finish'` replied in Indonesian because
the Indonesian tool-result description leaked and the language pin only covered Indonesian
input. Fix: made the pin **bidirectional** in `bot.py chat()` — English input now also gets a
"reply entirely in English" directive. Verified: that prompt now replies in English.

---

## FINAL BATTERY (post-fix, 25 prompts)

**23 ok / 1 miss / 0 error**, language checks clean after the bidirectional pin.
- The 1 `MISS` (`'Make a playlist of my most played songs'` → no tool) is **not a misroute**:
  the model asked for a playlist name first (name is required & wasn't given). Acceptable
  conversational behaviour; would complete on the next turn.
- Harness gap patched: the reply-language check now strips quoted lyrics/code blocks, so a
  reply that *quotes* foreign lyrics is no longer falsely flagged as a language mismatch.
- All 11 tools route correctly; ID prompts reply ID, EN prompts reply EN; BUG #2 titles are
  real; lyrics language correct.

---

## ✅ Tool routing — clean

All 11 tools routed correctly, **including the known traps**:

- `get_recommendation_history` vs `get_recommendations` (history vs fresh) — correct EN & ID
- `search_by_language` vs `play_songs` ("japanese songs") — correct
- `manage_playlist(from_history=…)` for all 3 modes (`most_played`, `completed`, `liked`) — correct
- `control_player`, `get_listening_stats`, `get_user_taste`, `get_lyrics`, `get_library_info`, `play_songs` — all correct

On this battery `qwen3:8b` routed reliably. The "small-model misrouting" risk noted in `DESIGN_BOT.md §8` did not surface here.

---

## 🐛 BUG #1 — Language drift on the recommendation flow

**Severity:** medium (user-facing, violates SYSTEM_PROMPT language rule)
**Status:** reproducible (3/3 runs)

A pure-Indonesian **recommendation** request gets an **English** reply:

- `"Rekomendasiin lagu dong"` → *"Here are 8 songs tailored for your taste…"* — **English, 3/3 runs**

But single-tool Indonesian prompts reply correctly **in Indonesian** (3/3 each):

- `"Putar lagu pop dong"` → *"Lagu pop sedang diputar! 🎶…"*
- `"Buatkan aku playlist lagu jazz santai namanya Tenang"` → *"Playlist 'Tenang' telah dibuat…"*
- `"Apa lagu yang paling sering aku putar?"` → *"Lagunya yang paling sering kamu putar…"*

**Expected:** per `bot.py` SYSTEM_PROMPT — *"Always reply in English UNLESS the user writes to you in another language (e.g. Indonesian)… match the user's language."* → Indonesian input should get an Indonesian reply.

**Investigation / root cause (narrowed):**
- The recommendation path is the **only one that chains two tool calls**: `get_user_taste` → `get_recommendations`.
- Tool result descriptions are **already Indonesian** (`app.py:1428` `"Ditemukan {n} rekomendasi lagu untuk kamu."`, `app.py:1562+` taste desc), so **English tool text is NOT the cause.**
- Conclusion: the language-matching instruction isn't surviving the multi-step tool loop; the model defaults to English when assembling the "Here are N songs" list after 2 roundtrips.

**Suggested fix (for the fixing agent):**
- Detect the user's input language up front and **pin it** across the loop — e.g. inject a per-turn directive like `"Reply ONLY in {lang}."` into the messages, or re-assert the language rule on each iteration of the `for _ in range(6)` loop in `bot.py chat()`.
- Alternatively strengthen the SYSTEM_PROMPT language rule and add an explicit routing line: *"After calling tools, still reply in the user's original language."*
- Re-run `./venv/Scripts/python.exe bot_test_harness.py --only Rekomendasiin` to confirm (should reply in Indonesian).
- Files: `bot.py` (`SYSTEM_PROMPT` ~L317, `chat()` loop ~L413).

---

## ⚠️ Harness gaps (not bot bugs)

### Gap A — false-positive "language leak"
`bot_test_harness.py` flagged `"Tolong pakai bahasa Indonesia"` as a leak. But that prompt **is** the switch request, and the bot correctly replied in Indonesian. The `indo_mode` flag flips **after** the verdict is computed (lines ~114–118), so the switch prompt always trips its own check.
**Fix:** flip `indo_mode` *before* evaluating the leak for that prompt, or skip the leak check on prompts that contain the switch phrase.

### Gap B — no coverage for lyrics-of-current-song, and no reply-language assertion
1. The harness calls `bot.chat()` directly, so the route-level `current_song_id` injection (done in `app.py bot_chat()`) never happens. `"Show the lyrics for this song"` always errors with *"specify the title."* Routing is correct (`get_lyrics` called with no args), but the path can't be validated without simulating a playing track.
   **Fix:** pass a fake `current_song_id` and replicate the route's injection so `get_lyrics()` resolves the current song.
2. The harness only checks for **Indonesian-before-a-switch** leaks — it does NOT check **"user wrote Indonesian → reply should be Indonesian."** That's why BUG #1 was invisible to the automated verdict and only caught by eye.
   **Fix:** add a check — when the input prompt is Indonesian, assert the reply is Indonesian (and vice-versa).

---

## Next-step options (pick for the fixing agent)
- **(a) Fix BUG #1** — language pinning in `bot.py`, then re-run. *(highest priority — only real user-facing bug)*
- **(b) Patch harness gaps A & B** so the battery auto-catches reply-language and lyrics-of-current-song.
- **(c) Expand battery** with adversarial / mixed-language / multi-intent prompts to stress routing harder.
