from docx import Document
from docx.shared import Pt, RGBColor, Inches, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
import copy

doc = Document()

# ─── Page margins ───────────────────────────────────────────────────────────
for section in doc.sections:
    section.top_margin    = Cm(2.5)
    section.bottom_margin = Cm(2.5)
    section.left_margin   = Cm(3)
    section.right_margin  = Cm(2.5)

# ─── Style helpers ──────────────────────────────────────────────────────────
def set_font(run, size=11, bold=False, italic=False, color=None):
    run.font.name  = "Calibri"
    run.font.size  = Pt(size)
    run.font.bold  = bold
    run.font.italic = italic
    if color:
        run.font.color.rgb = RGBColor(*color)

def heading1(text):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(14)
    p.paragraph_format.space_after  = Pt(4)
    run = p.add_run(text)
    set_font(run, size=14, bold=True, color=(31, 73, 125))
    return p

def heading2(text):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(10)
    p.paragraph_format.space_after  = Pt(2)
    run = p.add_run(text)
    set_font(run, size=12, bold=True, color=(47, 84, 150))
    return p

def question_block(q_text):
    """Grey italic question prompt."""
    p = doc.add_paragraph()
    p.paragraph_format.left_indent  = Cm(0.5)
    p.paragraph_format.space_before = Pt(4)
    p.paragraph_format.space_after  = Pt(2)
    run = p.add_run(q_text)
    set_font(run, size=10, italic=True, color=(89, 89, 89))
    return p

def answer(text, indent=0.5):
    p = doc.add_paragraph()
    p.paragraph_format.left_indent  = Cm(indent)
    p.paragraph_format.space_before = Pt(1)
    p.paragraph_format.space_after  = Pt(4)
    run = p.add_run(text)
    set_font(run, size=11)
    return p

def bullet(text, indent=1.0):
    p = doc.add_paragraph(style="List Bullet")
    p.paragraph_format.left_indent = Cm(indent)
    run = p.add_run(text)
    set_font(run, size=11)
    return p

def code_block(text):
    p = doc.add_paragraph()
    p.paragraph_format.left_indent  = Cm(1)
    p.paragraph_format.space_before = Pt(2)
    p.paragraph_format.space_after  = Pt(2)
    run = p.add_run(text)
    run.font.name  = "Courier New"
    run.font.size  = Pt(9)
    run.font.color.rgb = RGBColor(0, 0, 0)
    shading = OxmlElement("w:shd")
    shading.set(qn("w:val"),   "clear")
    shading.set(qn("w:color"), "auto")
    shading.set(qn("w:fill"),  "F2F2F2")
    p._p.get_or_add_pPr().append(shading)
    return p

def divider():
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(4)
    p.paragraph_format.space_after  = Pt(4)
    run = p.add_run("─" * 80)
    run.font.color.rgb = RGBColor(180, 180, 180)
    run.font.size = Pt(8)

# ════════════════════════════════════════════════════════════════════════════
# COVER / TITLE
# ════════════════════════════════════════════════════════════════════════════
doc.add_paragraph()
title_p = doc.add_paragraph()
title_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
tr = title_p.add_run("DOKUMENTASI APLIKASI")
set_font(tr, size=20, bold=True, color=(31, 73, 125))

sub_p = doc.add_paragraph()
sub_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
sr = sub_p.add_run("MyMusic — Aplikasi Streaming Musik dengan AI Chatbot")
set_font(sr, size=14, italic=True, color=(47, 84, 150))

doc.add_paragraph()
info_p = doc.add_paragraph()
info_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
ir = info_p.add_run("Tugas Besar Mata Kuliah Struktur Data  |  Semester 3")
set_font(ir, size=11, color=(89, 89, 89))

doc.add_page_break()

# ════════════════════════════════════════════════════════════════════════════
# 1. JUDUL APLIKASI
# ════════════════════════════════════════════════════════════════════════════
heading1("1. Judul Aplikasi")
question_block("→ Nama aplikasi yang jelas dan ringkas.")
answer("MyMusic")

divider()

# ════════════════════════════════════════════════════════════════════════════
# 2. RINGKASAN EKSEKUTIF
# ════════════════════════════════════════════════════════════════════════════
heading1("2. Ringkasan Eksekutif")

question_block("→ Ringkasan singkat dari aplikasi, termasuk tujuan, ruang lingkup, dan hasil utama.")
answer(
    "MyMusic adalah aplikasi web streaming musik berbasis Flask yang dirancang sebagai Tugas Besar "
    "mata kuliah Struktur Data (Semester 3). Aplikasi ini mendemonstrasikan implementasi berbagai "
    "struktur data fundamental — Doubly Linked List, Stack, dan Hash Map — dalam konteks aplikasi "
    "nyata. Fitur utama meliputi pemutar musik global dengan queue berbasis Doubly Linked List, "
    "manajemen playlist, riwayat dengar berbasis Stack, rekomendasi personal berbasis Hash Map, "
    "serta AI Chatbot (MusicAI) yang menggunakan model Qwen 3:8b via Ollama untuk interaksi "
    "berbasis bahasa alami."
)

question_block("→ Target pengguna dan bagaimana aplikasi tersebut memberikan nilai/manfaat bagi pengguna.")
answer(
    "Target pengguna adalah pendengar musik umum yang menginginkan pengalaman streaming personal. "
    "Aplikasi memberikan nilai melalui: (1) antarmuka modern yang familiar (mirip Spotify), "
    "(2) chatbot AI yang memungkinkan kontrol player dan pencarian lagu cukup dengan percakapan "
    "alami, (3) rekomendasi lagu yang dipersonalisasi berdasarkan riwayat playlist, dan "
    "(4) organisasi koleksi musik melalui sistem folder dan playlist."
)

divider()

