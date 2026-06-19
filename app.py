from flask import Flask, render_template, request, redirect, url_for, session, jsonify, send_from_directory, send_file, abort, flash
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import or_, case
from sqlalchemy import func
from sqlalchemy.sql import func
import json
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

# Presence: a user counts as "online" if their tab pinged within this window.
# Tabs heartbeat every ~30s; the window is wider to tolerate background throttling.
ONLINE_WINDOW_SECONDS = 120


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
    last_seen = db.Column(db.DateTime, nullable=True)   # heartbeat presence: updated while a tab is open; stale => offline
    last_device = db.Column(db.String(120), nullable=True)
    sidebar_pinned_order  = db.Column(db.Text, nullable=True)
    sidebar_library_order = db.Column(db.Text, nullable=True)
    rec_cutoff_at = db.Column(db.DateTime, nullable=True)   # set when user clears history; SVD ignores plays before this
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
        lazy="dynamic"   # or plain True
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

    # list of playlists that contain this song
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


class DailyRecommendation(db.Model):
    """Per-day snapshot of a user's Daily Recommendations (SVD + content fallback).

    One row per (user, day, song). Lets us serve a stable set per day, keep an
    archive the user/bot can look back on, and later evaluate the recommender
    (did the user actually play what we suggested?).
    """
    __tablename__ = "daily_recommendation"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False, index=True)
    song_id = db.Column(db.Integer, db.ForeignKey("song.id"), nullable=False)
    rec_date = db.Column(db.Date, nullable=False, index=True)   # calendar day the set was generated for
    rank = db.Column(db.Integer, nullable=False, default=0)     # display order (0 = first)
    score = db.Column(db.Float, nullable=True)                  # SVD score (None for content-fallback fills)
    source = db.Column(db.String(20), nullable=True)            # 'svd' | 'content'
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))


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
    tools_called = db.Column(db.Text, nullable=True)          # JSON array of tool names
    bot_reply = db.Column(db.Text, nullable=True)
    songs_played = db.Column(db.Integer, nullable=True)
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
    target_name = db.Column(db.String(255), nullable=True)  # song title or artist name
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

    # Server applies the user's saved drag order so the sidebar is correct on first
    # paint (no client-side reshuffle / FOUC). Keys mirror getItemKey() in
    # base_shell.html exactly. Items not in the saved order fall back to type-rank
    # + pin timestamp, preserving the old default ordering for un-dragged items.
    import json as _json

    def _parse_order(s):
        try:
            v = _json.loads(s or '[]')
            return {k: i for i, k in enumerate(v)} if isinstance(v, list) else {}
        except Exception:
            return {}

    _u = User.query.get(user_id)
    pinned_idx  = _parse_order(_u.sidebar_pinned_order  if _u else None)
    library_idx = _parse_order(_u.sidebar_library_order if _u else None)

    def _item_key(item):
        t, obj = item['type'], item['obj']
        if t == 'playlist': return 'pl-' + str(obj.id)
        if t == 'folder':   return 'fo-' + str(obj.id)
        if t == 'artist':   return 'ar-' + obj.artist_name
        if t == 'album':    return 'al-' + obj.artist + '-' + obj.album
        if t == 'song':     return 'so-' + str(obj.id)
        return ''

    def _key(item):
        t = item['type']
        k = _item_key(item)
        if t == 'song':
            pinned, pa = True, item['pin'].top_pinned_at
        elif t in ('album', 'artist'):
            pinned, pa = True, item['obj'].pinned_at
        else:  # playlist / folder
            pa = item['obj'].pinned_at
            pinned = pa is not None
        ts = -(pa.timestamp() if pa else 0)
        # Tuple: (bucket, in-saved-order?, order-value, timestamp-tiebreak)
        if pinned:
            rank = _PINNED_TYPE_RANK.get(t, 4)
            return (0, 0, pinned_idx[k], 0) if k in pinned_idx else (0, 1, rank, ts)
        rank = 0 if t == 'playlist' else 1
        return (1, 0, library_idx[k], 0) if k in library_idx else (1, 1, rank, ts)

    items.sort(key=_key)
    return items


@app.context_processor
def _inject_sidebar():
    user = get_current_user()
    if not user:
        return {'library_items': (lambda: []), 'sidebar_pinned_order': '[]', 'sidebar_library_order': '[]'}

    # Lazy + memoized: this runs on every request (context processors always do),
    # but the sidebar DB queries only fire if a template actually iterates
    # library_items. JSON/api routes never render the sidebar, so they pay nothing.
    # The template resolves it once via {% set library_items = library_items() %}.
    _cache = {}
    def _library_items():
        if 'items' not in _cache:
            _cache['items'] = get_library_items(user.id)
        return _cache['items']

    return {
        'library_items': _library_items,
        'sidebar_pinned_order':  user.sidebar_pinned_order  or '[]',
        'sidebar_library_order': user.sidebar_library_order or '[]',
    }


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

    # decode from URL
    artist_name = urllib.parse.unquote(artist_name)

    profile = get_or_create_artist_profile(artist_name)
    if not profile:
        return redirect(url_for("home_page"))

    if request.method == "POST":
        # change artist name (optional)
        new_name = (request.form.get("display_name") or "").strip()
        if new_name:
            profile.name = new_name

        # upload new avatar
        avatar = request.files.get("avatar")
        if avatar and avatar.filename:
            filename = secure_filename(avatar.filename)
            save_dir = os.path.join(app.static_folder, "artist_avatars")
            os.makedirs(save_dir, exist_ok=True)
            save_path = os.path.join(save_dir, filename)
            avatar.save(save_path)

            profile.avatar_url = f"artist_avatars/{filename}"

        db.session.commit()
        # redirect to the new name if it changed
        return redirect(url_for("artist_profile_page", artist_name=profile.name))

    # All songs belonging to this artist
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


# ── SVD Collaborative Filtering ────────────────────────────────────────────

try:
    from sklearn.decomposition import TruncatedSVD
    from sklearn.preprocessing import normalize
    import numpy as np
    _svd_available = True
except ImportError:
    _svd_available = False

_rec_cache = {
    "built_at": None,
    "user_index": {},    # user_id → row index
    "song_index": {},    # song_id → col index
    "song_ids": [],      # col index → song_id
    "U": None,           # user latent matrix  (n_users × k)
    "V": None,           # song latent matrix  (n_songs × k)
}
_REC_CACHE_TTL = 7200  # rebuild every 2 hours


def _build_rec_model():
    """Build user×song interaction matrix and fit TruncatedSVD."""
    if not _svd_available:
        return False

    now = datetime.now(timezone.utc)
    built = _rec_cache["built_at"]
    if built and (now - built).total_seconds() < _REC_CACHE_TTL:
        return True

    # --- gather interactions ---
    from collections import defaultdict
    scores = defaultdict(float)  # (user_id, song_id) → weight

    # build per-user cutoff map (history-clear timestamp)
    cutoffs = {u.id: u.rec_cutoff_at for u in User.query.with_entities(User.id, User.rec_cutoff_at).all()}

    song_dur = dict(db.session.query(Song.id, Song.duration_ms).all())

    for ph in PlayHistory.query.all():
        cutoff = cutoffs.get(ph.user_id)
        if cutoff and ph.played_at and ph.played_at.replace(tzinfo=None) < cutoff.replace(tzinfo=None):
            continue
        # Weight each play by LISTEN-THROUGH (how much was actually heard), not a flat +1 —
        # a 3-second skip barely counts, a full listen counts fully.
        sdur = song_dur.get(ph.song_id) or 0
        if ph.duration_played_ms and sdur > 0:
            w = min(ph.duration_played_ms / sdur, 1.0)
        else:
            w = 1.0 if ph.completed else 0.3   # fallback when duration unknown
        if ph.replayed:
            w += 0.5
        scores[(ph.user_id, ph.song_id)] += w

    for pl_log in PlaylistLog.query.all():
        delta = 3.0 if pl_log.action == "add" else -1.0
        scores[(pl_log.user_id, pl_log.song_id)] += delta

    if not scores:
        return False

    # --- build index maps ---
    user_ids = sorted({uid for uid, _ in scores})
    song_ids = sorted({sid for _, sid in scores})
    if len(user_ids) < 2 or len(song_ids) < 2:
        return False

    u_idx = {uid: i for i, uid in enumerate(user_ids)}
    s_idx = {sid: i for i, sid in enumerate(song_ids)}

    rows, cols, vals = [], [], []
    for (uid, sid), w in scores.items():
        rows.append(u_idx[uid])
        cols.append(s_idx[sid])
        vals.append(max(w, 0.0))

    from scipy.sparse import csr_matrix
    mat = csr_matrix((vals, (rows, cols)), shape=(len(user_ids), len(song_ids)))

    n_components = min(20, len(user_ids) - 1, len(song_ids) - 1)
    if n_components < 1:
        return False

    svd = TruncatedSVD(n_components=n_components, random_state=42)
    U = svd.fit_transform(mat)            # (n_users × k)
    V = svd.components_.T                 # (n_songs × k)

    _rec_cache.update({
        "built_at": now,
        "user_index": u_idx,
        "song_index": s_idx,
        "song_ids": song_ids,
        "U": normalize(U),
        "V": normalize(V),
    })
    return True


def _svd_scores_for_user(user_id, exclude_ids: set):
    """Return list of (song_id, score) sorted desc using SVD user vector."""
    if not _build_rec_model():
        return []
    u_idx = _rec_cache["user_index"]
    if user_id not in u_idx:
        return []

    user_vec = _rec_cache["U"][u_idx[user_id]]   # (k,)
    V = _rec_cache["V"]                           # (n_songs × k)
    scores = V @ user_vec                         # cosine similarity (already normalised)

    results = []
    for i, sid in enumerate(_rec_cache["song_ids"]):
        if sid not in exclude_ids:
            results.append((sid, float(scores[i])))
    results.sort(key=lambda x: x[1], reverse=True)
    return results


def _svd_scores_for_songs(seed_song_ids: set, exclude_ids: set):
    """Return list of (song_id, score) based on average vector of seed songs."""
    if not _build_rec_model():
        return []
    s_idx = _rec_cache["song_index"]
    V = _rec_cache["V"]

    seed_rows = [s_idx[sid] for sid in seed_song_ids if sid in s_idx]
    if not seed_rows:
        return []

    centroid = V[seed_rows].mean(axis=0)
    norm = np.linalg.norm(centroid)
    if norm > 0:
        centroid = centroid / norm

    results = []
    for i, sid in enumerate(_rec_cache["song_ids"]):
        if sid not in exclude_ids:
            results.append((sid, float(V[i] @ centroid)))
    results.sort(key=lambda x: x[1], reverse=True)
    return results


def invalidate_rec_cache():
    _rec_cache["built_at"] = None


# struktur data hashmap

