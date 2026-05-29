from flask import Flask, render_template, request, redirect, url_for, session, jsonify, send_from_directory, send_file, abort
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import or_
from sqlalchemy import func
from sqlalchemy.sql import func
from werkzeug.utils import secure_filename
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime, timezone, date, timedelta
import os
import io
import zipfile
import random
from mutagen import File as MutagenFile
from collections import defaultdict
import urllib.parse
from flask import request
from dotenv import load_dotenv
load_dotenv()

try:
    import bot as _bot_module
    _bot_available = True
except ImportError:
    _bot_available = False


#Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
#Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
#Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
import os

app = Flask(__name__)
app.secret_key = "#smirk449$"  

# ================== DATABASE CONFIG ==================
BASE_DIR = os.path.abspath(os.path.dirname(__file__))
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///" + os.path.join(BASE_DIR, "app.db")
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
AUDIO_FOLDER = os.path.join(BASE_DIR, "audio")
os.makedirs(AUDIO_FOLDER, exist_ok=True)
app.config["AUDIO_UPLOAD_FOLDER"] = AUDIO_FOLDER

ALLOWED_AUDIO_EXTENSIONS = {"mp3", "wav", "ogg", "m4a"}

COVER_FOLDER = os.path.join(BASE_DIR, "covers")
os.makedirs(COVER_FOLDER, exist_ok=True)
app.config["COVER_UPLOAD_FOLDER"] = COVER_FOLDER

ALLOWED_IMAGE_EXTENSIONS = {"jpg", "jpeg", "png", "gif"}


db = SQLAlchemy(app)

# ================== MODELS ==================

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(120), unique=True, nullable=False)
    display_name = db.Column(db.String(80), nullable=False)
    password = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), default="user")
    avatar_url = db.Column(db.String(255), nullable=True)
    bio = db.Column(db.Text, nullable=True)
    birthday = db.Column(db.Date, nullable=True)
    gender = db.Column(db.String(30), nullable=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    last_login = db.Column(db.DateTime, nullable=True)
    last_device = db.Column(db.String(120), nullable=True)
    sidebar_pinned_order  = db.Column(db.Text, nullable=True)
    sidebar_library_order = db.Column(db.Text, nullable=True)
    playlists = db.relationship("Playlist", backref="owner", lazy=True)
    folders = db.relationship("Folder", backref="owner", lazy=True)



class Folder(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    pinned_at = db.Column(db.DateTime, nullable=True, default=None)
    playlists = db.relationship("Playlist", backref="folder", lazy=True)



playlist_song = db.Table(
    "playlist_song",
    db.Column("playlist_id", db.Integer, db.ForeignKey("playlist.id"), primary_key=True),
    db.Column("song_id", db.Integer, db.ForeignKey("song.id"), primary_key=True),
    db.Column("added_at", db.DateTime, default=datetime.utcnow)
)


class Playlist(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)

    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    folder_id = db.Column(db.Integer, db.ForeignKey("folder.id"), nullable=True)

    cover_url = db.Column(db.String(500))
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    pinned_at = db.Column(db.DateTime, nullable=True, default=None)

    # many-to-many ke Song
    songs = db.relationship(
        "Song",
        secondary=playlist_song,
        back_populates="playlists",
        lazy="dynamic"   # atau True biasa
    )


class Song(db.Model):
    __table_args__ = {"sqlite_autoincrement": True}
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    artist = db.Column(db.String(120), nullable=False)
    album = db.Column(db.String(120))
    genre = db.Column(db.String(50))
    year = db.Column(db.Integer)
    duration_ms = db.Column(db.Integer)

    cover_url = db.Column(db.String(500))
    audio_url = db.Column(db.String(500))
    description = db.Column(db.Text)
    lyrics = db.Column(db.Text, nullable=True)
    play_count = db.Column(db.Integer, default=0)
    like_count = db.Column(db.Integer, default=0)

    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    # daftar playlist yang berisi lagu ini
    playlists = db.relationship(
        "Playlist",
        secondary=playlist_song,
        back_populates="songs"
    )

class ArtistProfile(db.Model):
    __tablename__ = "artist_profiles"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(255), unique=True, nullable=False)
    avatar_url = db.Column(db.Text, nullable=True)
    bio = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))


class UserFollowedArtist(db.Model):
    __tablename__ = "user_followed_artist"
    user_id     = db.Column(db.Integer, db.ForeignKey("user.id"), primary_key=True)
    artist_name = db.Column(db.String(255), primary_key=True)
    followed_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    pinned_at   = db.Column(db.DateTime, nullable=True, default=None)


class UserSavedAlbum(db.Model):
    __tablename__ = "user_saved_album"
    user_id   = db.Column(db.Integer, db.ForeignKey("user.id"), primary_key=True)
    artist    = db.Column(db.String(255), primary_key=True)
    album     = db.Column(db.String(255), primary_key=True)
    saved_at  = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    pinned_at = db.Column(db.DateTime, nullable=True, default=None)


class PlayHistory(db.Model):
    __tablename__ = "play_history"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    song_id = db.Column(db.Integer, db.ForeignKey("song.id"), nullable=False)
    played_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    completed = db.Column(db.Boolean, nullable=True)
    duration_played_ms = db.Column(db.Integer, nullable=True)
    replayed = db.Column(db.Boolean, default=False)
    source = db.Column(db.String(30), nullable=True)  # 'home'|'search'|'playlist'|'album'|'artist'|'genre'|'liked'|'bot'|'song'


class PageView(db.Model):
    __tablename__ = "page_view"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    path = db.Column(db.String(255), nullable=False)
    viewed_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))


class SearchLog(db.Model):
    __tablename__ = "search_log"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    query = db.Column(db.String(255), nullable=False)
    searched_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    result_count = db.Column(db.Integer, nullable=True)


class BotLog(db.Model):
    __tablename__ = "bot_log"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    user_message = db.Column(db.Text, nullable=False)
    tools_called = db.Column(db.String(500), nullable=True)  # comma-separated tool names
    replied_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))


class PlaylistLog(db.Model):
    __tablename__ = "playlist_log"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    playlist_id = db.Column(db.Integer, db.ForeignKey("playlist.id"), nullable=False)
    song_id = db.Column(db.Integer, db.ForeignKey("song.id"), nullable=False)
    action = db.Column(db.String(10), nullable=False)          # 'add' | 'remove'
    acted_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    source = db.Column(db.String(30), nullable=True)           # 'context_menu'|'song_detail'|'search'|'bot'|'recommendation'|'unknown'


class SearchClickLog(db.Model):
    __tablename__ = "search_click_log"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    query = db.Column(db.String(255), nullable=False)
    song_id = db.Column(db.Integer, db.ForeignKey("song.id"), nullable=True)
    target_type = db.Column(db.String(10), nullable=True)   # 'song' | 'artist'
    target_name = db.Column(db.String(255), nullable=True)  # judul lagu atau nama artist
    clicked_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))


class UserSession(db.Model):
    __tablename__ = "user_session"

    id          = db.Column(db.Integer, primary_key=True)
    user_id     = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    logged_in_at  = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    logged_out_at = db.Column(db.DateTime, nullable=True)


class HomeClickLog(db.Model):
    __tablename__ = "home_click_log"

    id          = db.Column(db.Integer, primary_key=True)
    user_id     = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    section     = db.Column(db.String(50), nullable=False)   # 'Albums' | 'New Releases' | 'Random Songs' | 'Your Playlist' | 'Genres'
    item_type   = db.Column(db.String(20), nullable=False)   # 'song' | 'album' | 'genre' | 'playlist'
    item_id     = db.Column(db.Integer, db.ForeignKey("song.id"), nullable=True)
    item_name   = db.Column(db.String(255), nullable=True)
    clicked_at  = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))


class UserSongLike(db.Model):
    __tablename__ = "user_song_like"
    user_id  = db.Column(db.Integer, db.ForeignKey("user.id"), primary_key=True)
    song_id  = db.Column(db.Integer, db.ForeignKey("song.id"), primary_key=True)
    liked_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))


class SongLikeLog(db.Model):
    __tablename__ = "song_like_log"
    id       = db.Column(db.Integer, primary_key=True)
    user_id  = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    song_id  = db.Column(db.Integer, db.ForeignKey("song.id"), nullable=False)
    action   = db.Column(db.String(10), nullable=False)  # 'like' | 'unlike'
    acted_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))


class PinnedSong(db.Model):
    __tablename__ = "pinned_song"
    user_id       = db.Column(db.Integer, db.ForeignKey("user.id"), primary_key=True)
    song_id       = db.Column(db.Integer, db.ForeignKey("song.id"), primary_key=True)
    pinned_at     = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    top_pinned_at = db.Column(db.DateTime, nullable=True)


class QueueLog(db.Model):
    __tablename__ = "queue_log"
    id        = db.Column(db.Integer, primary_key=True)
    user_id   = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    song_id   = db.Column(db.Integer, db.ForeignKey("song.id"), nullable=False)
    action    = db.Column(db.String(10), nullable=False)  # 'add' | 'remove'
    queued_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))


class ListeningHistory(db.Model):
    __tablename__ = "listening_history"
    id                = db.Column(db.Integer, primary_key=True)
    user_id           = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    song_id           = db.Column(db.Integer, db.ForeignKey("song.id"), nullable=False)
    first_listened_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    last_listened_at  = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    play_count        = db.Column(db.Integer, default=1)
    is_hidden         = db.Column(db.Boolean, default=False)


class DownloadLog(db.Model):
    __tablename__ = "download_log"
    id            = db.Column(db.Integer, primary_key=True)
    user_id       = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    song_id       = db.Column(db.Integer, db.ForeignKey("song.id"), nullable=True)   # null for playlist/album
    download_type = db.Column(db.String(10), nullable=False)   # 'song'|'playlist'|'album'
    item_id       = db.Column(db.Integer, nullable=True)       # song_id, playlist_id, or None
    downloaded_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))


class ArtistFollowLog(db.Model):
    __tablename__ = "artist_follow_log"
    id          = db.Column(db.Integer, primary_key=True)
    user_id     = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    artist_name = db.Column(db.String(255), nullable=False)
    action      = db.Column(db.String(10), nullable=False)     # 'follow'|'unfollow'
    acted_at    = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))


# ================== HELPER FUNCTIONS ==================

def get_current_user():
    email = session.get("user_email")
    if not email:
        return None
    return User.query.filter_by(email=email).first()


def get_root_playlists(user_id):
    """Return playlists at library root: folder_id IS NULL or points to a deleted folder. Pinned first."""
    valid_folder_ids = db.session.query(Folder.id).filter_by(user_id=user_id)
    playlists = Playlist.query.filter(
        Playlist.user_id == user_id,
        or_(
            Playlist.folder_id.is_(None),
            Playlist.folder_id.notin_(valid_folder_ids)
        )
    ).all()
    playlists.sort(key=lambda p: p.pinned_at is None)
    return playlists


def get_library_items(user_id):
    """Return unified sidebar list: pinned items first (newest pin first), then unpinned playlists, then unpinned folders."""
    valid_folder_ids = db.session.query(Folder.id).filter_by(user_id=user_id)
    root_playlists = Playlist.query.filter(
        Playlist.user_id == user_id,
        or_(
            Playlist.folder_id.is_(None),
            Playlist.folder_id.notin_(valid_folder_ids)
        )
    ).all()
    folders = Folder.query.filter_by(user_id=user_id).all()
    pinned_albums = UserSavedAlbum.query.filter(
        UserSavedAlbum.user_id == user_id,
        UserSavedAlbum.pinned_at.isnot(None)
    ).all()
    pinned_artists = UserFollowedArtist.query.filter(
        UserFollowedArtist.user_id == user_id,
        UserFollowedArtist.pinned_at.isnot(None)
    ).all()

    items = [{'type': 'playlist', 'obj': pl} for pl in root_playlists]
    items += [{'type': 'folder', 'obj': folder} for folder in folders]

    for alb in pinned_albums:
        first_song = Song.query.filter_by(artist=alb.artist, album=alb.album).first()
        items.append({
            'type': 'album',
            'obj': alb,
            'cover_url': first_song.cover_url if first_song else None,
        })

    for art in pinned_artists:
        profile = ArtistProfile.query.filter_by(name=art.artist_name).first()
        avatar_url = None
        if profile and profile.avatar_url:
            av = profile.avatar_url
            avatar_url = av if (av.startswith('http') or av.startswith('data:') or av.startswith('/')) else url_for('static', filename=av)
        items.append({
            'type': 'artist',
            'obj': art,
            'avatar_url': avatar_url,
        })

    top_pinned_songs = (
        db.session.query(Song, PinnedSong)
        .join(PinnedSong, Song.id == PinnedSong.song_id)
        .filter(PinnedSong.user_id == user_id, PinnedSong.top_pinned_at.isnot(None))
        .order_by(PinnedSong.top_pinned_at.asc())
        .all()
    )
    for song, pin in top_pinned_songs:
        items.append({
            'type': 'song',
            'obj': song,
            'pin': pin,
            'cover_url': song.cover_url or None,
        })

    _PINNED_TYPE_RANK = {'artist': 0, 'playlist': 1, 'folder': 1, 'album': 2, 'song': 3}

    def _key(item):
        t = item['type']
        if t == 'song':
            pa = item['pin'].top_pinned_at
            return (_PINNED_TYPE_RANK[t], -(pa.timestamp() if pa else 0))
        pa = item['obj'].pinned_at
        if pa:
            return (_PINNED_TYPE_RANK.get(t, 4), -pa.timestamp())
        return (10, 0) if t == 'playlist' else (11, 0)

    items.sort(key=_key)
    return items


@app.context_processor
def _inject_sidebar():
    user = get_current_user()
    if user:
        return {
            'library_items': get_library_items(user.id),
            'sidebar_pinned_order':  user.sidebar_pinned_order  or '[]',
            'sidebar_library_order': user.sidebar_library_order or '[]',
        }
    return {'library_items': [], 'sidebar_pinned_order': '[]', 'sidebar_library_order': '[]'}


def parse_device(ua_string: str) -> str:
    ua = ua_string.lower()
    if "iphone" in ua or "ipad" in ua:
        os_part = "iOS"
    elif "android" in ua:
        os_part = "Android"
    elif "windows" in ua:
        os_part = "Windows"
    elif "macintosh" in ua or "mac os" in ua:
        os_part = "macOS"
    elif "linux" in ua:
        os_part = "Linux"
    else:
        os_part = "Unknown OS"

    if "edg/" in ua or "edge/" in ua:
        browser = "Edge"
    elif "chrome/" in ua and "chromium" not in ua:
        browser = "Chrome"
    elif "firefox/" in ua:
        browser = "Firefox"
    elif "safari/" in ua and "chrome" not in ua:
        browser = "Safari"
    elif "opr/" in ua or "opera" in ua:
        browser = "Opera"
    else:
        browser = "Unknown Browser"

    return f"{browser} / {os_part}"


def get_or_create_artist_profile(artist_name: str) -> ArtistProfile:
    artist_name = (artist_name or "").strip()
    if not artist_name:
        return None

    profile = ArtistProfile.query.filter_by(name=artist_name).first()
    if profile:
        return profile

    profile = ArtistProfile(name=artist_name)
    db.session.add(profile)
    db.session.commit()
    return profile


@app.route("/artist/<artist_name>", methods=["GET", "POST"])
def artist_profile_page(artist_name):
    user = get_current_user()
    if not user:
        session.clear()
        return redirect(url_for("login"))

    # decode dari URL
    artist_name = urllib.parse.unquote(artist_name)

    profile = get_or_create_artist_profile(artist_name)
    if not profile:
        return redirect(url_for("home_page"))

    if request.method == "POST":
        # ganti nama artist (optional)
        new_name = (request.form.get("display_name") or "").strip()
        if new_name:
            profile.name = new_name

        # upload avatar baru
        avatar = request.files.get("avatar")
        if avatar and avatar.filename:
            filename = secure_filename(avatar.filename)
            save_dir = os.path.join(app.static_folder, "artist_avatars")
            os.makedirs(save_dir, exist_ok=True)
            save_path = os.path.join(save_dir, filename)
            avatar.save(save_path)

            profile.avatar_url = f"artist_avatars/{filename}"

        db.session.commit()
        # redirect ke nama baru kalau diubah
        return redirect(url_for("artist_profile_page", artist_name=profile.name))

    # Semua lagu milik artist ini
    songs = Song.query.filter(Song.artist == profile.name).all()
    songs_by_plays = sorted(songs, key=lambda s: s.play_count or 0, reverse=True)

    is_following = bool(UserFollowedArtist.query.filter_by(
        user_id=user.id, artist_name=profile.name
    ).first())

    follower_count = UserFollowedArtist.query.filter_by(artist_name=profile.name).count()

    thirty_days_ago = datetime.now(timezone.utc) - timedelta(days=30)
    monthly_listeners = db.session.query(func.count(func.distinct(PlayHistory.user_id)))\
        .join(Song, Song.id == PlayHistory.song_id)\
        .filter(Song.artist == profile.name)\
        .filter(PlayHistory.played_at >= thirty_days_ago)\
        .scalar() or 0

    total_duration_ms = sum(s.duration_ms or 0 for s in songs)

    albums_dict = {}
    for s in songs:
        if s.album:
            if s.album not in albums_dict:
                albums_dict[s.album] = {'name': s.album, 'cover_url': s.cover_url, 'song_count': 0}
            albums_dict[s.album]['song_count'] += 1

    albums = list(albums_dict.values())
    genres = sorted({s.genre for s in songs if s.genre})

    return render_template(
        "artist_profile.html",
        current_user=user,
        artist=profile,
        songs=songs,
        songs_by_plays=songs_by_plays,
        is_following=is_following,
        follower_count=follower_count,
        monthly_listeners=monthly_listeners,
        total_duration_ms=total_duration_ms,
        albums=albums,
        genres=genres,
    )