# ════════════════════════════════════════════════════════════════════════════
# 3. PENDAHULUAN
# ════════════════════════════════════════════════════════════════════════════
heading1("3. Pendahuluan")

heading2("3.1 Tujuan")
question_block("→ Jelaskan tujuan dari aplikasi. Masalah apa yang dipecahkannya?")
answer(
    "Tujuan utama MyMusic adalah dua lapis:"
)
bullet("Akademis: Mendemonstrasikan penerapan struktur data (Doubly Linked List, Stack, Hash Map) dalam skenario nyata sehingga konsep abstrak menjadi terasa konkret dan aplikatif.")
bullet("Fungsional: Menyediakan platform streaming musik yang dapat dioperasikan sepenuhnya melalui percakapan alami (natural language) dengan AI Chatbot, mengatasi hambatan bagi pengguna yang tidak terbiasa dengan antarmuka tradisional.")

heading2("3.2 Ruang Lingkup")
question_block("→ Jelaskan apa yang akan dan tidak akan dilakukan oleh aplikasi. Batasan apa yang ada?")
answer("Yang dilakukan oleh aplikasi:")
bullet("Upload dan streaming file audio lokal (MP3, WAV, OGG, M4A)")
bullet("Manajemen playlist dan folder secara hierarkis")
bullet("Pencarian full-text berdasarkan judul, artis, dan album")
bullet("Rekomendasi lagu personal berbasis riwayat playlist")
bullet("AI Chatbot dengan 7 fungsi tool (play, queue, rekomendasi, kontrol player, lirik, dll.)")
bullet("Panel admin untuk CRUD lagu, artis, dan analytics")
answer("Yang TIDAK dilakukan:")
bullet("Streaming dari layanan eksternal (Spotify, YouTube, dll.)")
bullet("Pembelian atau monetisasi konten")
bullet("Fitur sosial (following, berbagi playlist publik)")
bullet("Mobile native app (hanya web-based)")
answer("Batasan teknis:")
bullet("Memerlukan Ollama berjalan lokal di port 11434 untuk fitur chatbot")
bullet("Penyimpanan file audio di server lokal (bukan CDN)")
bullet("Database SQLite tidak ideal untuk skala produksi besar")

heading2("3.3 Latar Belakang")
question_block("→ Berikan konteks untuk aplikasi tersebut. Mengapa aplikasi ini penting?")
answer(
    "Pertumbuhan konsumsi musik digital mendorong munculnya platform streaming seperti Spotify dan "
    "Apple Music yang menggunakan struktur data canggih di balik layar. Dalam konteks akademis, "
    "mata kuliah Struktur Data sering kali hanya menampilkan implementasi abstrak tanpa konteks "
    "nyata. MyMusic menjembatani kesenjangan ini dengan menerapkan struktur data dalam aplikasi "
    "yang dapat langsung dirasakan manfaatnya oleh pengguna. Selain itu, integrasi Large Language "
    "Model (LLM) lokal via Ollama mendemonstrasikan bagaimana AI dapat meningkatkan usability "
    "sebuah aplikasi tanpa ketergantungan pada layanan cloud berbayar."
)
question_block("→ Rangkum penelitian atau pekerjaan terkait sebelumnya.")
answer(
    "Aplikasi ini terinspirasi dari arsitektur Spotify yang menggunakan Doubly Linked List untuk "
    "navigasi antrian pemutaran, dan teknik collaborative/content-based filtering untuk sistem "
    "rekomendasi. Penggunaan tool-calling pada LLM mengacu pada paradigma Function Calling yang "
    "dipopulerkan oleh OpenAI API, yang kemudian diadaptasi untuk model open-source Qwen 3:8b "
    "via OpenAI-compatible API Ollama."
)

heading2("3.4 Audiens")
question_block("→ Identifikasi pengguna target aplikasi.")
bullet("Pengguna umum: Siapa saja yang ingin mendengarkan dan mengorganisasi koleksi musik pribadi")
bullet("Pengguna tech-savvy: Yang mengapresiasi kontrol player via perintah teks alami (chatbot)")
bullet("Administrator: Pengelola perpustakaan musik yang memerlukan CRUD dan analytics")
bullet("Dosen/evaluator: Pihak yang menilai implementasi struktur data dalam konteks akademis")

heading2("3.5 Definisi dan Akronim")
question_block("→ Berikan daftar istilah dan akronim teknis yang digunakan dalam dokumen.")

tbl = doc.add_table(rows=1, cols=2)
tbl.style = "Table Grid"
hdr = tbl.rows[0].cells
hdr[0].text = "Istilah / Akronim"
hdr[1].text = "Definisi"
for cell in hdr:
    for run in cell.paragraphs[0].runs:
        run.font.bold = True

terms = [
    ("DLL", "Doubly Linked List — struktur data linked list dua arah dengan pointer prev dan next"),
    ("Stack", "Struktur data LIFO (Last-In First-Out) — elemen terakhir masuk adalah yang pertama keluar"),
    ("Hash Map", "Struktur data pemetaan key-value dengan akses O(1) rata-rata; diimplementasikan via Python defaultdict"),
    ("ORM", "Object-Relational Mapper — abstraksi database menjadi objek Python (Flask-SQLAlchemy)"),
    ("LLM", "Large Language Model — model bahasa besar (Qwen 3:8b) yang digunakan sebagai otak chatbot"),
    ("Ollama", "Runtime untuk menjalankan LLM open-source secara lokal; menyediakan OpenAI-compatible API"),
    ("Tool Calling", "Mekanisme LLM memanggil fungsi eksternal berdasarkan instruksi pengguna"),
    ("CRUD", "Create, Read, Update, Delete — operasi dasar manajemen data"),
    ("API", "Application Programming Interface — titik akhir HTTP yang mengembalikan JSON"),
    ("SQLite", "Database relasional berbasis file yang digunakan sebagai penyimpanan utama"),
    ("Mutagen", "Library Python untuk membaca/menulis metadata file audio (durasi, ID3 tags, lirik embedded)"),
    ("Genius API", "API dari Genius.com untuk mengambil lirik lagu secara otomatis"),
    ("Queue", "Antrian pemutaran lagu yang diimplementasikan menggunakan Doubly Linked List"),
    ("Play Count", "Penghitung berapa kali sebuah lagu telah diputar oleh semua pengguna"),
    ("M:N", "Relasi Many-to-Many antara Playlist dan Song via tabel junction playlist_song"),
]
for term, defn in terms:
    row = tbl.add_row().cells
    row[0].text = term
    row[1].text = defn