def get_recommended_songs_for_user(user, limit: int = 20):
    # 1. Collect all songs in the user's playlists
    user_playlists = Playlist.query.filter_by(user_id=user.id).all()
    user_song_ids = set()

    for pl in user_playlists:
        for song in pl.songs:
            user_song_ids.add(song.id)

    # If the user has no songs in playlists → fall back to newest global songs
    if not user_song_ids:
        return (
            Song.query
            .order_by(Song.id.desc())
            .limit(limit)
            .all()
        )

    # 2. Build artist & genre preference hash maps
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

    # 3. Candidates: all songs not already in the user's playlists
    all_songs = Song.query.all()
    candidates = [s for s in all_songs if s.id not in user_song_ids]

    scored = []
    for s in candidates:
        artist_key = (s.artist or "").strip().lower()
        genre_key = (s.genre or "").strip().lower()

        score = 0
        score += artist_pref.get(artist_key, 0) * 3   # artist lebih berat
        score += genre_pref.get(genre_key, 0) * 2     # genre sedikit lebih ringan

        if score <= 0:
            continue

        scored.append((score, s))

    if not scored:
        return (
            Song.query
            .order_by(Song.id.desc())
            .limit(limit)
            .all()
        )

    # 4. Sort by score (desc), tie-break using created_at/id
    scored.sort(
        key=lambda item: (
            item[0],
            item[1].created_at or datetime.min,
            item[1].id
        ),
        reverse=True,
    )

    return [s for _, s in scored[:limit]]


def _user_exclude_ids(user):
    """Songs to keep OUT of recommendations: everything in the user's playlists + everything they've already played."""
    exclude = set()
    for pl in Playlist.query.filter_by(user_id=user.id).all():
        for song in pl.songs:
            exclude.add(song.id)
    played = {sid for (sid,) in db.session.query(PlayHistory.song_id)
              .filter(PlayHistory.user_id == user.id).distinct().all()}
    exclude |= played
    return exclude


def _generate_daily_recommendations(user, limit, pool_size, exclude_ids):
    """Build a fresh recommendation list: SVD collaborative first, content-based hashmap as fallback fill.

    Returns a list of (song_id, score_or_None, source) tuples, length up to `limit`.
    """
    # 1) SVD collaborative filtering — sample from a wider top pool for variety
    svd_pairs = _svd_scores_for_user(user.id, exclude_ids)
    pool = svd_pairs[:pool_size]
    random.shuffle(pool)                      # reshuffles on every (re)generation
    chosen = [(sid, score, "svd") for sid, score in pool[:limit]]
    chosen_ids = {sid for sid, _, _ in chosen}

    # 2) Fallback: top up the remainder with the content-based hashmap engine,
    #    which scores the FULL catalog (the SVD only knows interacted songs).
    if len(chosen) < limit:
        candidates = get_recommended_songs_for_user(user, limit=limit * 4)
        random.shuffle(candidates)
        for s in candidates:
            if len(chosen) >= limit:
                break
            if s.id in exclude_ids or s.id in chosen_ids:
                continue
            chosen.append((s.id, None, "content"))
            chosen_ids.add(s.id)

    return chosen


def get_daily_recommendations(user, limit: int = 20, pool_size: int = 40, force_refresh: bool = False):
    """Daily Recommendations with per-day persistence + history archive.

    Once per calendar day a snapshot is stored in DailyRecommendation and reused
    for the rest of that day (stable). Pass force_refresh=True (home route does
    this on ?refresh=1) to recompute and overwrite today's snapshot — useful for
    eyeballing the model output. Excludes already-played and playlisted songs;
    falls back to the content-based engine when the SVD pool is too thin.
    """
    today = datetime.now(timezone.utc).date()   # UTC, consistent with play/log timestamps

    # serve today's stored snapshot unless a refresh was requested
    if not force_refresh:
        existing = (DailyRecommendation.query
                    .filter_by(user_id=user.id, rec_date=today)
                    .order_by(DailyRecommendation.rank)
                    .all())
        if existing:
            ids = [r.song_id for r in existing]
            by_id = {s.id: s for s in Song.query.filter(Song.id.in_(ids)).all()}
            return [by_id[i] for i in ids if i in by_id]

    chosen = _generate_daily_recommendations(user, limit, pool_size, _user_exclude_ids(user))
    if not chosen:
        return []

    # persist snapshot (replace any existing rows for today)
    DailyRecommendation.query.filter_by(user_id=user.id, rec_date=today).delete()
    ids = [sid for sid, _, _ in chosen]
    by_id = {s.id: s for s in Song.query.filter(Song.id.in_(ids)).all()}
    for rank, (sid, score, src) in enumerate(chosen):
        if sid in by_id:
            db.session.add(DailyRecommendation(
                user_id=user.id, song_id=sid, rec_date=today,
                rank=rank, score=score, source=src,
            ))
    db.session.commit()

    return [by_id[sid] for sid, _, _ in chosen if sid in by_id]


def get_recommended_songs_for_playlist(playlist, limit: int = 20):
    """
    Content-based recommendations for a single playlist.
    - Preferences are derived from the songs in this playlist.
    - Fitur: artist + genre.
    - Result: songs NOT already in this playlist.
    """
    if not playlist:
        return []

    playlist_song_ids = {s.id for s in playlist.songs}

    if not playlist_song_ids:
        return (
            Song.query
            .order_by(Song.id.desc())
            .limit(limit)
            .all()
        )

    # 2. Compute artist & genre preferences
    artist_pref = defaultdict(int)
    genre_pref = defaultdict(int)

    for s in playlist.songs:
        artist_key = (s.artist or "").strip().lower()
        genre_key  = (s.genre  or "").strip().lower()

        if artist_key:
            artist_pref[artist_key] += 1
        if genre_key:
            genre_pref[genre_key] += 1

    # 3. Candidates = ALL songs, except those already in the playlist
    all_songs = Song.query.all()
    candidates = [s for s in all_songs if s.id not in playlist_song_ids]

    scored = []
    for s in candidates:
        artist_key = (s.artist or "").strip().lower()
        genre_key  = (s.genre  or "").strip().lower()

        score = 0
        score += artist_pref.get(artist_key, 0) * 3
        score += genre_pref.get(genre_key, 0) * 2

        if score <= 0:
            continue

        scored.append((score, s))

    if not scored:
        return []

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
    """Create the default admin if it does not exist. Credentials read from .env."""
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
    """Create a sample folder & playlist for the admin so the sidebar is not empty."""
    admin = User.query.filter_by(email="admin@example.com").first()
    if not admin:
        return

    # if the admin has no playlists at all, create samples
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

    # --- PROPER DUPLICATE CHECK FOR lazy="dynamic" ---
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
        added = True   # only True if genuinely new

    # if called via AJAX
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

    # fallback if not AJAX
    next_url = request.form.get("next", url_for("playlist_page_by_id", playlist_id=playlist.id))
    if next_url:
        return redirect(next_url)
    return redirect(url_for("song_page", song_id=song.id))



# ================== LYRICS HELPERS ==================

GENIUS_API_KEY = os.environ.get("GENIUS_API_KEY", "")


def extract_lyrics_id3(file_path: str) -> str | None:
    """Read lyrics embedded in ID3 (USLT) tags using mutagen."""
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
    """Fetch lyrics from the Genius API. Returns None if not found or the API key is empty."""
    if not GENIUS_API_KEY or not title:
        return None
    try:
        import lyricsgenius
        import re as _re
        clean_title = title
        clean_title = _re.sub(r'\s*[\(\[].*?[\)\]]', '', clean_title)  # strip (Official Video), [MV], etc.
        clean_title = _re.sub(r'^[^-]+-\s*', '', clean_title)          # strip "Artist - " prefix
        clean_title = clean_title.strip() or title
        genius = lyricsgenius.Genius(
            GENIUS_API_KEY,
            skip_non_songs=True,
            excluded_terms=["(Remix)", "(Live)"],
            timeout=10,
        )
        genius.verbose = False  # set as attribute; not all versions accept it as a ctor kwarg
        song = genius.search_song(clean_title, artist or "")
        if song and song.lyrics:
            return song.lyrics.strip()
    except Exception as e:
        # Don't swallow silently — a bad token / API change otherwise looks
        # identical to "song not found" and hides real failures.
        print(f"[fetch_lyrics_genius] failed for {title!r} / {artist!r}: {e}")
    return None


def auto_fetch_lyrics(file_path: str, title: str, artist: str) -> str | None:
    """Try ID3 first, fall back to Genius."""
    lyrics = extract_lyrics_id3(file_path)
    if not lyrics:
        lyrics = fetch_lyrics_genius(title, artist)
    return lyrics


# ================== BOT AI ==================

def _serialize_song_for_bot(song):
    """Serialize the Song model to a dict for the frontend."""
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


def _detect_text_language(text: str) -> str:
    """Best-effort language of a block of text, by script.

    Counts characters falling in each known script's ranges; if a non-Latin
    script covers >=15% of the letters, return that language, else 'English'.
    Used so the bot reports the ACTUAL language of stored lyrics instead of
    guessing from the (often Japanese/Korean) song title.
    """
    if not text or not text.strip():
        return "Unknown"
    sample = text[:2000]
    counts = {}
    for ch in sample:
        cp = ord(ch)
        for lang, data in _LANG_SCRIPTS.items():
            for start, end in data["ranges"]:
                if start <= cp <= end:
                    counts[lang] = counts.get(lang, 0) + 1
                    break
    letters = sum(1 for ch in sample if ch.isalpha())
    if counts and letters:
        top = max(counts, key=counts.get)
        if counts[top] / letters >= 0.15:
            return top.capitalize()
    return "English"


# Mood -> genre/keyword map (Option A mood recommendations).
# Each mood maps to genre substrings that are matched against Song.genre with
# ILIKE. This is a lightweight heuristic — it's only as good as the genre tags —
# mirroring the language-script matcher above. Keys are normalized lowercase;
# common synonyms point at the same bucket.
_MOOD_GENRES = {
    "sad":        ["jazz", "classical", "acoustic", "ballad", "blues", "lo-fi", "lofi", "piano", "sad", "soul"],
    "happy":      ["pop", "dance", "edm", "funk", "disco", "happy", "k-pop", "j-pop"],
    "energetic":  ["edm", "rock", "metal", "hip-hop", "hip hop", "phonk", "electronic", "dance", "punk"],
    "chill":      ["lo-fi", "lofi", "jazz", "classical", "acoustic", "ambient", "chill", "piano", "city pop"],
    "angry":      ["metal", "rock", "hardcore", "punk", "screamo", "industrial"],
    "romantic":   ["r&b", "rnb", "soul", "ballad", "jazz", "pop", "acoustic"],
    "focus":      ["classical", "lo-fi", "lofi", "ambient", "instrumental", "piano", "jazz"],
}
# Synonyms -> canonical mood key.
_MOOD_ALIASES = {
    "melancholy": "sad", "melancholic": "sad", "down": "sad", "blue": "sad", "heartbroken": "sad", "gloomy": "sad",
    "cheerful": "happy", "upbeat": "happy", "joyful": "happy", "joy": "happy", "good": "happy", "bright": "happy",
    "hype": "energetic", "pumped": "energetic", "workout": "energetic", "gym": "energetic", "intense": "energetic", "hyped": "energetic",
    "calm": "chill", "relax": "chill", "relaxed": "chill", "relaxing": "chill", "mellow": "chill", "sleepy": "chill", "study": "focus", "studying": "focus", "concentrate": "focus", "focused": "focus",
    "mad": "angry", "rage": "angry", "aggressive": "angry", "furious": "angry",
    "love": "romantic", "loving": "romantic", "date": "romantic",
}


def _resolve_mood_genres(mood: str):
    """Map a free-text mood word to a list of genre substrings, or [] if unknown."""
    key = (mood or "").strip().lower()
    if not key:
        return []
    if key in _MOOD_GENRES:
        return _MOOD_GENRES[key]
    if key in _MOOD_ALIASES:
        return _MOOD_GENRES[_MOOD_ALIASES[key]]
    return []