@app.route("/api/artist/<path:artist_name>/summary")
def artist_summary_api(artist_name):
    user = get_current_user()
    if not user:
        return jsonify({"error": "unauthorized"}), 401

    artist_name = urllib.parse.unquote(artist_name)
    profile = ArtistProfile.query.filter_by(name=artist_name).first()
    songs = Song.query.filter(Song.artist == artist_name).all()
    songs_by_plays = sorted(songs, key=lambda s: s.play_count or 0, reverse=True)

    is_following = bool(UserFollowedArtist.query.filter_by(
        user_id=user.id, artist_name=artist_name
    ).first())
    follower_count = UserFollowedArtist.query.filter_by(artist_name=artist_name).count()

    thirty_days_ago = datetime.now(timezone.utc) - timedelta(days=30)
    monthly_listeners = db.session.query(
        func.count(func.distinct(PlayHistory.user_id))
    ).join(Song, Song.id == PlayHistory.song_id)\
     .filter(Song.artist == artist_name)\
     .filter(PlayHistory.played_at >= thirty_days_ago)\
     .scalar() or 0

    # avatar url — handle external vs static
    avatar_src = None
    if profile and profile.avatar_url:
        is_ext = profile.avatar_url.startswith('http') or profile.avatar_url.startswith('data:')
        avatar_src = profile.avatar_url if is_ext else url_for('static', filename=profile.avatar_url)

    # top 3 songs
    top_songs = []
    for s in songs_by_plays[:3]:
        if s.cover_url:
            is_ext = s.cover_url.startswith('http') or s.cover_url.startswith('data:')
            cover = s.cover_url if is_ext else url_for('serve_cover', filename=s.cover_url)
        else:
            cover = url_for('serve_cover', filename='default_cover.png')
        top_songs.append({
            'id': s.id,
            'title': s.title,
            'cover_url': cover,
            'play_count': s.play_count or 0,
        })

    genres = [s.genre for s in songs if s.genre]
    genre = max(set(genres), key=genres.count) if genres else None

    return jsonify({
        'name': artist_name,
        'avatar_url': avatar_src,
        'bio': profile.bio if profile else None,
        'follower_count': follower_count,
        'monthly_listeners': monthly_listeners,
        'is_following': is_following,
        'genre': genre,
        'song_count': len(songs),
        'top_songs': top_songs,
    })


@app.route("/api/artists/followed", methods=["GET"])
def api_artists_followed():
    user = get_current_user()
    if not user:
        return jsonify({"ok": False, "error": "Not logged in"}), 401
    follows = (UserFollowedArtist.query
               .filter_by(user_id=user.id)
               .filter(UserFollowedArtist.pinned_at.is_(None))
               .order_by(UserFollowedArtist.followed_at.desc())
               .all())
    result = []
    for f in follows:
        profile = ArtistProfile.query.filter_by(name=f.artist_name).first()
        result.append({
            "name": f.artist_name,
            "avatar_url": profile.avatar_url if profile else None,
            "pinned_at": f.pinned_at.isoformat() if f.pinned_at else None,
        })
    return jsonify({"ok": True, "artists": result})


@app.route("/api/artists/<path:artist_name>/follow", methods=["POST", "DELETE"])
def api_artist_follow(artist_name):
    user = get_current_user()
    if not user:
        return jsonify({"ok": False, "error": "Not logged in"}), 401
    artist_name = urllib.parse.unquote(artist_name)
    if request.method == "POST":
        get_or_create_artist_profile(artist_name)
        if not UserFollowedArtist.query.filter_by(user_id=user.id, artist_name=artist_name).first():
            db.session.add(UserFollowedArtist(user_id=user.id, artist_name=artist_name))
        db.session.add(ArtistFollowLog(user_id=user.id, artist_name=artist_name, action="follow"))
        db.session.commit()
        return jsonify({"ok": True, "following": True})
    else:
        UserFollowedArtist.query.filter_by(user_id=user.id, artist_name=artist_name).delete()
        db.session.add(ArtistFollowLog(user_id=user.id, artist_name=artist_name, action="unfollow"))
        db.session.commit()
        return jsonify({"ok": True, "following": False})



def _serialize_song(song):
    return {
        "id": song.id,
        "title": song.title,
        "artist": song.artist,
        "cover_url": song.cover_url or "/covers/default_cover.png",
        "audio_url": song.audio_url,
    }

@app.get("/api/songs")
def api_songs():
    ids_raw = request.args.get("ids", "")
    ids = [int(x) for x in ids_raw.split(",") if x.strip().isdigit()]
    if not ids:
        return jsonify({})

    songs = Song.query.filter(Song.id.in_(ids)).all()

    def pack(s):
        return {
            "id": s.id,
            "title": s.title,
            "artist": s.artist,
            "album": s.album or "",
            "cover_url": s.cover_url or "/covers/default_cover.png",
            "audio_url": s.audio_url,
        }

    return jsonify({s.id: pack(s) for s in songs})


@app.get("/api/queue/recommendations")
def api_queue_recommendations():
    user = get_current_user()
    if not user:
        return jsonify({"error": "not logged in"}), 401

    playlist_id = request.args.get("playlist_id", type=int)
    limit = min(request.args.get("limit", 40, type=int), 80)
    exclude_raw = request.args.get("exclude", "")
    exclude_ids = {int(x) for x in exclude_raw.split(",") if x.strip().isdigit()}

    if playlist_id:
        playlist = Playlist.query.filter_by(id=playlist_id, user_id=user.id).first()
        candidates = get_recommended_songs_for_playlist(playlist, limit=limit + len(exclude_ids) + 10)
    else:
        candidates = get_recommended_songs_for_user(user, limit=limit + len(exclude_ids) + 10)

    songs = [s for s in candidates if s.id not in exclude_ids][:limit]

    return jsonify({
        "songs": [
            {
                "id": s.id,
                "title": s.title,
                "artist": s.artist or "",
                "album": s.album or "",
                "cover_url": s.cover_url or "/covers/default_cover.png",
                "audio_url": s.audio_url,
            }
            for s in songs
        ]
    })


# struktur data hashmap

def get_recommended_songs_for_user(user, limit: int = 20):


    # 1. Kumpulkan semua lagu di playlist user
    user_playlists = Playlist.query.filter_by(user_id=user.id).all()
    user_song_ids = set()

    for pl in user_playlists:
        # pl.songs adalah relationship lazy="dynamic", bisa langsung di-iterate
        for song in pl.songs:
            user_song_ids.add(song.id)

    # Kalau user belum punya lagu di playlist → fallback lagu terbaru global
    if not user_song_ids:
        return (
            Song.query
            .order_by(Song.id.desc())
            .limit(limit)
            .all()
        )

    # 2. Bangun hash map preferensi artist & genre
    artist_pref = defaultdict(int)  # hash map: artist -> count
    genre_pref = defaultdict(int)   # hash map: genre -> count

    user_songs = Song.query.filter(Song.id.in_(user_song_ids)).all()
    for s in user_songs:
        artist_key = (s.artist or "").strip().lower()
        genre_key = (s.genre or "").strip().lower()

        if artist_key:
            artist_pref[artist_key] += 1
        if genre_key:
            genre_pref[genre_key] += 1

    # 3. Kandidat: semua lagu yang belum ada di playlist user
    all_songs = Song.query.all()
    candidates = [s for s in all_songs if s.id not in user_song_ids]

    scored = []
    for s in candidates:
        artist_key = (s.artist or "").strip().lower()
        genre_key = (s.genre or "").strip().lower()

        # skor pakai hash map
        score = 0
        score += artist_pref.get(artist_key, 0) * 3   # artist lebih berat
        score += genre_pref.get(genre_key, 0) * 2     # genre sedikit lebih ringan

        # skip lagu yang sama sekali nggak nyambung
        if score <= 0:
            continue

        scored.append((score, s))

    # Kalau ternyata nggak ada kandidat yang punya skor > 0 → fallback global lagi
    if not scored:
        return (
            Song.query
            .order_by(Song.id.desc())
            .limit(limit)
            .all()
        )

    # 4. Urutkan berdasarkan skor (desc), tie-break pakai created_at/id
    scored.sort(
        key=lambda item: (
            item[0],                                   # skor
            item[1].created_at or datetime.min,       # lebih baru sedikit diutamakan
            item[1].id                                # tie-break terakhir
        ),
        reverse=True,
    )

    # Ambil top-N
    top_songs = [s for _, s in scored[:limit]]
    return top_songs


def get_recommended_songs_for_playlist(playlist, limit: int = 20):
    """
    Rekomendasi berbasis konten untuk 1 playlist.
    - Preferensi diambil dari lagu-lagu di playlist ini.
    - Fitur: artist + genre.
    - Hasil: lagu-lagu yang BELUM ada di playlist ini.
    """
    if not playlist:
        return []

    # 1. ID semua lagu yang SUDAH ada di playlist ini
    playlist_song_ids = {s.id for s in playlist.songs}

    # Kalau playlist kosong → fallback: lagu terbaru global
    if not playlist_song_ids:
        return (
            Song.query
            .order_by(Song.id.desc())
            .limit(limit)
            .all()
        )

    # 2. Hitung preferensi artist & genre
    artist_pref = defaultdict(int)
    genre_pref = defaultdict(int)

    for s in playlist.songs:
        artist_key = (s.artist or "").strip().lower()
        genre_key  = (s.genre  or "").strip().lower()

        if artist_key:
            artist_pref[artist_key] += 1
        if genre_key:
            genre_pref[genre_key] += 1

    # 3. Kandidat = SEMUA lagu, kecuali yang sudah ada di playlist
    all_songs = Song.query.all()
    candidates = [s for s in all_songs if s.id not in playlist_song_ids]

    scored = []
    for s in candidates:
        artist_key = (s.artist or "").strip().lower()
        genre_key  = (s.genre  or "").strip().lower()

        score = 0
        score += artist_pref.get(artist_key, 0) * 3   # kecocokan artist
        score += genre_pref.get(genre_key, 0) * 2     # kecocokan genre

        # Kalau sama sekali nggak nyambung, skip
        if score <= 0:
            continue

        scored.append((score, s))

    # 4. Kalau nggak ada hasil setelah diskor → benar-benar tidak ada rekomendasi
    if not scored:
        return []   # <-- penting: balikin list kosong

    # 5. Urutkan berdasarkan skor (lalu created_at, lalu id)
    scored.sort(
        key=lambda item: (
            item[0],
            item[1].created_at or datetime.min,
            item[1].id
        ),
        reverse=True,
    )

    return [s for _, s in scored[:limit]]



def allowed_image_file(filename: str) -> bool:
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_IMAGE_EXTENSIONS


def allowed_audio_file(filename: str) -> bool:
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_AUDIO_EXTENSIONS

@app.route("/covers/<path:filename>")
def serve_cover(filename):
    return send_from_directory(app.config["COVER_UPLOAD_FOLDER"], filename)


def create_default_admin():
    """Bikin admin default kalau belum ada. Credentials dibaca dari .env."""
    admin_email    = os.environ.get("ADMIN_EMAIL", "admin@example.com")
    admin_password = os.environ.get("ADMIN_PASSWORD", "admin123")
    admin = User.query.filter_by(role="admin").first()
    if not admin:
        admin = User(
            email=admin_email,
            display_name="Admin",
            password=generate_password_hash(admin_password),
            role="admin",
        )
        db.session.add(admin)
        db.session.commit()


def create_default_library():
    """Bikin contoh folder & playlist untuk admin, biar sidebar nggak kosong."""
    admin = User.query.filter_by(email="admin@example.com").first()
    if not admin:
        return

    # kalau admin belum punya playlist sama sekali, bikin contoh
    has_playlist = Playlist.query.filter_by(user_id=admin.id).first()
    if has_playlist:
        return

    folder = Folder(name="New Folder", user_id=admin.id)
    db.session.add(folder)
    db.session.commit()

    p1 = Playlist(name="My Playlist #5", user_id=admin.id, folder_id=folder.id)
    p2 = Playlist(name="Chill Vibes", user_id=admin.id, folder_id=None)

    db.session.add_all([p1, p2])
    db.session.commit()



@app.route("/playlist/<int:playlist_id>/add-song/<int:song_id>", methods=["POST"])
def add_song_to_playlist(playlist_id, song_id):
    user = get_current_user()
    if not user:
        if request.headers.get("X-Requested-With") == "XMLHttpRequest":
            return jsonify({"success": False, "error": "AUTH_REQUIRED"}), 401
        return redirect(url_for("login"))

    playlist = Playlist.query.filter_by(id=playlist_id, user_id=user.id).first_or_404()
    song = Song.query.get_or_404(song_id)

    # --- CEK DUPLIKAT YANG BENAR UNTUK lazy="dynamic" ---
    if hasattr(playlist.songs, "filter_by"):
        existing = playlist.songs.filter_by(id=song.id).first()
    else:
        existing = song if song in playlist.songs else None

    added = False
    if existing is None:
        playlist.songs.append(song)
        _req_json = request.get_json(silent=True) or {}
        _source = _req_json.get("source", "unknown")
        db.session.add(PlaylistLog(user_id=user.id, playlist_id=playlist.id, song_id=song.id, action="add", source=_source))
        db.session.commit()
        added = True   # hanya True kalau benar-benar baru

    # kalau dipanggil via AJAX
    if request.headers.get("X-Requested-With") == "XMLHttpRequest":
        duration_label = None
        if song.duration_ms:
            total_sec = song.duration_ms // 1000
            mins = total_sec // 60
            secs = total_sec % 60
            duration_label = f"{mins}:{secs:02d}"

        return jsonify({
            "success": True,
            "added": added,
            "playlist_id": playlist.id,
            "song": {
                "id": song.id,
                "title": song.title,
                "artist": song.artist or "Unknown artist",
                "album": song.album,
                "duration_ms": song.duration_ms,
                "duration_label": duration_label,
                "cover_url": song.cover_url or url_for(
                    "serve_cover", filename="default_cover.png"
                ),
                "audio_url": song.audio_url,
            },
        })

    # fallback kalau bukan AJAX
    next_url = request.form.get("next", url_for("playlist_page_by_id", playlist_id=playlist.id))
    if next_url:
        return redirect(next_url)
    return redirect(url_for("song_page", song_id=song.id))



# ================== LYRICS HELPERS ==================

GENIUS_API_KEY = os.environ.get("GENIUS_API_KEY", "")


def extract_lyrics_id3(file_path: str) -> str | None:
    """Baca lirik yang di-embed di tag ID3 (USLT) pakai mutagen."""
    try:
        audio = MutagenFile(file_path)
        if audio is None:
            return None
        for key in audio.keys():
            if key.startswith("USLT"):
                return str(audio[key]).strip() or None
    except Exception:
        pass
    return None


def fetch_lyrics_genius(title: str, artist: str) -> str | None:
    """Ambil lirik dari Genius API. Return None kalau tidak ketemu atau API key kosong."""
    print(f"[Genius] API key set: {bool(GENIUS_API_KEY)}, title='{title}', artist='{artist}'")
    if not GENIUS_API_KEY or not title:
        print("[Genius] Skip: API key kosong atau title kosong")
        return None
    try:
        import lyricsgenius
        import re as _re
        clean_title = _re.sub(r'^[^-]+-\s*', '', title).strip() or title
        print(f"[Genius] Searching: title='{clean_title}', artist='{artist}'")
        genius = lyricsgenius.Genius(
            GENIUS_API_KEY,
            skip_non_songs=True,
            excluded_terms=["(Remix)", "(Live)"],
            timeout=10,
        )
        song = genius.search_song(clean_title, artist or "")
        if song and song.lyrics:
            print(f"[Genius] Found: '{song.title}' ({len(song.lyrics)} chars)")
            return song.lyrics.strip()
        print("[Genius] Not found or no lyrics")
    except Exception as e:
        print(f"[Genius] Exception: {e}")
    return None


def auto_fetch_lyrics(file_path: str, title: str, artist: str) -> str | None:
    """Coba ID3 dulu, fallback ke Genius."""
    lyrics = extract_lyrics_id3(file_path)
    if not lyrics:
        lyrics = fetch_lyrics_genius(title, artist)
    return lyrics


# ================== BOT AI ==================

def _serialize_song_for_bot(song):
    """Serialize Song model ke dict untuk dikirim ke frontend."""
    return {
        "id": song.id,
        "title": song.title,
        "artist": song.artist or "Unknown",
        "cover_url": song.cover_url or url_for("serve_cover", filename="default_cover.png"),
        "audio_url": song.audio_url,
    }


_LANG_SCRIPTS = {
    "japanese": {
        "ranges": [(0x3040, 0x309F), (0x30A0, 0x30FF), (0x4E00, 0x9FFF), (0xFF65, 0xFF9F)],
        "genres":  ["j-pop", "jpop", "j-rock", "jrock", "anime", "vocaloid", "city pop", "japanese"],
    },
    "korean": {
        "ranges": [(0xAC00, 0xD7AF), (0x1100, 0x11FF), (0x3130, 0x318F)],
        "genres":  ["k-pop", "kpop", "k-rock", "k-indie", "korean"],
    },
    "russian": {
        "ranges": [(0x0400, 0x04FF)],
        "genres":  ["russian", "rusia", "cyrillic"],
    },
    "arabic": {
        "ranges": [(0x0600, 0x06FF)],
        "genres":  ["arabic", "arab", "middle east"],
    },
    "chinese": {
        "ranges": [(0x4E00, 0x9FFF), (0x3400, 0x4DBF), (0xF900, 0xFAFF)],
        "genres":  ["c-pop", "cpop", "mandopop", "cantopop", "chinese", "mandarin"],
    },
    "thai": {
        "ranges": [(0x0E00, 0x0E7F)],
        "genres":  ["thai", "thailand"],
    },
    "hindi": {
        "ranges": [(0x0900, 0x097F)],
        "genres":  ["hindi", "bollywood", "indian"],
    },
    "greek": {
        "ranges": [(0x0370, 0x03FF)],
        "genres":  ["greek"],
    },
    "hebrew": {
        "ranges": [(0x0590, 0x05FF)],
        "genres":  ["hebrew", "israeli"],
    },
}


