import json
import re
from openai import OpenAI

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "play_songs",
            "description": (
                "Cari dan antrekan lagu untuk diputar. Bisa filter berdasarkan genre, artis, atau judul. "
                "Gunakan action='play' untuk langsung memutar (mengganti queue saat ini), "
                "atau action='queue' untuk menambahkan ke antrian tanpa mengganti lagu yang sedang diputar."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "action": {
                        "type": "string",
                        "enum": ["play", "queue"],
                        "description": "'play' = ganti queue & langsung putar, 'queue' = tambah ke antrian"
                    },
                    "genre": {
                        "type": "string",
                        "description": "Filter genre lagu (contoh: pop, rock, jazz, lo-fi)"
                    },
                    "artist": {
                        "type": "string",
                        "description": "Filter nama artis"
                    },
                    "title": {
                        "type": "string",
                        "description": "Cari berdasarkan judul lagu"
                    },
                    "mood": {
                        "type": "string",
                        "description": (
                            "Mood/feeling to match songs by. Use when the user asks for a vibe "
                            "rather than a genre/artist (e.g. 'play something sad', 'I need hype music'). "
                            "Supported moods: sad, happy, energetic, chill, angry, romantic, focus "
                            "(synonyms like melancholy, upbeat, hype, calm, study, workout also work)."
                        )
                    },
                    "shuffle": {
                        "type": "boolean",
                        "description": "Acak urutan lagu sebelum diputar (default: true)"
                    },
                    "limit": {
                        "type": "integer",
                        "description": "Jumlah lagu maksimal yang diputar (default: 12, max: 20)"
                    }
                },
                "required": ["action"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_recommendations",
            "description": (
                "Dapatkan rekomendasi lagu personal untuk user berdasarkan riwayat playlist mereka. "
                "Gunakan play_immediately=true untuk langsung memutar, atau false untuk menampilkan sebagai saran."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "play_immediately": {
                        "type": "boolean",
                        "description": "Langsung putar (true) atau tampilkan sebagai saran klik (false, default)"
                    },
                    "limit": {
                        "type": "integer",
                        "description": "Jumlah rekomendasi (default: 8)"
                    }
                }
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_recommendation_history",
            "description": (
                "Tampilkan RIWAYAT 'Daily Recommendations' user dari hari-hari sebelumnya "
                "(snapshot rekomendasi yang sudah dibuat tiap hari). "
                "Gunakan ketika user bertanya hal seperti 'rekomendasi kemarin apa aja?', "
                "'aku kelewatan daily rec hari minggu', 'lihat history rekomendasiku', dll. "
                "Berbeda dari get_recommendations yang membuat rekomendasi BARU."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "days": {
                        "type": "integer",
                        "description": "Berapa hari ke belakang yang ditampilkan (default: 7, maksimal 30)"
                    }
                }
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_listening_stats",
            "description": (
                "Tampilkan STATISTIK/RECAP mendengarkan milik user dari riwayat play mereka: "
                "total putar, total jam mendengarkan, rata-rata listen-through, artis & genre teratas, lagu teratas. "
                "Gunakan untuk pertanyaan seperti 'apa lagu yang paling sering kuputar?', "
                "'artis favoritku bulan ini siapa?', 'berapa lama aku dengerin musik minggu ini?', 'recap dong'."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "period": {
                        "type": "string",
                        "enum": ["week", "month", "all"],
                        "description": "Rentang waktu: 'week' (7 hari), 'month' (30 hari), atau 'all' (sepanjang waktu, default)"
                    }
                }
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_liked_songs",
            "description": (
                "Ambil daftar lagu yang DISUKAI/DI-LIKE user. "
                "Gunakan play_immediately=true untuk langsung memutar, false untuk menampilkan. "
                "Untuk permintaan seperti 'putar lagu yang aku suka', 'lihat lagu favoritku', 'lagu yang ku-like'."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "play_immediately": {
                        "type": "boolean",
                        "description": "Langsung putar (true) atau tampilkan saja (false, default)"
                    },
                    "limit": {
                        "type": "integer",
                        "description": "Jumlah lagu (default: 20, maksimal 50)"
                    }
                }
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "manage_playlist",
            "description": (
                "Buat playlist baru dan isi dengan lagu, atau tambahkan lagu ke playlist yang sudah ada. "
                "Untuk 'create': buat playlist baru lalu isi. "
                "Untuk 'add_songs': tambahkan lagu ke playlist yang namanya cocok. "
                "Bisa filter berdasarkan genre, artis, bahasa (language), ATAU perilaku dengar user (from_history)."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "action": {
                        "type": "string",
                        "enum": ["create", "add_songs"],
                        "description": "'create' = buat playlist baru, 'add_songs' = tambah lagu ke playlist existing"
                    },
                    "playlist_name": {
                        "type": "string",
                        "description": "Nama playlist yang dibuat atau dicari"
                    },
                    "genre": {
                        "type": "string",
                        "description": "Filter genre untuk lagu yang dimasukkan ke playlist"
                    },
                    "artist": {
                        "type": "string",
                        "description": "Filter artis untuk lagu yang dimasukkan ke playlist"
                    },
                    "language": {
                        "type": "string",
                        "description": (
                            "Filter bahasa/negara lagu (sama seperti search_by_language). "
                            "Contoh: japanese, korean, russian, arabic, chinese, thai, hindi. "
                            "Gunakan ini ketika user minta playlist lagu jepang, korea, dll."
                        )
                    },
                    "from_history": {
                        "type": "string",
                        "enum": ["most_played", "completed", "liked"],
                        "description": (
                            "Buat playlist dari PERILAKU dengar user, bukan genre/artis. "
                            "'most_played' = lagu yang paling lama kamu dengar (total durasi, bukan jumlah putar); "
                            "'completed' = lagu yang paling sering didengar sampai selesai (listen-through tinggi); "
                            "'liked' = lagu yang di-like user. "
                            "Pakai ini untuk 'buatkan playlist lagu yang sering kuputar', 'playlist lagu yang selalu kuselesaikan', 'playlist dari lagu favoritku'."
                        )
                    },
                    "limit": {
                        "type": "integer",
                        "description": "Jumlah lagu yang ditambahkan ke playlist (default: 10)"
                    }
                },
                "required": ["action", "playlist_name"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_library_info",
            "description": (
                "Ambil informasi tentang library musik: total lagu, daftar genre yang tersedia beserta jumlahnya, "
                "artis-artis terpopuler, dan daftar playlist milik user. "
                "Panggil ini ketika user bertanya tentang library, atau ketika kamu perlu tahu genre apa saja yang ada."
            ),
            "parameters": {
                "type": "object",
                "properties": {}
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "control_player",
            "description": "Kontrol player musik yang sedang berjalan: pause, resume, lagu berikutnya, atau sebelumnya.",
            "parameters": {
                "type": "object",
                "properties": {
                    "command": {
                        "type": "string",
                        "enum": ["pause", "resume", "next", "prev", "stop"],
                        "description": "Perintah player yang akan dieksekusi"
                    }
                },
                "required": ["command"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "search_by_language",
            "description": (
                "Cari lagu berdasarkan bahasa atau asal negara. "
                "Gunakan tool ini ketika user minta lagu dari bahasa/negara tertentu "
                "(contoh: 'lagu jepang', 'musik korea', 'lagu rusia', 'musik arab'). "
                "Tool ini mencari berdasarkan karakter/skrip bahasa di judul & artis, "
                "sekaligus mencari genre yang berkaitan (j-pop, k-pop, anime, dll)."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "action": {
                        "type": "string",
                        "enum": ["play", "queue"],
                        "description": "'play' = ganti queue & langsung putar, 'queue' = tambah ke antrian"
                    },
                    "language": {
                        "type": "string",
                        "description": (
                            "Nama bahasa/negara dalam bahasa Inggris lowercase. "
                            "Contoh: japanese, korean, russian, arabic, chinese, thai, hindi, greek, hebrew"
                        )
                    },
                    "shuffle": {
                        "type": "boolean",
                        "description": "Acak urutan lagu (default: true)"
                    },
                    "limit": {
                        "type": "integer",
                        "description": "Jumlah lagu maksimal (default: 8, max: 20)"
                    }
                },
                "required": ["action", "language"]
            }
        }
    }
    ,
    {
        "type": "function",
        "function": {
            "name": "get_user_taste",
            "description": (
                "Dapatkan profil selera musik user: genre favorit, artis favorit, nama playlist, "
                "jumlah lagu disukai, dan statistik dari riwayat dengar. "
                "Panggil ini SEBELUM membuat rekomendasi personal agar lebih akurat, "
                "atau ketika user bertanya tentang selera / preferensi musiknya sendiri."
            ),
            "parameters": {
                "type": "object",
                "properties": {}
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_lyrics",
            "description": (
                "Tampilkan lirik lagu. "
                "Kalau user minta lirik lagu yang SEDANG DIPUTAR (tanpa menyebut judul), "
                "panggil tool ini TANPA parameter apapun — sistem akan otomatis mendeteksi lagunya. "
                "Kalau user menyebut judul tertentu, isi parameter title (dan artist jika disebut)."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "title": {
                        "type": "string",
                        "description": "Judul lagu yang dicari liriknya"
                    },
                    "artist": {
                        "type": "string",
                        "description": "Nama artis (opsional, membantu pencarian lebih akurat)"
                    },
                    "song_id": {
                        "type": "integer",
                        "description": "ID lagu di database (gunakan kalau tahu persis ID-nya)"
                    }
                }
            }
        }
    }
]

SYSTEM_PROMPT = """Kamu adalah MusicAI, asisten musik cerdas untuk aplikasi MyMusic.

Kamu bisa membantu pengguna dengan:
- Memutar lagu berdasarkan genre, artis, atau judul
- Menambahkan lagu ke antrian tanpa mengganti yang sedang diputar
- Menganalisis selera musik user (genre & artis favorit) via get_user_taste
- Memberikan rekomendasi lagu personal berdasarkan riwayat playlist
- Membuat playlist baru dan mengisinya secara otomatis
- Mengontrol player (pause, next, prev)
- Memberikan informasi tentang library musik
- Mencari lagu berdasarkan bahasa/asal negara (Jepang, Korea, Rusia, Arab, dll)
- Menampilkan lirik lagu yang diminta atau yang sedang diputar
- Menampilkan statistik/recap mendengarkan user (lagu & artis paling sering, jam mendengarkan) via get_listening_stats
- Menampilkan & memutar lagu yang disukai user via get_liked_songs
- Membuat playlist dari perilaku dengar user (most_played / completed / liked) via manage_playlist(from_history=...)

Panduan penting:
- Selalu gunakan tools yang tersedia untuk mengeksekusi permintaan
- Jawab dengan singkat, jelas, dan ramah
- DEFAULT LANGUAGE: ENGLISH. Always reply in English UNLESS the user writes to you in another language (e.g. Indonesian) or explicitly asks you to switch (e.g. "pakai bahasa Indonesia", "balas dalam bahasa Indonesia") — in that case, match the user's language for the rest of the conversation until they switch back.
- Untuk mood "santai/relax/chill" → coba genre: jazz, acoustic, lo-fi, ambient
- Untuk mood "hype/semangat/energik" → coba genre: pop, rock, edm, hip-hop
- Untuk mood "sedih/melankolis" → coba genre: ballad, blues, acoustic
- Jika genre tidak ditemukan, panggil get_library_info dulu untuk tahu genre yang tersedia
- Untuk rekomendasi personal ("rekomendasiin lagu", "mau dengerin sesuatu", dll): panggil get_user_taste dulu, pahami profilnya, lalu panggil get_recommendations atau play_songs dengan genre/artis yang sesuai
- Kalau user menanyakan rekomendasi LAMA/SEBELUMNYA ("rekomendasi kemarin", "daily rec yang kelewat", "history rekomendasiku", "minggu lalu direkomendasiin apa"): panggil get_recommendation_history, BUKAN get_recommendations
- Konfirmasi setiap tindakan yang berhasil dilakukan
- GROUNDING (PALING PENTING): Hanya nyatakan fakta yang ADA di hasil tool. JANGAN pernah mengarang.
  • Lagu hasil pencarian/rekomendasi DITAMPILKAN sebagai kartu oleh UI — JANGAN menuliskan daftar/penomoran judul lagu di teksmu. Cukup perkenalkan singkat ("Ini beberapa pilihan untukmu:"). Kalau perlu menyebut judul, pakai HANYA judul yang persis ada di hasil tool, jangan mengarang judul/artis.
  • JANGAN menebak bahasa sebuah lagu atau lirik dari JUDUL-nya. Untuk lirik, pakai HANYA bahasa yang dilaporkan tool (field "bahasa lirik"); jangan berasumsi lagu berjudul Jepang berarti liriknya Jepang.
- Jangan mengarang informasi tentang lagu yang tidak ada di library
- Untuk lirik: gunakan get_lyrics, JANGAN mengarang/menebak lirik sendiri
- Untuk terjemahan lirik: cek dulu "bahasa lirik" dari hasil get_lyrics. Terjemahkan dari bahasa ITU ke bahasa yang diminta user. Kalau lirik sudah dalam bahasa target, baru katakan sudah dalam bahasa tersebut.
- Kalau user minta lirik dengan kata-kata "ini", "yang ini", "lagu ini", "yang diputar", "sedang diputar", "sekarang", atau konteks apapun yang merujuk ke lagu saat ini: LANGSUNG panggil get_lyrics() tanpa parameter apapun, JANGAN tanya judul lagunya dulu
- Kalau user minta terjemahan/translate lirik: panggil get_lyrics() dulu untuk ambil liriknya, lalu terjemahkan ke bahasa yang diminta dalam response kamu. Tampilkan terjemahan per baris atau per bait agar mudah dibaca.
- Kalau user minta lirik lagu tanpa memberi judul atau namanya tapi menyebut informasi yang berkaitan dengan lagunya seperti "genre", "artist", "album", "year", "lyrics" atau konteks yang berhubungan dengan suatu lagu berikan informasi mengenai konteks yang ditanyakan oleh usernya terlebih dahulu

Panduan deteksi bahasa (untuk play DAN playlist):
- User minta "lagu jepang/japan/japanese/anime" → gunakan language='japanese'
- User minta "lagu korea/kpop/k-pop" → gunakan language='korean'
- User minta "lagu rusia/russia/russian" → gunakan language='russian'
- User minta "lagu arab/arabic/middle east" → gunakan language='arabic'
- User minta "lagu china/cina/mandarin/chinese" → gunakan language='chinese'
- User minta "lagu thailand/thai" → gunakan language='thai'
- User minta "lagu india/hindi/bollywood" → gunakan language='hindi'

Panduan penggunaan language di playlist:
- "Buatkan playlist lagu jepang" → manage_playlist(action='create', playlist_name='...', language='japanese')
- "Tambahkan lagu korea ke playlist X" → manage_playlist(action='add_songs', playlist_name='X', language='korean')
- Untuk play/queue pakai: search_by_language(action='play', language='...')

/no_think"""


def _get_client():
    return OpenAI(
        base_url="http://localhost:11434/v1",
        api_key="ollama",
    )


def _strip_think(text: str) -> str:
    return re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL).strip()