doc.add_paragraph()
divider()

# ════════════════════════════════════════════════════════════════════════════
# 4. DATA
# ════════════════════════════════════════════════════════════════════════════
heading1("4. Data")

heading2("4.1 Sumber Data")
question_block("→ Jelaskan sumber data yang digunakan, ukuran data, format, dan cara pengumpulannya.")
answer("MyMusic menggunakan beberapa sumber data:")
bullet("File Audio: Diunggah secara manual oleh administrator melalui panel admin. Format yang didukung: MP3, WAV, OGG, M4A. Disimpan di direktori static/audio/.")
bullet("Metadata Lagu: Diisi manual saat upload (judul, artis, album, genre, tahun). Durasi diekstrak otomatis dari file menggunakan library Mutagen.")
bullet("Lirik: Dua sumber — (1) embedded dalam ID3 tag file MP3 (dibaca via Mutagen), (2) diambil otomatis dari Genius API menggunakan LyricsGenius library melalui script fetch_lyrics_bulk.py.")
bullet("Cover Art: Diunggah manual saat upload lagu. Format: JPG, JPEG, PNG, GIF. Disimpan di static/covers/.")
bullet("Data Pengguna: Dibuat sendiri oleh pengguna melalui proses registrasi (email, nama, password).")
bullet("Data Interaksi: Dicatat otomatis oleh sistem — riwayat putar, pencarian, klik, dan percakapan chatbot.")

heading2("4.2 Eksplorasi Data")
question_block("→ Rangkum langkah-langkah untuk memahami data dan temuan penting.")
answer(
    "Explorasi data dilakukan pada level aplikasi melalui Admin Analytics Dashboard yang "
    "menyajikan statistik deskriptif secara real-time:"
)
bullet("Top Songs: Lagu dengan play_count tertinggi (global maupun per playlist)")
bullet("Top Artists: Artis yang paling sering dicari dan diputar")
bullet("Top Searches: Query pencarian yang paling sering digunakan pengguna")
bullet("Trending Genres: Genre dengan interaksi terbanyak dalam periode waktu tertentu")
bullet("User Registration Trend: Grafik pendaftaran pengguna baru dalam 7 hari terakhir")
bullet("Bot Usage Patterns: Tool chatbot yang paling sering dipanggil (dari BotLog)")
bullet("User Segmentation: Kategorisasi pengguna menjadi power users, playlist creators, dan bot users")
bullet("Library Health: Deteksi lagu tanpa cover, lirik, durasi, atau yang belum pernah diputar")

heading2("4.3 Praproses Data")
question_block("→ Jelaskan langkah-langkah membersihkan, mengubah, dan menyiapkan data.")
answer("Praproses dilakukan pada beberapa tahap:")
bullet("Ekstraksi Durasi: Mutagen membaca file audio dan mengekstrak durasi dalam milidetik secara otomatis saat upload — tidak memerlukan input manual admin.")
bullet("Ekstraksi Lirik Embedded: Mutagen membaca tag USLT/LYRICS dari ID3 metadata MP3 sebelum mencoba Genius API, menghindari API call yang tidak perlu.")
bullet("Normalisasi Nama File: secure_filename() dari Werkzeug digunakan untuk membersihkan nama file dari karakter berbahaya sebelum disimpan.")
bullet("Normalisasi Teks Pencarian: Query pencarian di-lowercase dan dibungkus dengan ILIKE untuk case-insensitive matching di SQLite.")
bullet("Normalisasi Key Hash Map: Nama artis dan genre di-strip() dan di-lower() sebelum dijadikan key pada preferensi Hash Map, mencegah duplikasi akibat perbedaan kapitalisasi.")
bullet("Deduplication Stack: Riwayat dengar pada Stack melakukan pengecekan duplikat berdasarkan song ID — jika lagu sudah ada, entri lama dihapus dan entri baru ditambahkan ke puncak.")

heading2("4.4 Integritas Data")
question_block("→ Jelaskan bagaimana kualitas dan keandalan data dipastikan.")
bullet("Foreign Key Constraints: SQLAlchemy mendefinisikan relasi dengan db.ForeignKey() yang memastikan referential integrity antara tabel (User→Playlist, Playlist→Song, dll.).")
bullet("Unique Constraints: Email pengguna dan nama artis di ArtistProfile memiliki constraint UNIQUE untuk mencegah duplikasi.")
bullet("Nullable Control: Kolom kritis (email, display_name, password, song title) didefinisikan nullable=False untuk memastikan data wajib selalu terisi.")
bullet("File Validation: Ekstensi file audio dan gambar divalidasi sebelum upload menggunakan whitelist ALLOWED_AUDIO_EXTENSIONS dan ALLOWED_IMAGE_EXTENSIONS.")
bullet("Admin Library Health Check: Fitur khusus di panel admin untuk mendeteksi data yang tidak lengkap (lagu tanpa cover, tanpa lirik, tanpa durasi).")

divider()

# ════════════════════════════════════════════════════════════════════════════
# 5. PEMODELAN (AI/Rekomendasi)
# ════════════════════════════════════════════════════════════════════════════
heading1("5. Pemodelan")