def _script_match(text: str, ranges: list) -> bool:
    if not text:
        return False
    for ch in text:
        cp = ord(ch)
        for start, end in ranges:
            if start <= cp <= end:
                return True
    return False


def execute_bot_tool(tool_name: str, tool_input: dict, user) -> dict:
    """Eksekusi tool yang dipanggil Bot. Mengembalikan dict hasil."""

    if tool_name == "play_songs":
        action     = tool_input.get("action", "play")
        genre      = (tool_input.get("genre") or "").strip()
        artist     = (tool_input.get("artist") or "").strip()
        title      = (tool_input.get("title") or "").strip()
        do_shuffle = tool_input.get("shuffle", True)
        limit      = min(int(tool_input.get("limit") or 8), 20)

        query = Song.query
        if genre:
            query = query.filter(Song.genre.ilike(f"%{genre}%"))
        if artist:
            query = query.filter(Song.artist.ilike(f"%{artist}%"))
        if title:
            query = query.filter(Song.title.ilike(f"%{title}%"))

        songs = query.limit(limit * 3 if do_shuffle else limit).all()

        if do_shuffle:
            random.shuffle(songs)
        songs = songs[:limit]

        if not songs:
            label = genre or artist or title or "kriteria tersebut"
            return {
                "description": f"Tidak ada lagu ditemukan dengan {label}. Coba genre/artis lain.",
                "songs": [],
                "action_type": action,
            }

        tag = genre or artist or title or "sesuai permintaan"
        return {
            "description": f"Ditemukan {len(songs)} lagu ({tag}). Siap {'diputar' if action == 'play' else 'dimasukkan ke antrian'}.",
            "songs": [_serialize_song_for_bot(s) for s in songs],
            "action_type": action,
        }

    if tool_name == "get_recommendations":
        play_now = tool_input.get("play_immediately", False)
        limit    = min(int(tool_input.get("limit") or 8), 20)
        songs    = get_recommended_songs_for_user(user, limit)

        if not songs:
            return {"description": "Belum ada data untuk rekomendasi. Coba tambahkan lagu ke playlist dulu.", "songs": []}

        action_type = "play" if play_now else "recommend"
        return {
            "description": f"Ditemukan {len(songs)} rekomendasi lagu untuk kamu.",
            "songs": [_serialize_song_for_bot(s) for s in songs],
            "action_type": action_type,
        }

    if tool_name == "get_user_taste":
        # Build preference hashmaps from playlists
        user_playlists = Playlist.query.filter_by(user_id=user.id).all()
        user_song_ids = set()
        for pl in user_playlists:
            for song in pl.songs:
                user_song_ids.add(song.id)

        artist_pref = defaultdict(int)
        genre_pref  = defaultdict(int)

        if user_song_ids:
            playlist_songs = Song.query.filter(Song.id.in_(user_song_ids)).all()
            for s in playlist_songs:
                if s.artist:
                    artist_pref[s.artist.strip()] += 1
                if s.genre:
                    genre_pref[s.genre.strip()] += 1

        # Weight by play count from listening history (skip hidden entries)
        history = (ListeningHistory.query
                   .filter_by(user_id=user.id, is_hidden=False)
                   .order_by(ListeningHistory.play_count.desc())
                   .limit(50).all())
        if history:
            h_song_ids = [h.song_id for h in history]
            h_songs    = {s.id: s for s in Song.query.filter(Song.id.in_(h_song_ids)).all()}
            for h in history:
                s = h_songs.get(h.song_id)
                if s:
                    if s.artist:
                        artist_pref[s.artist.strip()] += h.play_count
                    if s.genre:
                        genre_pref[s.genre.strip()] += h.play_count

        top_genres  = [g for g, _ in sorted(genre_pref.items(),  key=lambda x: x[1], reverse=True)[:5]]
        top_artists = [a for a, _ in sorted(artist_pref.items(), key=lambda x: x[1], reverse=True)[:5]]
        liked_count  = UserSongLike.query.filter_by(user_id=user.id).count()
        playlist_names = [pl.name for pl in user_playlists]

        if not user_song_ids and not history:
            desc = "User belum memiliki data preferensi (belum ada playlist atau riwayat dengar)."
        else:
            pl_preview = ", ".join(playlist_names[:3]) + ("…" if len(playlist_names) > 3 else "")
            desc = (
                f"Profil selera musik user — "
                f"Genre favorit: {', '.join(top_genres) or 'belum ada'}. "
                f"Artis favorit: {', '.join(top_artists) or 'belum ada'}. "
                f"Playlist ({len(user_playlists)}): {pl_preview or '-'}. "
                f"Lagu disukai: {liked_count}."
            )

        return {
            "description": desc,
            "taste_profile": {
                "top_genres":    top_genres,
                "top_artists":   top_artists,
                "playlist_names": playlist_names,
                "songs_in_playlists": len(user_song_ids),
                "liked_songs":   liked_count,
            },
        }

    if tool_name == "manage_playlist":
        action        = tool_input.get("action")
        playlist_name = (tool_input.get("playlist_name") or "").strip()
        genre         = (tool_input.get("genre") or "").strip()
        artist        = (tool_input.get("artist") or "").strip()
        language      = (tool_input.get("language") or "").strip().lower()
        limit         = min(int(tool_input.get("limit") or 10), 20)

        if not playlist_name:
            return {"description": "Nama playlist tidak boleh kosong."}

        def _get_songs_for_playlist(limit):
            """Ambil lagu berdasarkan filter genre/artist/language."""
            if language:
                lang_data = _LANG_SCRIPTS.get(language)
                if not lang_data:
                    return [], f"Bahasa '{language}' belum didukung."

                ranges = lang_data["ranges"]
                all_songs = Song.query.limit(2000).all()
                script_matched = [s for s in all_songs if _script_match(s.title, ranges) or _script_match(s.artist, ranges)]

                genre_matched = []
                for kw in lang_data["genres"]:
                    genre_matched += Song.query.filter(
                        or_(Song.genre.ilike(f"%{kw}%"), Song.title.ilike(f"%{kw}%"))
                    ).all()

                seen_ids = set()
                combined = []
                for s in script_matched + genre_matched:
                    if s.id not in seen_ids:
                        seen_ids.add(s.id)
                        combined.append(s)

                if genre:
                    combined = [s for s in combined if s.genre and genre.lower() in s.genre.lower()]
                if artist:
                    combined = [s for s in combined if s.artist and artist.lower() in s.artist.lower()]

                random.shuffle(combined)
                return combined[:limit], None

            # fallback: filter genre/artist saja
            q = Song.query
            if genre:
                q = q.filter(Song.genre.ilike(f"%{genre}%"))
            if artist:
                q = q.filter(Song.artist.ilike(f"%{artist}%"))
            return q.limit(limit).all(), None

        if action == "create":
            playlist = Playlist(name=playlist_name, user_id=user.id)
            db.session.add(playlist)
            db.session.commit()

            songs_added = 0
            if genre or artist or language:
                songs, err = _get_songs_for_playlist(limit)
                if err:
                    return {"description": err, "playlist_info": {"id": playlist.id, "name": playlist.name, "songs_added": 0}}
                for s in songs:
                    playlist.songs.append(s)
                    db.session.add(PlaylistLog(user_id=user.id, playlist_id=playlist.id, song_id=s.id, action="add", source="bot"))
                    songs_added += 1
                db.session.commit()

            tag = language or genre or artist or ""
            tag_str = f" ({tag})" if tag else ""
            return {
                "description": f"Playlist '{playlist_name}' berhasil dibuat dengan {songs_added} lagu{tag_str}.",
                "playlist_info": {"id": playlist.id, "name": playlist.name, "songs_added": songs_added},
            }

        if action == "add_songs":
            playlist = Playlist.query.filter(
                Playlist.user_id == user.id,
                Playlist.name.ilike(f"%{playlist_name}%")
            ).first()

            if not playlist:
                return {"description": f"Playlist '{playlist_name}' tidak ditemukan di library kamu."}

            songs, err = _get_songs_for_playlist(limit * 3)
            if err:
                return {"description": err}

            songs_added = 0
            for s in songs[:limit * 3]:
                if songs_added >= limit:
                    break
                existing = None
                if hasattr(playlist.songs, "filter_by"):
                    existing = playlist.songs.filter_by(id=s.id).first()
                else:
                    existing = s if s in playlist.songs else None
                if existing is None:
                    playlist.songs.append(s)
                    db.session.add(PlaylistLog(user_id=user.id, playlist_id=playlist.id, song_id=s.id, action="add", source="bot"))
                    songs_added += 1
            db.session.commit()

            tag = language or genre or artist or ""
            tag_str = f" ({tag})" if tag else ""
            return {
                "description": f"Berhasil menambahkan {songs_added} lagu{tag_str} ke playlist '{playlist.name}'.",
                "playlist_info": {"id": playlist.id, "name": playlist.name, "songs_added": songs_added},
            }

        return {"description": "Aksi playlist tidak dikenali."}

    if tool_name == "get_library_info":
        total_songs = Song.query.count()

        genre_rows = (
            db.session.query(Song.genre, func.count(Song.id))
            .filter(Song.genre.isnot(None), Song.genre != "")
            .group_by(Song.genre)
            .order_by(func.count(Song.id).desc())
            .all()
        )
        genre_list = [{"name": g, "count": c} for g, c in genre_rows]

        artist_rows = (
            db.session.query(Song.artist, func.count(Song.id))
            .filter(Song.artist.isnot(None))
            .group_by(Song.artist)
            .order_by(func.count(Song.id).desc())
            .limit(10)
            .all()
        )
        artist_list = [{"name": a, "count": c} for a, c in artist_rows]

        playlists = Playlist.query.filter_by(user_id=user.id).all()

        genre_summary = ", ".join(g["name"] for g in genre_list[:8]) or "belum ada"
        return {
            "description": (
                f"Library: {total_songs} lagu, {len(genre_list)} genre, {len(artist_list)} artis. "
                f"Genre tersedia: {genre_summary}."
            ),
            "library_info": {
                "total_songs": total_songs,
                "genres": genre_list,
                "top_artists": artist_list,
                "playlists": [{"id": p.id, "name": p.name} for p in playlists],
            },
        }

    if tool_name == "control_player":
        command = tool_input.get("command", "")
        labels  = {"pause": "Pause", "resume": "Resume", "next": "Lagu berikutnya", "prev": "Lagu sebelumnya", "stop": "Stop"}
        return {
            "description": f"{labels.get(command, command)} berhasil.",
            "player_command": command,
        }

    if tool_name == "search_by_language":
        language   = (tool_input.get("language") or "").strip().lower()
        action     = tool_input.get("action", "play")
        limit      = min(int(tool_input.get("limit") or 8), 20)
        do_shuffle = tool_input.get("shuffle", True)

        lang_data = _LANG_SCRIPTS.get(language)
        if not lang_data:
            return {
                "description": f"Bahasa '{language}' belum didukung. Bahasa yang tersedia: {', '.join(_LANG_SCRIPTS)}.",
                "songs": [],
            }

        ranges = lang_data["ranges"]
        all_songs = Song.query.limit(2000).all()
        script_matched = [s for s in all_songs if _script_match(s.title, ranges) or _script_match(s.artist, ranges)]

        genre_matched = []
        for kw in lang_data["genres"]:
            genre_matched += Song.query.filter(
                or_(Song.genre.ilike(f"%{kw}%"), Song.title.ilike(f"%{kw}%"))
            ).all()

        seen_ids = set()
        combined = []
        for s in script_matched + genre_matched:
            if s.id not in seen_ids:
                seen_ids.add(s.id)
                combined.append(s)

        if do_shuffle:
            random.shuffle(combined)
        songs = combined[:limit]

        if not songs:
            return {
                "description": (
                    f"Tidak ada lagu berbahasa {language} ditemukan di library. "
                    f"Coba upload lagu dengan judul/artis/genre berbahasa {language} "
                    f"(contoh genre: {', '.join(lang_data['genres'][:3])})."
                ),
                "songs": [],
                "action_type": action,
            }

        return {
            "description": f"Ditemukan {len(songs)} lagu {language}. Siap {'diputar' if action == 'play' else 'dimasukkan ke antrian'}.",
            "songs": [_serialize_song_for_bot(s) for s in songs],
            "action_type": action,
        }

    if tool_name == "get_lyrics":
        song_id = tool_input.get("song_id")
        title   = (tool_input.get("title") or "").strip()
        artist  = (tool_input.get("artist") or "").strip()
        print(f"[get_lyrics] song_id={song_id!r}, title={title!r}, artist={artist!r}")

        song = None
        if song_id:
            song = Song.query.get(song_id)
            print(f"[get_lyrics] found by id: {song}")
        elif title:
            q = Song.query.filter(Song.title.ilike(f"%{title}%"))
            if artist:
                q = q.filter(Song.artist.ilike(f"%{artist}%"))
            song = q.first()

        if not song:
            return {"description": f"Lagu '{title or song_id}' tidak ditemukan di library."}

        if not song.lyrics:
            return {"description": f"Lirik untuk '{song.title}' oleh {song.artist} belum tersedia."}

        return {
            "description": f"Lirik '{song.title}' oleh {song.artist}:\n\n{song.lyrics}",
            "lyrics": song.lyrics,
            "song_title": song.title,
            "song_artist": song.artist,
        }

    return {"description": f"Tool '{tool_name}' tidak dikenali."}


@app.route("/api/track/play", methods=["POST"])
def track_play():
    user = get_current_user()
    if not user:
        return jsonify({"ok": False}), 401
    data = request.get_json(silent=True) or {}
    song_id = data.get("song_id")
    if not song_id:
        return jsonify({"ok": False}), 400
    song = Song.query.get(song_id)
    if not song:
        return jsonify({"ok": False}), 404

    # cek replay: apakah lagu ini sudah diputar user dalam 30 menit terakhir
    from datetime import timedelta
    cutoff = datetime.now(timezone.utc) - timedelta(minutes=30)
    recent = PlayHistory.query.filter(
        PlayHistory.user_id == user.id,
        PlayHistory.song_id == song.id,
        PlayHistory.played_at >= cutoff,
    ).first()
    is_replay = recent is not None

    source = data.get("source") or None
    entry = PlayHistory(user_id=user.id, song_id=song.id, replayed=is_replay, source=source)
    db.session.add(entry)

    song.play_count = (song.play_count or 0) + 1

    # upsert ListeningHistory
    now = datetime.now(timezone.utc)
    lh = ListeningHistory.query.filter_by(user_id=user.id, song_id=song.id).first()
    if lh:
        lh.last_listened_at = now
        lh.play_count = (lh.play_count or 0) + 1
        lh.is_hidden = False
    else:
        db.session.add(ListeningHistory(user_id=user.id, song_id=song.id,
                                        first_listened_at=now, last_listened_at=now))

    db.session.commit()

    return jsonify({"ok": True, "history_id": entry.id})


@app.route("/api/track/search-click", methods=["POST"])
def track_search_click():
    user = get_current_user()
    if not user:
        return jsonify({"ok": False}), 401
    data = request.get_json(silent=True) or {}
    query       = (data.get("query") or "").strip()
    target_type = (data.get("target_type") or "song").strip()   # 'song' | 'artist'
    song_id     = data.get("song_id")
    target_name = (data.get("target_name") or "").strip() or None

    if not query:
        return jsonify({"ok": False}), 400

    if target_type == "song":
        if not song_id:
            return jsonify({"ok": False}), 400
        song = Song.query.get(song_id)
        if not song:
            return jsonify({"ok": False}), 404
        target_name = target_name or song.title
        db.session.add(SearchClickLog(
            user_id=user.id, query=query,
            song_id=song_id, target_type="song", target_name=target_name,
        ))
    elif target_type == "artist":
        db.session.add(SearchClickLog(
            user_id=user.id, query=query,
            song_id=None, target_type="artist", target_name=target_name,
        ))
    else:
        return jsonify({"ok": False}), 400

    db.session.commit()
    return jsonify({"ok": True})


@app.route("/api/track/home-click", methods=["POST"])
def track_home_click():
    user = get_current_user()
    if not user:
        return jsonify({"ok": False}), 401
    data      = request.get_json(silent=True) or {}
    section   = (data.get("section") or "").strip()
    item_type = (data.get("item_type") or "").strip()
    item_name = (data.get("item_name") or "").strip() or None
    item_id   = data.get("item_id")

    valid_sections  = {"Albums", "New Releases", "Random Songs", "Your Playlist", "Genres"}
    valid_types     = {"song", "album", "genre", "playlist"}
    if section not in valid_sections or item_type not in valid_types:
        return jsonify({"ok": False}), 400

    db.session.add(HomeClickLog(
        user_id=user.id, section=section, item_type=item_type,
        item_id=item_id, item_name=item_name,
    ))
    db.session.commit()
    return jsonify({"ok": True})