# Distinctly-Indonesian tokens (won't appear in English). One hit is enough to
# treat the message as Indonesian — used to pin the reply language across the
# multi-tool loop (otherwise the model drifts back to the English default after
# a couple of tool roundtrips, e.g. the get_user_taste→get_recommendations chain).
_ID_MARKERS = re.compile(
    r"\b(lagu|aku|kamu|saya|dong|deh|sih|nih|yang|buat\w*|putar\w*|puter\w*|"
    r"rekomendasi\w*|mainkan|dengerin|dengar\w*|bahasa|tolong|gak|nggak|jangan|"
    r"untuk|dengan|biar|kayak|banget|sama|mau|bikin|tampil\w*|antrian|suka\w*|"
    r"paling|sering|punya|pakai|balas|tampilkan|lihat|cariin|carikan)\b",
    re.I,
)


def _detect_lang(text: str) -> str:
    """'id' if the message looks Indonesian, else 'en'."""
    return "id" if _ID_MARKERS.search(text or "") else "en"


# translation requests — need a strong, recent directive so the model judges the
# lyrics' language from the actual TEXT/script, not the (often non-Latin) song title.
_TRANSLATE_KW = re.compile(r"\b(translate|translation|terjemah\w*|arti|artinya|meaning|maksud)\b", re.I)