def execute_bot_tool(tool_name: str, tool_input: dict, user) -> dict:
    """Execute the tool called by the Bot. Returns a result dict."""

    if tool_name == "play_songs":
        action     = tool_input.get("action", "play")
        genre      = (tool_input.get("genre") or "").strip()
        artist     = (tool_input.get("artist") or "").strip()
        title      = (tool_input.get("title") or "").strip()
        mood       = (tool_input.get("mood") or "").strip()
        do_shuffle = tool_input.get("shuffle", True)
        limit      = min(int(tool_input.get("limit") or 12), 20)

        mood_genres = _resolve_mood_genres(mood)

        query = Song.query
        if genre:
            query = query.filter(Song.genre.ilike(f"%{genre}%"))
        if mood_genres:
            query = query.filter(or_(*[Song.genre.ilike(f"%{g}%") for g in mood_genres]))
        if artist:
            query = query.filter(Song.artist.ilike(f"%{artist}%"))
        if title:
            query = query.filter(Song.title.ilike(f"%{title}%"))

        songs = query.limit(limit * 3 if do_shuffle else limit).all()

        if do_shuffle:
            random.shuffle(songs)
        songs = songs[:limit]

        if not songs:
            label = mood or genre or artist or title or "those criteria"
            return {
                "description": f"No songs found with {label}. Try a different genre/artist/mood.",
                "songs": [],
                "action_type": action,
            }

        tag = (f"{mood} mood" if mood_genres else "") or genre or artist or title or "as requested"
        _titles = "; ".join(f"{s.title} — {s.artist or 'Unknown'}" for s in songs)
        return {
            "description": (
                f"Found {len(songs)} songs ({tag}), already shown as cards & "
                f"{'played' if action == 'play' else 'added to the queue'} (don't repeat them as a list). "
                f"Original titles: {_titles}"
            ),
            "songs": [_serialize_song_for_bot(s) for s in songs],
            "action_type": action,
        }

    if tool_name == "get_recommendations":
        play_now = tool_input.get("play_immediately", False)
        limit    = min(int(tool_input.get("limit") or 8), 20)
        songs    = get_recommended_songs_for_user(user, limit)

        if not songs:
            return {"description": "No data yet for recommendations. Try adding songs to a playlist first.", "songs": []}

        action_type = "play" if play_now else "recommend"
        _titles = "; ".join(f"{s.title} — {s.artist or 'Unknown'}" for s in songs)
        return {
            "description": (
                f"Found {len(songs)} song recommendations for you (already shown as cards, "
                f"don't repeat them as a list). Original titles: {_titles}"
            ),
            "songs": [_serialize_song_for_bot(s) for s in songs],
            "action_type": action_type,
        }

    if tool_name == "get_recommendation_history":
        # How many past days of Daily Recommendations to look back over
        days = min(int(tool_input.get("days") or 7), 30)
        today = datetime.now(timezone.utc).date()   # UTC, consistent with play/log timestamps
        since = today - timedelta(days=days - 1)

        rows = (DailyRecommendation.query
                .filter(DailyRecommendation.user_id == user.id,
                        DailyRecommendation.rec_date >= since)
                .order_by(DailyRecommendation.rec_date.desc(), DailyRecommendation.rank)
                .all())

        if not rows:
            return {"description": "No saved Daily Recommendations history for this user yet.", "songs": []}

        # group by date, preserving rank order
        by_date = defaultdict(list)
        for r in rows:
            by_date[r.rec_date].append(r)

        song_ids = [r.song_id for r in rows]
        songs_by_id = {s.id: s for s in Song.query.filter(Song.id.in_(song_ids)).all()}

        history = []
        for d in sorted(by_date.keys(), reverse=True):
            day_songs = [songs_by_id[r.song_id] for r in by_date[d] if r.song_id in songs_by_id]
            label = "Hari ini" if d == today else ("Kemarin" if d == today - timedelta(days=1) else d.strftime("%d %b %Y"))
            history.append({
                "date": d.isoformat(),
                "label": label,
                "titles": [f"{s.title} — {s.artist or 'Unknown'}" for s in day_songs],
            })

        # newest day's songs returned as clickable cards
        newest_day = sorted(by_date.keys(), reverse=True)[0]
        newest_songs = [songs_by_id[r.song_id] for r in by_date[newest_day] if r.song_id in songs_by_id]

        summary_lines = [
            f"{h['label']}: " + ", ".join(h["titles"][:5]) + ("…" if len(h["titles"]) > 5 else "")
            for h in history
        ]
        desc = (
            f"Daily Recommendations history (last {len(history)} days):\n"
            + "\n".join(summary_lines)
        )

        return {
            "description": desc,
            "history": history,
            "songs": [_serialize_song_for_bot(s) for s in newest_songs],
            "action_type": "recommend",
        }

    if tool_name == "get_listening_stats":
        period = (tool_input.get("period") or "all").lower()
        now = datetime.now(timezone.utc)
        if period in ("week", "minggu", "7d", "7"):
            since, plabel = now - timedelta(days=7), "last 7 days"
        elif period in ("month", "bulan", "30d", "30"):
            since, plabel = now - timedelta(days=30), "last 30 days"
        else:
            since, plabel = None, "all time"

        q = PlayHistory.query.filter_by(user_id=user.id)
        if since is not None:
            q = q.filter(PlayHistory.played_at >= since)
        plays = q.all()
        if not plays:
            return {"description": f"No listening history yet ({plabel}).", "songs": []}

        sids = [p.song_id for p in plays]
        smap = {s.id: s for s in Song.query.filter(Song.id.in_(set(sids))).all()}
        # Rank "favorites" by how long the user ACTUALLY LISTENED (total duration played),
        # not raw play count — a song started 50x and skipped at 3s is not a favorite.
        song_ms, artist_ms, genre_ms = defaultdict(int), defaultdict(int), defaultdict(int)
        total_ms, lt_sum, lt_n = 0, 0.0, 0
        for p in plays:
            dur = p.duration_played_ms or 0
            total_ms += dur
            s = smap.get(p.song_id)
            if not s:
                continue
            song_ms[p.song_id] += dur
            if s.artist:
                artist_ms[s.artist.strip()] += dur
            if s.genre:
                genre_ms[s.genre.strip()] += dur
            if p.duration_played_ms and s.duration_ms:
                lt_sum += min(p.duration_played_ms / s.duration_ms, 1.0)
                lt_n += 1

        top_artists = sorted(artist_ms.items(), key=lambda x: x[1], reverse=True)[:5]   # (artist, ms)
        top_genres  = sorted(genre_ms.items(),  key=lambda x: x[1], reverse=True)[:5]
        top_song_ids = [sid for sid, _ in sorted(song_ms.items(), key=lambda x: x[1], reverse=True)[:10]]
        top_songs    = [smap[sid] for sid in top_song_ids if sid in smap]
        hours  = total_ms / 3_600_000
        avg_lt = (lt_sum / lt_n * 100) if lt_n else 0

        desc = (
            f"Your listening stats ({plabel}) — ranked by TOTAL DURATION listened, not "
            f"play count: {len(plays)} plays, ~{hours:.1f} hours listened, average "
            f"listen-through {avg_lt:.0f}%. "
            f"Most-listened artists: {', '.join(a for a, _ in top_artists) or '-'}. "
            f"Top genres: {', '.join(g for g, _ in top_genres) or '-'}."
        )
        return {
            "description": desc,
            "listening_stats": {
                "period": plabel,
                "total_plays": len(plays),
                "listen_hours": round(hours, 1),
                "avg_listen_through": round(avg_lt, 0),
                "ranked_by": "listen_time",
                "top_artists": [{"name": a, "minutes": round(ms / 60000, 1)} for a, ms in top_artists],
                "top_genres": [{"name": g, "minutes": round(ms / 60000, 1)} for g, ms in top_genres],
            },
            "songs": [_serialize_song_for_bot(s) for s in top_songs],
            "action_type": "recommend",
        }

    if tool_name == "get_liked_songs":
        play_now = tool_input.get("play_immediately", False)
        limit    = min(int(tool_input.get("limit") or 20), 50)
        liked = (db.session.query(Song)
                 .join(UserSongLike, UserSongLike.song_id == Song.id)
                 .filter(UserSongLike.user_id == user.id)
                 .order_by(UserSongLike.liked_at.desc()).limit(limit).all())
        if not liked:
            return {"description": "You have not liked any songs yet. Like a few songs first!", "songs": []}
        return {
            "description": f"You have {len(liked)} liked songs.",
            "songs": [_serialize_song_for_bot(s) for s in liked],
            "action_type": "play" if play_now else "recommend",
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

        # Weight by total LISTEN TIME (minutes), not play count — skips shouldn't
        # define taste. Hidden songs are excluded.
        hidden_ids = {h.song_id for h in
                      ListeningHistory.query.filter_by(user_id=user.id, is_hidden=True).all()}
        listen_ms = defaultdict(int)
        for sid, dur in (db.session.query(PlayHistory.song_id, PlayHistory.duration_played_ms)
                         .filter(PlayHistory.user_id == user.id)):
            if sid not in hidden_ids:
                listen_ms[sid] += (dur or 0)
        if listen_ms:
            h_songs = {s.id: s for s in Song.query.filter(Song.id.in_(listen_ms.keys())).all()}
            for sid, ms in listen_ms.items():
                s = h_songs.get(sid)
                if not s:
                    continue
                minutes = ms / 60000.0
                if s.artist:
                    artist_pref[s.artist.strip()] += minutes
                if s.genre:
                    genre_pref[s.genre.strip()] += minutes

        top_genres  = [g for g, _ in sorted(genre_pref.items(),  key=lambda x: x[1], reverse=True)[:5]]
        top_artists = [a for a, _ in sorted(artist_pref.items(), key=lambda x: x[1], reverse=True)[:5]]
        liked_count  = UserSongLike.query.filter_by(user_id=user.id).count()
        playlist_names = [pl.name for pl in user_playlists]

        if not user_song_ids and not history:
            desc = "The user has no preference data yet (no playlists or listening history)."
        else:
            pl_preview = ", ".join(playlist_names[:3]) + ("…" if len(playlist_names) > 3 else "")
            desc = (
                f"Profil selera musik user — "
                f"Favorite genres: {', '.join(top_genres) or 'none yet'}. "
                f"Favorite artists: {', '.join(top_artists) or 'none yet'}. "
                f"Playlist ({len(user_playlists)}): {pl_preview or '-'}. "
                f"Liked songs: {liked_count}."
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
        from_history  = (tool_input.get("from_history") or "").strip().lower()
        limit         = min(int(tool_input.get("limit") or 10), 20)

        if not playlist_name:
            return {"description": "Playlist name cannot be empty."}

        def _get_songs_for_playlist(limit):
            """Fetch songs based on user behavior (from_history) or genre/artist/language filters."""
            # behaviour-based playlists from the user's own listening data
            if from_history:
                if from_history in ("liked", "favorite", "favorites", "disukai"):
                    songs = (db.session.query(Song)
                             .join(UserSongLike, UserSongLike.song_id == Song.id)
                             .filter(UserSongLike.user_id == user.id)
                             .order_by(UserSongLike.liked_at.desc()).limit(limit).all())
                    return songs, (None if songs else "You have not liked any songs yet.")
                if from_history in ("most_played", "most_listened", "top", "sering", "favorit"):
                    # rank by total listen time, not play count (skips don't count as favorites)
                    rows = (db.session.query(Song, func.sum(PlayHistory.duration_played_ms))
                            .join(PlayHistory, PlayHistory.song_id == Song.id)
                            .filter(PlayHistory.user_id == user.id)
                            .group_by(Song.id)
                            .order_by(func.sum(PlayHistory.duration_played_ms).desc()).limit(limit).all())
                    songs = [s for s, _ in rows]
                    return songs, (None if songs else "No listening history yet to build this playlist.")
                if from_history in ("completed", "finished", "selesai"):
                    # songs the user actually finishes: highest avg listen-through (min 2 plays)
                    rows = (db.session.query(PlayHistory.song_id, PlayHistory.duration_played_ms, Song.duration_ms)
                            .join(Song, Song.id == PlayHistory.song_id)
                            .filter(PlayHistory.user_id == user.id,
                                    PlayHistory.duration_played_ms.isnot(None), Song.duration_ms > 0).all())
                    agg = defaultdict(lambda: {"sum": 0.0, "n": 0})
                    for sid, dur, tot in rows:
                        agg[sid]["sum"] += min(dur / tot, 1.0)
                        agg[sid]["n"] += 1
                    ranked = sorted(((sid, d["sum"] / d["n"]) for sid, d in agg.items() if d["n"] >= 2),
                                    key=lambda x: x[1], reverse=True)[:limit]
                    smap = {s.id: s for s in Song.query.filter(Song.id.in_([sid for sid, _ in ranked])).all()}
                    songs = [smap[sid] for sid, _ in ranked if sid in smap]
                    return songs, (None if songs else "Not enough data to find songs you often finish.")
                return [], f"Unknown playlist type '{from_history}' (use: most_played, completed, or liked)."

            if language:
                lang_data = _LANG_SCRIPTS.get(language)
                if not lang_data:
                    return [], f"Language '{language}' is not supported yet."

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
            if genre or artist or language or from_history:
                songs, err = _get_songs_for_playlist(limit)
                if err:
                    return {"description": err, "playlist_info": {"id": playlist.id, "name": playlist.name, "songs_added": 0}}
                for s in songs:
                    playlist.songs.append(s)
                    db.session.add(PlaylistLog(user_id=user.id, playlist_id=playlist.id, song_id=s.id, action="add", source="bot"))
                    songs_added += 1
                db.session.commit()

            tag = from_history or language or genre or artist or ""
            tag_str = f" ({tag})" if tag else ""
            return {
                "description": f"Playlist '{playlist_name}' created with {songs_added} songs{tag_str}.",
                "playlist_info": {"id": playlist.id, "name": playlist.name, "songs_added": songs_added},
            }

        if action == "add_songs":
            playlist = Playlist.query.filter(
                Playlist.user_id == user.id,
                Playlist.name.ilike(f"%{playlist_name}%")
            ).first()

            if not playlist:
                return {"description": f"Playlist '{playlist_name}' not found in your library."}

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

            tag = from_history or language or genre or artist or ""
            tag_str = f" ({tag})" if tag else ""
            return {
                "description": f"Added {songs_added} songs{tag_str} to playlist '{playlist.name}'.",
                "playlist_info": {"id": playlist.id, "name": playlist.name, "songs_added": songs_added},
            }

        return {"description": "Unknown playlist action."}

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

        genre_summary = ", ".join(g["name"] for g in genre_list[:8]) or "none yet"
        return {
            "description": (
                f"Library: {total_songs} songs, {len(genre_list)} genres, {len(artist_list)} artists. "
                f"Available genres: {genre_summary}."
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
        labels  = {"pause": "Pause", "resume": "Resume", "next": "Next song", "prev": "Previous song", "stop": "Stop"}
        return {
            "description": f"{labels.get(command, command)} succeeded.",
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
                "description": f"Language '{language}' is not supported yet. Available languages: {', '.join(_LANG_SCRIPTS)}.",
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
                    f"No {language} songs found in the library. "
                    f"Try uploading a song with a {language} title/artist/genre "
                    f"(example genres: {', '.join(lang_data['genres'][:3])})."
                ),
                "songs": [],
                "action_type": action,
            }

        return {
            "description": f"Found {len(songs)} {language} songs. Ready to {'play' if action == 'play' else 'add to the queue'}.",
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
            return {"description": f"Song '{title or song_id}' not found in the library."}

        if not song.lyrics:
            return {"description": f"Lyrics for '{song.title}' by {song.artist} are not available yet."}

        lyrics_lang = _detect_text_language(song.lyrics)
        return {
            "description": (
                f"Lyrics for '{song.title}' by {song.artist} (lyric language: {lyrics_lang}):\n\n{song.lyrics}"
            ),
            "lyrics": song.lyrics,
            "lyrics_language": lyrics_lang,
            "song_title": song.title,
            "song_artist": song.artist,
        }

    return {"description": f"Unknown tool '{tool_name}'."}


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

    from datetime import timedelta
    now = datetime.now(timezone.utc)

    # Idempotency guard: a second play of the SAME song by the SAME user within a few
    # seconds is a double-fire (double-click / duplicate event), NOT a real second play.
    # Return the existing entry without creating a new row or incrementing any counter.
    dup = PlayHistory.query.filter(
        PlayHistory.user_id == user.id,
        PlayHistory.song_id == song.id,
        PlayHistory.played_at >= now - timedelta(seconds=5),
    ).order_by(PlayHistory.played_at.desc()).first()
    if dup:
        return jsonify({"ok": True, "history_id": dup.id, "deduped": True})

    # check replay: whether the user already played this song in the last 30 minutes
    cutoff = now - timedelta(minutes=30)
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
    user.last_seen = datetime.now(timezone.utc)
    db.session.commit()
    return jsonify({"ok": True})


@app.route("/api/track/heartbeat", methods=["POST"])
def track_heartbeat():
    # Presence ping sent by every open tab. Keeps last_seen fresh so the admin
    # "online" view reflects live tabs, not just recent full-page loads.
    user = get_current_user()
    if not user:
        return ("", 204)
    user.last_seen = datetime.now(timezone.utc)
    db.session.commit()
    return ("", 204)


@app.route("/api/track/offline", methods=["POST"])
def track_offline():
    # Fired via navigator.sendBeacon when a tab is closing. Push last_seen outside
    # the online window so the user flips to offline immediately (not after timeout).
    user = get_current_user()
    if not user:
        return ("", 204)
    user.last_seen = datetime.now(timezone.utc) - timedelta(minutes=10)
    db.session.commit()
    return ("", 204)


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
    user.rec_cutoff_at = datetime.now(timezone.utc)
    db.session.commit()
    invalidate_rec_cache()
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
            "error": "Package 'openai' is not installed. Run: pip install openai"
        }), 503

    data             = request.get_json() or {}
    user_message     = (data.get("message") or "").strip()
    text_history     = data.get("history") or []
    current_song_id  = data.get("current_song_id")

    if not user_message:
        return jsonify({"error": "Message cannot be empty."}), 400

    if len(text_history) > 20:
        text_history = text_history[-20:]

    # Does the user clearly mean the CURRENTLY-PLAYING song? If so we must force the
    # current song id even if the model guessed a (stale) title from earlier turns —
    # otherwise "lyrics of this song" returns the previous song's lyrics.
    _current_song_phrases = [
        "this song", "this track", "current song", "currently playing", "now playing",
        "the song playing", "playing now", "lagu ini", "lagu yang ini", "yang ini",
        "yang diputar", "sedang diputar", "lagu sekarang", "yang sekarang", "lagi diputar",
    ]
    _wants_current_song = any(p in user_message.lower() for p in _current_song_phrases)

    def tool_executor(tool_name, tool_input):
        if tool_name == "get_lyrics" and current_song_id:
            no_target = not tool_input.get("song_id") and not tool_input.get("title")
            # force current song when the user said "this song" (override stale title),
            # or when the model passed no target at all
            if _wants_current_song or no_target:
                print(f"[bot/chat] forcing current_song_id={current_song_id!r} into get_lyrics "
                      f"(wants_current={_wants_current_song}, had={tool_input!r})")
                tool_input["song_id"] = current_song_id
                tool_input.pop("title", None)
                tool_input.pop("artist", None)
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
            tools_called=json.dumps(_tools_called),
            bot_reply=(result.get("reply") or "")[:2000],
            songs_played=len(result.get("songs") or []),
        ))
        db.session.commit()

        return jsonify(result)
    except ValueError as e:
        return jsonify({"error": str(e)}), 503
    except Exception as e:
        app.logger.error(f"Bot error: {e}")
        return jsonify({"error": "An internal error occurred. Please try again."}), 500


