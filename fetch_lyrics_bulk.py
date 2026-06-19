"""
Fetch lirik untuk semua lagu di DB yang belum punya lirik.
Jalankan sekali: python fetch_lyrics_bulk.py
"""
import os
import re
import sqlite3
from dotenv import load_dotenv

load_dotenv()

GENIUS_API_KEY = os.environ.get("GENIUS_API_KEY", "")
DB_PATH = os.path.join(os.path.dirname(__file__), "app.db")


def fetch_lyrics_genius(title: str) -> str | None:
    if not GENIUS_API_KEY or not title:
        return None
    try:
        import lyricsgenius
        clean_title = re.sub(r'^[^-]+-\s*', '', title).strip() or title
        genius = lyricsgenius.Genius(
            GENIUS_API_KEY,
            skip_non_songs=True,
            excluded_terms=["(Remix)", "(Live)"],
            timeout=10,
        )
        song = genius.search_song(clean_title)
        if song and song.lyrics:
            return song.lyrics.strip()
    except Exception as e:
        print(f"    [!] Exception: {e}")
    return None


def main():
    if not GENIUS_API_KEY:
        print("ERROR: GENIUS_API_KEY tidak diset. Isi file .env dulu.")
        return

    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    cur.execute("SELECT id, title FROM song WHERE lyrics IS NULL OR lyrics = ''")
    songs = cur.fetchall()

    print(f"Ditemukan {len(songs)} lagu tanpa lirik.\n")

    ok, skip, fail = 0, 0, 0

    for i, (song_id, title) in enumerate(songs, 1):
        print(f"[{i}/{len(songs)}] {title}")
        lyrics = fetch_lyrics_genius(title)

        if lyrics:
            cur.execute("UPDATE song SET lyrics = ? WHERE id = ?", (lyrics, song_id))
            conn.commit()
            print(f"    OK ({len(lyrics)} chars)")
            ok += 1
        else:
            print(f"    Tidak ditemukan, skip.")
            skip += 1

    conn.close()
    print(f"\nSelesai. Berhasil: {ok} | Tidak ditemukan: {skip} | Error: {fail}")


if __name__ == "__main__":
    main()