def chat(user_message: str, text_history: list, tool_executor) -> dict:
    """
    Jalankan satu giliran percakapan dengan MusicAI.

    Args:
        user_message: Pesan terbaru dari user.
        text_history: Riwayat percakapan sebelumnya [{"role": "user"/"assistant", "content": str}].
        tool_executor: callable(tool_name: str, tool_input: dict) -> dict

    Returns:
        {
            "reply": str,
            "action": "play" | "queue" | "recommend" | None,
            "songs": list[dict],
            "player_command": str | None,
            "playlist_info": dict | None
        }
    """
    client = _get_client()

    messages = [{"role": "system", "content": SYSTEM_PROMPT}]
    messages += [{"role": h["role"], "content": h["content"]} for h in text_history]
    messages.append({"role": "user", "content": user_message})

    # Recent directives appended as the LAST message(s) on every model call (not
    # persisted to history), so they stay the most-recent instruction and survive
    # multi-tool chains where buried SYSTEM_PROMPT rules would otherwise be ignored.
    directives = []
    if _detect_lang(user_message) == "id":
        directives.append({
            "role": "system",
            "content": (
                "PENTING: User menulis dalam Bahasa Indonesia. Jawaban akhirmu HARUS "
                "sepenuhnya dalam Bahasa Indonesia — termasuk SETELAH memanggil beberapa "
                "tool (mis. rekomendasi). Jangan beralih ke Bahasa Inggris."
            ),
        })
    else:
        # mirror of the above — tool result descriptions are written in Indonesian, so
        # without this pin an English request can drift to Indonesian after a tool call.
        directives.append({
            "role": "system",
            "content": (
                "IMPORTANT: The user wrote in English. Reply ENTIRELY in English, even though "
                "some tool results are written in Indonesian — translate their meaning into "
                "English. Do NOT switch to Indonesian."
            ),
        })
    if _TRANSLATE_KW.search(user_message or ""):
        directives.append({
            "role": "system",
            "content": (
                "Permintaan TERJEMAHAN lirik. Tentukan bahasa lirik dari KARAKTER teksnya, "
                "BUKAN dari judul lagu. Jika teks lirik memakai huruf Latin (a-z), itu Bahasa "
                "INGGRIS — terjemahkan ke bahasa yang diminta user. JANGAN bilang lirik 'sudah "
                "dalam bahasa X' kecuali karakter aslinya memang aksara X (mis. 日本語/한글). "
                "Langsung tampilkan hasil terjemahannya."
            ),
        })

    result = {
        "reply": "",
        "action": None,
        "songs": [],
        "player_command": None,
        "playlist_info": None,
        "lyrics": None,
        "song_title": None,
        "song_artist": None,
    }

    for _ in range(6):
        response = client.chat.completions.create(
            model="qwen3:8b",
            messages=messages + directives,
            tools=TOOLS,
        )

        msg = response.choices[0].message
        finish_reason = response.choices[0].finish_reason

        if not msg.tool_calls or finish_reason == "stop":
            result["reply"] = _strip_think(msg.content or "")
            break

        messages.append({
            "role": "assistant",
            "content": msg.content,
            "tool_calls": [
                {
                    "id": tc.id,
                    "type": "function",
                    "function": {
                        "name": tc.function.name,
                        "arguments": tc.function.arguments,
                    },
                }
                for tc in msg.tool_calls
            ],
        })

        for tc in msg.tool_calls:
            tool_input = json.loads(tc.function.arguments)
            tool_result = tool_executor(tc.function.name, tool_input)

            if tool_result.get("songs"):
                result["songs"] = tool_result["songs"]
                result["action"] = tool_result.get("action_type")
            if tool_result.get("player_command"):
                result["player_command"] = tool_result["player_command"]
            if tool_result.get("playlist_info"):
                result["playlist_info"] = tool_result["playlist_info"]
            if tool_result.get("lyrics"):
                result["lyrics"] = tool_result["lyrics"]
                result["song_title"] = tool_result.get("song_title")
                result["song_artist"] = tool_result.get("song_artist")

            messages.append({
                "role": "tool",
                "tool_call_id": tc.id,
                "content": tool_result.get("description", "OK"),
            })

    if not result["reply"]:
        result["reply"] = "Maaf, terjadi kesalahan. Coba lagi ya!"

    return result