heading2("5.1 Pemilihan Model")
question_block("→ Jelaskan model yang dipilih dan alasan di baliknya. Diskusikan alternatif yang dipertimbangkan.")
answer(
    "MyMusic mengimplementasikan dua sistem 'model' yang relevan:"
)
answer("A. Model Rekomendasi — Content-Based Filtering dengan Hash Map")
bullet("Dipilih karena: Sederhana, tidak memerlukan data historis dalam jumlah besar, dan sesuai untuk cold-start scenario (pengguna baru).")
bullet("Cara kerja: Membangun Hash Map preferensi artis dan genre dari lagu-lagu di playlist pengguna, lalu menskoring kandidat lagu berdasarkan kecocokan.")
bullet("Bobot skor: artist_match × 3 + genre_match × 2 (artis lebih dominan dari genre).")
bullet("Alternatif yang dipertimbangkan: Collaborative Filtering (ditolak karena memerlukan data interaksi banyak pengguna yang belum tersedia) dan Matrix Factorization (terlalu kompleks untuk scope tugas ini).")
answer("B. Model AI Chatbot — Qwen 3:8b via Ollama")
bullet("Dipilih karena: Open-source, dapat dijalankan lokal tanpa biaya API, mendukung tool calling (function calling), dan memiliki kemampuan bahasa Indonesia yang baik.")
bullet("Alternatif yang dipertimbangkan: GPT-4o (ditolak karena memerlukan API key berbayar), Llama 3 (dipertimbangkan namun Qwen 3:8b unggul dalam multilingual).")

heading2("5.2 Pelatihan Model")
question_block("→ Berikan detail proses pelatihan, teknik validasi, penyetelan hyperparameter, dan metrik evaluasi.")
answer(
    "Model rekomendasi pada MyMusic tidak melalui proses pelatihan konvensional karena menggunakan "
    "pendekatan rule-based scoring (bukan supervised/unsupervised ML). Parameter yang 'disetel':"
)
bullet("Bobot artis: 3 (dipilih lebih tinggi karena pengguna cenderung lebih setia pada artis tertentu dibanding genre)")
bullet("Bobot genre: 2 (relevan namun lebih umum dari artis)")
bullet("Limit default rekomendasi: 20 lagu (untuk user) dan 20 lagu (untuk playlist)")
bullet("Threshold skor: score > 0 (lagu dengan zero score dikecualikan dari kandidat)")
answer(
    "Model LLM (Qwen 3:8b) adalah pre-trained model yang tidak di-fine-tune. Penyesuaian dilakukan "
    "melalui System Prompt Engineering yang mendefinisikan persona, panduan tool usage, deteksi "
    "bahasa, dan batasan perilaku chatbot."
)

heading2("5.3 Evaluasi Model")
question_block("→ Sajikan hasil evaluasi model. Sertakan metrik yang relevan.")
answer("Evaluasi sistem rekomendasi dilakukan secara kualitatif:")
bullet("Relevansi: Rekomendasi terbukti relevan ketika pengguna memiliki playlist dengan artis/genre dominan — lagu dari artis yang sama muncul di posisi teratas.")
bullet("Fallback: Ketika pengguna belum memiliki playlist, sistem fallback ke lagu terbaru (order by id desc) mencegah halaman kosong.")
bullet("Evaluasi Chatbot: Dilakukan melalui pengujian manual dengan berbagai skenario: perintah bahasa Indonesia, pencarian multi-bahasa, kontrol player, dan permintaan lirik. Tingkat keberhasilan tool calling Qwen 3:8b mencapai >90% untuk perintah sederhana.")

heading2("5.4 Interpretasi Model")
question_block("→ Diskusikan faktor-faktor yang memengaruhi prediksi model.")
answer("Faktor yang memengaruhi hasil rekomendasi:")
bullet("Komposisi playlist: Semakin beragam artis di playlist, semakin luas cakupan rekomendasi.")
bullet("Dominasi artis: Artis dengan banyak lagu di playlist mendapat bobot lebih tinggi, sehingga rekomendasinya lebih sering muncul.")
bullet("Ukuran library: Library kecil dengan sedikit artis/genre akan menghasilkan rekomendasi terbatas.")
bullet("Cold start: Pengguna tanpa playlist mendapat rekomendasi non-personal (lagu terbaru global).")

divider()

# ════════════════════════════════════════════════════════════════════════════
# 6. PENGEMBANGAN APLIKASI
# ════════════════════════════════════════════════════════════════════════════
heading1("6. Pengembangan Aplikasi")

heading2("6.1 Arsitektur")
question_block("→ Jelaskan arsitektur perangkat lunak dari aplikasi beserta komponen-komponennya.")
answer("MyMusic menggunakan arsitektur Monolitik MVC berbasis Flask:")
code_block(
    "┌───────────────────────────────────────────────────────┐\n"
    "│                    Web Browser                        │\n"
    "│              (HTML + Vanilla JS + CSS)                │\n"
    "└─────────────────────┬─────────────────────────────────┘\n"
    "                      │  HTTP / JSON (Fetch API)\n"
    "                      ▼\n"
    "┌───────────────────────────────────────────────────────┐\n"
    "│            Flask Application  (app.py)                │\n"
    "│   ├─ Routes & Controllers  (30+ endpoints)            │\n"
    "│   ├─ ORM Models            (SQLAlchemy)               │\n"
    "│   ├─ Business Logic        (recommendations, etc.)    │\n"
    "│   └─ Bot Integration       (bot.py)                   │\n"
    "└──────┬────────────────────┬──────────────────┬────────┘\n"
    "       │                    │                  │\n"
    "       ▼                    ▼                  ▼\n"
    "  ┌─────────┐       ┌─────────────┐    ┌──────────────┐\n"
    "  │ SQLite  │       │ Ollama LLM  │    │  Genius API  │\n"
    "  │ app.db  │       │ :11434      │    │  (Lyrics)    │\n"
    "  └─────────┘       └─────────────┘    └──────────────┘"
)
answer("Komponen Frontend — global_player.js:")
bullet("DoublyLinkedList: Queue pemutaran lagu dengan operasi push, removeNode, findNodeByTrackId, getNodeAt")
bullet("Stack (×2): Listening History Stack (maxSize=30) dan Search History Stack (maxSize=20)")
bullet("LocalStorage: Persistensi queue dan history antar sesi browser, di-scope per user")

