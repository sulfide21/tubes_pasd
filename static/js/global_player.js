document.addEventListener("DOMContentLoaded", function () {


  class Node {
    constructor(track) {
      this.track = track; // {id, title, artist, audio_url, cover_url}
      this.prev = null;
      this.next = null;
    }
  }

  
  // ===================== DOUBLY LINKED LIST (QUEUE PLAYER) =====================
  class DoublyLinkedList {
    constructor() {
      this.head = null;
      this.tail = null;
    }

    push(track) {
      const node = new Node(track);
      if (!this.head) {
        this.head = this.tail = node;
      } else {
        node.prev = this.tail;
        this.tail.next = node;
        this.tail = node;
      }
      return node;
    }

    clear() {
      this.head = this.tail = null;
    }

    toArray() {
      const arr = [];
      let cur = this.head;
      while (cur) {
        arr.push(cur.track);
        cur = cur.next;
      }
      return arr;
    }

    getNodeAt(index) {
      let cur = this.head;
      let i = 0;
      while (cur && i < index) {
        cur = cur.next;
        i++;
      }
      return cur || null;
    }

    indexOfNode(node) {
      let cur = this.head;
      let i = 0;
      while (cur) {
        if (cur === node) return i;
        cur = cur.next;
        i++;
      }
      return -1;
    }

    findNodeByTrackId(songId) {
      const target = String(songId);
      let cur = this.head;
      while (cur) {
        const t = cur.track;
        if (t && t.id != null && String(t.id) === target) return cur;
        cur = cur.next;
      }
      return null;
    }

    insertAfter(refNode, track) {
      if (!refNode) return this.push(track);
      const node = new Node(track);
      const next = refNode.next;
      node.prev = refNode;
      node.next = next;
      refNode.next = node;
      if (next) next.prev = node;
      else this.tail = node;
      return node;
    }

    removeNode(node) {
      if (!node) return false;

      const prev = node.prev;
      const next = node.next;

      if (prev) prev.next = next;
      else this.head = next;

      if (next) next.prev = prev;
      else this.tail = prev;

      node.prev = null;
      node.next = null;
      return true;
    }
  }

  // ============= STACK =================

  class Stack {
    constructor(maxSize = 50) {
      this.items = [];
      this.maxSize = maxSize;
    }

    push(item) {
      this.items.push(item);
      if (this.items.length > this.maxSize) {
        this.items.shift();
      }
    }

    pop() {
      if (this.items.length === 0) return null;
      return this.items.pop();
    }

    peek() {
      if (this.items.length === 0) return null;
      return this.items[this.items.length - 1];
    }

    toArray() {
      return [...this.items].reverse();
    }

    isEmpty() {
      return this.items.length === 0;
    }
  }

  // ===================== HELPER KEY PER-USER =====================
  function getUserKey() {
    if (window.MyMusic && window.MyMusic.userKey != null) {
      return String(window.MyMusic.userKey);
    }
    return "anon";
  }

  function makeUserScopedKey(base) {
    return base + "_" + getUserKey();
  }

  // ===================== RIWAYAT PENCARIAN =====================
  const SEARCH_HISTORY_BASE_KEY = "mymusic_search_history_v1";
  let searchHistoryStack = new Stack(20);

  function getSearchHistoryKey() {
    return makeUserScopedKey(SEARCH_HISTORY_BASE_KEY);
  }

  function saveSearchHistory() {
    try {
      localStorage.setItem(
        getSearchHistoryKey(),
        JSON.stringify(searchHistoryStack.items)
      );
    } catch (e) {
      console.warn("Failed to save search history", e);
    }
  }

  function restoreSearchHistory() {
    try {
      const raw = localStorage.getItem(getSearchHistoryKey());
      if (!raw) return;
      const arr = JSON.parse(raw);
      searchHistoryStack.items = Array.isArray(arr) ? arr : [];
    } catch (e) {
      console.warn("Failed to restore search history", e);
    }
  }

  function clearSearchHistory() {
    searchHistoryStack.items = [];
    saveSearchHistory();

    if (typeof window.renderSearchHistorySection === "function") {
      window.renderSearchHistorySection();
    }
  }

  // ===================== RIWAYAT DENGAR LAGU =====================
  const LISTENING_HISTORY_BASE_KEY = "mymusic_listening_history_v1";
  let listeningHistoryStack = new Stack(30);

  function getListeningHistoryKey() {
    return makeUserScopedKey(LISTENING_HISTORY_BASE_KEY);
  }

  function saveListeningHistory() {
    try {
      const raw = JSON.stringify(listeningHistoryStack.items);
      localStorage.setItem(getListeningHistoryKey(), raw);
    } catch (e) {
      console.warn("Failed to save listening history", e);
    }
  }

  function restoreListeningHistory() {
    try {
      const raw = localStorage.getItem(getListeningHistoryKey());
      if (!raw) return;
      const arr = JSON.parse(raw);

      if (!Array.isArray(arr)) {
        listeningHistoryStack.items = [];
        return;
      }

      const seen = new Set();
      const deduped = [];

      // arr: lama → baru → iterasi mundur untuk ambil kemunculan terakhir
      for (let i = arr.length - 1; i >= 0; i--) {
        const item = arr[i];
        if (!item || item.id == null) continue;
        const key = String(item.id);
        if (seen.has(key)) continue;
        seen.add(key);
        deduped.push(item);
      }

      deduped.reverse(); 
      listeningHistoryStack.items = deduped;
    } catch (e) {
      console.warn("Failed to restore listening history", e);
      listeningHistoryStack.items = [];
    }
  }

  function pushListeningHistory(track) {
    const payload = {
      id: track.id,
      title: track.title,
      artist: track.artist,
      cover_url: track.cover_url || null,
      audio_url: track.audio_url || null,
    };

    // dedupe by id (keep latest)
    listeningHistoryStack.items = listeningHistoryStack.items.filter(
      (item) => String(item.id) !== String(payload.id)
    );

    listeningHistoryStack.push(payload);
    saveListeningHistory();
  }

  // --- API kecil ke global (window) ---
  function addSearchQuery(query) {
    if (!query) return;
    const top = searchHistoryStack.peek();
    if (!top || top.query !== query) {
      searchHistoryStack.push({ query, ts: Date.now() });
      saveSearchHistory();

      if (typeof window.renderSearchHistorySection === "function") {
        window.renderSearchHistorySection();
      }
    }
  }

  function getSearchHistoryArray() {
    return searchHistoryStack.toArray();
  }

  function getListeningHistoryArray() {
    const arr = listeningHistoryStack.toArray(); // terbaru → terlama
    const seen = new Set();
    const result = [];

    for (const item of arr) {
      if (!item || item.id == null) continue;
      const key = String(item.id);
      if (seen.has(key)) continue;
      seen.add(key);
      result.push(item);
    }

    return result;
  }

  function removeSearchHistoryItem(ts) {
    if (ts == null) return;

    // hapus 1 item berdasarkan ts (unik per entry)
    const target = String(ts);
    searchHistoryStack.items = searchHistoryStack.items.filter(
      (item) => String(item && item.ts) !== target
    );

    saveSearchHistory();

    if (typeof window.renderSearchHistorySection === "function") {
      window.renderSearchHistorySection();
    }
  }

  window.MusicHistory = {
    addSearchQuery,
    getSearchHistory: getSearchHistoryArray,
    getListeningHistory: getListeningHistoryArray,
    clearSearchHistory,
    removeSearchHistoryItem,
  };


  // ===================== GLOBAL PLAYER =====================

  function _logQueue(songId, action) {
    fetch("/api/track/queue", {
      method: "POST", credentials: "same-origin",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ song_id: songId, action }),
    }).catch(() => {});
  }

  function _deriveSource() {
    const p = window.location.pathname;
    if (p.startsWith("/playlist/"))   return "playlist";
    if (p.startsWith("/album"))       return "album";
    if (p.startsWith("/artist/"))     return "artist";
    if (p.startsWith("/genre/"))      return "genre";
    if (p.startsWith("/search"))      return "search";
    if (p.startsWith("/liked-songs")) return "liked";
    if (p.startsWith("/song/"))       return "song";
    if (p.startsWith("/songs"))       return "library";
    if (p.startsWith("/home"))        return "home";
    return "other";
  }

  function _deriveSourceLabel() {
    const p = window.location.pathname;
    if (p.startsWith("/playlist/"))   return "Playlist";
    if (p.startsWith("/album"))       return "Album";
    if (p.startsWith("/artist/"))     return "Artist";
    if (p.startsWith("/genre/"))      return "Genre";
    if (p.startsWith("/search"))      return "Search";
    if (p.startsWith("/liked-songs")) return "Liked Songs";
    if (p.startsWith("/home"))        return "Home";
    return "";
  }

  function _updateSourceLabelUI(label) {
    const el = document.getElementById("playerSourceLabel");
    if (!el) return;
    el.textContent = label ? "Playing from: " + label : "";
  }

  const audio    = document.getElementById("globalAudio");
  const titleEl  = document.querySelector(".player__track-title");
  const artistEl = document.querySelector(".player__track-artist");
  const coverEl  = document.querySelector(".player__cover");

  const progressBar  = document.querySelector(".player__progress");
  const progressFill = document.querySelector(".player__progress-fill");
  const volumeBar    = document.querySelector(".player__volume");
  const volumeFill   = document.querySelector(".player__volume-fill");
  const timeCurrent  = document.getElementById("playerTimeCurrent");
  const timeTotal    = document.getElementById("playerTimeTotal");

  function formatTime(secs) {
    if (!isFinite(secs) || secs < 0) return "0:00";
    const m = Math.floor(secs / 60);
    const s = Math.floor(secs % 60);
    return `${m}:${s.toString().padStart(2, "0")}`;
  }

  const btnLoop    = document.getElementById("btnLoop");
  const btnPrev    = document.getElementById("btnPrev");
  const btnPlay    = document.getElementById("btnPlay");
  const btnNext    = document.getElementById("btnNext");
  const btnShuffle = document.getElementById("btnShuffle");

  let shuffleActive = false;

  function toggleShuffle() {
    shuffleActive = !shuffleActive;
    if (btnShuffle) btnShuffle.classList.toggle('player__btn--loop-active', shuffleActive);
    window.dispatchEvent(new CustomEvent('player-shuffle-changed', { detail: { active: shuffleActive } }));
    if (shuffleActive) {
      setLoop("none");
    }
  }

  if (!audio) return;

  // prevent double init if this script is injected twice (SPA-ish)
  if (audio.dataset.gpInit === "1") return;
  audio.dataset.gpInit = "1";

  if (typeof audio.volume !== "number" || isNaN(audio.volume)) {
    audio.volume = 0.7;
  }
  if (volumeFill) {
    volumeFill.style.width = `${audio.volume * 100}%`;
  }

  const PLAYER_STATE_BASE_KEY = "mymusic_player_state_v1";
  function getPlayerStateKey() {
    return makeUserScopedKey(PLAYER_STATE_BASE_KEY);
  }

  const queue = new DoublyLinkedList();
  let currentNode = null;
  let loopMode = "none"; // "none" | "one" | "all"
  let _currentHistoryId = null;
  let _trackStartTime = null;
  let _sourceLabel = "";
  let _sourceOverride = null; // set by loadQueueFromTracks when opts.source is given (e.g. 'bot')
  let _lastPlayId = null;     // guard against a duplicate play of the same track (double-fire)
  let _lastPlayTs = 0;

  // ===================== HELPERS =====================
  function isPlayableTrack(track) {
    return !!(track && track.audio_url);
  }

  function getNextValidNode(startNode, direction) {
    let cur = startNode || null;
    const dir = direction === "prev" ? "prev" : "next";

    while (cur) {
      if (cur.track && isPlayableTrack(cur.track)) return cur;
      cur = cur[dir];
    }
    return null;
  }

  function setUI(track) {
    if (!track) return;
    if (titleEl)  titleEl.textContent  = track.title || "Song title";
    if (artistEl) artistEl.textContent = track.artist || "Artist name";

    if (coverEl) {
      if (track.cover_url) {
        coverEl.style.backgroundImage = `url('${track.cover_url}')`;
      } else {
        coverEl.style.backgroundImage = "";
      }
    }

    _updateMediaSession(track);
    window.dispatchEvent(new CustomEvent('player-song-changed', { detail: { id: track.id, title: track.title, artist: track.artist, cover_url: track.cover_url || '' } }));
    _dispatchQueueChanged();
  }

  function _updateMediaSession(track) {
    if (!('mediaSession' in navigator)) return;
    const artwork = track.cover_url
      ? [{ src: track.cover_url, sizes: '512x512', type: 'image/jpeg' }]
      : [];
    navigator.mediaSession.metadata = new MediaMetadata({
      title:  track.title  || 'Unknown Title',
      artist: track.artist || 'Unknown Artist',
      artwork,
    });
  }

  function updatePlayIcon() {
    if (!btnPlay) return;
    btnPlay.classList.toggle('is-playing', !audio.paused);
  }

  function updateLoopButtonUI() {
    if (!btnLoop) return;
    btnLoop.classList.toggle("player__btn--loop-active", loopMode !== "none");
    btnLoop.dataset.loopMode = loopMode;
  }

  function serializeState() {
    const tracks = queue.toArray();
    let currentIndex = -1;

    if (currentNode) {
      currentIndex = queue.indexOfNode(currentNode);
    }

    return {
      tracks,
      currentIndex,
      position: audio.currentTime || 0,
      playing: !audio.paused,
      loopMode,
      volume: audio.volume,
      sourceLabel: _sourceLabel,
      // so a playing playlist/album keeps its identity across reloads
      playContext: (window._getPlayContext && window._getPlayContext()) || null,
    };
  }

  function _readPlayerStateRaw() {
    const currentKey = getPlayerStateKey();
    const keysToTry = [
      currentKey,
      PLAYER_STATE_BASE_KEY + "_anon", // fallback if some pages missed userKey
      PLAYER_STATE_BASE_KEY,           // legacy
    ];

    for (const k of keysToTry) {
      try {
        const raw = localStorage.getItem(k);
        if (raw) return { raw, key: k, currentKey };
      } catch (_) {}
    }
    return { raw: null, key: null, currentKey };
  }

  function saveState() {
    try {
      const st = serializeState();
      const raw = JSON.stringify(st);
      localStorage.setItem(getPlayerStateKey(), raw);
    } catch (e) {
      console.warn("Failed to save player state", e);
    }
  }

  // throttle saveState on timeupdate
  let _lastSavedSecond = -1;

  function _maybeSaveOnTimeUpdate() {
    const sec = Math.floor(audio.currentTime || 0);
    if (sec <= 0) return;

    // every 3 seconds, but only once per second tick
    if (sec % 3 === 0 && sec !== _lastSavedSecond) {
      _lastSavedSecond = sec;
      saveState();
    }
  }

  function _safeSetCurrentTime(seconds) {
    const target = Number(seconds) || 0;

    // attempt immediately
    try {
      audio.currentTime = target;
      return;
    } catch (_) {}

    // fallback once metadata is ready
    const once = () => {
      audio.removeEventListener("loadedmetadata", once);
      try { audio.currentTime = target; } catch (_) {}
    };
    audio.addEventListener("loadedmetadata", once);
  }

  function rebuildFromState(st) {
    if (!st || !Array.isArray(st.tracks)) return;

    queue.clear();
    currentNode = null;

    st.tracks.forEach((t, idx) => {
      const node = queue.push(t);
      if (idx === st.currentIndex) currentNode = node;
    });

    loopMode = st.loopMode || "none";
    updateLoopButtonUI();

    _sourceLabel = st.sourceLabel || "";
    _updateSourceLabelUI(_sourceLabel);
    // stash the saved context for base_shell to pick up (it owns _playContext,
    // and its script runs after this one) — keeps a playlist queue in sync
    window.__restoredPlayContext = st.playContext || null;

    if (typeof st.volume === "number") {
      audio.volume = Math.min(Math.max(st.volume, 0), 1);
    } else {
      audio.volume = 0.7;
    }
    if (volumeFill) {
      volumeFill.style.width = `${audio.volume * 100}%`;
    }

    if (currentNode) {
      const t = currentNode.track;
      if (t && t.audio_url) {
        audio.pause();
        audio.src = t.audio_url || "";
        audio.load();

        _safeSetCurrentTime(st.position || 0);
        setUI(t);

        if (st.playing && audio.src) {
          audio.play().then(updatePlayIcon).catch(() => updatePlayIcon());
        } else {
          updatePlayIcon();
        }
      }
    }
  }

  function playNode(node, opts = {}) {
    if (!node) return;
    currentNode = node;

    const t = node.track;
    if (!t || !t.audio_url) return;

    // Guard against a double-fire: the same track asked to play again within 1s is a
    // duplicate click/event — ignore it so the audio doesn't restart and it isn't
    // re-logged (backend dedupes the count too; this stops the audible stutter).
    const _now = Date.now();
    if (t.id != null && _lastPlayId === t.id && (_now - _lastPlayTs) < 1000) {
      return;
    }
    _lastPlayId = t.id;
    _lastPlayTs = _now;

    const resumeTime =
      typeof opts.resumeTime === "number" && opts.resumeTime > 0
        ? opts.resumeTime
        : 0;
    const autoplay = opts.autoplay !== false; // default: true

    audio.pause();
    audio.src = t.audio_url;
    audio.load();

    _safeSetCurrentTime(resumeTime);
    setUI(t);

    if (autoplay) {
      audio
        .play()
        .then(() => {
          updatePlayIcon();
          saveState();
        })
        .catch((e) => {
          console.error("Failed to play track:", e);
          updatePlayIcon();
        });
    } else {
      audio.pause();
      updatePlayIcon();
      saveState();
    }

    pushListeningHistory(t);

    if (t.id != null) {
      // tandai lagu sebelumnya sebagai skip kalau belum selesai
      if (_currentHistoryId !== null) {
        const durMs = _trackStartTime ? Math.round((Date.now() - _trackStartTime)) : null;
        const prevId = _currentHistoryId;
        fetch("/api/track/complete", {
          method: "POST",
          credentials: "same-origin",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ history_id: prevId, completed: false, duration_played_ms: durMs }),
        }).catch(() => {});
        _currentHistoryId = null;
      }

      _trackStartTime = Date.now();
      fetch("/api/track/play", {
        method: "POST",
        credentials: "same-origin",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ song_id: t.id, source: t._isRec ? "recommendation" : (_sourceOverride || _deriveSource()) }),
      })
        .then(r => r.json())
        .then(d => {
          if (d.ok) {
            _currentHistoryId = d.history_id;
            if (typeof window.renderListeningHistorySection === "function") {
              window.renderListeningHistorySection();
            }
          }
        })
        .catch(() => {});
    }
  }

  function getQueueSnapshot() {
    return {
      tracks: queue.toArray(),
      currentIndex: currentNode ? queue.indexOfNode(currentNode) : -1,
    };
  }

  function jumpToIndex(index) {
    const node = queue.getNodeAt(index);
    if (node) playNode(node);
  }

  function _dispatchQueueChanged() {
    window.dispatchEvent(new CustomEvent('queue-changed'));
  }

  function loadQueueFromTracks(tracks, startIndex = 0, opts = {}) {
    queue.clear();
    currentNode = null;
    shuffleActive = false;
    if (btnShuffle) btnShuffle.classList.remove('player__btn--loop-active');

    tracks.forEach((t, idx) => {
      const node = queue.push(t);
      if (t.id) _logQueue(t.id, "add");
      if (idx === startIndex) currentNode = node;
    });

    _sourceLabel = opts.sourceLabel || _deriveSourceLabel();
    _updateSourceLabelUI(_sourceLabel);
    _sourceOverride = opts.source || null;

    if (!currentNode && queue.head) currentNode = queue.head;

    if (currentNode) playNode(currentNode, opts);
    else saveState();

    _dispatchQueueChanged();
  }

  function setLoop(mode) {
    loopMode = mode;
    updateLoopButtonUI();
    saveState();
    window.dispatchEvent(new CustomEvent('player-loop-mode-changed', { detail: { mode } }));
  }

  function toggleLoopMode() {
    if (loopMode === "none") setLoop("all");
    else if (loopMode === "all") setLoop("one");
    else setLoop("none");
    if (loopMode !== "none") {
      shuffleActive = false;
      if (btnShuffle) btnShuffle.classList.remove('player__btn--loop-active');
    }
  }

  function playNext() {
    if (!currentNode) return;

    if (loopMode === "one") {
      playNode(currentNode);
      return;
    }

    if (shuffleActive) {
      const allNodes = [];
      let n = queue.head;
      while (n) { if (n !== currentNode) allNodes.push(n); n = n.next; }
      if (allNodes.length) {
        playNode(allNodes[Math.floor(Math.random() * allNodes.length)]);
      } else {
        audio.pause();
        audio.currentTime = 0;
        updatePlayIcon();
        saveState();
      }
      return;
    }

    const candidate = getNextValidNode(currentNode.next, "next");

    if (candidate) {
      playNode(candidate);
    } else if (loopMode === "all" && queue.head) {
      const headValid = getNextValidNode(queue.head, "next");
      if (headValid) playNode(headValid);
      else {
        audio.pause();
        audio.currentTime = 0;
        updatePlayIcon();
        saveState();
      }
    } else {
      audio.pause();
      audio.currentTime = 0;
      updatePlayIcon();
      saveState();
    }
  }

  function playPrev() {
    if (!currentNode) return;

    if (audio.currentTime > 3) {
      playNode(currentNode);
      return;
    }

    const candidate = getNextValidNode(currentNode.prev, "prev");

    if (candidate) {
      playNode(candidate);
    } else if (loopMode === "all" && queue.tail) {
      const tailValid = getNextValidNode(queue.tail, "prev");
      if (tailValid) playNode(tailValid);
    }
  }

  function togglePlay() {
    if (!audio.src) return;

    if (audio.paused) {
      audio
        .play()
        .then(() => {
          updatePlayIcon();
          saveState();
        })
        .catch((e) => {
          console.error(e);
          updatePlayIcon();
        });
    } else {
      audio.pause();
      updatePlayIcon();
      saveState();
    }
  }

  // ===================== EVENT BINDING =====================
  if (btnLoop) {
    btnLoop.addEventListener("click", (e) => {
      e.preventDefault();
      e.stopPropagation();
      toggleLoopMode();
    });
  }

  if (btnShuffle) {
    btnShuffle.addEventListener("click", (e) => {
      e.preventDefault();
      e.stopPropagation();
      toggleShuffle();
    });
  }

  if (btnPlay) {
    btnPlay.addEventListener("click", (e) => {
      e.stopPropagation();
      togglePlay();
    });
  }

  if (btnPrev) {
    btnPrev.addEventListener("click", (e) => {
      e.stopPropagation();
      playPrev();
    });
  }

  if (btnNext) {
    btnNext.addEventListener("click", (e) => {
      e.stopPropagation();
      playNext();
    });
  }

  audio.addEventListener("timeupdate", () => {
    if (!audio.duration || !progressFill) return;
    const ratio = audio.currentTime / audio.duration;
    progressFill.style.width = `${ratio * 100}%`;
    if (timeCurrent) timeCurrent.textContent = formatTime(audio.currentTime);
    _maybeSaveOnTimeUpdate();
  });

  audio.addEventListener("durationchange", () => {
    if (timeTotal) timeTotal.textContent = formatTime(audio.duration);
  });

  audio.addEventListener("play", () => {
    updatePlayIcon();
    saveState();
  });

  audio.addEventListener("pause", () => {
    updatePlayIcon();
    saveState();
  });

  audio.addEventListener("ended", () => {
    // tandai lagu selesai diputar full
    if (_currentHistoryId !== null) {
      const durMs = _trackStartTime ? Math.round(Date.now() - _trackStartTime) : null;
      fetch("/api/track/complete", {
        method: "POST",
        credentials: "same-origin",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ history_id: _currentHistoryId, completed: true, duration_played_ms: durMs }),
      }).catch(() => {});
      _currentHistoryId = null;
    }

    if (loopMode === "one") {
      audio.currentTime = 0;
      audio.play().catch(() => {});
      return;
    }
    playNext();
  });

  window.addEventListener("beforeunload", saveState);

  // ===================== MEDIA SESSION API =====================
  if ('mediaSession' in navigator) {
    const ms = navigator.mediaSession;
    const _trySet = (action, fn) => { try { ms.setActionHandler(action, fn); } catch (_) {} };
    _trySet('play',          () => { audio.play().catch(() => {}); });
    _trySet('pause',         () => { audio.pause(); });
    _trySet('previoustrack', () => { playPrev(); });
    _trySet('nexttrack',     () => { playNext(); });
    _trySet('seekbackward',  (d) => { audio.currentTime = Math.max(0, audio.currentTime - (d?.seekOffset ?? 10)); });
    _trySet('seekforward',   (d) => { audio.currentTime = Math.min(audio.duration || Infinity, audio.currentTime + (d?.seekOffset ?? 10)); });
    _trySet('seekto',        (d) => { if (d?.seekTime != null) audio.currentTime = d.seekTime; });

    audio.addEventListener('play',  () => { ms.playbackState = 'playing'; });
    audio.addEventListener('pause', () => { ms.playbackState = 'paused';  });
  }

  // ===================== PROGRESS & VOLUME BAR INTERAKTIF =====================
  let isSeeking = false;
  let isAdjustingVolume = false;

  let wasPlayingBeforeSeek = false;

  function _getClientX(e) {
    if (!e) return 0;
    if (e.touches && e.touches[0]) return e.touches[0].clientX;
    if (e.changedTouches && e.changedTouches[0]) return e.changedTouches[0].clientX;
    return e.clientX;
  }

  function seekFromEvent(e) {
    if (!audio.duration || !progressBar) return;

    const rect = progressBar.getBoundingClientRect();
    const offsetX = _getClientX(e) - rect.left;
    const ratio = Math.min(Math.max(offsetX / rect.width, 0), 1);

    audio.currentTime = ratio * audio.duration;

    if (progressFill) {
      progressFill.style.width = `${ratio * 100}%`;
    }
  }

  function setVolumeFromEvent(e) {
    if (!volumeBar) return;

    const rect = volumeBar.getBoundingClientRect();
    const offsetX = _getClientX(e) - rect.left;
    let ratio = offsetX / rect.width;

    if (ratio < 0) ratio = 0;
    if (ratio > 1) ratio = 1;

    audio.volume = ratio;
    if (volumeFill) {
      volumeFill.style.width = `${ratio * 100}%`;
    }

    saveState();
  }

  if (progressBar) {
    // Click seek: pause briefly to avoid glitch/echo on some browsers
    progressBar.addEventListener("click", (e) => {
      e.preventDefault();
      e.stopPropagation();

      const wasPlaying = !audio.paused;
      if (wasPlaying) audio.pause();

      seekFromEvent(e);

      if (wasPlaying) audio.play().catch(() => {});
      saveState();
    });

    progressBar.addEventListener("mousedown", (e) => {
      e.preventDefault();
      e.stopPropagation();

      wasPlayingBeforeSeek = !audio.paused;
      audio.pause(); // critical: stop while dragging to prevent “echo”
      isSeeking = true;
      seekFromEvent(e);
    });

    document.addEventListener("mousemove", (e) => {
      if (!isSeeking) return;
      seekFromEvent(e);
    });

    document.addEventListener("mouseup", () => {
      if (!isSeeking) return;
      isSeeking = false;

      if (wasPlayingBeforeSeek) {
        audio.play().catch(() => {});
      }
      saveState();
    });

    // touch support
    progressBar.addEventListener("touchstart", (e) => {
      e.preventDefault();
      e.stopPropagation();

      wasPlayingBeforeSeek = !audio.paused;
      audio.pause();
      isSeeking = true;
      seekFromEvent(e);
    }, { passive: false });

    document.addEventListener("touchmove", (e) => {
      if (!isSeeking) return;
      seekFromEvent(e);
    }, { passive: false });

    document.addEventListener("touchend", () => {
      if (!isSeeking) return;
      isSeeking = false;

      if (wasPlayingBeforeSeek) {
        audio.play().catch(() => {});
      }
      saveState();
    });
  }

  if (volumeBar) {
    volumeBar.addEventListener("click", (e) => {
      e.preventDefault();
      e.stopPropagation();
      setVolumeFromEvent(e);
    });

    volumeBar.addEventListener("mousedown", (e) => {
      e.preventDefault();
      e.stopPropagation();
      isAdjustingVolume = true;
      setVolumeFromEvent(e);
    });

    document.addEventListener("mousemove", (e) => {
      if (!isAdjustingVolume) return;
      setVolumeFromEvent(e);
    });

    document.addEventListener("mouseup", () => {
      isAdjustingVolume = false;
    });

    // touch support
    volumeBar.addEventListener("touchstart", (e) => {
      e.preventDefault();
      e.stopPropagation();
      isAdjustingVolume = true;
      setVolumeFromEvent(e);
    }, { passive: false });

    document.addEventListener("touchmove", (e) => {
      if (!isAdjustingVolume) return;
      setVolumeFromEvent(e);
    }, { passive: false });

    document.addEventListener("touchend", () => {
      isAdjustingVolume = false;
    });
  }

  function getCurrentInfo() {
    if (!currentNode || !currentNode.track) return null;
    const t = currentNode.track;
    const idx = queue.indexOfNode(currentNode);

    return {
      id: t.id,
      title: t.title,
      artist: t.artist,
      index: idx,
      position: audio.currentTime || 0,
      playing: !audio.paused,
      loopMode,
      shuffleActive,
    };
  }

  // ===================== EXPOSE KE GLOBAL =====================
  window.AppPlayer = {
    playPlaylist(tracks, startIndex = 0, opts = {}) {
      if (!Array.isArray(tracks) || tracks.length === 0) return;
      loadQueueFromTracks(tracks, startIndex, opts || {});
    },

    playSingle(track) {
      if (!track || !track.audio_url) return;
      loadQueueFromTracks([track], 0, { autoplay: true, resumeTime: 0 });
    },

    removeFromQueueById(songId) {
      const node = queue.findNodeByTrackId(songId);
      if (!node) return false;
      const index = queue.indexOfNode(node);
      return this.removeFromQueueByIndex(index);
    },

    removeFromQueueByIndex(index) {
      const node = queue.getNodeAt(index);
      if (!node) return false;
      if (node.track && node.track.id) _logQueue(node.track.id, "remove");

      const wasCurrent = (node === currentNode);
      const wasPlaying = !audio.paused;

      let replacement = null;
      if (wasCurrent) {
        replacement =
          getNextValidNode(node.next, "next") ||
          getNextValidNode(node.prev, "prev");
      }

      queue.removeNode(node);

      if (wasCurrent) {
        currentNode = replacement;

        if (currentNode && isPlayableTrack(currentNode.track)) {
          playNode(currentNode, { autoplay: wasPlaying, resumeTime: 0 });
        } else {
          currentNode = null;
          audio.pause();
          audio.currentTime = 0;
          audio.src = "";
          updatePlayIcon();
          saveState();
        }
      } else {
        saveState();
      }

      _dispatchQueueChanged();
      return true;
    },

    addToQueue(tracks, opts = {}) {
      if (!Array.isArray(tracks) || tracks.length === 0) return;
      if (opts.source) _sourceOverride = opts.source;
      const wasEmpty = !queue.head;
      let ref = currentNode || queue.tail;
      tracks.forEach(t => {
        if (ref) {
          ref = queue.insertAfter(ref, t);
        } else {
          ref = queue.push(t);
        }
        if (t.id) _logQueue(t.id, "add");
      });
      if (wasEmpty) {
        currentNode = queue.head;
        if (currentNode) playNode(currentNode);
      } else {
        saveState();
      }
      _dispatchQueueChanged();
    },

    addToQueueNext(tracks) {
      if (!Array.isArray(tracks) || tracks.length === 0) return;
      let ref = currentNode || queue.tail;
      tracks.forEach(t => {
        const node = queue.insertAfter(ref, t);
        if (t.id) _logQueue(t.id, "add");
        ref = node;
      });
      if (!currentNode) {
        currentNode = queue.head;
        if (currentNode) playNode(currentNode);
      } else {
        saveState();
      }
      _dispatchQueueChanged();
    },

    // Rebuild the queue so it MIRRORS `tracks` (the playlist's current songs, in order)
    // WITHOUT interrupting playback — used to keep the live queue == the playlist when it
    // is edited while playing. The now-playing song keeps playing (we don't re-load audio);
    // every other node is rebuilt so the queue exactly matches the list, including any
    // drift (stray recs / removed songs) being wiped. The currently-playing node is
    // re-pointed to its match in the new list.
    // Cursor caveat: a song that sorts BEFORE the now-playing node sits in the
    // already-played portion, so it shows in "Next Up" only after the queue wraps / replay.
    syncQueue(tracks) {
      if (!Array.isArray(tracks)) return;
      const curId = currentNode?.track?.id;
      const hadCurrent = currentNode != null;
      queue.clear();
      let newCurrent = null;
      tracks.forEach(t => {
        const node = queue.push(t);
        if (newCurrent === null && curId != null && String(t.id) === String(curId)) {
          newCurrent = node;
        }
      });
      currentNode = hadCurrent ? (newCurrent || queue.head) : null;
      saveState();
      _dispatchQueueChanged();
    },

    setLoopMode(mode) {
      setLoop(mode);
    },

    setSourceLabel(label) {
      _sourceLabel = label || "";
      _updateSourceLabelUI(_sourceLabel);
    },

    jumpToIndex(index) { jumpToIndex(index); },
    getQueueSnapshot,

    clearRecommendations() {
      let cur = queue.head;
      while (cur) {
        const nxt = cur.next;
        if (cur.track?._isRec && cur !== currentNode) {
          queue.removeNode(cur);
        } else if (cur === currentNode && cur.track?._isRec) {
          cur.track._isRec = false;
        }
        cur = nxt;
      }
      saveState();
      _dispatchQueueChanged();
    },

    reorderQueue(fromIndex, toIndex) {
      if (fromIndex === toIndex) return;
      const tracks = queue.toArray();
      if (fromIndex < 0 || toIndex < 0 || fromIndex >= tracks.length || toIndex >= tracks.length) return;
      const currentId = currentNode?.track?.id != null ? String(currentNode.track.id) : null;
      const [moved] = tracks.splice(fromIndex, 1);
      tracks.splice(toIndex, 0, moved);
      queue.clear();
      currentNode = null;
      tracks.forEach(t => {
        const node = queue.push(t);
        if (currentId != null && t.id != null && String(t.id) === currentId) currentNode = node;
      });
      if (!currentNode && queue.head) currentNode = queue.head;
      saveState();
      _dispatchQueueChanged();
    },

    next: playNext,
    prev: playPrev,
    togglePlay,
    toggleLoop: toggleLoopMode,
    toggleShuffle,
    getLoopMode: () => loopMode,
    isShuffleActive: () => shuffleActive,
    getCurrentInfo,
  };

  // ===================== INIT DARI localStorage =====================
  restoreSearchHistory();
  restoreListeningHistory();

  if (typeof window.renderSearchHistorySection === "function") {
    window.renderSearchHistorySection();
  }

  if (typeof window.renderListeningHistorySection === "function") {
    window.renderListeningHistorySection();
  }

  // restore player state with fallback keys, then migrate to current key
  try {
    const { raw, key, currentKey } = _readPlayerStateRaw();
    if (raw) {
      const st = JSON.parse(raw);
      rebuildFromState(st);

      // migrate to current scoped key if it came from fallback
      if (key && currentKey && key !== currentKey) {
        try { localStorage.setItem(currentKey, raw); } catch (_) {}
      }
    } else {
      updatePlayIcon();
    }
  } catch (e) {
    console.warn("Failed to restore player state", e);
    updatePlayIcon();
  }

  updateLoopButtonUI();
});