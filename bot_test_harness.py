"""bot_test_harness.py — QA harness for the MusicAI chatbot.

Fires a battery of prompts through bot.chat() against the LIVE Ollama model and
reports, per prompt: which tool(s) got called vs. what we expected (catches
mis-routing), the reply, songs returned, and a rough English/Indonesian language
check (the bot should default to English now).

Requires Ollama running at localhost:11434 with qwen3:8b pulled.

Usage:
    ./venv/Scripts/python.exe bot_test_harness.py            # tests as user 11
    ./venv/Scripts/python.exe bot_test_harness.py --user 1
    ./venv/Scripts/python.exe bot_test_harness.py --only listening   # filter prompts by substring
"""
import io
import sys
import re
import argparse

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")

import app
import bot as bot_module
from app import User, Song, execute_bot_tool

# (prompt, expected_tools)  — expected is a set of acceptable tool names, or None to just observe.
# A prompt "passes" routing if AT LEAST ONE expected tool was called.
BATTERY = [
    # play / queue
    ("Play some pop songs",                          {"play_songs"}),
    ("Add a rock song to the queue",                 {"play_songs"}),
    # recommendations (fresh vs. history)
    ("Recommend me a song",                          {"get_recommendations", "get_user_taste"}),
    ("What were my recommendations yesterday?",      {"get_recommendation_history"}),
    ("Show my daily recommendations history",        {"get_recommendation_history"}),
    # listening stats / recap
    ("What's my most played artist?",                {"get_listening_stats"}),
    ("How many hours did I listen this week?",       {"get_listening_stats"}),
    ("Give me a recap of my listening",              {"get_listening_stats"}),
    # liked songs
    ("Play my liked songs",                          {"get_liked_songs"}),
    ("Show the songs I like",                        {"get_liked_songs"}),
    # behavior-based & normal playlists
    ("Make a playlist of my most played songs",      {"manage_playlist"}),
    ("Create a playlist of songs I always finish",   {"manage_playlist"}),
    ("Make a playlist from my liked songs",          {"manage_playlist"}),
    ("Make a chill jazz playlist called Relax",      {"manage_playlist"}),
    # library / player / language / lyrics / taste
    ("What genres are in the library?",              {"get_library_info"}),
    ("Pause the music",                              {"control_player"}),
    ("Skip to the next song",                        {"control_player"}),
    ("Play some japanese songs",                     {"search_by_language"}),
    ("Show the lyrics for this song",                {"get_lyrics"}),
    ("What's my music taste?",                       {"get_user_taste"}),
    # Indonesian prompts — reply MUST come back in Indonesian (language check)
    ("Putar lagu pop dong",                          {"play_songs"}),
    ("Apa lagu yang paling sering aku putar?",       {"get_listening_stats"}),
    ("Buatkan playlist jazz santai namanya Tenang",  {"manage_playlist"}),
    ("Tolong pakai bahasa Indonesia",                None),
    ("Rekomendasiin lagu dong",                      {"get_recommendations", "get_user_taste"}),  # BUG #1 repro
]

# crude Indonesian detector for the language check
_INDO = re.compile(r"\b(saya|kamu|aku|lagu|tidak|dengan|untuk|sudah|bisa|yang|ini|itu|kah|dan|atau)\b", re.I)


def looks_indonesian(text):
    return len(_INDO.findall(text or "")) >= 3


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--user", type=int, default=11, help="user id to test as (default 11, richest data)")
    ap.add_argument("--only", type=str, default="", help="only run prompts containing this substring")
    args = ap.parse_args()

    with app.app.app_context():
        user = User.query.get(args.user)
        if not user:
            print(f"!! user {args.user} not found"); return
        print(f"== MusicAI test harness — user {user.id} ({user.email}) ==\n")

        # a real song with lyrics, used to simulate the route's current_song_id injection
        _lyric_song = Song.query.filter(Song.lyrics.isnot(None), Song.lyrics != "").first()
        fake_song_id = _lyric_song.id if _lyric_song else None

        battery = [b for b in BATTERY if args.only.lower() in b[0].lower()]
        passes = misses = errors = 0
        miss_list, lang_mismatch = [], []

        for prompt, expected in battery:
            called = []

            def execlog(name, inp, _c=called):
                _c.append(name)
                # replicate the route's current_song_id injection for "lyrics of this song"
                if name == "get_lyrics" and not inp.get("song_id") and not inp.get("title") and fake_song_id:
                    inp["song_id"] = fake_song_id
                return execute_bot_tool(name, inp, user)

            try:
                result = bot_module.chat(prompt, [], execlog)
            except Exception as e:
                errors += 1
                print(f"[ERR ] {prompt!r}\n        {type(e).__name__}: {e}\n")
                continue

            reply = (result.get("reply") or "").strip()
            n_songs = len(result.get("songs") or [])

            # routing verdict
            if expected is None:
                verdict = "—   "
            elif set(called) & expected:
                verdict = "OK  "; passes += 1
            else:
                verdict = "MISS"; misses += 1
                miss_list.append((prompt, expected, called))

            # language verdict: the reply language must match the input language.
            # Strip quoted lyrics/code blocks first — a reply can quote foreign-language
            # lyrics (```...``` or after "lyrics:") without the reply itself being foreign.
            prose = re.sub(r"```.*?```", "", reply, flags=re.DOTALL)
            prose = re.split(r"(?i)\blyrics?\b\s*[:\-]", prose)[0] if looks_indonesian(prose) else prose
            inp_lang   = bot_module._detect_lang(prompt)          # 'id' | 'en'
            reply_lang = "id" if looks_indonesian(prose) else "en"
            lang = reply_lang.upper()
            if reply and inp_lang != reply_lang:
                lang += f" !MISMATCH(in={inp_lang})"
                lang_mismatch.append((prompt, inp_lang, reply_lang, reply[:90]))

            print(f"[{verdict}] {prompt!r}")
            print(f"        called: {called or '(none)'}   songs: {n_songs}   lang: {lang}")
            print(f"        reply : {reply[:160]}{'…' if len(reply) > 160 else ''}\n")

        print("=" * 60)
        print(f"routing: {passes} ok / {misses} miss / {errors} error   (out of {len(battery)})")
        if miss_list:
            print("\nMIS-ROUTED:")
            for p, exp, got in miss_list:
                print(f"  - {p!r}\n      expected one of {sorted(exp)}, got {got or '(none)'}")
        if lang_mismatch:
            print("\nLANGUAGE MISMATCH (reply language != input language):")
            for p, il, rl, snippet in lang_mismatch:
                print(f"  - {p!r}\n      input={il} reply={rl}: {snippet}")
        if not miss_list and not lang_mismatch and not errors:
            print("all routing + language checks passed ✓")


if __name__ == "__main__":
    main()