# ================== ROUTES ==================

@app.route("/")
def index():
    # if already logged in, go straight to /home
    if "user_email" in session:
        return redirect(url_for("home_page"))
    # public landing page for logged-out visitors
    return render_template("landing.html", current_year=datetime.now().year)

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
            error = "Email and password are required."
            return render_template("signup.html", error=error)

        # check whether the email already exists
        existing = User.query.filter_by(email=email).first()
        if existing:
            error = "Email is already registered."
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

        # save to the database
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
        user.last_seen = datetime.now(timezone.utc)
        user.last_device = parse_device(request.user_agent.string or "")
        db.session.add(UserSession(user_id=user.id))
        db.session.commit()

        # auto-login lalu ke /home
        session["user_email"] = user.email
        return redirect(url_for("home_page"))

    # first GET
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

# fetch the artist profile that was previously created
    profiles = ArtistProfile.query.filter(ArtistProfile.name.in_(artist_names)).all()
    profile_by_name = {p.name: p for p in profiles}

    artist_results = []
    for name in artist_names:
        if not name:
            continue

        profile = profile_by_name.get(name)

    # fallback cover: grab any song from this artist that has a cover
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

    # playlist_results can be filled later; empty is fine for now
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
            error = "Email/username and password are required."
            return render_template("login.html", error=error)

        user = User.query.filter(
            or_(
                User.email == login_id,
                db.func.lower(User.display_name) == login_id,
            )
        ).first()

        if not user or not check_password_hash(user.password, password):
            error = "Incorrect email/username or password."
            return render_template("login.html", error=error)

        user.last_login = datetime.now(timezone.utc)
        user.last_seen = datetime.now(timezone.utc)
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

    # admin only
    if user.role != "admin":
        return redirect(url_for("home_page"))

    # ====== GLOBAL STATS BASED ON THE SONG TABLE ======
    total_songs = Song.query.count()

    # total artist unik
    total_artists = (
        db.session.query(func.count(func.distinct(Song.artist)))
        .scalar()
        or 0
    )

    # total unique albums (non-NULL / non-empty)
    total_albums = (
        db.session.query(func.count(func.distinct(Song.album)))
        .scalar()
        or 0
    )

    # the most recently added songs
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
    total_dur_ms     = db.session.query(func.sum(PlayHistory.duration_played_ms))\
                         .filter(PlayHistory.duration_played_ms.isnot(None)).scalar() or 0
    total_listen_hours = round(total_dur_ms / 3_600_000, 1)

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
        total_listen_hours=total_listen_hours,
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

    songs = Song.query.order_by(Song.created_at.desc()).all()

    download_counts_raw = (
        db.session.query(DownloadLog.song_id, func.count(DownloadLog.id).label("cnt"))
        .filter(DownloadLog.song_id.isnot(None))
        .group_by(DownloadLog.song_id)
        .all()
    )
    download_counts = {row.song_id: row.cnt for row in download_counts_raw}

    genres = [
        row[0] for row in
        db.session.query(Song.genre)
        .filter(Song.genre.isnot(None), Song.genre != "")
        .distinct()
        .order_by(Song.genre)
        .all()
    ]

    return render_template(
        "admin_view_all_song.html",
        current_user=user,
        songs=songs,
        download_counts=download_counts,
        genres=genres,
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
        # ============ READ FIELDS FROM THE FORM ============
        title = (request.form.get("title") or "").strip()
        artist = (request.form.get("artist") or "").strip()
        album  = (request.form.get("album") or "").strip()
        genre  = (request.form.get("genre") or "").strip()
        # "Other" lets the admin type a free-text genre in the genre_custom field.
        if genre == "Other":
            genre = (request.form.get("genre_custom") or "").strip() or "Other"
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
                errors.append("Year must be a number.")

        # ====== HANDLE AUDIO FILE (and automatic duration) ======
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

                # read duration automatically (if using mutagen)
                try:
                    info = MutagenFile(file_path)
                    if info is not None and info.info is not None:
                        duration_ms = int(info.info.length * 1000)
                except Exception as e:
                    print("Failed to read duration:", e)

                # try ID3 first
                _auto_lyrics = extract_lyrics_id3(file_path)


        # Genius fallback: if no lyrics from ID3 (or no audio), try Genius
        if not _auto_lyrics and not lyrics_form:
            _auto_lyrics = fetch_lyrics_genius(title, artist)

        # ====== HANDLE COVER (URL or file) ======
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
                errors.append("Unsupported cover image format.")
        elif cover_url_input:
            final_cover_url = cover_url_input

        if errors:
            # recompute next_song_code so the Song ID field stays filled
            next_index = db.session.query(func.max(Song.id)).scalar() or 0
            next_song_code = f"S{next_index + 1:03d}"
            return render_template(
                "admin_add_song.html",
                current_user=user,
                errors=errors,
                next_song_code=next_song_code,
            )

        # ====== SAVE TO DB (GLOBAL SONG, NO PLAYLIST) ======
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

        flash("Song added successfully.", "success")
        return redirect(url_for("admin_view_all_song"))

    # ============ GET METHOD: compute the next Song ID ============
    next_index = db.session.query(func.max(Song.id)).scalar() or 0
    next_song_code = f"S{next_index + 1:03d}"

    return render_template(
        "admin_add_song.html",
        current_user=user,
        next_song_code=next_song_code,
    )


@app.route("/admin/extract-youtube", methods=["POST"])
def admin_extract_youtube():
    user = get_current_user()
    if not user or user.role != "admin":
        return jsonify({"success": False, "error": "Unauthorized"}), 403

    data = request.get_json(silent=True) or {}
    yt_url = (data.get("url") or "").strip()
    if not yt_url:
        return jsonify({"success": False, "error": "No URL provided."}), 400

    try:
        import yt_dlp

        import sys as _sys
        import io as _io

        class _SilentLogger:
            def debug(self, msg): pass
            def info(self, msg): pass
            def warning(self, msg): pass
            def error(self, msg): pass

        _base_opts = {
            "quiet": True,
            "no_warnings": True,
            "logger": _SilentLogger(),
        }

        # Redirect stdout/stderr to in-memory buffers to avoid Windows charmap
        # encoding errors when yt-dlp writes Unicode characters to the console.
        _saved_out, _saved_err = _sys.stdout, _sys.stderr
        _sys.stdout = _sys.stderr = _io.StringIO()
        try:
            # Step 1: Extract metadata only (no download)
            with yt_dlp.YoutubeDL(_base_opts) as ydl:
                info = ydl.extract_info(yt_url, download=False)

            video_id    = info.get("id", "unknown")
            title       = (info.get("title") or "Untitled").strip()
            artist      = (info.get("uploader") or info.get("channel") or "Unknown Artist").strip()
            upload_date = info.get("upload_date", "")
            year        = int(upload_date[:4]) if upload_date and len(upload_date) >= 4 else None
            description = (info.get("description") or "").strip()
            thumbnail   = info.get("thumbnail") or ""
            duration_ms = int(info.get("duration", 0) * 1000) if info.get("duration") else None

            # Step 2: Download audio as mp3 via ffmpeg
            unique       = datetime.utcnow().strftime("%Y%m%d%H%M%S%f")
            base_name    = f"yt_{video_id}_{unique}"
            audio_folder = app.config["AUDIO_UPLOAD_FOLDER"]
            os.makedirs(audio_folder, exist_ok=True)

            dl_opts = {
                **_base_opts,
                "format": "bestaudio/best",
                "outtmpl": os.path.join(audio_folder, f"{base_name}.%(ext)s"),
                "postprocessors": [{
                    "key": "FFmpegExtractAudio",
                    "preferredcodec": "mp3",
                    "preferredquality": "192",
                }],
            }
            with yt_dlp.YoutubeDL(dl_opts) as ydl:
                ydl.download([yt_url])
        finally:
            _sys.stdout, _sys.stderr = _saved_out, _saved_err

        # Find the downloaded file (should be .mp3 with ffmpeg)
        import glob as _glob
        candidates = _glob.glob(os.path.join(audio_folder, f"{base_name}.*"))
        if not candidates:
            return jsonify({"success": False, "error": "Audio download failed — file not found."}), 500

        actual_filename = os.path.basename(candidates[0])
        audio_url_val   = url_for("serve_audio", filename=actual_filename)

        # Read duration from file if yt-dlp didn't provide it
        if not duration_ms:
            try:
                mut = MutagenFile(os.path.join(audio_folder, actual_filename))
                if mut and mut.info:
                    duration_ms = int(mut.info.length * 1000)
            except Exception:
                pass

        # Fetch lyrics via Genius (best-effort — never blocks the save)
        try:
            lyrics = fetch_lyrics_genius(title, artist) or None
        except Exception:
            lyrics = None

        # Step 3: Save song
        song = Song(
            title=title,
            artist=artist,
            album=artist,
            genre="Other",
            year=year,
            description=description or None,
            cover_url=thumbnail or None,
            audio_url=audio_url_val,
            duration_ms=duration_ms,
            lyrics=lyrics,
        )
        db.session.add(song)
        db.session.commit()
        get_or_create_artist_profile(artist)

        flash(f"'{title}' added from YouTube.", "success")
        return jsonify({
            "success": True,
            "song_id": song.id,
            "redirect": url_for("admin_view_all_song"),
        })

    except ImportError:
        return jsonify({"success": False, "error": "yt-dlp is not installed. Run: pip install yt-dlp"}), 500
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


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
        # "Other" lets the admin type a free-text genre in the genre_custom field.
        if genre == "Other":
            genre = (request.form.get("genre_custom") or "").strip() or "Other"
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
                errors.append("Year must be a number.")

        # parse mm:ss duration -> duration_ms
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
                    raise ValueError("Invalid duration format")

                if mins < 0 or secs < 0 or secs >= 60:
                    raise ValueError("Duration value out of range")

                total_seconds = mins * 60 + secs
                duration_ms = total_seconds * 1000
            except Exception:
                errors.append("Duration must be in mm:ss format, e.g. 3:45.")
        
            
        if errors:
            # re-render with the error message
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

        # only update audio_url if the field is filled
        if audio_url_raw:
            song.audio_url = audio_url_raw
        if cover_url:
            song.cover_url = cover_url
            
        song.description = description or None
        song.lyrics = lyrics_edit or None

        db.session.commit()
        get_or_create_artist_profile(artist)
        flash("Song updated successfully.", "success")
        return redirect(url_for("admin_view_all_song"))

    # GET: show the form with existing data
    return render_template(
        "admin_edit_song.html",
        current_user=user,
        song=song,
        errors=errors,
    )


@app.route("/admin/delete-song/<int:song_id>", methods=["POST"])
def admin_delete_song(song_id):
    """Delete a single song from the global library."""
    user = get_current_user()
    if not user:
        session.clear()
        return redirect(url_for("login"))

    if user.role != "admin":
        return redirect(url_for("home_page"))

    song = Song.query.get_or_404(song_id)

    # detach the song from all playlists first so the many-to-many relation stays clean
    for pl in list(song.playlists):
        pl.songs.remove(song)

    db.session.delete(song)
    db.session.commit()

    flash("Song deleted.", "success")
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

    # Fetch all unique artist names from the Song table (search/sort now client-side)
    all_song_artist_names = {
        name for (name,) in
        db.session.query(func.distinct(Song.artist))
        .filter(Song.artist.isnot(None), Song.artist != "").all()
        if name
    }

    # Auto-create an ArtistProfile for artists that do not have one yet
    existing_names = {p.name for p in ArtistProfile.query.filter(ArtistProfile.name.in_(all_song_artist_names)).all()}
    for name in all_song_artist_names - existing_names:
        db.session.add(ArtistProfile(name=name))
    if all_song_artist_names - existing_names:
        db.session.commit()

    artists = ArtistProfile.query.order_by(ArtistProfile.name.asc()).all()

    # Stats
    total_artists = ArtistProfile.query.count()
    artists_with_avatar = ArtistProfile.query.filter(ArtistProfile.avatar_url.isnot(None), ArtistProfile.avatar_url != "").count()
    artists_with_bio = ArtistProfile.query.filter(ArtistProfile.bio.isnot(None), ArtistProfile.bio != "").count()

    # Song count per artist
    song_counts_raw = db.session.query(Song.artist, func.count(Song.id).label("cnt")) \
        .filter(Song.artist.isnot(None)).group_by(Song.artist).all()
    song_count_map = {name: cnt for name, cnt in song_counts_raw}

    return render_template(
        "admin_artist.html",
        artists=artists,
        current_user=user,
        total_artists=total_artists,
        artists_with_avatar=artists_with_avatar,
        artists_with_bio=artists_with_bio,
        song_count_map=song_count_map,
        all_artist_ids=[a.id for a in artists],
    )


def _artist_source_video_id(artist_name):
    """Pull the YouTube video id from one of the artist's downloaded songs
    (audio files are named yt_<videoid>_<timestamp>.mp3). Video ids can contain
    underscores, so we strip the yt_ prefix and the trailing _<timestamp>.mp3."""
    song = (Song.query
            .filter(Song.artist == artist_name, Song.audio_url.like('%yt_%'))
            .first())
    if not song or not song.audio_url:
        return None
    import re as _re
    base = song.audio_url.split('/')[-1]
    m = _re.match(r'yt_(.+)_\d{10,}\.mp3$', base)
    return m.group(1) if m else None


def _fetch_youtube_artist(video_id, artist_name):
    """Resolve the artist's YouTube channel (via their own source video, which is
    an exact match; fuzzy name search only as a fallback) and return its avatar +
    bio. Returns {'avatar', 'bio', 'channel'} or None."""
    try:
        import yt_dlp, sys as _sys, io as _io

        class _SilentLogger:
            def debug(self, m): pass
            def info(self, m): pass
            def warning(self, m): pass
            def error(self, m): pass

        opts = {"quiet": True, "no_warnings": True, "logger": _SilentLogger(),
                "extract_flat": True, "playlist_items": "1"}

        # yt-dlp writes Unicode to the console → silence stdout/stderr on Windows
        _so, _se = _sys.stdout, _sys.stderr
        _sys.stdout = _sys.stderr = _io.StringIO()
        try:
            with yt_dlp.YoutubeDL(opts) as ydl:
                churl = None
                if video_id:
                    v = ydl.extract_info("https://www.youtube.com/watch?v=" + video_id,
                                         download=False) or {}
                    churl = v.get("channel_url") or v.get("uploader_url")
                if not churl and artist_name:
                    # fallback: fuzzy search (less reliable — may match a re-uploader)
                    r = ydl.extract_info("ytsearch1:" + artist_name, download=False) or {}
                    ent = (r.get("entries") or [None])[0] or {}
                    churl = ent.get("channel_url") or ent.get("uploader_url")
                ch = ydl.extract_info(churl, download=False) if churl else {}
        finally:
            _sys.stdout, _sys.stderr = _so, _se

        if not ch:
            return None
        thumbs = ch.get("thumbnails") or []
        return {
            "avatar": thumbs[-1]["url"] if thumbs else None,   # largest = original
            "bio": (ch.get("description") or "").strip(),
            "channel": ch.get("channel"),
        }
    except Exception as e:
        print(f"[fetch_youtube_artist] failed for {artist_name!r}: {e}")
        return None


@app.route("/admin/artists/<int:artist_id>/fetch-youtube", methods=["POST"])
def admin_fetch_artist_youtube(artist_id):
    """Fetch one artist's avatar + bio from their YouTube channel. Driven one at a
    time by the Library/Artist page button so the browser shows progress."""
    user = get_current_user()
    if not user or user.role != "admin":
        return jsonify({"ok": False, "status": "unauthorized"}), 403

    artist = ArtistProfile.query.get(artist_id)
    if not artist:
        return jsonify({"ok": False, "status": "not_found"}), 404

    force = request.args.get("force") == "1"
    had_avatar = bool((artist.avatar_url or "").strip())

    # "missing" pass skips artists that already have an avatar; force re-fetches all
    if had_avatar and not force:
        return jsonify({"ok": True, "status": "skipped"})

    vid = _artist_source_video_id(artist.name)
    info = _fetch_youtube_artist(vid, artist.name)
    if not info:
        return jsonify({"ok": True, "status": "not_found_on_youtube"})

    changed = False
    if info.get("avatar") and (force or not had_avatar):
        artist.avatar_url = info["avatar"]
        changed = True
    if info.get("bio") and (force or not (artist.bio or "").strip()):
        artist.bio = info["bio"]
        changed = True

    if changed:
        db.session.commit()
        return jsonify({"ok": True, "status": "replaced" if had_avatar else "filled",
                        "channel": info.get("channel")})
    return jsonify({"ok": True, "status": "no_change"})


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

    # find the artist profile by name; create it if it does not exist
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
            return render_template("edit_artist.html", current_user=user, artist=artist, error="Name is required.")

        # validasi unik
        exists = ArtistProfile.query.filter(
            func.lower(ArtistProfile.name) == name.lower(),
            ArtistProfile.id != artist.id
        ).first()
        if exists:
            return render_template("edit_artist.html", current_user=user, artist=artist, error="Artist name already exists.")

        if bio:
            import re as _re
            bio_sentences = [s for s in _re.split(r'[.!?]+(?:\s+|$)', bio.strip()) if s.strip()]
            if len(bio_sentences) > 10:
                return render_template("edit_artist.html", current_user=user, artist=artist, error="Bio maksimal 10 kalimat.")

        old_name = artist.name

        # update profile
        artist.name = name
        artist.avatar_url = avatar_url if avatar_url else None
        artist.bio = bio if bio else None

        # if the name changed, update all matching Song.artist
        if old_name != name:
            Song.query.filter(Song.artist == old_name).update({Song.artist: name})

        db.session.commit()
        flash("Artist updated successfully.", "success")
        return redirect(url_for("admin_artists"))

    return render_template("edit_artist.html", current_user=user, artist=artist)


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

    # --- search click-through: per query, top 5 clicked results ---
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
    # --- top 10 most-clicked artists from search ---
    top_searched_artists = (
        db.session.query(SearchClickLog.target_name, func.count(SearchClickLog.id).label("clicks"))
        .filter(SearchClickLog.target_type == "artist", SearchClickLog.target_name.isnot(None))
        .group_by(SearchClickLog.target_name)
        .order_by(func.count(SearchClickLog.id).desc())
        .limit(10).all()
    )

    # --- top 10 most-clicked songs from search ---
    top_searched_songs = (
        db.session.query(Song, func.count(SearchClickLog.id).label("search_clicks"))
        .join(SearchClickLog, SearchClickLog.song_id == Song.id)
        .filter(SearchClickLog.target_type == "song")
        .group_by(Song.id)
        .order_by(func.count(SearchClickLog.id).desc())
        .limit(10).all()
    )

    # --- top most-clicked genres from search ---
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
    # sort queries by total clicks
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

    # "From home" tables ranked by total LISTEN TIME of the clicked content (not click
    # count): take the set of songs/albums/genres clicked from home, then sum the
    # duration_played_ms of that content across all plays.
    _sum_ms = func.coalesce(func.sum(PlayHistory.duration_played_ms), 0)

    _home_song_ids = [sid for (sid,) in db.session.query(HomeClickLog.item_id)
                      .filter(HomeClickLog.item_type == "song", HomeClickLog.item_id.isnot(None)).distinct()]
    top_home_songs = (
        db.session.query(Song, _sum_ms.label("ms"))
        .outerjoin(PlayHistory, PlayHistory.song_id == Song.id)
        .filter(Song.id.in_(_home_song_ids))
        .group_by(Song.id).order_by(_sum_ms.desc()).limit(10).all()
    ) if _home_song_ids else []

    _home_albums = [n for (n,) in db.session.query(HomeClickLog.item_name)
                    .filter(HomeClickLog.item_type == "album", HomeClickLog.item_name.isnot(None)).distinct()]
    top_home_albums = (
        db.session.query(Song.album, _sum_ms.label("ms"))
        .outerjoin(PlayHistory, PlayHistory.song_id == Song.id)
        .filter(Song.album.in_(_home_albums))
        .group_by(Song.album).order_by(_sum_ms.desc()).limit(10).all()
    ) if _home_albums else []

    # Top genres by total listen time (global — all genres, not just home-clicked)
    top_genres_listen = (
        db.session.query(Song.genre, _sum_ms.label("ms"))
        .outerjoin(PlayHistory, PlayHistory.song_id == Song.id)
        .filter(Song.genre.isnot(None), Song.genre != "")
        .group_by(Song.genre).order_by(_sum_ms.desc()).limit(10).all()
    )

    # --- top visited artist / genre pages (from PageView) ---
    # Normalize the raw path before aggregating: strip the prefix + any #fragment / ?query,
    # then URL-decode. Fixes (AN1) encoded display names ('Osama%20llama' -> 'Osama llama',
    # '%E3%83%84%E3%83%A6' -> 'ツユ') and (AN2) split counts ('BCC Gaming' vs
    # 'BCC Gaming#albums' now merge into one row).
    def _page_name(path, prefix):
        name = path[len(prefix):] if path.startswith(prefix) else path
        name = name.split("#")[0].split("?")[0]
        return urllib.parse.unquote(name).strip()

    _artist_agg = {}
    for _path, _uid in (db.session.query(PageView.path, PageView.user_id)
                        .filter(PageView.path.like("/artist/%")).all()):
        _name = _page_name(_path, "/artist/")
        if not _name:
            continue
        a = _artist_agg.setdefault(_name, {"visits": 0, "users": set()})
        a["visits"] += 1
        a["users"].add(_uid)
    top_visited_artists = sorted(
        [(name, d["visits"], len(d["users"])) for name, d in _artist_agg.items()],
        key=lambda x: x[1], reverse=True,
    )[:10]

    _genre_agg = {}
    for (_path,) in (db.session.query(PageView.path)
                     .filter(PageView.path.like("/genre/%")).all()):
        _name = _page_name(_path, "/genre/")
        if not _name:
            continue
        _genre_agg[_name] = _genre_agg.get(_name, 0) + 1
    top_visited_genre_pages = sorted(
        _genre_agg.items(), key=lambda x: x[1], reverse=True,
    )[:10]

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

    # --- top 10 most played songs ---
    top_songs = (
        db.session.query(Song, func.count(PlayHistory.id).label("plays"))
        .join(PlayHistory, PlayHistory.song_id == Song.id)
        .group_by(Song.id)
        .order_by(func.count(PlayHistory.id).desc())
        .limit(10).all()
    )

    # --- top 10 songs added to playlists ---
    top_playlist_songs = (
        db.session.query(Song, func.count(playlist_song.c.playlist_id).label("added"))
        .join(playlist_song, playlist_song.c.song_id == Song.id)
        .group_by(Song.id)
        .order_by(func.count(playlist_song.c.playlist_id).desc())
        .limit(10).all()
    )

    # --- play source quality: source + completion rate ---
    play_source_quality = (
        db.session.query(
            PlayHistory.source,
            func.count(PlayHistory.id).label("total"),
            func.sum(case((PlayHistory.completed == True, 1), else_=0)).label("completed"),
        )
        .filter(PlayHistory.source.isnot(None))
        .group_by(PlayHistory.source)
        .order_by(func.count(PlayHistory.id).desc())
        .all()
    )

    # --- play trends: daily plays for last 30 days ---
    thirty_days_ago = datetime.now(timezone.utc) - timedelta(days=30)
    play_trends = (
        db.session.query(
            func.date(PlayHistory.played_at).label("day"),
            func.count(PlayHistory.id).label("plays"),
        )
        .filter(PlayHistory.played_at >= thirty_days_ago)
        .group_by(func.date(PlayHistory.played_at))
        .order_by(func.date(PlayHistory.played_at))
        .all()
    )

    # --- artist follow activity ---
    artist_follow_stats = (
        db.session.query(
            ArtistFollowLog.artist_name,
            func.sum(case((ArtistFollowLog.action == "follow", 1), else_=0)).label("follows"),
            func.sum(case((ArtistFollowLog.action == "unfollow", 1), else_=0)).label("unfollows"),
        )
        .group_by(ArtistFollowLog.artist_name)
        .order_by(func.sum(case((ArtistFollowLog.action == "follow", 1), else_=0)).desc())
        .limit(10).all()
    )

    # --- top played artists (by play events) — moved here from the Artists page ---
    top_played_artists = (
        db.session.query(Song.artist, func.count(PlayHistory.id).label("plays"))
        .join(PlayHistory, PlayHistory.song_id == Song.id)
        .filter(Song.artist.isnot(None), Song.artist != "")
        .group_by(Song.artist)
        .order_by(func.count(PlayHistory.id).desc())
        .limit(10).all()
    )

    # --- download analytics ---
    downloads_by_type = (
        db.session.query(DownloadLog.download_type, func.count(DownloadLog.id).label("count"))
        .group_by(DownloadLog.download_type)
        .order_by(func.count(DownloadLog.id).desc())
        .all()
    )
    top_downloaded_songs = (
        db.session.query(Song, func.count(DownloadLog.id).label("downloads"))
        .join(DownloadLog, DownloadLog.song_id == Song.id)
        .filter(DownloadLog.song_id.isnot(None))
        .group_by(Song.id)
        .order_by(func.count(DownloadLog.id).desc())
        .limit(10).all()
    )

    # --- bot analytics ---
    total_bot_chats = BotLog.query.count()
    bot_with_plays = db.session.query(func.count(BotLog.id)).filter(
        BotLog.songs_played.isnot(None), BotLog.songs_played > 0
    ).scalar() or 0
    bot_tool_raw = BotLog.query.with_entities(BotLog.tools_called).all()
    _bot_tool_counts = defaultdict(int)
    for (tc,) in bot_tool_raw:
        if tc:
            try:
                for t in json.loads(tc):
                    _bot_tool_counts[t] += 1
            except (json.JSONDecodeError, TypeError):
                for t in tc.split(","):
                    if t.strip():
                        _bot_tool_counts[t.strip()] += 1
    bot_top_tools = sorted(_bot_tool_counts.items(), key=lambda x: x[1], reverse=True)[:10]

    # --- user analytics (moved here from the Users page) ---
    from datetime import date as _date
    reg_days = []
    for i in range(6, -1, -1):
        d       = _date.today() - timedelta(days=i)
        d_start = datetime(d.year, d.month, d.day)
        d_end   = datetime(d.year, d.month, d.day, 23, 59, 59)
        count   = User.query.filter(User.created_at >= d_start, User.created_at <= d_end).count()
        reg_days.append({"label": d.strftime("%d/%m"), "count": count})

    power_users = (
        db.session.query(User, func.sum(PlayHistory.duration_played_ms).label("ms"))
        .join(PlayHistory, PlayHistory.user_id == User.id)
        .group_by(User.id).order_by(func.sum(PlayHistory.duration_played_ms).desc()).limit(5).all()
    )
    top_playlist_users = (
        db.session.query(User, func.count(Playlist.id).label("playlists"))
        .join(Playlist, Playlist.user_id == User.id)
        .group_by(User.id).order_by(func.count(Playlist.id).desc()).limit(5).all()
    )
    top_bot_users = (
        db.session.query(User, func.count(BotLog.id).label("chats"))
        .join(BotLog, BotLog.user_id == User.id)
        .group_by(User.id).order_by(func.count(BotLog.id).desc()).limit(5).all()
    )

    # ── Listen-through / retention (duration_played_ms vs song length) ──────────
    lt_rows = (
        db.session.query(PlayHistory.song_id, PlayHistory.duration_played_ms, Song.duration_ms)
        .join(Song, Song.id == PlayHistory.song_id)
        .filter(PlayHistory.duration_played_ms.isnot(None),
                Song.duration_ms.isnot(None), Song.duration_ms > 0)
        .all()
    )
    listen_buckets = [
        {"label": "0–10%",   "lo": 0.0,  "hi": 0.10, "count": 0},
        {"label": "10–25%",  "lo": 0.10, "hi": 0.25, "count": 0},
        {"label": "25–50%",  "lo": 0.25, "hi": 0.50, "count": 0},
        {"label": "50–75%",  "lo": 0.50, "hi": 0.75, "count": 0},
        {"label": "75–100%", "lo": 0.75, "hi": 1.01, "count": 0},
    ]
    _lt_sum = 0.0
    _per_song = defaultdict(lambda: {"sum": 0.0, "n": 0})
    for sid, dur, total in lt_rows:
        r = min(dur / total, 1.0)
        _lt_sum += r
        _per_song[sid]["sum"] += r
        _per_song[sid]["n"] += 1
        for b in listen_buckets:
            if b["lo"] <= r < b["hi"]:
                b["count"] += 1
                break
    listen_total = len(lt_rows)
    avg_listen_through = (_lt_sum / listen_total * 100) if listen_total else 0
    _song_map = {s.id: s for s in Song.query.all()}
    retention_songs = []
    for sid, d in _per_song.items():
        if d["n"] >= 3 and sid in _song_map:
            s = _song_map[sid]
            retention_songs.append({
                "title": s.title, "artist": s.artist or "",
                "avg": round(d["sum"] / d["n"] * 100, 1), "plays": d["n"],
            })
    retention_songs.sort(key=lambda x: x["avg"], reverse=True)

    # ── Listening history (reach + repeat distribution) ─────────────────────────
    lh_total          = ListeningHistory.query.count()
    lh_hidden         = ListeningHistory.query.filter_by(is_hidden=True).count()
    lh_distinct_songs = db.session.query(ListeningHistory.song_id).distinct().count()
    repeat_buckets = [
        {"label": "1 play", "lo": 1,  "hi": 1,        "count": 0},
        {"label": "2–3",    "lo": 2,  "hi": 3,        "count": 0},
        {"label": "4–10",   "lo": 4,  "hi": 10,       "count": 0},
        {"label": "10+",    "lo": 11, "hi": 10**9,    "count": 0},
    ]
    for (pc,) in db.session.query(ListeningHistory.play_count).all():
        pc = pc or 0
        for b in repeat_buckets:
            if b["lo"] <= pc <= b["hi"]:
                b["count"] += 1
                break
    top_repeat_songs = (
        db.session.query(Song, func.sum(ListeningHistory.play_count).label("pc"))
        .join(ListeningHistory, ListeningHistory.song_id == Song.id)
        .group_by(Song.id).order_by(func.sum(ListeningHistory.play_count).desc())
        .limit(10).all()
    )

    # ── Likes ───────────────────────────────────────────────────────────────────
    most_liked_songs = (
        db.session.query(Song, func.count(UserSongLike.song_id).label("likes"))
        .join(UserSongLike, UserSongLike.song_id == Song.id)
        .group_by(Song.id).order_by(func.count(UserSongLike.song_id).desc())
        .limit(10).all()
    )
    total_likes_now = UserSongLike.query.count()
    like_events     = SongLikeLog.query.filter_by(action="like").count()
    unlike_events   = SongLikeLog.query.filter_by(action="unlike").count()

    # ── Playlist add/remove churn (from the event log, not current membership) ──
    pl_add    = PlaylistLog.query.filter_by(action="add").count()
    pl_remove = PlaylistLog.query.filter_by(action="remove").count()
    pl_removal_rate = (pl_remove / (pl_add + pl_remove) * 100) if (pl_add + pl_remove) else 0
    most_removed_songs = (
        db.session.query(Song, func.count(PlaylistLog.id).label("removes"))
        .join(PlaylistLog, PlaylistLog.song_id == Song.id)
        .filter(PlaylistLog.action == "remove")
        .group_by(Song.id).order_by(func.count(PlaylistLog.id).desc())
        .limit(10).all()
    )
    # NULL source and the literal string "unknown" both mean "untracked" — merge them
    # into one bucket so the panel doesn't show two identical-looking "unknown" rows.
    _pl_src_agg = defaultdict(int)
    for _src, in db.session.query(PlaylistLog.source).filter(PlaylistLog.action == "add"):
        key = _src if (_src and _src != "unknown") else "unknown"
        _pl_src_agg[key] += 1
    pl_add_sources = sorted(_pl_src_agg.items(), key=lambda x: x[1], reverse=True)

    # ── Daily Recommendations: coverage, SVD-vs-content split, rec→play conversion ─
    rec_total   = DailyRecommendation.query.count()
    rec_days    = db.session.query(DailyRecommendation.rec_date).distinct().count()
    rec_users   = db.session.query(DailyRecommendation.user_id).distinct().count()
    rec_svd     = DailyRecommendation.query.filter_by(source="svd").count()
    rec_content = DailyRecommendation.query.filter_by(source="content").count()
    # latest play date per (user, song) — a rec "converts" if the user played that
    # song on/after the day it was recommended.
    play_last = {}
    for _uid, _sid, _pat in db.session.query(
            PlayHistory.user_id, PlayHistory.song_id, PlayHistory.played_at
    ).filter(PlayHistory.played_at.isnot(None)):
        _d = _pat.date() if hasattr(_pat, "date") else _pat
        _k = (_uid, _sid)
        if _k not in play_last or _d > play_last[_k]:
            play_last[_k] = _d
    rec_converted = rec_svd_conv = rec_content_conv = 0
    for _uid, _sid, _rdate, _src in db.session.query(
            DailyRecommendation.user_id, DailyRecommendation.song_id,
            DailyRecommendation.rec_date, DailyRecommendation.source):
        _last = play_last.get((_uid, _sid))
        if _last and _last >= _rdate:
            rec_converted += 1
            if _src == "svd":
                rec_svd_conv += 1
            elif _src == "content":
                rec_content_conv += 1
    rec_conv_rate         = (rec_converted / rec_total * 100) if rec_total else 0
    rec_svd_conv_rate     = (rec_svd_conv / rec_svd * 100) if rec_svd else 0
    rec_content_conv_rate = (rec_content_conv / rec_content * 100) if rec_content else 0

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
        top_genres_listen=top_genres_listen,
        top_visited_artists=top_visited_artists,
        top_visited_genre_pages=top_visited_genre_pages,
        zero_result_searches=zero_result_searches,
        play_source_breakdown=play_source_breakdown,
        top_songs=top_songs,
        top_playlist_songs=top_playlist_songs,
        play_source_quality=play_source_quality,
        play_trends=play_trends,
        artist_follow_stats=artist_follow_stats,
        top_played_artists=top_played_artists,
        downloads_by_type=downloads_by_type,
        top_downloaded_songs=top_downloaded_songs,
        total_bot_chats=total_bot_chats,
        bot_with_plays=bot_with_plays,
        bot_top_tools=bot_top_tools,
        reg_days=reg_days,
        power_users=power_users,
        top_playlist_users=top_playlist_users,
        top_bot_users=top_bot_users,
        # listen-through / retention
        avg_listen_through=avg_listen_through,
        listen_total=listen_total,
        listen_buckets=listen_buckets,
        retention_songs=retention_songs,
        # listening history
        lh_total=lh_total,
        lh_hidden=lh_hidden,
        lh_distinct_songs=lh_distinct_songs,
        repeat_buckets=repeat_buckets,
        top_repeat_songs=top_repeat_songs,
        # likes
        most_liked_songs=most_liked_songs,
        total_likes_now=total_likes_now,
        like_events=like_events,
        unlike_events=unlike_events,
        # playlist churn
        pl_add=pl_add,
        pl_remove=pl_remove,
        pl_removal_rate=pl_removal_rate,
        most_removed_songs=most_removed_songs,
        pl_add_sources=pl_add_sources,
        # daily recommendations
        rec_total=rec_total,
        rec_days=rec_days,
        rec_users=rec_users,
        rec_svd=rec_svd,
        rec_content=rec_content,
        rec_converted=rec_converted,
        rec_conv_rate=rec_conv_rate,
        rec_svd_conv=rec_svd_conv,
        rec_svd_conv_rate=rec_svd_conv_rate,
        rec_content_conv=rec_content_conv,
        rec_content_conv_rate=rec_content_conv_rate,
    )