@app.route("/api/track/complete", methods=["POST"])
def track_complete():
    user = get_current_user()
    if not user:
        return jsonify({"ok": False}), 401
    data = request.get_json(silent=True) or {}
    history_id = data.get("history_id")
    if not history_id:
        return jsonify({"ok": False}), 400
    entry = PlayHistory.query.filter_by(id=history_id, user_id=user.id).first()
    if not entry:
        return jsonify({"ok": False}), 404
    entry.completed = data.get("completed")           # True / False
    entry.duration_played_ms = data.get("duration_played_ms")
    db.session.commit()
    return jsonify({"ok": True})


@app.route("/api/track/pageview", methods=["POST"])
def track_pageview():
    user = get_current_user()
    if not user:
        return jsonify({"ok": False}), 401
    data = request.get_json(silent=True) or {}
    path = (data.get("path") or "").strip()[:255]
    if not path:
        return jsonify({"ok": False}), 400
    db.session.add(PageView(user_id=user.id, path=path))
    db.session.commit()
    return jsonify({"ok": True})


@app.route("/api/track/queue", methods=["POST"])
def track_queue():
    user = get_current_user()
    if not user:
        return jsonify({"ok": False}), 401
    data = request.get_json(silent=True) or {}
    song_id = data.get("song_id")
    action  = data.get("action")  # 'add' | 'remove'
    if not song_id or action not in ("add", "remove"):
        return jsonify({"ok": False}), 400
    if not Song.query.get(song_id):
        return jsonify({"ok": False}), 404
    db.session.add(QueueLog(user_id=user.id, song_id=song_id, action=action))
    db.session.commit()
    return jsonify({"ok": True})


@app.route("/api/history", methods=["GET"])
def get_listening_history():
    user = get_current_user()
    if not user:
        return jsonify([]), 401
    rows = (ListeningHistory.query
            .filter_by(user_id=user.id, is_hidden=False)
            .order_by(ListeningHistory.last_listened_at.desc())
            .limit(50)
            .all())
    result = []
    for lh in rows:
        song = Song.query.get(lh.song_id)
        if not song:
            continue
        result.append({
            "id": song.id,
            "title": song.title,
            "artist": song.artist or "Unknown artist",
            "cover_url": song.cover_url or "",
            "audio_url": song.audio_url or "",
            "play_count": lh.play_count,
            "last_listened_at": lh.last_listened_at.isoformat() if lh.last_listened_at else None,
        })
    return jsonify(result)


@app.route("/api/history/<int:song_id>/remove", methods=["POST"])
def remove_history_entry(song_id):
    user = get_current_user()
    if not user:
        return jsonify({"ok": False}), 401
    lh = ListeningHistory.query.filter_by(user_id=user.id, song_id=song_id).first()
    if lh:
        lh.is_hidden = True
        db.session.commit()
    return jsonify({"ok": True})


@app.route("/api/history/clear", methods=["POST"])
def clear_listening_history():
    user = get_current_user()
    if not user:
        return jsonify({"ok": False}), 401
    (ListeningHistory.query
     .filter_by(user_id=user.id, is_hidden=False)
     .update({"is_hidden": True}))
    db.session.commit()
    return jsonify({"ok": True})


@app.route("/api/songs/unlike-all", methods=["POST"])
def unlike_all_songs():
    user = get_current_user()
    if not user:
        return jsonify({"ok": False}), 401
    likes = UserSongLike.query.filter_by(user_id=user.id).all()
    for like in likes:
        song = Song.query.get(like.song_id)
        if song and song.like_count > 0:
            song.like_count -= 1
    UserSongLike.query.filter_by(user_id=user.id).delete()
    db.session.commit()
    return jsonify({"ok": True})


@app.route("/api/user/delete-account", methods=["POST"])
def delete_account():
    user = get_current_user()
    if not user:
        return jsonify({"ok": False, "error": "Not logged in"}), 401

    data     = request.get_json() or {}
    password = data.get("password", "")

    if not check_password_hash(user.password, password):
        return jsonify({"ok": False, "error": "Incorrect password"}), 403

    if user.role == "admin":
        if User.query.filter_by(role="admin").count() <= 1:
            return jsonify({"ok": False, "error": "Cannot delete the last admin account"}), 400

    # 1. Decrement like counts and remove likes
    likes = UserSongLike.query.filter_by(user_id=user.id).all()
    for like in likes:
        song = Song.query.get(like.song_id)
        if song and song.like_count > 0:
            song.like_count -= 1
    UserSongLike.query.filter_by(user_id=user.id).delete()

    # 2. Remove playlist-song associations for all user playlists
    playlist_ids = [p.id for p in Playlist.query.filter_by(user_id=user.id).all()]
    if playlist_ids:
        db.session.execute(
            playlist_song.delete().where(playlist_song.c.playlist_id.in_(playlist_ids))
        )

    # 3. Delete playlists and folders
    Playlist.query.filter_by(user_id=user.id).delete()
    Folder.query.filter_by(user_id=user.id).delete()

    # 4. Delete the user (logs are kept — SQLite does not enforce FK by default)
    db.session.delete(user)
    db.session.commit()

    session.clear()
    return jsonify({"ok": True})


@app.route("/api/bot/chat", methods=["POST"])
def bot_chat():
    user = get_current_user()
    if not user:
        return jsonify({"error": "Login diperlukan."}), 401

    if not _bot_available:
        return jsonify({
            "error": "Package 'openai' belum terinstall. Jalankan: pip install openai"
        }), 503

    data             = request.get_json() or {}
    user_message     = (data.get("message") or "").strip()
    text_history     = data.get("history") or []
    current_song_id  = data.get("current_song_id")

    if not user_message:
        return jsonify({"error": "Pesan tidak boleh kosong."}), 400

    if len(text_history) > 20:
        text_history = text_history[-20:]

    def tool_executor(tool_name, tool_input):
        if tool_name == "get_lyrics" and not tool_input.get("song_id") and not tool_input.get("title"):
            print(f"[bot/chat] injecting current_song_id={current_song_id!r} into get_lyrics")
            if current_song_id:
                tool_input["song_id"] = current_song_id
        return execute_bot_tool(tool_name, tool_input, user)

    _translation_keywords = ["translate", "terjemah", "arti", "artinya", "meaning", "maksud"]
    _is_translation = any(kw in user_message.lower() for kw in _translation_keywords)

    _tools_called = []

    def tool_executor_logged(tool_name, tool_input):
        _tools_called.append(tool_name)
        return tool_executor(tool_name, tool_input)

    try:
        result = _bot_module.chat(user_message, text_history, tool_executor_logged)
        if _is_translation:
            result["lyrics"] = None
            result["song_title"] = None
            result["song_artist"] = None

        db.session.add(BotLog(
            user_id=user.id,
            user_message=user_message,
            tools_called=",".join(_tools_called) if _tools_called else None,
        ))
        db.session.commit()

        return jsonify(result)
    except ValueError as e:
        return jsonify({"error": str(e)}), 503
    except Exception as e:
        app.logger.error(f"Bot error: {e}")
        return jsonify({"error": "Terjadi kesalahan internal. Coba lagi."}), 500


# ================== ROUTES ==================

@app.route("/")
def index():
    # kalau sudah login, langsung ke /home
    if "user_email" in session:
        return redirect(url_for("home_page"))
    # kalau mau landing page khusus, bisa ganti ke render_template("index.html")
    return redirect(url_for("login"))

@app.route("/audio/<path:filename>")
def serve_audio(filename):
    return send_from_directory(app.config["AUDIO_UPLOAD_FOLDER"], filename)

# ---------- SIGNUP ----------
@app.route("/signup", methods=["GET", "POST"])
def signup():
    error = None

    if request.method == "POST":
        email = (request.form.get("email") or "").strip().lower()
        password = request.form.get("password") or ""
        display_name = (request.form.get("display_name") or "").strip()

        # validasi basic
        if not email or not password:
            error = "Email dan password wajib diisi."
            return render_template("signup.html", error=error)

        # cek email sudah ada apa belum
        existing = User.query.filter_by(email=email).first()
        if existing:
            error = "Email sudah terdaftar."
            return render_template("signup.html", error=error)

        if not display_name:
            display_name = email.split("@")[0]

        # parse date of birth from signup form (day/month-name/year)
        _month_map = {
            "January": 1, "February": 2, "March": 3, "April": 4,
            "May": 5, "June": 6, "July": 7, "August": 8,
            "September": 9, "October": 10, "November": 11, "December": 12,
        }
        birthday = None
        try:
            day   = int(request.form.get("day") or 0)
            month = _month_map.get(request.form.get("month", ""), 0)
            year  = int(request.form.get("year") or 0)
            if day and month and year:
                birthday = date(year, month, day)
        except (ValueError, TypeError):
            pass

        gender_raw = (request.form.get("gender") or "").strip()
        gender = gender_raw if gender_raw in ("Man", "Woman", "Prefer not to say") else None

        # simpan ke database
        user = User(
            email=email,
            display_name=display_name,
            password=generate_password_hash(password),
            role="user",
            birthday=birthday,
            gender=gender,
        )
        db.session.add(user)
        db.session.flush()  # get user.id before commit
        user.last_login = datetime.now(timezone.utc)
        user.last_device = parse_device(request.user_agent.string or "")
        db.session.add(UserSession(user_id=user.id))
        db.session.commit()

        # auto-login lalu ke /home
        session["user_email"] = user.email
        return redirect(url_for("home_page"))

    # GET pertama kali
    return render_template("signup.html", error=error)


@app.route("/search")
def search_results_page():
    user = get_current_user()
    if not user:
        session.clear()
        return redirect(url_for("login"))

    q = (request.args.get("q") or "").strip()
    if not q:
        return redirect(url_for("home_page"))

    # SONG RESULTS
    song_results = (
        Song.query
        .filter(
            or_(
                Song.title.ilike(f"%{q}%"),
                Song.artist.ilike(f"%{q}%"),
                Song.album.ilike(f"%{q}%"),
            )
        )
        .order_by(Song.title.asc())
        .all()
    )


    # ==== ARTIST RESULTS ====
    artist_rows = (
        db.session.query(Song.artist)
        .filter(Song.artist.ilike(f"%{q}%"))
        .distinct()
        .all()
    )

    artist_names = [row[0] for row in artist_rows if row[0]]

# ambil profil artist yang sudah pernah dibuat
    profiles = ArtistProfile.query.filter(ArtistProfile.name.in_(artist_names)).all()
    profile_by_name = {p.name: p for p in profiles}

    artist_results = []
    for name in artist_names:
        if not name:
            continue

        profile = profile_by_name.get(name)

    # fallback cover: ambil satu lagu apapun dari artist ini yang punya cover
        cover_song = (
            Song.query
            .filter_by(artist=name)
            .filter(Song.cover_url.isnot(None))
            .first()
        )

        avatar_url = None
        if profile and profile.avatar_url:
            if (
                profile.avatar_url.startswith("http://")
                or profile.avatar_url.startswith("https://")
                or profile.avatar_url.startswith("data:")
            ):
                avatar_url = profile.avatar_url
            else:
                avatar_url = url_for("static", filename=profile.avatar_url)
        elif cover_song and cover_song.cover_url:
            avatar_url = cover_song.cover_url

        artist_results.append({
            "name": name,
            "avatar_url": avatar_url,
        })

    result_count = len(song_results) + len(artist_results)
    db.session.add(SearchLog(user_id=user.id, query=q, result_count=result_count))
    db.session.commit()

    # playlist_results nanti bisa kamu isi, sementara kosong juga boleh
    playlist_results = []

    top_song = song_results[0] if song_results else None
    featured_playlists = []

    root_playlists = get_root_playlists(user.id)
    folders = Folder.query.filter_by(user_id=user.id).all()

    return render_template(
        "search_results.html",
        current_user=user,
        root_playlists=root_playlists,
        folders=folders,
        query=q,
        top_song=top_song,
        song_results=song_results,
        artist_results=artist_results,
        playlist_results=playlist_results,
        featured_playlists=featured_playlists,
    )


# ---------- LOGIN ----------
@app.route("/login", methods=["GET", "POST"])
def login():
    error = None

    if request.method == "POST":
        login_id = (request.form.get("login_id") or "").strip().lower()
        password = request.form.get("password") or ""

        if not login_id or not password:
            error = "Email/username dan password wajib diisi."
            return render_template("login.html", error=error)

        user = User.query.filter(
            or_(
                User.email == login_id,
                db.func.lower(User.display_name) == login_id,
            )
        ).first()

        if not user or not check_password_hash(user.password, password):
            error = "Email/username atau password salah."
            return render_template("login.html", error=error)

        user.last_login = datetime.now(timezone.utc)
        user.last_device = parse_device(request.user_agent.string or "")
        db.session.add(UserSession(user_id=user.id))
        db.session.commit()
        session["user_email"] = user.email
        if user.role == "admin":
            return redirect(url_for("admin_page"))
        return redirect(url_for("home_page"))

    return render_template("login.html", error=error)


# ---------- ADMIN ----------
@app.route("/admin")
def admin_page():
    user = get_current_user()
    if not user:
        session.clear()
        return redirect(url_for("login"))

    # cuma admin yg boleh
    if user.role != "admin":
        return redirect(url_for("home_page"))

    # ====== STATISTIK GLOBAL BERDASARKAN TABEL SONG ======
    total_songs = Song.query.count()

    # total artist unik
    total_artists = (
        db.session.query(func.count(func.distinct(Song.artist)))
        .scalar()
        or 0
    )

    # total album unik (yang tidak NULL / kosong)
    total_albums = (
        db.session.query(func.count(func.distinct(Song.album)))
        .scalar()
        or 0
    )

    # beberapa lagu terakhir yang baru ditambahkan
    recent_songs = (
        Song.query
        .order_by(Song.created_at.desc())
        .limit(5)
        .all()
    )

    from datetime import timedelta, date as _date
    # KPIs
    total_plays      = PlayHistory.query.count()
    completed_plays  = PlayHistory.query.filter_by(completed=True).count()
    skipped_plays    = PlayHistory.query.filter_by(completed=False).count()
    total_users      = User.query.count()
    cutoff_7d        = datetime.now(timezone.utc) - timedelta(days=7)
    active_users_7d  = User.query.filter(User.last_login >= cutoff_7d).count()
    total_searches   = db.session.query(SearchLog).count()
    total_bot_chats  = BotLog.query.count()
    avg_dur_ms       = db.session.query(func.avg(PlayHistory.duration_played_ms))\
                         .filter(PlayHistory.duration_played_ms.isnot(None)).scalar() or 0
    avg_dur_min      = round(avg_dur_ms / 60000, 1)

    # Registrations last 7 days
    reg_days = []
    for i in range(6, -1, -1):
        d       = _date.today() - timedelta(days=i)
        d_start = datetime(d.year, d.month, d.day)
        d_end   = datetime(d.year, d.month, d.day, 23, 59, 59)
        count   = User.query.filter(User.created_at >= d_start, User.created_at <= d_end).count()
        reg_days.append({"label": d.strftime("%d/%m"), "count": count})

    return render_template(
        "admin_home.html",
        current_user=user,
        total_songs=total_songs,
        total_artists=total_artists,
        total_albums=total_albums,
        recent_songs=recent_songs,
        total_plays=total_plays,
        completed_plays=completed_plays,
        skipped_plays=skipped_plays,
        total_users=total_users,
        active_users_7d=active_users_7d,
        total_searches=total_searches,
        total_bot_chats=total_bot_chats,
        avg_dur_min=avg_dur_min,
        reg_days=reg_days,
    )


@app.route("/admin/songs")
def admin_view_all_song():
    user = get_current_user()
    if not user:
        session.clear()
        return redirect(url_for("login"))
    if user.role != "admin":
        return redirect(url_for("home_page"))

    songs = Song.query.order_by(Song.id.asc()).all()

    top_songs = (
        db.session.query(Song, func.count(PlayHistory.id).label("plays"))
        .join(PlayHistory, PlayHistory.song_id == Song.id)
        .group_by(Song.id)
        .order_by(func.count(PlayHistory.id).desc())
        .limit(10).all()
    )
    top_playlist_songs = (
        db.session.query(Song, func.count(playlist_song.c.playlist_id).label("added"))
        .join(playlist_song, playlist_song.c.song_id == Song.id)
        .group_by(Song.id)
        .order_by(func.count(playlist_song.c.playlist_id).desc())
        .limit(10).all()
    )

    return render_template(
        "admin_view_all_song.html",
        current_user=user,
        songs=songs,
        top_songs=top_songs,
        top_playlist_songs=top_playlist_songs,
    )