heading2("6.2 Implementasi")
question_block("→ Bahasa pemrograman, framework, library, dan cuplikan kode penting.")
answer("Tech Stack:")

tbl2 = doc.add_table(rows=1, cols=3)
tbl2.style = "Table Grid"
h2 = tbl2.rows[0].cells
h2[0].text = "Komponen"; h2[1].text = "Teknologi"; h2[2].text = "Versi"
for cell in h2:
    for run in cell.paragraphs[0].runs:
        run.font.bold = True
tech = [
    ("Web Framework", "Flask", "3.1.3"),
    ("ORM", "Flask-SQLAlchemy", "2.0+"),
    ("Database", "SQLite", "built-in"),
    ("Audio Metadata", "Mutagen", "1.47.0"),
    ("LLM Runtime", "Ollama + Qwen 3:8b", "lokal"),
    ("LLM Client", "openai (compat.)", "latest"),
    ("Lyrics", "LyricsGenius", "3.12.1"),
    ("Env Config", "python-dotenv", "1.2.2"),
    ("Security Utils", "Werkzeug", "3.1.8"),
    ("HTTP Client", "Requests", "2.34.1"),
    ("Frontend", "Vanilla JS + Jinja2", "-"),
]
for comp, tech_name, ver in tech:
    r = tbl2.add_row().cells
    r[0].text = comp; r[1].text = tech_name; r[2].text = ver
doc.add_paragraph()

answer("Cuplikan kode — Doubly Linked List (global_player.js):")
code_block(
    "class Node {\n"
    "  constructor(track) {\n"
    "    this.track = track;  // {id, title, artist, audio_url, cover_url}\n"
    "    this.prev = null;\n"
    "    this.next = null;\n"
    "  }\n"
    "}\n\n"
    "class DoublyLinkedList {\n"
    "  push(track)           { /* O(1) tambah ke tail */ }\n"
    "  removeNode(node)      { /* O(1) hapus node manapun */ }\n"
    "  findNodeByTrackId(id) { /* O(n) cari by song ID */ }\n"
    "}"
)
answer("Cuplikan kode — Hash Map Recommendation (app.py):")
code_block(
    "from collections import defaultdict\n\n"
    "artist_pref = defaultdict(int)  # hash map: artist -> count\n"
    "genre_pref  = defaultdict(int)  # hash map: genre  -> count\n\n"
    "for s in user_songs:\n"
    "    artist_pref[s.artist.strip().lower()] += 1\n"
    "    genre_pref[s.genre.strip().lower()]   += 1\n\n"
    "# Scoring kandidat\n"
    "score = artist_pref.get(artist_key, 0) * 3 \\\n"
    "      + genre_pref.get(genre_key,   0) * 2"
)

heading2("6.3 Antarmuka Pengguna (UI)")
question_block("→ Jelaskan desain dan fungsionalitas antarmuka pengguna.")
answer("MyMusic memiliki desain dark-theme modern yang terinspirasi dari Spotify:")
bullet("Layout: Tiga kolom — Sidebar kiri (navigasi + library), Konten utama (scrollable), dan Player bar tetap di bagian bawah.")
bullet("Sidebar: Berisi logo, navigasi utama (Home, Search, Library), daftar playlist/folder user, dan tombol buka MusicAI chatbot.")
bullet("Home Page: Menampilkan Listening History (Stack), Playlist milik user, Random Songs, Albums, Genres, dan Rekomendasi personal.")
bullet("Global Player (bottom bar): Cover art, judul & artis, tombol Prev/Play/Pause/Next/Stop, progress bar dengan seek, volume slider, dan loop mode toggle (none/one/all).")
bullet("Search Results: Top song match di bagian atas, diikuti daftar lagu dan artis yang cocok.")
bullet("Admin Panel: Tabel data dengan aksi CRUD, form upload, dan halaman analytics dengan statistik terformat.")
bullet("MusicAI Chatbot: Panel slide-in dari kanan dengan tampilan bubble chat, mendukung teks bebas dan menampilkan hasil tool calling (daftar lagu, lirik, konfirmasi aksi).")

heading2("6.4 API")
question_block("→ Dokumentasikan titik akhir API, parameter, dan format respons.")

tbl3 = doc.add_table(rows=1, cols=4)
tbl3.style = "Table Grid"
h3 = tbl3.rows[0].cells
for i, t in enumerate(["Endpoint", "Method", "Parameter", "Deskripsi"]):
    h3[i].text = t
    for run in h3[i].paragraphs[0].runs:
        run.font.bold = True
        run.font.size = Pt(9)