@app.route("/admin/users")
def admin_users():
    user = get_current_user()
    if not user:
        session.clear()
        return redirect(url_for("login"))
    if user.role != "admin":
        return redirect(url_for("home_page"))

    from datetime import timedelta

    cutoff_month = datetime.now() - timedelta(days=30)

    users = User.query.order_by(User.created_at.desc()).all()

    def naive(dt):
        return dt.replace(tzinfo=None) if dt and dt.tzinfo else dt

    # "Online now" = the user's tab pinged us recently (heartbeat). Every open tab
    # sends /api/track/heartbeat on a timer, so a live tab keeps last_seen fresh; a
    # closed tab stops pinging (and fires an offline beacon), and logout pushes
    # last_seen into the past — all three flip the user to offline. The window is a
    # few heartbeat intervals to tolerate background-tab timer throttling.
    online_cutoff = naive(datetime.now(timezone.utc)) - timedelta(seconds=ONLINE_WINDOW_SECONDS)

    def _is_online(u):
        ls = naive(u.last_seen)
        return ls is not None and ls >= online_cutoff

    online_user_ids = {u.id for u in users if _is_online(u)}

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

    new_this_month = sum(
        1 for u in users
        if u.created_at is not None and naive(u.created_at) >= cutoff_month
    )

    return render_template(
        "admin_users.html",
        current_user=user,
        user_stats=user_stats,
        total_users=total_users,
        active_count=active_count,
        new_this_month=new_this_month,
    )