@app.route("/admin/add-song", methods=["GET", "POST"])
def admin_add_song():
    user = get_current_user()
    if not user:
        session.clear()
        return redirect(url_for("login"))

    if user.role != "admin":
        return redirect(url_for("home_page"))

    if request.method == "POST":
        # ============ BACA FIELD DARI FORM ============
        title = (request.form.get("title") or "").strip()
        artist = (request.form.get("artist") or "").strip()
        album  = (request.form.get("album") or "").strip()
        genre  = (request.form.get("genre") or "").strip()
        year_raw = (request.form.get("year") or "").strip()
        description = (request.form.get("description") or "").strip()
        lyrics_form  = (request.form.get("lyrics") or "").strip()

        errors = []
        _auto_lyrics = None

        if not title:
            errors.append("Title is required.")
        if not artist:
            errors.append("Artist is required.")

        year = None
        if year_raw:
            try:
                year = int(year_raw)
            except ValueError:
                errors.append("Year harus berupa angka.")

        # ====== HANDLE AUDIO FILE (dan durasi otomatis) ======
        audio_file = request.files.get("audio_file")
        audio_url = None
        duration_ms = None

        if audio_file and audio_file.filename:
            if allowed_audio_file(audio_file.filename):
                filename = secure_filename(audio_file.filename)
                name, ext = os.path.splitext(filename)
                unique = datetime.utcnow().strftime("%Y%m%d%H%M%S%f")
                filename = f"{name}_{unique}{ext}"

                audio_folder = app.config["AUDIO_UPLOAD_FOLDER"]
                os.makedirs(audio_folder, exist_ok=True)
                file_path = os.path.join(audio_folder, filename)
                audio_file.save(file_path)

                audio_url = url_for("serve_audio", filename=filename)

                # baca durasi otomatis (kalau pakai mutagen)
                try:
                    info = MutagenFile(file_path)
                    if info is not None and info.info is not None:
                        duration_ms = int(info.info.length * 1000)
                except Exception as e:
                    print("Gagal baca durasi:", e)

                # coba ID3 dulu
                _auto_lyrics = extract_lyrics_id3(file_path)


        # Genius fallback: kalau belum ada lirik dari ID3 (atau tidak ada audio), coba Genius
        if not _auto_lyrics and not lyrics_form:
            _auto_lyrics = fetch_lyrics_genius(title, artist)

        # ====== HANDLE COVER (URL atau file) ======
        cover_url_input = (request.form.get("cover_url") or "").strip()
        cover_file = request.files.get("cover_file")
        final_cover_url = None

        if cover_file and cover_file.filename:
            if allowed_image_file(cover_file.filename):
                filename = secure_filename(cover_file.filename)
                name, ext = os.path.splitext(filename)
                unique = datetime.utcnow().strftime("%Y%m%d%H%M%S%f")
                filename = f"{name}_{unique}{ext}"

                cover_folder = app.config["COVER_UPLOAD_FOLDER"]
                os.makedirs(cover_folder, exist_ok=True)
                cover_path = os.path.join(cover_folder, filename)
                cover_file.save(cover_path)

                final_cover_url = url_for("serve_cover", filename=filename)
            else:
                errors.append("Format gambar cover tidak didukung.")
        elif cover_url_input:
            final_cover_url = cover_url_input

        if errors:
            # hitung next_song_code lagi supaya field Song ID tetap isi
            next_index = db.session.query(func.max(Song.id)).scalar() or 0
            next_song_code = f"S{next_index + 1:03d}"
            return render_template(
                "admin_add_song.html",
                current_user=user,
                errors=errors,
                next_song_code=next_song_code,
            )

        # ====== SIMPAN KE DB (GLOBAL SONG, TANPA PLAYLIST) ======
        song = Song(
            title=title,
            artist=artist,
            album=album or None,
            genre=genre or None,
            year=year,
            duration_ms=duration_ms,
            cover_url=final_cover_url,
            audio_url=audio_url,
            description=description or None,
            lyrics=lyrics_form or _auto_lyrics or None,
        )
        db.session.add(song)
        db.session.commit()
        get_or_create_artist_profile(artist)

        return redirect(url_for("admin_view_all_song"))

    # ============ METHOD GET: hitung Song ID berikutnya ============
    next_index = db.session.query(func.max(Song.id)).scalar() or 0
    next_song_code = f"S{next_index + 1:03d}"

    return render_template(
        "admin_add_song.html",
        current_user=user,
        next_song_code=next_song_code,
    )


@app.route("/admin/edit-song/<int:song_id>", methods=["GET", "POST"])
def admin_edit_song(song_id):
    user = get_current_user()
    if not user:
        session.clear()
        return redirect(url_for("login"))

    if user.role != "admin":
        return redirect(url_for("home_page"))

    song = Song.query.get_or_404(song_id)

    errors = []

    if request.method == "POST":
        # field dasar
        title = (request.form.get("title") or "").strip()
        artist = (request.form.get("artist") or "").strip()
        album = (request.form.get("album") or "").strip()
        genre = (request.form.get("genre") or "").strip()
        year_raw = (request.form.get("year") or "").strip()
        duration_str = (request.form.get("duration") or "").strip()
        audio_url_raw = (request.form.get("audio_url") or "").strip()
        description = (request.form.get("description") or "").strip()
        cover_url = (request.form.get("cover_url") or "").strip()
        lyrics_edit = (request.form.get("lyrics") or "").strip()
        
        if not title:
            errors.append("Title is required.")
        if not artist:
            errors.append("Artist is required.")

        # year (opsional)
        year = None
        if year_raw:
            try:
                year = int(year_raw)
            except ValueError:
                errors.append("Year harus berupa angka.")

        # parsing durasi mm:ss -> duration_ms
        duration_ms = song.duration_ms
        if duration_str:
            try:
                parts = duration_str.split(":")
                if len(parts) == 2:
                    mins = int(parts[0].strip() or "0")
                    secs = int(parts[1].strip() or "0")
                elif len(parts) == 1:
                    mins = int(parts[0].strip() or "0")
                    secs = 0
                else:
                    raise ValueError("Format durasi tidak valid")

                if mins < 0 or secs < 0 or secs >= 60:
                    raise ValueError("Nilai durasi di luar range")

                total_seconds = mins * 60 + secs
                duration_ms = total_seconds * 1000
            except Exception:
                errors.append("Duration harus dalam format mm:ss, misalnya 3:45.")
        
            
        if errors:
            # render ulang dengan pesan error
            return render_template(
                "admin_edit_song.html",
                current_user=user,
                song=song,
                errors=errors,
            )

        # update field ke model
        song.title = title
        song.artist = artist
        song.album = album or None
        song.genre = genre or None
        song.year = year
        song.duration_ms = duration_ms

        # hanya update audio_url kalau field diisi
        if audio_url_raw:
            song.audio_url = audio_url_raw
        if cover_url:
            song.cover_url = cover_url
            
        song.description = description or None
        song.lyrics = lyrics_edit or None

        db.session.commit()
        get_or_create_artist_profile(artist)
        return redirect(url_for("admin_view_all_song"))

    # GET: tampilkan form dengan data existing
    return render_template(
        "admin_edit_song.html",
        current_user=user,
        song=song,
        errors=errors,
    )


@app.route("/admin/delete-song/<int:song_id>", methods=["POST"])
def admin_delete_song(song_id):
    """Hapus satu lagu dari library global."""
    user = get_current_user()
    if not user:
        session.clear()
        return redirect(url_for("login"))

    if user.role != "admin":
        return redirect(url_for("home_page"))

    song = Song.query.get_or_404(song_id)

    # lepas lagu dari semua playlist dulu supaya relasi many-to-many bersih
    for pl in list(song.playlists):
        pl.songs.remove(song)

    db.session.delete(song)
    db.session.commit()

    return redirect(url_for("admin_view_all_song"))



# ---------- ADMIN: ARTISTS ----------
@app.route("/admin/artists", methods=["GET"])
def admin_artists():
    user = get_current_user()
    if not user:
        session.clear()
        return redirect(url_for("login"))

    if user.role != "admin":
        return redirect(url_for("home_page"))

    q = (request.args.get("q") or "").strip()

    # Ambil semua nama artis unik dari tabel Song
    song_artists_q = db.session.query(func.distinct(Song.artist)).filter(Song.artist.isnot(None), Song.artist != "")
    if q:
        song_artists_q = song_artists_q.filter(Song.artist.ilike(f"%{q}%"))
    all_song_artist_names = {name for (name,) in song_artists_q.all() if name}

    # Auto-create ArtistProfile untuk artis yang belum punya profile
    existing_names = {p.name for p in ArtistProfile.query.filter(ArtistProfile.name.in_(all_song_artist_names)).all()}
    for name in all_song_artist_names - existing_names:
        db.session.add(ArtistProfile(name=name))
    if all_song_artist_names - existing_names:
        db.session.commit()

    # Query final dengan filter pencarian
    query = ArtistProfile.query
    if q:
        query = query.filter(ArtistProfile.name.ilike(f"%{q}%"))
    artists = query.order_by(ArtistProfile.name.asc()).all()

    # Stats
    total_artists = ArtistProfile.query.count()
    artists_with_avatar = ArtistProfile.query.filter(ArtistProfile.avatar_url.isnot(None), ArtistProfile.avatar_url != "").count()
    artists_with_bio = ArtistProfile.query.filter(ArtistProfile.bio.isnot(None), ArtistProfile.bio != "").count()

    # Song count per artist
    song_counts_raw = db.session.query(Song.artist, func.count(Song.id).label("cnt")) \
        .filter(Song.artist.isnot(None)).group_by(Song.artist).all()
    song_count_map = {name: cnt for name, cnt in song_counts_raw}

    # Top played artists
    top_played = db.session.query(Song.artist, func.count(PlayHistory.id).label("plays")) \
        .join(PlayHistory, PlayHistory.song_id == Song.id) \
        .filter(Song.artist.isnot(None)) \
        .group_by(Song.artist).order_by(func.count(PlayHistory.id).desc()).limit(5).all()

    return render_template(
        "admin_artist.html",
        artists=artists, q=q,
        current_user=user,
        total_artists=total_artists,
        artists_with_avatar=artists_with_avatar,
        artists_with_bio=artists_with_bio,
        song_count_map=song_count_map,
        top_played=top_played,
    )


@app.route("/admin/artists/edit/<path:name>", methods=["GET"])
def admin_edit_artist(name):
    user = get_current_user()
    if not user:
        session.clear()
        return redirect(url_for("login"))

    if user.role != "admin":
        return redirect(url_for("home_page"))

    name = (name or "").strip()
    if not name:
        return redirect(url_for("admin_artists"))

    # cari artist profile berdasarkan nama; buat jika belum ada
    artist = ArtistProfile.query.filter(func.lower(ArtistProfile.name) == name.lower()).first()
    if not artist:
        artist = ArtistProfile(name=name)
        db.session.add(artist)
        db.session.commit()

    return redirect(url_for("admin_edit_artist_by_id", artist_id=artist.id))


@app.route("/admin/artists/<int:artist_id>/edit", methods=["GET", "POST"])
def admin_edit_artist_by_id(artist_id):
    user = get_current_user()
    if not user:
        session.clear()
        return redirect(url_for("login"))

    if user.role != "admin":
        return redirect(url_for("home_page"))

    artist = ArtistProfile.query.get_or_404(artist_id)

    if request.method == "POST":
        name = (request.form.get("name") or "").strip()
        avatar_url = (request.form.get("avatar_url") or "").strip()
        bio = (request.form.get("bio") or "").strip()

        if not name:
            return render_template("edit_artist.html", artist=artist, error="Name is required.")

        # validasi unik
        exists = ArtistProfile.query.filter(
            func.lower(ArtistProfile.name) == name.lower(),
            ArtistProfile.id != artist.id
        ).first()
        if exists:
            return render_template("edit_artist.html", artist=artist, error="Artist name already exists.")

        if bio:
            import re as _re
            bio_sentences = [s for s in _re.split(r'[.!?]+(?:\s+|$)', bio.strip()) if s.strip()]
            if len(bio_sentences) > 10:
                return render_template("edit_artist.html", artist=artist, error="Bio maksimal 10 kalimat.")

        old_name = artist.name

        # update profile
        artist.name = name
        artist.avatar_url = avatar_url if avatar_url else None
        artist.bio = bio if bio else None

        # kalau nama berubah, update semua Song.artist yg cocok
        if old_name != name:
            Song.query.filter(Song.artist == old_name).update({Song.artist: name})

        db.session.commit()
        return redirect(url_for("admin_artists"))

    return render_template("edit_artist.html", artist=artist)


@app.route("/admin/analytics")
def admin_analytics():
    user = get_current_user()
    if not user:
        session.clear()
        return redirect(url_for("login"))
    if user.role != "admin":
        return redirect(url_for("home_page"))

    from datetime import timedelta

    # --- top 10 query pencarian ---
    top_searches = (
        db.session.query(SearchLog.query, func.count(SearchLog.id).label("count"))
        .group_by(SearchLog.query)
        .order_by(func.count(SearchLog.id).desc())
        .limit(10).all()
    )

    # --- search click-through: per query, top 5 hasil yang diklik ---
    click_rows = (
        db.session.query(
            SearchClickLog.query,
            SearchClickLog.target_type,
            SearchClickLog.target_name,
            func.count(SearchClickLog.id).label("clicks"),
        )
        .filter(SearchClickLog.target_name.isnot(None))
        .group_by(SearchClickLog.query, SearchClickLog.target_type, SearchClickLog.target_name)
        .order_by(SearchClickLog.query, func.count(SearchClickLog.id).desc())
        .all()
    )
    # --- top 10 artist paling sering diklik dari pencarian ---
    top_searched_artists = (
        db.session.query(SearchClickLog.target_name, func.count(SearchClickLog.id).label("clicks"))
        .filter(SearchClickLog.target_type == "artist", SearchClickLog.target_name.isnot(None))
        .group_by(SearchClickLog.target_name)
        .order_by(func.count(SearchClickLog.id).desc())
        .limit(10).all()
    )

    # --- top 10 lagu paling sering diklik dari pencarian ---
    top_searched_songs = (
        db.session.query(Song, func.count(SearchClickLog.id).label("search_clicks"))
        .join(SearchClickLog, SearchClickLog.song_id == Song.id)
        .filter(SearchClickLog.target_type == "song")
        .group_by(Song.id)
        .order_by(func.count(SearchClickLog.id).desc())
        .limit(10).all()
    )

    # --- top genre yang paling sering diklik dari pencarian ---
    top_searched_genres = (
        db.session.query(Song.genre, func.count(SearchClickLog.id).label("clicks"))
        .join(SearchClickLog, SearchClickLog.song_id == Song.id)
        .filter(SearchClickLog.target_type == "song", Song.genre.isnot(None), Song.genre != "")
        .group_by(Song.genre)
        .order_by(func.count(SearchClickLog.id).desc())
        .limit(10).all()
    )

    # kelompokkan per query → { query: [ {type, name, clicks}, ... ] }
    from collections import defaultdict
    search_clicks_by_query = defaultdict(list)
    for row in click_rows:
        if len(search_clicks_by_query[row.query]) < 5:
            search_clicks_by_query[row.query].append({
                "type": row.target_type or "song",
                "name": row.target_name,
                "clicks": row.clicks,
            })
    # urutkan query berdasarkan total klik
    search_click_summary = sorted(
        search_clicks_by_query.items(),
        key=lambda x: sum(r["clicks"] for r in x[1]),
        reverse=True,
    )[:10]

    # --- home page clicks ---
    total_home_clicks = HomeClickLog.query.count()

    # top clicked per section
    home_clicks_by_section = (
        db.session.query(HomeClickLog.section, func.count(HomeClickLog.id).label("clicks"))
        .group_by(HomeClickLog.section)
        .order_by(func.count(HomeClickLog.id).desc())
        .all()
    )

    # top 10 songs clicked from home (New Releases / Random Songs)
    top_home_songs = (
        db.session.query(Song, func.count(HomeClickLog.id).label("clicks"))
        .join(HomeClickLog, HomeClickLog.item_id == Song.id)
        .filter(HomeClickLog.item_type == "song")
        .group_by(Song.id)
        .order_by(func.count(HomeClickLog.id).desc())
        .limit(10).all()
    )

    # top 10 albums clicked from home
    top_home_albums = (
        db.session.query(HomeClickLog.item_name, func.count(HomeClickLog.id).label("clicks"))
        .filter(HomeClickLog.item_type == "album", HomeClickLog.item_name.isnot(None))
        .group_by(HomeClickLog.item_name)
        .order_by(func.count(HomeClickLog.id).desc())
        .limit(10).all()
    )

    # top genres clicked from home
    top_home_genres = (
        db.session.query(HomeClickLog.item_name, func.count(HomeClickLog.id).label("clicks"))
        .filter(HomeClickLog.item_type == "genre", HomeClickLog.item_name.isnot(None))
        .group_by(HomeClickLog.item_name)
        .order_by(func.count(HomeClickLog.id).desc())
        .limit(10).all()
    )

    # --- top visited artist pages (from PageView) ---
    top_visited_artists = (
        db.session.query(
            PageView.path,
            func.count(PageView.id).label("visits"),
            func.count(PageView.user_id.distinct()).label("unique_visitors"),
        )
        .filter(PageView.path.like("/artist/%"))
        .group_by(PageView.path)
        .order_by(func.count(PageView.id).desc())
        .limit(10).all()
    )

    # --- top visited genre pages (from PageView) ---
    top_visited_genre_pages = (
        db.session.query(
            PageView.path,
            func.count(PageView.id).label("visits"),
        )
        .filter(PageView.path.like("/genre/%"))
        .group_by(PageView.path)
        .order_by(func.count(PageView.id).desc())
        .limit(10).all()
    )

    # --- zero-result searches ---
    zero_result_searches = (
        db.session.query(SearchLog.query, func.count(SearchLog.id).label("count"))
        .filter(SearchLog.result_count == 0)
        .group_by(SearchLog.query)
        .order_by(func.count(SearchLog.id).desc())
        .limit(20).all()
    )

    # --- play source breakdown ---
    play_source_breakdown = (
        db.session.query(PlayHistory.source, func.count(PlayHistory.id).label("count"))
        .filter(PlayHistory.source.isnot(None))
        .group_by(PlayHistory.source)
        .order_by(func.count(PlayHistory.id).desc())
        .all()
    )

    return render_template(
        "admin_analytics.html",
        current_user=user,
        top_searches=top_searches,
        top_searched_artists=top_searched_artists,
        top_searched_songs=top_searched_songs,
        top_searched_genres=top_searched_genres,
        search_click_summary=search_click_summary,
        total_home_clicks=total_home_clicks,
        home_clicks_by_section=home_clicks_by_section,
        top_home_songs=top_home_songs,
        top_home_albums=top_home_albums,
        top_home_genres=top_home_genres,
        top_visited_artists=top_visited_artists,
        top_visited_genre_pages=top_visited_genre_pages,
        zero_result_searches=zero_result_searches,
        play_source_breakdown=play_source_breakdown,
    )