apis = [
    ("/api/songs", "GET", "ids=1,2,3", "Ambil metadata lagu by ID list → {id: {title,artist,cover_url,audio_url}}"),
    ("/api/search_songs", "GET", "q=keyword", "Search autocomplete → [{id,title,artist,cover_url}]"),
    ("/api/track/play", "POST", "song_id (JSON)", "Log event pemutaran lagu ke PlayHistory"),
    ("/api/track/complete", "POST", "song_id, completed, duration_played_ms (JSON)", "Log status selesai/skip pemutaran"),
    ("/api/track/search-click", "POST", "query, song_id, target_type (JSON)", "Log klik hasil pencarian ke SearchClickLog"),
    ("/api/track/home-click", "POST", "section, item_type, item_id, item_name (JSON)", "Log klik section di halaman home"),
    ("/api/bot/chat", "POST", "message, history, current_song_id (JSON)", "Kirim pesan ke MusicAI → {reply, action, songs, player_command, lyrics}"),
    ("/api/library/folders", "POST", "name (JSON)", "Buat folder baru"),
    ("/api/library/playlists", "POST", "name, folder_id (JSON)", "Buat playlist baru"),
    ("/api/library/playlists/<id>", "PUT/DELETE", "name (PUT) / - (DELETE)", "Update nama atau hapus playlist"),
    ("/api/library/folders/<id>", "PUT/DELETE", "name (PUT) / - (DELETE)", "Update nama atau hapus folder"),
]
for ep, method, params, desc in apis:
    r = tbl3.add_row().cells
    r[0].text = ep; r[1].text = method; r[2].text = params; r[3].text = desc
    for cell in r:
        for run in cell.paragraphs[0].runs:
            run.font.size = Pt(9)
doc.add_paragraph()

heading2("6.5 Infrastruktur")
question_block("→ Jelaskan lingkungan tempat aplikasi berjalan, termasuk server, database, dan sumber daya lain.")
bullet("Server: Aplikasi berjalan di atas Flask development server (python app.py), diakses via localhost:5000. Untuk produksi, disarankan menggunakan Gunicorn + Nginx.")
bullet("Database: SQLite (file app.db) di direktori root project. Tidak memerlukan server database terpisah.")
bullet("LLM Runtime: Ollama berjalan sebagai proses terpisah di localhost:11434, melayani model Qwen 3:8b. Memerlukan minimal 8GB RAM atau GPU dengan VRAM 6GB+.")
bullet("File Storage: Audio (static/audio/), cover (static/covers/), avatar (static/avatars/, static/artist_avatars/) disimpan di filesystem lokal server.")
bullet("Environment Variables: Dikonfigurasi via file .env — berisi GENIUS_API_KEY untuk fetch lirik dari Genius API.")
bullet("Platform: Dikembangkan dan diuji di Windows 11 dengan Python 3.12.")

divider()

# ════════════════════════════════════════════════════════════════════════════
# 7. DEPLOYMENT
# ════════════════════════════════════════════════════════════════════════════
heading1("7. Deployment")

heading2("7.1 Strategi Deployment")
question_block("→ Jelaskan bagaimana aplikasi di-deploy, kontainerisasi, orkestrasi, dan pemantauan.")
answer("Deployment saat ini menggunakan metode lokal (development mode):")
code_block(
    "# 1. Aktivasi virtual environment\n"
    ".\\venv\\Scripts\\activate\n\n"
    "# 2. Install dependencies\n"
    "pip install flask flask-sqlalchemy mutagen lyricsgenius python-dotenv openai\n\n"
    "# 3. Siapkan file .env dengan GENIUS_API_KEY\n\n"
    "# 4. Jalankan Ollama di terminal terpisah\n"
    "ollama serve\n\n"
    "# 5. Jalankan Flask\n"
    "python app.py\n"
    "# Akses: http://localhost:5000"
)
answer(
    "Untuk deployment produksi (rekomendasi ke depan): gunakan Docker container untuk Flask + "
    "Ollama, dengan Nginx sebagai reverse proxy dan Gunicorn sebagai WSGI server. Database "
    "dapat dimigrasikan ke PostgreSQL menggunakan Flask-Migrate (Alembic)."
)

heading2("7.2 Pengujian")
question_block("→ Jelaskan strategi pengujian dan jenis pengujian yang dilakukan.")
answer("Pengujian dilakukan secara manual (manual testing) karena keterbatasan waktu pengembangan:")
bullet("Pengujian Unit Fungsional: Setiap route diuji secara individual — login/signup, CRUD lagu, upload file, pencarian.")
bullet("Pengujian Integrasi: Alur end-to-end diuji — dari upload lagu admin, pencarian user, penambahan ke playlist, hingga pemutaran via player.")
bullet("Pengujian Struktur Data: Operasi Doubly Linked List (push, removeNode, navigasi next/prev) dan Stack (push dengan deduplikasi, toArray) diverifikasi via browser DevTools.")
bullet("Pengujian Chatbot: Skenario percakapan berbagai bahasa dan perintah diuji — play by genre, play by language, buat playlist, minta lirik, kontrol player.")
bullet("Pengujian Admin: CRUD lagu, upload cover, edit artis, dan halaman analytics diverifikasi.")
bullet("Library Health Check: Fitur khusus admin digunakan untuk memverifikasi kelengkapan data lagu di database.")

heading2("7.3 Pemantauan dan Pemeliharaan")
question_block("→ Jelaskan bagaimana kinerja aplikasi akan dipantau dan rencana pemeliharaan.")
bullet("Analytics Dashboard: Admin dapat memantau play count, search trends, bot usage, dan user activity melalui halaman /admin/analytics secara real-time dari database.")
bullet("Library Health Page: Halaman /admin/library-health menampilkan daftar lagu dengan data tidak lengkap untuk pemeliharaan rutin.")
bullet("Log Database: Tabel BotLog, SearchLog, PlayHistory, SearchClickLog, dan HomeClickLog menyimpan jejak aktivitas untuk audit dan analisis performa.")
bullet("Pemeliharaan Model: Bobot scoring rekomendasi dapat disesuaikan langsung di source code (app.py) tanpa migrasi database. Prompt chatbot dapat diperbarui di bot.py.")
bullet("Bug Fixing: Dilakukan langsung pada source code dengan restart Flask server (tanpa downtime panjang karena aplikasi lokal).")