@app.route("/admin/library-health")
def admin_library_health():
    user = get_current_user()
    if not user:
        session.clear()
        return redirect(url_for("login"))
    if user.role != "admin":
        return redirect(url_for("home_page"))

    # Every Song attribute we care about. (attr, label, critical?)
    # "critical" = breaks playback / core identity → audio, title, artist.
    CHECK_DEFS = [
        ("audio_url",   "Audio",       True),   # no audio = unplayable
        ("title",       "Title",       True),
        ("artist",      "Artist",      True),
        ("cover_url",   "Cover",       False),
        ("duration_ms", "Duration",    False),
        ("album",       "Album",       False),
        ("genre",       "Genre",       False),
        ("year",        "Year",        False),
        ("description", "Description", False),
        ("lyrics",      "Lyrics",      False),
    ]

    def _missing(v):
        return v is None or (isinstance(v, str) and not v.strip())

    songs = Song.query.order_by(Song.title).all()
    total_songs = len(songs)

    check_counts = {attr: 0 for attr, _, _ in CHECK_DEFS}
    flagged = []
    for s in songs:
        issues = [(attr, label, crit) for attr, label, crit in CHECK_DEFS if _missing(getattr(s, attr))]
        if issues:
            for attr, _, _ in issues:
                check_counts[attr] += 1
            flagged.append({
                "song": s,
                "issues": [{"label": label, "critical": crit} for _, label, crit in issues],
                "issue_keys": [attr for attr, _, _ in issues],   # for per-attribute filter chips
                                                                 # (NOT "keys" — shadows dict.keys in Jinja)
                "critical": any(crit for _, _, crit in issues),
            })

    # critical songs first, then most issues, then title
    flagged.sort(key=lambda f: (not f["critical"], -len(f["issues"]), (f["song"].title or "").lower()))

    checks = [{
        "attr": attr,
        "label": label,
        "critical": crit,
        "count": check_counts[attr],
        "pct": (check_counts[attr] / total_songs * 100) if total_songs else 0,
    } for attr, label, crit in CHECK_DEFS]

    songs_with_issues = len(flagged)
    critical_count    = sum(1 for f in flagged if f["critical"])
    clean_count       = total_songs - songs_with_issues

    return render_template(
        "admin_library_health.html",
        current_user=user,
        total_songs=total_songs,
        checks=checks,
        flagged=flagged,
        songs_with_issues=songs_with_issues,
        critical_count=critical_count,
        clean_count=clean_count,
        genius_enabled=bool(GENIUS_API_KEY),
        all_song_ids=[s.id for s in songs],
    )