@app.route("/admin/users")
def admin_users():
    user = get_current_user()
    if not user:
        session.clear()
        return redirect(url_for("login"))
    if user.role != "admin":
        return redirect(url_for("home_page"))

    from datetime import timedelta, date as _date

    cutoff_7d    = datetime.now() - timedelta(days=7)
    cutoff_month = datetime.now() - timedelta(days=30)

    users = User.query.order_by(User.created_at.desc()).all()

    # Registrations last 7 days
    reg_days = []
    for i in range(6, -1, -1):
        d       = _date.today() - timedelta(days=i)
        d_start = datetime(d.year, d.month, d.day)
        d_end   = datetime(d.year, d.month, d.day, 23, 59, 59)
        count   = User.query.filter(User.created_at >= d_start, User.created_at <= d_end).count()
        reg_days.append({"label": d.strftime("%d/%m"), "count": count})

    # user yang punya session terbuka (logged_out_at IS NULL) = online sekarang
    online_user_ids = {
        row.user_id for row in
        UserSession.query.filter_by(logged_out_at=None).all()
    }

    user_stats = []
    for u in users:
        play_count     = PlayHistory.query.filter_by(user_id=u.id).count()
        playlist_count = Playlist.query.filter_by(user_id=u.id).count()
        is_online      = u.id in online_user_ids
        user_stats.append({
            "user": u,
            "play_count": play_count,
            "playlist_count": playlist_count,
            "is_online": is_online,
        })

    total_users  = len(users)
    active_count = len(online_user_ids)

    def naive(dt):
        return dt.replace(tzinfo=None) if dt and dt.tzinfo else dt

    new_this_month = sum(
        1 for u in users
        if u.created_at is not None and naive(u.created_at) >= cutoff_month
    )

    # --- user segmentation ---
    # power users: top 5 by play count
    power_users = (
        db.session.query(User, func.count(PlayHistory.id).label("plays"))
        .join(PlayHistory, PlayHistory.user_id == User.id)
        .group_by(User.id)
        .order_by(func.count(PlayHistory.id).desc())
        .limit(5).all()
    )
    # most playlists
    top_playlist_users = (
        db.session.query(User, func.count(Playlist.id).label("playlists"))
        .join(Playlist, Playlist.user_id == User.id)
        .group_by(User.id)
        .order_by(func.count(Playlist.id).desc())
        .limit(5).all()
    )
    # most bot usage
    top_bot_users = (
        db.session.query(User, func.count(BotLog.id).label("chats"))
        .join(BotLog, BotLog.user_id == User.id)
        .group_by(User.id)
        .order_by(func.count(BotLog.id).desc())
        .limit(5).all()
    )

    return render_template(
        "admin_users.html",
        current_user=user,
        user_stats=user_stats,
        total_users=total_users,
        active_count=active_count,
        new_this_month=new_this_month,
        power_users=power_users,
        top_playlist_users=top_playlist_users,
        top_bot_users=top_bot_users,
        reg_days=reg_days,
    )






@app.route("/admin/library-health")
def admin_library_health():
    user = get_current_user()
    if not user:
        session.clear()
        return redirect(url_for("login"))
    if user.role != "admin":
        return redirect(url_for("home_page"))

    no_cover    = Song.query.filter(Song.cover_url.is_(None)).order_by(Song.title).all()
    no_lyrics   = Song.query.filter(Song.lyrics.is_(None)).order_by(Song.title).all()
    no_duration = Song.query.filter(Song.duration_ms.is_(None)).order_by(Song.title).all()
    total_songs = Song.query.count()

    return render_template(
        "admin_library_health.html",
        current_user=user,
        no_cover=no_cover,
        no_lyrics=no_lyrics,
        no_duration=no_duration,
        total_songs=total_songs,
    )


# ---------- profile ----------
AVATAR_DIR = os.path.join(app.root_path, "static", "avatars")
os.makedirs(AVATAR_DIR, exist_ok=True)

def allowed_image(filename):
    if "." not in filename:
        return False
    ext = filename.rsplit(".", 1)[1].lower()
    return ext in {"png", "jpg", "jpeg", "webp", "gif"}


@app.route("/profile", methods=["GET", "POST"])
def profile_page():
    user = get_current_user()
    if not user:
        session.clear()
        return redirect(url_for("login"))

    if request.method == "POST":
        display_name = (request.form.get("display_name") or "").strip()
        if display_name:
            user.display_name = display_name

        bio = request.form.get("bio", "").strip()
        user.bio = bio or None

        birthday_str = (request.form.get("birthday") or "").strip()
        if birthday_str:
            try:
                from datetime import date as _date
                user.birthday = _date.fromisoformat(birthday_str)
            except ValueError:
                pass
        else:
            user.birthday = None

        gender = (request.form.get("gender") or "").strip()
        user.gender = gender or None

        file = request.files.get("avatar")
        if file and file.filename:
            if allowed_image(file.filename):
                base = secure_filename(file.filename)
                name, ext = os.path.splitext(base)
                unique = datetime.utcnow().strftime("%Y%m%d%H%M%S%f")
                filename = f"{user.id}_{unique}{ext}"
                save_path = os.path.join(AVATAR_DIR, filename)
                os.makedirs(os.path.dirname(save_path), exist_ok=True)
                file.save(save_path)
                user.avatar_url = f"avatars/{filename}"

        db.session.commit()
        return redirect(url_for("profile_page"))

    # ----- GET -----
    root_playlists = get_root_playlists(user.id)
    folders = Folder.query.filter_by(user_id=user.id).all()
    user_playlists = Playlist.query.filter_by(user_id=user.id).all()

    liked_count = UserSongLike.query.filter_by(user_id=user.id).count()
    following_count = UserFollowedArtist.query.filter_by(user_id=user.id).count()

    followed_rows = (
        db.session.query(UserFollowedArtist, ArtistProfile)
        .outerjoin(ArtistProfile, ArtistProfile.name == UserFollowedArtist.artist_name)
        .filter(UserFollowedArtist.user_id == user.id)
        .order_by(UserFollowedArtist.followed_at.desc())
        .all()
    )

    total_plays = PlayHistory.query.filter_by(user_id=user.id).count()

    total_ms_row = db.session.query(
        db.func.sum(PlayHistory.duration_played_ms)
    ).filter(PlayHistory.user_id == user.id).scalar() or 0
    total_hours = round(total_ms_row / 3_600_000, 1)

    top_history = (
        ListeningHistory.query
        .filter_by(user_id=user.id, is_hidden=False)
        .order_by(ListeningHistory.play_count.desc())
        .first()
    )
    top_song = Song.query.get(top_history.song_id) if top_history else None

    member_year = user.created_at.year if user.created_at else "—"

    return render_template(
        "profile.html",
        user=user,
        current_user=user,
        user_playlists=user_playlists,
        root_playlists=root_playlists,
        folders=folders,
        liked_count=liked_count,
        following_count=following_count,
        followed_artists=followed_rows,
        total_plays=total_plays,
        total_hours=total_hours,
        top_song=top_song,
        member_year=member_year,
    )


# ---------- settings ----------
@app.route("/settings", methods=["GET", "POST"])
def settings_page():
    user = get_current_user()
    if not user:
        session.clear()
        return redirect(url_for("login"))

    if request.method == "POST":
        action = request.form.get("action", "account")

        if action == "account":
            new_name = (request.form.get("display_name") or "").strip()
            if new_name:
                user.display_name = new_name
            user.bio = (request.form.get("bio") or "").strip() or None
            gender_raw = (request.form.get("gender") or "").strip()
            user.gender = gender_raw if gender_raw in ("Man", "Woman", "Prefer not to say") else None
            bday_str = (request.form.get("birthday") or "").strip()
            if bday_str:
                try:
                    user.birthday = date.fromisoformat(bday_str)
                except ValueError:
                    pass
            else:
                user.birthday = None
            db.session.commit()

        elif action == "password":
            current_pw = request.form.get("current_password", "")
            new_pw = (request.form.get("new_password") or "").strip()
            confirm_pw = (request.form.get("confirm_password") or "").strip()

            if not check_password_hash(user.password, current_pw):
                return redirect(url_for("settings_page") + "?error=wrong_password&tab=account")
            if len(new_pw) < 6:
                return redirect(url_for("settings_page") + "?error=too_short&tab=account")
            if new_pw != confirm_pw:
                return redirect(url_for("settings_page") + "?error=mismatch&tab=account")

            user.password = generate_password_hash(new_pw)
            db.session.commit()

        return redirect(url_for("settings_page") + "?success=1&tab=account")

    root_playlists = get_root_playlists(user.id)
    folders = Folder.query.filter_by(user_id=user.id).all()

    return render_template(
        "setting.html",
        user=user,
        current_user=user,
        root_playlists=root_playlists,
        folders=folders,
    )




# ---------- API -----------
@app.route("/api/library/folders", methods=["POST"])
def api_create_folder():
    user = get_current_user()
    if not user:
        return jsonify({"ok": False, "error": "Not logged in"}), 401

    data = request.get_json() or {}
    name = (data.get("name") or "").strip()

    if not name:
        return jsonify({"ok": False, "error": "Folder name is required"}), 400

    folder = Folder(name=name, user_id=user.id)
    db.session.add(folder)
    db.session.commit()

    return jsonify({
        "ok": True,
        "folder": {
            "id": folder.id,
            "name": folder.name,
        }
    })


@app.route("/api/library/playlists", methods=["POST"])
def api_create_playlist():
    user = get_current_user()
    if not user:
        return jsonify({"ok": False, "error": "Not logged in"}), 401

    data = request.get_json() or {}
    name = (data.get("name") or "").strip()
    folder_id = data.get("folder_id")

    if not name:
        return jsonify({"ok": False, "error": "Playlist name is required"}), 400

    folder = None
    if folder_id is not None:
        folder = Folder.query.filter_by(id=folder_id, user_id=user.id).first()
        if not folder:
            return jsonify({"ok": False, "error": "Folder not found"}), 404

    playlist = Playlist(
        name=name,
        user_id=user.id,
        folder_id=folder.id if folder else None,
    )
    db.session.add(playlist)
    db.session.commit()

    return jsonify({
        "ok": True,
        "playlist": {
            "id": playlist.id,
            "name": playlist.name,
            "folder_id": playlist.folder_id,
        }
    })

@app.route("/api/search/history/clear", methods=["POST"])
def clear_search_history():
    user = get_current_user()
    if not user:
        return jsonify({"ok": False}), 401
    SearchClickLog.query.filter_by(user_id=user.id).delete()
    db.session.commit()
    return jsonify({"ok": True})


@app.route("/api/search_songs")
def api_search_songs():
    user = get_current_user()
    if not user:
        return jsonify({"ok": False, "error": "Not logged in"}), 401

    q = (request.args.get("q") or "").strip()
    if not q:
        return jsonify({"ok": True, "songs": []})

    db.session.add(SearchLog(user_id=user.id, query=q))
    db.session.commit()

    results = (
        Song.query
        .filter(
            or_(
                Song.title.ilike(f"%{q}%"),
                Song.artist.ilike(f"%{q}%"),
                Song.album.ilike(f"%{q}%"),
            )
        )
        .order_by(Song.title.asc())
        .limit(8)
        .all()
    )

    songs = []
    for s in results:
        cover_url = s.cover_url or url_for(
            "static", filename="images/default_cover.jpg"
        )
        songs.append(
            {
                "id": s.id,
                "title": s.title,
                "artist": s.artist or "",
                "coverUrl": cover_url,
                "audioUrl": s.audio_url or "",   
            }
        )

    return jsonify({"ok": True, "songs": songs})


@app.route("/api/library/playlists/<int:playlist_id>", methods=["PUT", "DELETE"])
def api_playlist_detail(playlist_id):
    user = get_current_user()
    if not user:
        return jsonify({"ok": False, "error": "Not logged in"}), 401

    playlist = Playlist.query.filter_by(id=playlist_id, user_id=user.id).first()
    if not playlist:
        return jsonify({"ok": False, "error": "Playlist not found"}), 404

    if request.method == "PUT":
        data = request.get_json() or {}
        name = (data.get("name") or "").strip()
        if not name:
            return jsonify({"ok": False, "error": "Name is required"}), 400

        playlist.name = name
        db.session.commit()

        return jsonify({
            "ok": True,
            "playlist": {
                "id": playlist.id,
                "name": playlist.name,
                "folder_id": playlist.folder_id,
            },
        })

    # DELETE
    db.session.delete(playlist)
    db.session.commit()
    return jsonify({"ok": True})

@app.route("/api/library/playlists/<int:playlist_id>/move", methods=["PATCH"])
def api_playlist_move(playlist_id):
    user = get_current_user()
    if not user:
        return jsonify({"ok": False, "error": "Not logged in"}), 401

    playlist = Playlist.query.filter_by(id=playlist_id, user_id=user.id).first()
    if not playlist:
        return jsonify({"ok": False, "error": "Playlist not found"}), 404

    data = request.get_json() or {}
    folder_id = data.get("folder_id")  # None = root, int = folder

    if folder_id is not None:
        folder = Folder.query.filter_by(id=folder_id, user_id=user.id).first()
        if not folder:
            return jsonify({"ok": False, "error": "Folder not found"}), 404

    playlist.folder_id = folder_id
    db.session.commit()
    return jsonify({"ok": True, "playlist": {"id": playlist.id, "folder_id": playlist.folder_id}})

@app.route("/api/library/playlists/<int:playlist_id>/pin", methods=["POST"])
def api_playlist_pin(playlist_id):
    user = get_current_user()
    if not user:
        return jsonify({"ok": False, "error": "Not logged in"}), 401
    playlist = Playlist.query.filter_by(id=playlist_id, user_id=user.id).first()
    if not playlist:
        return jsonify({"ok": False, "error": "Not found"}), 404
    if playlist.pinned_at:
        playlist.pinned_at = None
        pinned = False
    else:
        playlist.pinned_at = datetime.now(timezone.utc)
        pinned = True
    db.session.commit()
    return jsonify({"ok": True, "pinned": pinned})

@app.route("/api/library/folders/<int:folder_id>/pin", methods=["POST"])
def api_folder_pin(folder_id):
    user = get_current_user()
    if not user:
        return jsonify({"ok": False, "error": "Not logged in"}), 401
    folder = Folder.query.filter_by(id=folder_id, user_id=user.id).first()
    if not folder:
        return jsonify({"ok": False, "error": "Not found"}), 404
    if folder.pinned_at:
        folder.pinned_at = None
        pinned = False
    else:
        folder.pinned_at = datetime.now(timezone.utc)
        pinned = True
    db.session.commit()
    return jsonify({"ok": True, "pinned": pinned})

@app.route("/api/library/albums", methods=["GET", "POST", "DELETE"])
def api_library_albums():
    user = get_current_user()
    if not user:
        return jsonify({"ok": False, "error": "Not logged in"}), 401

    if request.method == "GET":
        saved = (UserSavedAlbum.query
                 .filter_by(user_id=user.id)
                 .filter(UserSavedAlbum.pinned_at.is_(None))
                 .order_by(UserSavedAlbum.saved_at.desc())
                 .all())
        result = []
        for s in saved:
            first_song = Song.query.filter_by(artist=s.artist, album=s.album).first()
            result.append({
                "artist":    s.artist,
                "album":     s.album,
                "cover_url": first_song.cover_url if first_song else None,
                "saved_at":  s.saved_at.isoformat() if s.saved_at else None,
                "pinned_at": s.pinned_at.isoformat() if s.pinned_at else None,
            })
        return jsonify({"ok": True, "albums": result})

    data   = request.get_json() or {}
    artist = (data.get("artist") or "").strip()
    album  = (data.get("album")  or "").strip()
    if not artist or not album:
        return jsonify({"ok": False, "error": "artist and album required"}), 400

    if request.method == "POST":
        if not UserSavedAlbum.query.filter_by(user_id=user.id, artist=artist, album=album).first():
            db.session.add(UserSavedAlbum(user_id=user.id, artist=artist, album=album))
            db.session.commit()
        return jsonify({"ok": True, "saved": True})

    # DELETE
    UserSavedAlbum.query.filter_by(user_id=user.id, artist=artist, album=album).delete()
    db.session.commit()
    return jsonify({"ok": True, "saved": False})


@app.route("/api/library/albums/pin", methods=["POST"])
def api_library_albums_pin():
    user = get_current_user()
    if not user:
        return jsonify({"ok": False, "error": "Not logged in"}), 401
    data   = request.get_json() or {}
    artist = (data.get("artist") or "").strip()
    album  = (data.get("album")  or "").strip()
    saved  = UserSavedAlbum.query.filter_by(user_id=user.id, artist=artist, album=album).first()
    if not saved:
        return jsonify({"ok": False, "error": "Album not in library"}), 404
    if saved.pinned_at:
        saved.pinned_at = None
        pinned = False
    else:
        saved.pinned_at = datetime.now(timezone.utc)
        pinned = True
    db.session.commit()
    return jsonify({"ok": True, "pinned": pinned})


@app.route("/api/library/artists/<path:artist_name>/pin", methods=["POST"])
def api_library_artist_pin(artist_name):
    user = get_current_user()
    if not user:
        return jsonify({"ok": False, "error": "Not logged in"}), 401
    artist_name = urllib.parse.unquote(artist_name)
    follow = UserFollowedArtist.query.filter_by(user_id=user.id, artist_name=artist_name).first()
    if not follow:
        return jsonify({"ok": False, "error": "Artist not followed"}), 404
    if follow.pinned_at:
        follow.pinned_at = None
        pinned = False
    else:
        follow.pinned_at = datetime.now(timezone.utc)
        pinned = True
    db.session.commit()
    return jsonify({"ok": True, "pinned": pinned})