divider()

# ════════════════════════════════════════════════════════════════════════════
# 8. EVALUASI
# ════════════════════════════════════════════════════════════════════════════
heading1("8. Evaluasi")

heading2("8.1 Dampak Bisnis / Akademis")
question_block("→ Jelaskan bagaimana aplikasi memberikan nilai dan ukur dampaknya pada metrik utama.")
answer("Dampak Akademis:")
bullet("Demonstrasi implementasi Doubly Linked List yang langsung terasa: tombol Next/Prev di player bekerja dengan traversal linked list, bukan array index.")
bullet("Stack terbukti berguna: Riwayat dengar otomatis terbentuk dan dapat diakses kembali, menunjukkan manfaat nyata struktur LIFO.")
bullet("Hash Map untuk rekomendasi: Algoritma menghasilkan rekomendasi yang relevan dengan kompleksitas O(n) tanpa framework ML eksternal.")
answer("Dampak Fungsional:")
bullet("Chatbot MusicAI mengurangi friction: Pengguna dapat memutar lagu genre tertentu hanya dengan mengetik 'putar lagu jazz santai', tanpa harus navigasi menu.")
bullet("Sistem playlist + folder memungkinkan organisasi koleksi musik yang terstruktur dan personal.")
bullet("Admin analytics memberikan visibilitas penuh terhadap pola konsumsi musik tanpa tools BI eksternal.")

heading2("8.2 Pelajaran yang Dipetik")
question_block("→ Rangkum keberhasilan dan kegagalan aplikasi. Apa yang bisa dilakukan secara berbeda?")
answer("Keberhasilan:")
bullet("Integrasi LLM lokal (Ollama) berhasil memberikan pengalaman chatbot yang responsif tanpa biaya API cloud.")
bullet("Arsitektur Doubly Linked List terbukti tepat untuk queue player — operasi insertions dan deletions di tengah queue berjalan efisien.")
bullet("Sistem tracking analytics yang komprehensif dibangun tanpa framework analytics eksternal.")
answer("Kegagalan / Hal yang Perlu Diperbaiki:")
bullet("Password disimpan sebagai plaintext — seharusnya menggunakan bcrypt atau werkzeug.security.generate_password_hash dari awal.")
bullet("Tidak ada sistem migrasi database (Alembic) — setiap perubahan schema memerlukan manipulasi manual.")
bullet("Ollama berjalan sebagai dependency eksternal tanpa health check otomatis — seharusnya ada fallback graceful jika Ollama tidak tersedia.")
bullet("N+1 query di fungsi rekomendasi — seharusnya menggunakan SQLAlchemy eager loading (joinedload) sejak awal.")

divider()

# ════════════════════════════════════════════════════════════════════════════
# 9. BATASAN DAN PEKERJAAN MASA DEPAN
# ════════════════════════════════════════════════════════════════════════════
heading1("9. Batasan dan Pekerjaan di Masa Depan")

heading2("9.1 Batasan")
question_block("→ Jelaskan batasan aplikasi saat ini.")
answer("Batasan Teknis:")
bullet("Password Plaintext: Keamanan autentikasi sangat lemah — tidak boleh digunakan di lingkungan produksi tanpa hashing.")
bullet("SQLite Single-Writer: Database SQLite tidak mendukung concurrent writes, sehingga tidak scalable untuk banyak pengguna simultan.")
bullet("Ollama Dependency: Fitur chatbot sepenuhnya bergantung pada Ollama yang berjalan lokal — tidak ada fallback jika service down.")
bullet("File Storage Lokal: Audio dan gambar disimpan langsung di server — tidak scalable dan tidak ada CDN caching.")
bullet("Tanpa Database Migration: Perubahan schema memerlukan intervensi manual, rentan terhadap data loss.")
answer("Batasan Fungsional:")
bullet("Rekomendasi hanya berbasis artis dan genre — tidak mempertimbangkan mood, tempo, atau collaborative filtering antar pengguna.")
bullet("Lirik Genius API memiliki rate limit — bulk fetch bisa gagal di tengah jalan untuk library besar.")
bullet("Pencarian hanya full-text sederhana (ILIKE) — tidak ada fuzzy search atau ranking relevansi.")
bullet("Tidak ada fitur sosial (berbagi playlist, following artis/pengguna lain).")

heading2("9.2 Pekerjaan di Masa Depan")
question_block("→ Sarankan perbaikan atau ekstensi untuk aplikasi.")
bullet("Keamanan: Implementasikan password hashing (bcrypt), rate limiting login, dan CSRF protection.")
bullet("Database: Migrasikan ke PostgreSQL dengan Flask-Migrate (Alembic) untuk schema versioning yang proper.")
bullet("Skalabilitas: Gunakan object storage (MinIO atau S3-compatible) untuk file audio dan gambar.")
bullet("Rekomendasi Lanjutan: Tambahkan collaborative filtering (user-based atau item-based) dan pertimbangkan fitur audio seperti tempo/BPM.")
bullet("Deployment: Kontainerisasi dengan Docker Compose (Flask + Ollama + PostgreSQL + Nginx) untuk kemudahan deployment.")
bullet("Testing Otomatis: Tulis unit test dengan pytest untuk business logic dan integration test untuk API endpoints.")
bullet("Responsif: Optimalkan UI untuk mobile browser dengan CSS media queries dan touch events pada player.")
bullet("Offline Support: Tambahkan Service Worker untuk caching aset statis dan playback offline.")

divider()