@app.route("/admin/song/<int:song_id>/fetch-lyrics", methods=["POST"])
def admin_fetch_lyrics(song_id):
    """Fetch lyrics for a single song from Genius. Driven one-at-a-time by the
    Library Health "fill missing lyrics" button so the browser can show progress
    and survive partial failures instead of one giant blocking request."""
    user = get_current_user()
    if not user or user.role != "admin":
        return jsonify({"ok": False, "status": "unauthorized"}), 403

    if not GENIUS_API_KEY:
        return jsonify({"ok": False, "status": "no_api_key"}), 400

    # force=1 (the "replace all" button) re-fetches even when lyrics already exist
    force = request.args.get("force") == "1"

    song = Song.query.get(song_id)
    if not song:
        return jsonify({"ok": False, "status": "not_found"}), 404

    had_lyrics = bool(song.lyrics and song.lyrics.strip())

    # Already has lyrics → skip (idempotent), UNLESS force is set.
    if had_lyrics and not force:
        return jsonify({"ok": True, "status": "skipped"})

    lyrics = fetch_lyrics_genius(song.title, song.artist)
    if lyrics:
        song.lyrics = lyrics
        db.session.commit()
        return jsonify({"ok": True, "status": "replaced" if had_lyrics else "filled", "chars": len(lyrics)})

    # Genius had no match — never wipe what's already there on a miss.
    return jsonify({"ok": True, "status": "not_found_on_genius"})