@app.route("/api/library/albums/check", methods=["GET"])
def api_library_albums_check():
    user = get_current_user()
    if not user:
        return jsonify({"ok": False, "saved": False})
    artist = request.args.get("artist", "").strip()
    album  = request.args.get("album",  "").strip()
    saved  = UserSavedAlbum.query.filter_by(user_id=user.id, artist=artist, album=album).first()
    return jsonify({"ok": True, "saved": bool(saved), "pinned": bool(saved and saved.pinned_at)})


@app.route("/api/sidebar/order", methods=["POST"])
def api_sidebar_order():
    user = get_current_user()
    if not user:
        return jsonify({"ok": False, "error": "Not logged in"}), 401
    data      = request.get_json(silent=True) or {}
    container = data.get("container")
    order     = data.get("order")
    if container not in ("pinnedList", "libraryList") or not isinstance(order, list):
        return jsonify({"ok": False, "error": "Bad request"}), 400
    import json as _json
    if container == "pinnedList":
        user.sidebar_pinned_order = _json.dumps(order)
    else:
        user.sidebar_library_order = _json.dumps(order)
    db.session.commit()
    return jsonify({"ok": True})


@app.route("/api/library/folders/<int:folder_id>", methods=["PUT", "DELETE"])
def api_folder_detail(folder_id):
    user = get_current_user()
    if not user:
        return jsonify({"ok": False, "error": "Not logged in"}), 401

    folder = Folder.query.filter_by(id=folder_id, user_id=user.id).first()
    if not folder:
        return jsonify({"ok": False, "error": "Folder not found"}), 404

    if request.method == "PUT":
        data = request.get_json() or {}
        name = (data.get("name") or "").strip()
        if not name:
            return jsonify({"ok": False, "error": "Name is required"}), 400

        folder.name = name
        db.session.commit()

        return jsonify({
            "ok": True,
            "folder": {
                "id": folder.id,
                "name": folder.name,
            },
        })

    # DELETE → sekalian hapus semua playlist di dalam folder ini
    Playlist.query.filter_by(user_id=user.id, folder_id=folder.id).delete()
    db.session.delete(folder)
    db.session.commit()
    return jsonify({"ok": True})


# ---------- HOME ----------
@app.route("/home")
def home_page():
    user = get_current_user()
    if not user:
        session.clear()
        return redirect(url_for("login"))

    root_playlists = get_root_playlists(user.id)
    root_playlists_ui = []
    for pl in root_playlists:
        first_song = pl.songs.order_by(Song.created_at.asc()).first()

        cover_url = (
            pl.cover_url
            or (first_song.cover_url if first_song and first_song.cover_url else None)
            or url_for("serve_cover", filename="default_cover.png")
        )

        root_playlists_ui.append({
            "id": pl.id,
            "name": pl.name,
            "cover_url": cover_url,
        })

    folders = Folder.query.filter_by(user_id=user.id).all()
    newest_songs = Song.query.order_by(Song.id.desc()).limit(20).all()
    # rekomendasi personal berbasis playlist user (pakai hash map)
    recommended_songs = get_recommended_songs_for_user(user, limit=30)
    random_songs = Song.query.order_by(func.random()).limit(20).all()
    # ambil satu lagu rekomendasi utama (kalau mau dipakai di hero, dsb)
    rec_song = recommended_songs[0] if recommended_songs else None

    
    # ==== ALBUMS (group by artist + album) ====
    sub = (
        db.session.query(
            Song.artist.label("artist"),
            Song.album.label("album"),
            func.min(Song.id).label("min_id"),
            func.count(Song.id).label("song_count"),
        )
        .filter(Song.album.isnot(None), Song.album != "")
        .group_by(Song.artist, Song.album)
        .subquery()
    )

    rows = (
        db.session.query(sub.c.artist, sub.c.album, sub.c.song_count, Song.cover_url)
        .join(Song, Song.id == sub.c.min_id)
        .order_by(sub.c.song_count.desc(), sub.c.artist.asc(), sub.c.album.asc())
        .limit(20)
        .all()
    )

    albums = []
    for artist, album, song_count, cover_url in rows:
        albums.append({
            "artist": artist,
            "album": album,
            "song_count": song_count,
            "cover_url": cover_url or url_for("serve_cover", filename="default_cover.png"),
        })
        
    # ==== GENRES (top 10 by jumlah lagu) ====
    genre_rows = (
        db.session.query(
            Song.genre.label("genre"),
            func.count(Song.id).label("song_count")
        )
        .filter(Song.genre.isnot(None), Song.genre != "")
        .group_by(Song.genre)
        .order_by(func.count(Song.id).desc(), Song.genre.asc())
        .limit(10)
        .all()
    )

    genres = [{"name": g, "song_count": c} for (g, c) in genre_rows]

    preferred_songs = (
        db.session.query(Song)
        .join(UserSongLike, Song.id == UserSongLike.song_id)
        .filter(UserSongLike.user_id == user.id)
        .order_by(UserSongLike.liked_at.desc())
        .limit(10)
        .all()
    )

    return render_template(
        "home.html",
        current_user=user,
        root_playlists=root_playlists,
        root_playlists_ui=root_playlists_ui,
        folders=folders,
        recommended_songs=recommended_songs,
        rec_song=rec_song,
        random_songs=random_songs,
        albums=albums,
        genres=genres,
        newest_songs=newest_songs,
        preferred_songs=preferred_songs,
    )

@app.route("/album")
def album_page():
    user = get_current_user()
    if not user:
        session.clear()
        return redirect(url_for("login"))

    artist = (request.args.get("artist") or "").strip()
    album  = (request.args.get("album") or "").strip()
    if not artist or not album:
        return redirect(url_for("home_page"))

    songs = (Song.query
        .filter(Song.artist == artist, Song.album == album)
        .order_by(Song.title.asc())
        .all()
    )

    root_playlists = get_root_playlists(user.id)
    folders = Folder.query.filter_by(user_id=user.id).all()

    cover = (songs[0].cover_url if songs and songs[0].cover_url else url_for("serve_cover", filename="default_cover.png"))

    return render_template(
        "album.html",
        current_user=user,
        root_playlists=root_playlists,
        folders=folders,
        artist=artist,
        album=album,
        cover=cover,
        songs=songs
    )


@app.route("/albums")
def albums_page():
    user = get_current_user()
    if not user:
        session.clear()
        return redirect(url_for("login"))

    # versi "show all" (tanpa limit)
    sub = (
        db.session.query(
            Song.artist.label("artist"),
            Song.album.label("album"),
            func.min(Song.id).label("min_id"),
            func.count(Song.id).label("song_count"),
        )
        .filter(Song.album.isnot(None), Song.album != "")
        .group_by(Song.artist, Song.album)
        .subquery()
    )

    rows = (
        db.session.query(sub.c.artist, sub.c.album, sub.c.song_count, Song.cover_url)
        .join(Song, Song.id == sub.c.min_id)
        .order_by(sub.c.song_count.desc(), sub.c.artist.asc(), sub.c.album.asc())
        .all()
    )

    albums = [{
        "artist": a,
        "album": b,
        "song_count": c,
        "cover_url": (cv or url_for("serve_cover", filename="default_cover.png")),
    } for (a,b,c,cv) in rows]

    root_playlists = get_root_playlists(user.id)
    folders = Folder.query.filter_by(user_id=user.id).all()

    return render_template(
        "album.html",
        current_user=user,
        root_playlists=root_playlists,
        folders=folders,
        albums=albums
    )




@app.route("/genre/<path:genre_name>")
def genre_page(genre_name):
    user = get_current_user()
    if not user:
        session.clear()
        return redirect(url_for("login"))

    genre_name = (genre_name or "").strip()
    if not genre_name:
        return redirect(url_for("home_page"))

    root_playlists = get_root_playlists(user.id)
    folders = Folder.query.filter_by(user_id=user.id).all()

    songs = (
        Song.query
        .filter(Song.genre == genre_name)
        .order_by(Song.created_at.desc())
        .all()
    )

    return render_template(
        "genre.html",
        current_user=user,
        root_playlists=root_playlists,
        folders=folders,
        genre=genre_name,
        songs=songs
    )