# ════════════════════════════════════════════════════════════════════════════
# 10. REFERENSI
# ════════════════════════════════════════════════════════════════════════════
heading1("10. Referensi")
question_block("→ Cantumkan semua sumber yang dirujuk dalam dokumen.")
bullet("Flask Documentation. (2024). Flask Web Framework. https://flask.palletsprojects.com/")
bullet("SQLAlchemy Documentation. (2024). SQLAlchemy ORM. https://docs.sqlalchemy.org/")
bullet("Mutagen Documentation. (2024). Audio Metadata Library. https://mutagen.readthedocs.io/")
bullet("Ollama. (2024). Run LLMs Locally. https://ollama.com/")
bullet("Qwen Team, Alibaba Cloud. (2024). Qwen 3 Technical Report.")
bullet("LyricsGenius. (2024). Python Client for the Genius.com API. https://lyricsgenius.readthedocs.io/")
bullet("OpenAI. (2024). Function Calling Documentation. https://platform.openai.com/docs/guides/function-calling")
bullet("Cormen, T. H., et al. (2009). Introduction to Algorithms (3rd ed.). MIT Press. [Referensi Doubly Linked List & Hash Map]")
bullet("Goodrich, M. T., & Tamassia, R. (2014). Data Structures and Algorithms in Python. Wiley. [Referensi Stack]")

divider()

# ════════════════════════════════════════════════════════════════════════════
# 11. LAMPIRAN
# ════════════════════════════════════════════════════════════════════════════
heading1("11. Lampiran")
question_block("→ Sertakan materi tambahan yang relevan.")

heading2("Lampiran A — Skema Database Lengkap")
code_block(
    "User          (id, email*, display_name, password, role, avatar_url, created_at, last_login, last_device)\n"
    "Song          (id, title, artist, album, genre, year, duration_ms, cover_url, audio_url, lyrics, play_count, created_at)\n"
    "Playlist      (id, name, user_id→User, folder_id→Folder, cover_url)\n"
    "Folder        (id, name, user_id→User)\n"
    "playlist_song (playlist_id→Playlist, song_id→Song, added_at)  ← junction M:N\n"
    "ArtistProfile (id, name*, avatar_url, bio)\n"
    "PlayHistory   (id, user_id→User, song_id→Song, played_at, completed, duration_played_ms, replayed)\n"
    "SearchLog     (id, user_id→User, query, searched_at)\n"
    "SearchClickLog(id, user_id→User, query, song_id→Song, target_type, target_name, clicked_at)\n"
    "HomeClickLog  (id, user_id→User, section, item_type, item_id→Song, item_name, clicked_at)\n"
    "BotLog        (id, user_id→User, user_message, tools_called, replied_at)\n"
    "PlaylistLog   (id, user_id→User, playlist_id→Playlist, song_id→Song, action, acted_at)\n"
    "UserSession   (id, user_id→User, logged_in_at, logged_out_at)\n"
    "* = UNIQUE constraint"
)

heading2("Lampiran B — Daftar Tools MusicAI Chatbot")
tbl4 = doc.add_table(rows=1, cols=3)
tbl4.style = "Table Grid"
h4 = tbl4.rows[0].cells
for i, t in enumerate(["Nama Tool", "Parameter Utama", "Fungsi"]):
    h4[i].text = t
    for run in h4[i].paragraphs[0].runs:
        run.font.bold = True
        run.font.size = Pt(9)
tools = [
    ("play_songs", "action, genre, artist, title, shuffle, limit", "Cari & putar/antrekan lagu berdasarkan filter"),
    ("get_recommendations", "play_immediately, limit", "Rekomendasi personal dari riwayat playlist"),
    ("manage_playlist", "action, playlist_name, genre, artist, language, limit", "Buat/isi playlist secara otomatis"),
    ("get_library_info", "-", "Info library: total lagu, genre, artis, playlist user"),
    ("control_player", "command (pause/resume/next/prev/stop)", "Kontrol player yang sedang berjalan"),
    ("search_by_language", "action, language, shuffle, limit", "Cari lagu berdasarkan bahasa/negara asal"),
    ("get_lyrics", "title, artist, song_id (semua opsional)", "Tampilkan lirik lagu yang diminta atau yang sedang diputar"),
]
for name, params, func in tools:
    r = tbl4.add_row().cells
    r[0].text = name; r[1].text = params; r[2].text = func
    for cell in r:
        for run in cell.paragraphs[0].runs:
            run.font.size = Pt(9)
doc.add_paragraph()

heading2("Lampiran C — Struktur Direktori Lengkap")
code_block(
    "tubes_strukdat/\n"
    "├── app.py                    # Flask app utama (~3500 baris)\n"
    "├── bot.py                    # MusicAI chatbot logic\n"
    "├── fetch_lyrics_bulk.py      # Script satu kali untuk bulk fetch lirik\n"
    "├── .env                      # API keys (jangan di-commit)\n"
    "├── app.db                    # SQLite database\n"
    "├── templates/                # 22 Jinja2 HTML templates\n"
    "│   ├── base_shell.html       # Base layout\n"
    "│   ├── home.html\n"
    "│   ├── login.html / signup.html\n"
    "│   ├── search_results.html / song_detail.html\n"
    "│   ├── playlist.html / folder.html / song_library.html\n"
    "│   ├── artist_profile.html / profile.html / setting.html\n"
    "│   ├── genre.html / album.html\n"
    "│   └── admin_*.html          # 6 halaman panel admin\n"
    "└── static/\n"
    "    ├── js/global_player.js   # Player + DLL + Stack implementation\n"
    "    ├── css/style.css\n"
    "    ├── audio/                # File audio yang diupload\n"
    "    ├── covers/               # Cover art lagu\n"
    "    ├── avatars/              # Avatar pengguna\n"
    "    └── artist_avatars/       # Avatar artis"
)

# ─── Save ───────────────────────────────────────────────────────────────────
output_path = r"c:\Users\Abraham\Documents\SMT3\tubes_strukdat\Dokumentasi_MyMusic.docx"
doc.save(output_path)
print(f"Saved: {output_path}")