@app.route("/api/song/<int:song_id>/lyrics")
def api_song_lyrics(song_id):
    """Plain lyrics for the in-player lyrics panel (static view, no timing)."""
    user = get_current_user()
    if not user:
        return jsonify({"ok": False, "error": "unauthorized"}), 401
    song = Song.query.get(song_id)
    if not song:
        return jsonify({"ok": False, "error": "not_found"}), 404
    return jsonify({
        "ok": True,
        "song_id": song.id,
        "title": song.title,
        "artist": song.artist,
        "lyrics": (song.lyrics or "").strip() or None,
    })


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

    # Resolve a display cover for each playlist: explicit cover_url, else the first
    # song's cover (mirrors playlist_page_by_id), else None → template uses default.
    # Also stash a song count for the card subtitle. Transient attrs (not persisted).
    for pl in user_playlists:
        first_song = pl.songs.order_by(Song.id.asc()).first()
        pl.song_count = pl.songs.count()
        if pl.cover_url:
            pl.display_cover = pl.cover_url
        elif first_song and first_song.cover_url:
            pl.display_cover = first_song.cover_url
        else:
            pl.display_cover = None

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

    # Top song = the one the user LISTENED to longest (total duration), not most started.
    _hidden_ids = {h.song_id for h in
                   ListeningHistory.query.filter_by(user_id=user.id, is_hidden=True).all()}
    top_song = None
    for sid, _ms in (db.session.query(PlayHistory.song_id, func.sum(PlayHistory.duration_played_ms))
                     .filter(PlayHistory.user_id == user.id)
                     .group_by(PlayHistory.song_id)
                     .order_by(func.sum(PlayHistory.duration_played_ms).desc()).all()):
        if sid not in _hidden_ids:
            top_song = Song.query.get(sid)
            break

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
    # PlaylistLog rows are disposable analytics — drop them with the playlist so
    # they don't orphan (the FK has no cascade). The playlist_song links are
    # cleaned up automatically by SQLAlchemy via the secondary table.
    PlaylistLog.query.filter_by(playlist_id=playlist.id).delete()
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

    # DELETE → also delete all playlists inside this folder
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
    # personal recommendations based on the user's playlists (using a hash map)
    recommended_songs = get_recommended_songs_for_user(user, limit=30)
    # SVD collaborative filtering — "Daily Recommendations"
    # ?refresh=1 forces regeneration of today's snapshot (for testing the model)
    # Gate: only show daily recommendations once the account is at least 1 day old,
    # so brand-new users (with no listening history yet) don't get a cold-start section.
    _created = user.created_at
    if _created is not None and _created.tzinfo is None:
        _created = _created.replace(tzinfo=timezone.utc)
    account_age_ok = _created is not None and (datetime.now(timezone.utc) - _created) >= timedelta(days=1)
    _force_rec = request.args.get("refresh") in ("1", "true", "yes")
    if account_age_ok:
        daily_recommendations = get_daily_recommendations(user, limit=20, force_refresh=_force_rec)
    else:
        daily_recommendations = []
    random_songs = Song.query.order_by(func.random()).limit(20).all()
    # grab one primary recommended song (e.g. for a hero section)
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
        
    # ==== GENRES (top 10 by song count) ====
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
        daily_recommendations=daily_recommendations,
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

    # "show all" version (no limit)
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

    # use the many-to-many relation
    songs = (
        playlist.songs
        .order_by(Song.id.asc())   # stable order; id ASC ≈ upload order, and the
        .all()                      # frontend reuses data-id to insert new rows in place
    )

    song_count = len(songs)

    total_duration_ms = sum(s.duration_ms or 0 for s in songs)
    total_minutes = total_duration_ms // 60000
    total_seconds = (total_duration_ms // 1000) % 60

    # Duration label
    if song_count == 0 or total_duration_ms == 0:
        duration_label = "0 min"
    else:
        if total_minutes:
            duration_label = f"{total_minutes} min"
        else:
            duration_label = f"{total_seconds}s"

    # Tentukan cover:
    if playlist.cover_url:
        # Already contains url_for("serve_cover", filename=...)
        cover_url = playlist.cover_url
    elif song_count > 0 and songs[0].cover_url:
        # Use the first song's cover (also already a full URL)
        cover_url = songs[0].cover_url
    else:
        # DON'T set a default in Python; let the template handle it
        cover_url = None

    # Song recommendations based on the artists & genres in this playlist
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


# Backward-compat (old name-based URL) → redirect to the ID-based URL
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
    """Core remove logic shared by ID- and name-based routes."""
    song = Song.query.get(song_id)
    if not song:
        return False

    # many-to-many, lazy="dynamic" or list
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


# NOTE: the legacy name-based remove route (/playlist/<name>/remove-song/<id>) was
# removed — playlist names aren't stable across renames, which broke the table-row
# "×" after an in-session rename. All callers now use remove_song_from_playlist_by_id.



    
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


# NOTE: the legacy name-based cover-upload route (/playlist/<name>/upload-cover) was
# removed for the same reason as the remove route above. All callers now use
# upload_playlist_cover_by_id.




@app.route("/song/<int:song_id>")
def song_page(song_id):
    user = get_current_user()
    if not user:
        session.clear()
        return redirect(url_for("login"))

    # ==== data for the sidebar (same as home / library) ====
    root_playlists = get_root_playlists(user.id)
    folders = Folder.query.filter_by(user_id=user.id).all()

    # ==== fetch the song; DON'T use get_or_404 so we can handle a custom case ====
    song = Song.query.get(song_id)

    # ==== if the song was deleted / not found ====
    if song is None:
        return render_template(
            "song_removed.html",
            current_user=user,
            root_playlists=root_playlists,
            folders=folders,
            missing_song_id=song_id,
            message=(
                "Sorry, the song you are looking for was removed for various reasons "
                "or because it was deemed to violate our policy."
            ),
        ), 404

    # ==== duration (if the song still exists) ====
    total_seconds = (song.duration_ms or 0) // 1000
    minutes = total_seconds // 60
    seconds = total_seconds % 60

    # ==== other songs by the same artist (More by…) ====
    more_songs = (
        Song.query
        .filter(Song.artist == song.artist, Song.id != song.id)
        .order_by(Song.created_at.desc())
        .limit(10)
        .all()
    )

    # ==== render the song detail as usual ====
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

    # ✅ build UI data: playlist cover -> first song's cover -> default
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
        # mark offline immediately for the admin presence view
        user.last_seen = datetime.now(timezone.utc) - timedelta(minutes=10)
        db.session.commit()
    session.clear()
    return redirect(url_for("index"))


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
    # Match the order shown on the playlist page (playlist_page_by_id) so
    # "Add all to queue" enqueues songs in the same order the user sees (Song.id ASC).
    ordered = pl.songs.order_by(Song.id.asc())
    return jsonify({"ok": True, "songs": [pack(s) for s in ordered]})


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
    """Add a new column to an existing table (SQLite does not support ALTER TABLE ADD COLUMN IF NOT EXISTS)."""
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
        add_col("user", "last_seen", "DATETIME")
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

        # search_click_log: song_id needs to be nullable (for artist clicks)
        # SQLite can't ALTER COLUMN, so recreate the table if song_id is still NOT NULL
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