# ---------- PLAYLIST DETAIL ----------
@app.route("/playlist/<int:playlist_id>")
def playlist_page_by_id(playlist_id):
    user = get_current_user()
    if not user:
        session.clear()
        return redirect(url_for("login"))

    playlist = Playlist.query.filter_by(id=playlist_id, user_id=user.id).first()
    if not playlist:
        return redirect(url_for("home_page"))

    # pakai relasi many-to-many
    songs = (
        playlist.songs
        .order_by(Song.created_at.asc())
        .all()
    )

    song_count = len(songs)

    total_duration_ms = sum(s.duration_ms or 0 for s in songs)
    total_minutes = total_duration_ms // 60000
    total_seconds = (total_duration_ms // 1000) % 60

    # Label durasi
    if song_count == 0 or total_duration_ms == 0:
        duration_label = "0 min"
    else:
        if total_minutes:
            duration_label = f"{total_minutes} min"
        else:
            duration_label = f"{total_seconds}s"

    # Tentukan cover:
    if playlist.cover_url:
        # Sudah berisi url_for("serve_cover", filename=...)
        cover_url = playlist.cover_url
    elif song_count > 0 and songs[0].cover_url:
        # Pakai cover lagu pertama (juga sudah full URL)
        cover_url = songs[0].cover_url
    else:
        # JANGAN kasih default di Python, biar template yang handle
        cover_url = None

    # Rekomendasi lagu berdasarkan artist & genre di playlist ini
    recommended_songs = get_recommended_songs_for_playlist(playlist, limit=15)

    root_playlists = get_root_playlists(user.id)
    folders = Folder.query.filter_by(user_id=user.id).all()

    return render_template(
        "playlist.html",
        playlist_name=playlist.name,
        playlist=playlist,
        current_user=user,
        root_playlists=root_playlists,
        folders=folders,
        songs=songs,
        song_count=song_count,
        duration_label=duration_label,
        cover_url=cover_url,
        recommended_songs=recommended_songs,
    )


# Backward-compat (URL lama berdasarkan nama) → redirect ke URL berbasis ID
@app.route("/playlist/<playlist_name>")
def playlist_page(playlist_name):
    user = get_current_user()
    if not user:
        session.clear()
        return redirect(url_for("login"))

    playlist = Playlist.query.filter_by(user_id=user.id, name=playlist_name).first()
    if not playlist:
        return redirect(url_for("home_page"))

    return redirect(url_for("playlist_page_by_id", playlist_id=playlist.id))




def _remove_song_from_playlist_obj(playlist, song_id: int, user_id: int = None) -> bool:
    """Core remove logic shared by ID- dan name-based routes."""
    song = Song.query.get(song_id)
    if not song:
        return False

    # many-to-many, lazy="dynamic" atau list
    if hasattr(playlist.songs, "filter_by"):
        existing = playlist.songs.filter_by(id=song_id).first()
    else:
        existing = song if song in playlist.songs else None

    if not existing:
        return False

    playlist.songs.remove(existing)
    if user_id:
        db.session.add(PlaylistLog(user_id=user_id, playlist_id=playlist.id, song_id=song_id, action="remove"))
    db.session.commit()
    return True


@app.route("/playlist/<int:playlist_id>/remove-song/<int:song_id>", methods=["POST"])
def remove_song_from_playlist_by_id(playlist_id, song_id):
    user = get_current_user()
    if not user:
        session.clear()
        if request.headers.get("X-Requested-With") == "XMLHttpRequest":
            return jsonify({"success": False, "error": "AUTH_REQUIRED"}), 401
        return redirect(url_for("login"))

    playlist = Playlist.query.filter_by(id=playlist_id, user_id=user.id).first()
    if not playlist:
        if request.headers.get("X-Requested-With") == "XMLHttpRequest":
            return jsonify({"success": False, "error": "PLAYLIST_NOT_FOUND"}), 404
        return redirect(url_for("home_page"))

    removed = _remove_song_from_playlist_obj(playlist, song_id, user_id=user.id)

    if request.headers.get("X-Requested-With") == "XMLHttpRequest":
        return jsonify({
            "success": True,
            "removed": removed,
            "song_id": song_id,
            "playlist_id": playlist.id,
        })

    next_url = request.form.get(
        "next",
        url_for("playlist_page_by_id", playlist_id=playlist.id)
    )
    return redirect(next_url)


@app.route("/playlist/<playlist_name>/remove-song/<int:song_id>", methods=["POST"])
def remove_song_from_playlist(playlist_name, song_id):
    """Backward-compat: endpoint lama berbasis nama."""
    user = get_current_user()
    if not user:
        session.clear()
        if request.headers.get("X-Requested-With") == "XMLHttpRequest":
            return jsonify({"success": False, "error": "AUTH_REQUIRED"}), 401
        return redirect(url_for("login"))

    playlist = Playlist.query.filter_by(user_id=user.id, name=playlist_name).first()
    if not playlist:
        if request.headers.get("X-Requested-With") == "XMLHttpRequest":
            return jsonify({"success": False, "error": "PLAYLIST_NOT_FOUND"}), 404
        return redirect(url_for("home_page"))

    removed = _remove_song_from_playlist_obj(playlist, song_id, user_id=user.id)

    if request.headers.get("X-Requested-With") == "XMLHttpRequest":
        return jsonify({
            "success": True,
            "removed": removed,
            "song_id": song_id,
            "playlist_id": playlist.id,
        })

    next_url = request.form.get(
        "next",
        url_for("playlist_page_by_id", playlist_id=playlist.id)
    )
    return redirect(next_url)



    
def allowed_image_file(filename: str) -> bool:
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_IMAGE_EXTENSIONS



@app.route("/playlist/<int:playlist_id>/upload-cover", methods=["POST"])
def upload_playlist_cover_by_id(playlist_id):
    user = get_current_user()
    if not user:
        session.clear()
        return redirect(url_for("login"))

    playlist = Playlist.query.filter_by(id=playlist_id, user_id=user.id).first_or_404()

    file = request.files.get("cover")
    if not file or file.filename == "":
        return redirect(url_for("playlist_page_by_id", playlist_id=playlist.id))

    if not allowed_image_file(file.filename):
        return redirect(url_for("playlist_page_by_id", playlist_id=playlist.id))

    filename = secure_filename(file.filename)
    name, ext = os.path.splitext(filename)
    unique = datetime.utcnow().strftime("%Y%m%d%H%M%S%f")
    filename = f"{name}_{unique}{ext}"

    cover_folder = app.config["COVER_UPLOAD_FOLDER"]
    os.makedirs(cover_folder, exist_ok=True)
    cover_path = os.path.join(cover_folder, filename)
    file.save(cover_path)

    playlist.cover_url = url_for("serve_cover", filename=filename)
    db.session.commit()

    return redirect(url_for("playlist_page_by_id", playlist_id=playlist.id))


@app.route("/playlist/<playlist_name>/upload-cover", methods=["POST"])
def upload_playlist_cover(playlist_name):
    """Backward-compat: endpoint lama berbasis nama."""
    user = get_current_user()
    if not user:
        session.clear()
        return redirect(url_for("login"))

    playlist = Playlist.query.filter_by(
        user_id=user.id,
        name=playlist_name
    ).first_or_404()

    file = request.files.get("cover")
    if not file or file.filename == "":
        return redirect(url_for("playlist_page_by_id", playlist_id=playlist.id))

    if not allowed_image_file(file.filename):
        return redirect(url_for("playlist_page_by_id", playlist_id=playlist.id))

    filename = secure_filename(file.filename)
    name, ext = os.path.splitext(filename)
    unique = datetime.utcnow().strftime("%Y%m%d%H%M%S%f")
    filename = f"{name}_{unique}{ext}"

    cover_folder = app.config["COVER_UPLOAD_FOLDER"]
    os.makedirs(cover_folder, exist_ok=True)
    cover_path = os.path.join(cover_folder, filename)
    file.save(cover_path)

    playlist.cover_url = url_for("serve_cover", filename=filename)
    db.session.commit()

    return redirect(url_for("playlist_page_by_id", playlist_id=playlist.id))




@app.route("/song/<int:song_id>")
def song_page(song_id):
    user = get_current_user()
    if not user:
        session.clear()
        return redirect(url_for("login"))

    # ==== data buat sidebar (sama seperti di home / library) ====
    root_playlists = get_root_playlists(user.id)
    folders = Folder.query.filter_by(user_id=user.id).all()

    # ==== ambil lagu; JANGAN pakai get_or_404 supaya bisa handle custom ====
    song = Song.query.get(song_id)

    # ==== kalau lagu sudah dihapus / tidak ditemukan ====
    if song is None:
        return render_template(
            "song_removed.html",
            current_user=user,
            root_playlists=root_playlists,
            folders=folders,
            missing_song_id=song_id,
            message=(
                "Maaf, lagu yang Anda tuju sudah dihapus karena beberapa alasan "
                "atau dianggap mengganggu kebijakan kami."
            ),
        ), 404

    # ==== durasi (kalau lagu masih ada) ====
    total_seconds = (song.duration_ms or 0) // 1000
    minutes = total_seconds // 60
    seconds = total_seconds % 60

    # ==== lagu lain dari artist yang sama (More by…) ====
    more_songs = (
        Song.query
        .filter(Song.artist == song.artist, Song.id != song.id)
        .order_by(Song.created_at.desc())
        .limit(10)
        .all()
    )

    # ==== render detail lagu seperti biasa ====
    return render_template(
        "song_detail.html",
        current_user=user,
        song=song,
        minutes=minutes,
        seconds=seconds,
        more_songs=more_songs,
        root_playlists=root_playlists,
        folders=folders,
    )


@app.route("/songs")
@app.route("/songs/<view>")
def song_library(view="all"):
    user = get_current_user()
    if not user:
        session.clear()
        return redirect(url_for("login"))

    view = (request.args.get("view") or view or "all").lower()
    if view not in {"all", "playlists", "history", "albums"}:
        view = "all"

    songs = []
    albums = []
    root_playlists = []
    folders = []

    if view == "all":
        songs = Song.query.order_by(Song.title.asc()).all()

    elif view == "playlists":
        root_playlists = get_root_playlists(user.id)
        folders = Folder.query.filter_by(user_id=user.id).all()

    elif view == "albums":
        sub = (
            db.session.query(
                Song.artist.label("artist"),
                Song.album.label("album"),
                func.min(Song.id).label("min_id"),
                func.count(Song.id).label("song_count"),
            )
            .filter(Song.album.isnot(None), Song.album != "")
            .group_by(Song.artist, Song.album)
            .subquery()
        )

        rows = (
            db.session.query(sub.c.artist, sub.c.album, sub.c.song_count, Song.cover_url)
            .join(Song, Song.id == sub.c.min_id)
            .order_by(sub.c.artist.asc(), sub.c.album.asc())
            .all()
        )

        for artist, album, song_count, cover_url in rows:
            albums.append({
                "artist": artist,
                "album": album,
                "song_count": song_count,
                "cover_url": cover_url or url_for("serve_cover", filename="default_cover.png"),
            })

    return render_template(
        "song_library.html",
        view=view,
        songs=songs,
        albums=albums,             
        root_playlists=root_playlists,
        folders=folders,
        current_user=user,
    )




@app.route("/folder/<int:folder_id>")
def folder_page(folder_id):
    user = get_current_user()
    if not user:
        session.clear()
        return redirect(url_for("login"))

    folder = Folder.query.filter_by(id=folder_id, user_id=user.id).first()
    if not folder:
        return redirect(url_for("home_page"))

    root_playlists = get_root_playlists(user.id)
    folders = Folder.query.filter_by(user_id=user.id).all()

    playlists = Playlist.query.filter_by(user_id=user.id, folder_id=folder.id).all()

    # ✅ bikin data UI: cover playlist -> cover lagu pertama -> default
    playlists_ui = []
    for pl in playlists:
        first_song = pl.songs.order_by(Song.created_at.asc()).first()
        cover_url = (
            pl.cover_url
            or (first_song.cover_url if first_song and first_song.cover_url else None)
            or url_for("serve_cover", filename="default_cover.png")
        )
        playlists_ui.append({
            "id": pl.id,
            "name": pl.name,
            "cover_url": cover_url,
            "song_count": pl.songs.count(),
        })

    return render_template(
        "folder.html",
        current_user=user,
        folder=folder,
        playlists=playlists_ui,   
        root_playlists=root_playlists,
        folders=folders,
    )

# ---------- LOGOUT ----------
@app.route("/logout")
def logout():
    user = get_current_user()
    if user:
        open_session = UserSession.query.filter_by(
            user_id=user.id, logged_out_at=None
        ).order_by(UserSession.logged_in_at.desc()).first()
        if open_session:
            open_session.logged_out_at = datetime.now(timezone.utc)
            db.session.commit()
    session.clear()
    return redirect(url_for("login"))


# ---------- LIKED SONGS ----------
@app.route("/api/songs/<int:song_id>/like", methods=["POST"])
def toggle_like(song_id):
    user = get_current_user()
    if not user:
        return jsonify({"success": False, "error": "AUTH_REQUIRED"}), 401
    song = Song.query.get_or_404(song_id)
    like = UserSongLike.query.filter_by(user_id=user.id, song_id=song_id).first()
    if like:
        db.session.delete(like)
        song.like_count = max(0, (song.like_count or 0) - 1)
        action = "unlike"
        liked = False
    else:
        db.session.add(UserSongLike(user_id=user.id, song_id=song_id))
        song.like_count = (song.like_count or 0) + 1
        action = "like"
        liked = True
    db.session.add(SongLikeLog(user_id=user.id, song_id=song_id, action=action))
    db.session.commit()
    return jsonify({"success": True, "liked": liked, "like_count": song.like_count})


@app.route("/api/songs/<int:song_id>/liked")
def check_liked(song_id):
    user = get_current_user()
    if not user:
        return jsonify({"liked": False})
    like = UserSongLike.query.filter_by(user_id=user.id, song_id=song_id).first()
    return jsonify({"liked": like is not None})


@app.route("/api/songs/<int:song_id>/pinned")
def check_pinned(song_id):
    user = get_current_user()
    if not user:
        return jsonify({"pinned": False})
    pin = PinnedSong.query.filter_by(user_id=user.id, song_id=song_id).first()
    return jsonify({"pinned": pin is not None})


@app.route("/api/songs/<int:song_id>/pin", methods=["POST"])
def toggle_pin(song_id):
    user = get_current_user()
    if not user:
        return jsonify({"success": False, "error": "AUTH_REQUIRED"}), 401
    song = Song.query.get_or_404(song_id)
    pin = PinnedSong.query.filter_by(user_id=user.id, song_id=song_id).first()
    if pin:
        db.session.delete(pin)
        db.session.commit()
        return jsonify({"success": True, "pinned": False})
    db.session.add(PinnedSong(user_id=user.id, song_id=song_id))
    db.session.commit()
    return jsonify({"success": True, "pinned": True})


@app.route("/api/songs/pinned")
def api_pinned_songs():
    user = get_current_user()
    if not user:
        return jsonify({"ok": False}), 401
    pins = (
        db.session.query(Song)
        .join(PinnedSong, Song.id == PinnedSong.song_id)
        .filter(PinnedSong.user_id == user.id)
        .order_by(PinnedSong.pinned_at.asc())
        .all()
    )
    return jsonify({"ok": True, "songs": [
        {"id": s.id, "title": s.title, "artist": s.artist,
         "cover_url": s.cover_url or "/covers/default_cover.png",
         "audio_url": s.audio_url}
        for s in pins
    ]})


@app.route("/api/songs/<int:song_id>/saved")
def check_saved(song_id):
    user = get_current_user()
    if not user:
        return jsonify({"saved": False})
    pin = PinnedSong.query.filter_by(user_id=user.id, song_id=song_id).first()
    return jsonify({"saved": pin is not None})


@app.route("/api/songs/<int:song_id>/save", methods=["POST"])
def toggle_save(song_id):
    user = get_current_user()
    if not user:
        return jsonify({"ok": False, "error": "AUTH_REQUIRED"}), 401
    Song.query.get_or_404(song_id)
    pin = PinnedSong.query.filter_by(user_id=user.id, song_id=song_id).first()
    if pin:
        db.session.delete(pin)
        db.session.commit()
        return jsonify({"ok": True, "saved": False})
    db.session.add(PinnedSong(user_id=user.id, song_id=song_id))
    db.session.commit()
    return jsonify({"ok": True, "saved": True})


@app.route("/api/songs/<int:song_id>/download")
def download_song(song_id):
    user = get_current_user()
    if not user:
        return redirect(url_for("login"))
    song = Song.query.get_or_404(song_id)
    if not song.audio_url:
        abort(404)
    db.session.add(DownloadLog(user_id=user.id, song_id=song.id, download_type="song", item_id=song.id))
    db.session.commit()
    filename = song.audio_url.split("/")[-1]
    safe_title = "".join(c for c in (song.title or "song") if c.isalnum() or c in " _-").strip() or "song"
    return send_from_directory(
        app.config["AUDIO_UPLOAD_FOLDER"],
        filename,
        as_attachment=True,
        download_name=f"{safe_title}.mp3",
    )


@app.route("/api/playlists/<int:playlist_id>/download")
def download_playlist(playlist_id):
    user = get_current_user()
    if not user:
        return redirect(url_for("login"))
    pl = Playlist.query.filter_by(id=playlist_id, user_id=user.id).first_or_404()
    songs = list(pl.songs)
    if not songs:
        abort(404)
    db.session.add(DownloadLog(user_id=user.id, song_id=None, download_type="playlist", item_id=pl.id))
    db.session.commit()
    audio_folder = app.config["AUDIO_UPLOAD_FOLDER"]
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for i, song in enumerate(songs, 1):
            if not song.audio_url:
                continue
            filename = song.audio_url.split("/")[-1]
            filepath = os.path.join(audio_folder, filename)
            if not os.path.isfile(filepath):
                continue
            safe_title = "".join(c for c in (song.title or "track") if c.isalnum() or c in " _-").strip() or f"track_{i}"
            zf.write(filepath, f"{i:02d} {safe_title}.mp3")
    buf.seek(0)
    safe_name = "".join(c for c in (pl.name or "playlist") if c.isalnum() or c in " _-").strip() or "playlist"
    return send_file(buf, mimetype="application/zip", as_attachment=True, download_name=f"{safe_name}.zip")


@app.route("/api/albums/download")
def download_album():
    user = get_current_user()
    if not user:
        return redirect(url_for("login"))
    artist = request.args.get("artist", "").strip()
    album  = request.args.get("album",  "").strip()
    if not artist or not album:
        abort(400)
    songs = Song.query.filter_by(artist=artist, album=album).order_by(Song.id).all()
    if not songs:
        abort(404)
    db.session.add(DownloadLog(user_id=user.id, song_id=None, download_type="album", item_id=None))
    db.session.commit()
    audio_folder = app.config["AUDIO_UPLOAD_FOLDER"]
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for i, song in enumerate(songs, 1):
            if not song.audio_url:
                continue
            filename = song.audio_url.split("/")[-1]
            filepath = os.path.join(audio_folder, filename)
            if not os.path.isfile(filepath):
                continue
            safe_title = "".join(c for c in (song.title or "track") if c.isalnum() or c in " _-").strip() or f"track_{i}"
            zf.write(filepath, f"{i:02d} {safe_title}.mp3")
    buf.seek(0)
    safe_album = "".join(c for c in (album or "album") if c.isalnum() or c in " _-").strip() or "album"
    return send_file(buf, mimetype="application/zip", as_attachment=True, download_name=f"{safe_album}.zip")


@app.route("/api/songs/<int:song_id>/pin-top", methods=["POST"])
def toggle_song_pin_top(song_id):
    user = get_current_user()
    if not user:
        return jsonify({"ok": False, "error": "AUTH_REQUIRED"}), 401
    pin = PinnedSong.query.filter_by(user_id=user.id, song_id=song_id).first()
    if not pin:
        # Auto-save first if not already saved
        pin = PinnedSong(user_id=user.id, song_id=song_id)
        db.session.add(pin)
    if pin.top_pinned_at:
        pin.top_pinned_at = None
        db.session.commit()
        return jsonify({"ok": True, "pinned": False})
    pin.top_pinned_at = datetime.now(timezone.utc)
    db.session.commit()
    song = Song.query.get_or_404(song_id)
    return jsonify({"ok": True, "pinned": True, "song": {
        "id": song.id, "title": song.title, "artist": song.artist,
        "cover_url": song.cover_url or "/covers/default_cover.png",
        "audio_url": song.audio_url
    }})


@app.route("/api/songs/saved")
def api_saved_songs():
    user = get_current_user()
    if not user:
        return jsonify({"ok": False}), 401
    pins = (
        db.session.query(Song)
        .join(PinnedSong, Song.id == PinnedSong.song_id)
        .filter(PinnedSong.user_id == user.id, PinnedSong.top_pinned_at.is_(None))
        .order_by(PinnedSong.pinned_at.asc())
        .all()
    )
    return jsonify({"ok": True, "songs": [
        {"id": s.id, "title": s.title, "artist": s.artist,
         "cover_url": s.cover_url or "/covers/default_cover.png",
         "audio_url": s.audio_url}
        for s in pins
    ]})


@app.route("/api/playlists/<int:playlist_id>/songs")
def api_playlist_songs(playlist_id):
    user = get_current_user()
    if not user:
        return jsonify({"ok": False, "error": "Not logged in"}), 401
    pl = Playlist.query.filter_by(id=playlist_id, user_id=user.id).first()
    if not pl:
        return jsonify({"ok": False, "error": "Not found"}), 404
    def pack(s):
        return {"id": s.id, "title": s.title, "artist": s.artist,
                "cover_url": s.cover_url or "/covers/default_cover.png",
                "audio_url": s.audio_url}
    return jsonify({"ok": True, "songs": [pack(s) for s in pl.songs]})


@app.route("/api/liked-songs")
def api_liked_songs():
    user = get_current_user()
    if not user:
        return jsonify({"ok": False, "error": "Not logged in"}), 401
    songs = (
        db.session.query(Song)
        .join(UserSongLike, Song.id == UserSongLike.song_id)
        .filter(UserSongLike.user_id == user.id)
        .order_by(UserSongLike.liked_at.desc())
        .all()
    )
    def pack(s):
        return {"id": s.id, "title": s.title, "artist": s.artist,
                "cover_url": s.cover_url or "/covers/default_cover.png",
                "audio_url": s.audio_url}
    return jsonify({"ok": True, "songs": [pack(s) for s in songs]})


@app.route("/api/albums/songs")
def api_album_songs():
    artist = request.args.get("artist", "").strip()
    album  = request.args.get("album", "").strip()
    if not artist or not album:
        return jsonify({"ok": False, "error": "Missing artist or album"}), 400
    songs = Song.query.filter_by(artist=artist, album=album).all()
    def pack(s):
        return {"id": s.id, "title": s.title, "artist": s.artist,
                "cover_url": s.cover_url or "/covers/default_cover.png",
                "audio_url": s.audio_url}
    return jsonify({"ok": True, "songs": [pack(s) for s in songs]})


@app.route("/api/artists/<path:artist_name>/songs")
def api_artist_songs(artist_name):
    artist_name = urllib.parse.unquote(artist_name)
    songs = Song.query.filter_by(artist=artist_name).all()
    def pack(s):
        return {"id": s.id, "title": s.title, "artist": s.artist,
                "cover_url": s.cover_url or "/covers/default_cover.png",
                "audio_url": s.audio_url}
    return jsonify({"ok": True, "songs": [pack(s) for s in songs]})


@app.route("/liked-songs")
def liked_songs_page():
    user = get_current_user()
    if not user:
        session.clear()
        return redirect(url_for("login"))
    liked_songs = (
        db.session.query(Song)
        .join(UserSongLike, Song.id == UserSongLike.song_id)
        .filter(UserSongLike.user_id == user.id)
        .order_by(UserSongLike.liked_at.desc())
        .all()
    )
    root_playlists = get_root_playlists(user.id)
    folders = Folder.query.filter_by(user_id=user.id).all()
    return render_template(
        "liked_songs.html",
        current_user=user,
        liked_songs=liked_songs,
        root_playlists=root_playlists,
        folders=folders,
    )


# ================== MAIN ==================

def run_migrations():
    """Tambah kolom baru ke tabel yang sudah ada (SQLite tidak support ALTER TABLE ADD COLUMN IF NOT EXISTS)."""
    with db.engine.connect() as conn:
        def add_col(table, col, col_type):
            existing = {row[1] for row in conn.execute(db.text(f"PRAGMA table_info({table})"))}
            if col not in existing:
                conn.execute(db.text(f"ALTER TABLE {table} ADD COLUMN {col} {col_type}"))

        add_col("playlist", "pinned_at", "DATETIME")
        add_col("folder", "pinned_at", "DATETIME")
        add_col("user_followed_artist", "pinned_at", "DATETIME")
        add_col("user", "created_at", "DATETIME")
        add_col("user", "last_login", "DATETIME")
        add_col("user", "last_device", "VARCHAR(120)")
        add_col("user", "bio", "TEXT")
        add_col("user", "birthday", "DATE")
        add_col("user", "gender", "VARCHAR(30)")
        add_col("song", "play_count", "INTEGER DEFAULT 0")
        add_col("play_history", "completed", "BOOLEAN")
        add_col("play_history", "duration_played_ms", "INTEGER")
        add_col("play_history", "replayed", "BOOLEAN DEFAULT 0")
        add_col("play_history", "source", "VARCHAR(30)")
        add_col("song", "like_count", "INTEGER DEFAULT 0")
        add_col("pinned_song", "top_pinned_at", "DATETIME")
        add_col("user", "sidebar_pinned_order",  "TEXT")
        add_col("user", "sidebar_library_order", "TEXT")
        add_col("search_log", "result_count", "INTEGER")
        add_col("playlist_log", "source", "VARCHAR(30)")

        # search_click_log: song_id perlu nullable (untuk artist click)
        # SQLite tidak bisa ALTER COLUMN, jadi recreate tabel jika song_id masih NOT NULL
        scl_pragma = list(conn.execute(db.text("PRAGMA table_info(search_click_log)")))
        song_id_notnull = next((row[3] for row in scl_pragma if row[1] == "song_id"), 0)
        if song_id_notnull:
            conn.execute(db.text("""
                CREATE TABLE search_click_log_new (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL REFERENCES user(id),
                    query VARCHAR(255) NOT NULL,
                    song_id INTEGER REFERENCES song(id),
                    target_type VARCHAR(10),
                    target_name VARCHAR(255),
                    clicked_at DATETIME
                )
            """))
            conn.execute(db.text("""
                INSERT INTO search_click_log_new (id, user_id, query, song_id, clicked_at)
                SELECT id, user_id, query, song_id, clicked_at FROM search_click_log
            """))
            conn.execute(db.text("DROP TABLE search_click_log"))
            conn.execute(db.text("ALTER TABLE search_click_log_new RENAME TO search_click_log"))

        conn.commit()


if __name__ == "__main__":
    with app.app_context():
        db.create_all()
        run_migrations()
        create_default_admin()
        create_default_library()
    app.run(debug=True)
