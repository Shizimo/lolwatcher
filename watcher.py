"""League Watcher engine (no UI).

Accepts the ready check in every mode. While a phone is connected (phone.py)
it also passes champ select actions from the phone to the client.

Hard rule: never talk to the client while a game is loading or running.
As soon as the game phase starts or the game process exists, the engine
sleeps and only looks at the Windows process list (names only) until the
game process has ended. Then it wakes up and waits for the next match.
"""
from __future__ import annotations

import base64
import ctypes
import json
import os
import re
import ssl
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from ctypes import wintypes
from pathlib import Path

from texts import DD_LOCALE, LANGS, local, system_language, text, token

VERSION = "1.12.0"
# Update notice: the app only reads this file and compares locally. It sends nothing about itself
# (no version, no id) and never downloads or installs anything. UPDATE_PAGE is what the notice opens.
UPDATE_HOSTS = ("lolwatcher.com", "www.lolwatcher.com")
UPDATE_URL = "https://lolwatcher.com/version.json"
UPDATE_PAGE = "https://lolwatcher.com/"
UPDATE_EVERY = 6 * 3600   # seconds between checks while the app stays open
UPDATE_FIRST_DELAY = 3    # let the engine notice a running game before the first check
UPDATE_MAX_BYTES = 16384
GAME_EXE = "league of legends.exe"
CLIENT_EXES = {"leagueclientux.exe", "leagueclient.exe"}
DATA_DIR = Path(os.environ.get("LOCALAPPDATA", Path.home())) / "League Watcher"
SETTINGS_FILE = DATA_DIR / "settings.json"   # the one thing the app remembers: {"lang": "de" | "en"}
# Riot records the League install path here on every PC
RIOT_SETTINGS = Path(os.environ.get("PROGRAMDATA", r"C:\ProgramData")) / (
    r"Riot Games\Metadata\league_of_legends.live\league_of_legends.live.product_settings.yaml")
FALLBACK_INSTALLS = [Path(r"C:\Riot Games\League of Legends")]
HISTORY_MAX = 30

TICK_ACTIVE = 0.5         # seconds between client checks while waiting
TICK_IDLE = 2.0           # no client, or sleeping
SLEEP_NO_GAME_TIMEOUT = 180  # wake up if the game process never appeared

GAME_PHASES = {"GameStart", "InProgress", "Reconnect"}
NO_RUNE_MODES = {"CHERRY", "STRAWBERRY"}  # Arena, Swarm: no rune pages in champ select
PAGES_REFRESH = 10        # seconds between rune page reads while a phone is connected
LOCK_CONFIRM_PAUSES = (0, 0.15, 0.3, 0.5)  # seconds before each look at the client after a lock-in or ban
LOBBY_PHASES = {"None", "Lobby", "Matchmaking"}  # phone sees invitations / lobby here
# After the game (game process gone): the phone offers "play again", which the client accepts once the
# result screens are up (PreEndOfGame, EndOfGame)
POST_GAME_PHASES = {"WaitingForStats", "PreEndOfGame", "EndOfGame"}
PLAY_AGAIN_PHASES = {"PreEndOfGame", "EndOfGame"}
CARDS_RETRY = 1.0         # seconds between looks for the ARAM cards while the client lists none yet
LOBBY_REFRESH = 1.5       # seconds between lobby reads while a phone is connected
FRIENDS_REFRESH = 4       # seconds between friend list reads (only inside a lobby)
MODES_REFRESH = 600       # seconds between reads of the available game modes
# Everything the engine puts into words lives in texts.py (German and English). Here are only the keys.
MAP_GROUPS = (11, 12, 30)  # Summoner's Rift, Howling Abyss, Arena: own groups in the mode list
FRIEND_STATUS = {"outOfGame", "inQueue", "championSelect", "inGame", "spectating"}
FRIEND_BUSY = {"inQueue", "championSelect", "inGame"}
POSITIONS_LCU = ("TOP", "JUNGLE", "MIDDLE", "BOTTOM", "UTILITY", "FILL")
MODE_NAMES = {"CLASSIC", "ARAM", "KIWI", "CHERRY", "URF", "SWIFTPLAY"}
_CTX = ssl._create_unverified_context()  # client uses a self-signed cert on 127.0.0.1


# --------------------------------------------------------------------------- #
# Game process detection (reads process names only, opens no process)
# --------------------------------------------------------------------------- #
class _PROCESSENTRY32W(ctypes.Structure):
    _fields_ = [
        ("dwSize", wintypes.DWORD),
        ("cntUsage", wintypes.DWORD),
        ("th32ProcessID", wintypes.DWORD),
        ("th32DefaultHeapID", ctypes.c_size_t),
        ("th32ModuleID", wintypes.DWORD),
        ("cntThreads", wintypes.DWORD),
        ("th32ParentProcessID", wintypes.DWORD),
        ("pcPriClassBase", ctypes.c_long),
        ("dwFlags", wintypes.DWORD),
        ("szExeFile", ctypes.c_wchar * 260),
    ]


_k32 = ctypes.WinDLL("kernel32", use_last_error=True)
_k32.CreateToolhelp32Snapshot.argtypes = [wintypes.DWORD, wintypes.DWORD]
_k32.CreateToolhelp32Snapshot.restype = wintypes.HANDLE
_k32.Process32FirstW.argtypes = [wintypes.HANDLE, ctypes.POINTER(_PROCESSENTRY32W)]
_k32.Process32FirstW.restype = wintypes.BOOL
_k32.Process32NextW.argtypes = [wintypes.HANDLE, ctypes.POINTER(_PROCESSENTRY32W)]
_k32.Process32NextW.restype = wintypes.BOOL
_k32.CloseHandle.argtypes = [wintypes.HANDLE]
_INVALID_HANDLE = wintypes.HANDLE(-1).value


def running_processes(names: set[str]) -> set[str]:
    """Which of the given exe names (lower case) are running."""
    found: set[str] = set()
    snap = _k32.CreateToolhelp32Snapshot(0x2, 0)  # TH32CS_SNAPPROCESS
    if not snap or snap == _INVALID_HANDLE:
        return found
    try:
        entry = _PROCESSENTRY32W()
        entry.dwSize = ctypes.sizeof(entry)
        ok = _k32.Process32FirstW(snap, ctypes.byref(entry))
        while ok:
            name = entry.szExeFile.lower()
            if name in names:
                found.add(name)
            ok = _k32.Process32NextW(snap, ctypes.byref(entry))
    finally:
        _k32.CloseHandle(snap)
    return found


def game_running() -> bool:
    return bool(running_processes({GAME_EXE}))


# --------------------------------------------------------------------------- #
# League client API (localhost only)
# --------------------------------------------------------------------------- #
_lockfile_cache: dict = {"path": None, "checked": 0.0}


def find_lockfile() -> Path | None:
    """League's lockfile (exists only while the client runs). Install path is read
    from Riot's own settings file, so this works on any PC."""
    cached = _lockfile_cache["path"]
    if cached and cached.exists():
        return cached
    if time.time() - _lockfile_cache["checked"] < 5:  # don't re-scan more than every 5 s
        return None
    _lockfile_cache["checked"] = time.time()
    installs = []
    try:
        m = re.search(r'^product_install_full_path:\s*"?(.+?)"?\s*$',
                      RIOT_SETTINGS.read_text(encoding="utf-8"), re.MULTILINE)
        if m:
            installs.append(Path(m.group(1).replace("\\\\", "\\")))
    except OSError:
        pass
    for folder in installs + FALLBACK_INSTALLS:
        if (folder / "lockfile").exists():
            _lockfile_cache["path"] = folder / "lockfile"
            return _lockfile_cache["path"]
    return None


def lcu(method: str, path: str, body=None):
    """Returns (http_status, json_or_None). Status 0 = client not reachable."""
    lockfile = find_lockfile()
    if not lockfile:
        return 0, None
    try:
        _, _, port, pw, _ = lockfile.read_text(encoding="utf-8").strip().split(":")
    except (OSError, ValueError):
        return 0, None
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(f"https://127.0.0.1:{port}{path}", data=data, method=method)
    req.add_header("Authorization", "Basic " + base64.b64encode(f"riot:{pw}".encode()).decode())
    req.add_header("Accept", "application/json")
    if data is not None:
        req.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(req, context=_CTX, timeout=3) as r:
            body = r.read()
            return r.status, (json.loads(body) if body else None)
    except urllib.error.HTTPError as e:
        return e.code, None
    except Exception:
        return 0, None


# --------------------------------------------------------------------------- #
# Language (the only setting that is kept between starts)
# --------------------------------------------------------------------------- #
def saved_language() -> str | None:
    """The language chosen in the title bar last time, None if nothing (valid) is stored."""
    try:
        lang = json.loads(SETTINGS_FILE.read_text(encoding="utf-8")).get("lang")
    except (OSError, ValueError, AttributeError):
        return None
    return lang if lang in LANGS else None


def save_language(lang: str) -> bool:
    """Remembers the language for the next start. Called only when the user picks one in the window;
    Watcher.set_language() itself never writes, so demos and tests leave the file alone."""
    if lang not in LANGS:
        return False
    try:
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        SETTINGS_FILE.write_text(json.dumps({"lang": lang}), encoding="utf-8")
        return True
    except OSError:
        return False   # not writable: the choice still holds for this session


def start_language() -> str:
    """Language the app starts in: the remembered choice, otherwise the Windows display language."""
    return saved_language() or system_language()


# --------------------------------------------------------------------------- #
# Champion data (Riot's public Data Dragon, cached in data/)
# --------------------------------------------------------------------------- #
CATALOG_FORMAT = 6  # bump when the cached fields change


def load_catalog(lang: str = "de") -> dict:
    """Champions, summoner spells and runes from Data Dragon in one language, cached in DATA_DIR
    (one file per language).
    {"version": "15.1.1", "lang": "de", "champions": {key: [name, image id]},
     "spells": {key: [name, image id, [game modes]]},
     "runes": {id: [name, icon path]}}  — rune trees and keystones only; keys are ids as strings."""
    lang = lang if lang in LANGS else "de"
    locale = DD_LOCALE[lang]
    cache = DATA_DIR / f"champions.{lang}.json"
    get = lambda url: json.load(urllib.request.urlopen(url, timeout=10))
    cdn = "https://ddragon.leagueoflegends.com/cdn"
    try:
        cached = json.loads(cache.read_text(encoding="utf-8")) if cache.exists() else {}
    except (OSError, ValueError):
        cached = {}
    try:
        version = get("https://ddragon.leagueoflegends.com/api/versions.json")[0]
        if cached.get("version") != version or cached.get("format") != CATALOG_FORMAT:
            champs = get(f"{cdn}/{version}/data/{locale}/champion.json")["data"]
            spells = get(f"{cdn}/{version}/data/{locale}/summoner.json")["data"]
            styles = get(f"{cdn}/{version}/data/{locale}/runesReforged.json")
            runes = {}
            for style in styles:
                runes[str(style["id"])] = [style["name"], style["icon"]]
                for rune in (style.get("slots") or [{}])[0].get("runes", []):  # first row = keystones
                    runes[str(rune["id"])] = [rune["name"], rune["icon"]]
            cached = {
                "format": CATALOG_FORMAT,
                "version": version,
                "lang": lang,
                "champions": {c["key"]: [c["name"], c["id"]] for c in champs.values()},
                "spells": {s["key"]: [s["name"], s["id"], s.get("modes", [])] for s in spells.values()},
                "runes": runes,
            }
            DATA_DIR.mkdir(parents=True, exist_ok=True)
            cache.write_text(json.dumps(cached, ensure_ascii=False), encoding="utf-8")
            try:
                (DATA_DIR / "champions.json").unlink()  # cache file of versions before 1.10.0
            except OSError:
                pass
    except Exception:
        pass  # offline: last known data (or nothing)
    if "champions" not in cached:
        return {"version": "", "lang": lang, "champions": {}, "spells": {}, "runes": {}}
    cached.setdefault("lang", lang)
    cached.setdefault("spells", {})
    cached.setdefault("runes", {})
    return cached


# --------------------------------------------------------------------------- #
# Update notice (reads version.json from the website, compares locally)
# --------------------------------------------------------------------------- #
def parse_version(text) -> tuple[int, ...] | None:
    """"1.9.0" -> (1, 9, 0). None for anything that is not two to four plain numbers."""
    if not isinstance(text, str) or not re.fullmatch(r"\d{1,4}(\.\d{1,4}){1,3}", text):
        return None
    return tuple(int(part) for part in text.split("."))


def newer_version(payload: bytes, current: str = VERSION) -> str:
    """The version named in version.json if it is newer than this app, otherwise ""."""
    try:
        data = json.loads(payload.decode("utf-8"))
    except (ValueError, UnicodeDecodeError):
        return ""
    found = parse_version(data.get("version") if isinstance(data, dict) else None)
    mine = parse_version(current)
    if not found or not mine:
        return ""
    width = max(len(found), len(mine))
    pad = lambda v: v + (0,) * (width - len(v))
    return data["version"] if pad(found) > pad(mine) else ""


class _SameSiteRedirects(urllib.request.HTTPRedirectHandler):
    """Follows redirects only within the website over HTTPS (e.g. to www), nowhere else."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        target = urllib.parse.urlsplit(newurl)
        if target.scheme != "https" or target.hostname not in UPDATE_HOSTS:
            return None
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def check_update(url: str = UPDATE_URL, current: str = VERSION) -> str:
    """Newer version available on the website, or "" (also when offline or on any error).
    The certificate is verified. The request carries no version and no identifier."""
    if urllib.parse.urlsplit(url).scheme != "https":
        return ""
    opener = urllib.request.build_opener(_SameSiteRedirects())
    req = urllib.request.Request(url, headers={"User-Agent": "League Watcher", "Accept": "application/json"})
    try:
        with opener.open(req, timeout=5) as r:
            if r.status != 200:
                return ""
            return newer_version(r.read(UPDATE_MAX_BYTES + 1)[:UPDATE_MAX_BYTES], current)
    except Exception:
        return ""


# --------------------------------------------------------------------------- #
# Engine
# --------------------------------------------------------------------------- #
class Watcher:
    """Status keys: off, no_client, connecting, waiting, queue, ready, champ_select, sleeping."""

    def __init__(self, on_change=None, lang: str = "de"):
        self._on_change = on_change or (lambda state: None)
        self._lang = lang if lang in LANGS else "de"   # language of history entries and answers to the phone
        self._lock = threading.Lock()
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._run, name="watcher", daemon=True)
        self._update_thread = threading.Thread(target=self._update_loop, name="update", daemon=True)
        self._update = ""                      # newer version on the website ("" = none known)
        self._enabled = False                  # Watcher switch = accept matches automatically, off at start
        self._client = False                   # League client process running (process list only)
        self._status = "connecting"
        self._ready_response = ""              # my answer to the ready check: "None", "Accepted", "Declined"
        self._detail = 0                       # champion id of my champion in champ select (0 = none)
        self._history: list[dict] = []         # {"time", "key", "args", "kind"}: put into words when shown
        self._catalogs: dict[str, dict] = {}   # language -> champion data (load_catalog)
        # phone (see phone.py): last champ select session, only kept during champ select
        self._phone_active = False
        self._session: dict | None = None
        self._session_at = 0.0
        # pickable/bannable champion ids, ARAM cards and the game mode (None = not asked yet)
        self._choices: dict = _empty_choices()
        # phone outside champ select: invitations and own lobby (only read while a phone is connected)
        self._phase = ""                       # last gameflow phase from the client
        self._lobby: dict = {"invites": [], "lobby": None, "at": 0.0}
        self._summoner_names: dict = {}        # summoner id -> "Name#TAG" (inviters only)
        self._queue_names: dict = {}           # queue id -> name
        self._modes: dict = {"list": [], "at": 0.0}     # game modes that can be started now
        self._friends: dict = {"list": [], "at": 0.0}   # online friends (only while in a lobby)
        # per-run state
        self._sleep_since: float | None = None
        self._sleep_saw_game = False
        self._last_champ: int | None = None
        self._accepted_this_check = False

    # ---- public API -------------------------------------------------------
    def start(self, check_updates: bool = True):
        self._thread.start()
        if check_updates:
            self._update_thread.start()

    def stop(self):
        self._stop.set()
        self._thread.join(timeout=3)
        if self._update_thread.is_alive():
            self._update_thread.join(timeout=0.5)  # daemon: a request still in flight ends with the process

    def set_enabled(self, enabled: bool):
        """The Watcher switch: accept found matches automatically. The connection to the client does not
        depend on it (since 1.12.0): with the switch off the phone can accept or decline."""
        with self._lock:
            if self._enabled == enabled:
                return
            self._enabled = enabled
        self._event("ev.on" if enabled else "ev.off", "system")
        self._publish()

    @property
    def language(self) -> str:
        return self._lang

    def set_language(self, lang: str):
        """German or English for everything the engine puts into words. Nothing is written here (the
        window stores the choice with save_language()). The names of champions, spells and runes in the
        other language are loaded the first time it is chosen."""
        if lang not in LANGS:
            return
        with self._lock:
            if lang == self._lang:
                return
            self._lang = lang
        if lang not in self._catalogs:
            threading.Thread(target=self._load_catalog, args=(lang,), name="catalog", daemon=True).start()
        self._publish()

    def set_phone_active(self, active: bool):
        """Phone connected: also fetch the champion lists needed for picking."""
        with self._lock:
            self._phone_active = active

    def snapshot(self, lang: str | None = None) -> dict:
        """What the window shows, in the app's language (or the one asked for)."""
        lang = lang or self._lang
        with self._lock:
            state = {
                "version": VERSION,
                "lang": lang,
                "update": self._update,
                "enabled": self._enabled,
                "client": self._client,
                "status": self._status,
                "detail": self._detail,
                "history": list(self._history),
            }
        state["detail"] = self._name(state["detail"], lang) if state["detail"] else ""
        state["history"] = [self._entry(e, lang) for e in state["history"]]
        return state

    # ---- internals --------------------------------------------------------
    def _event(self, key: str, kind: str = "info", **args):
        """History entry: a key from texts.py plus what it names (champion id, spell ids, names)."""
        with self._lock:
            self._history.insert(0, {"time": time.strftime("%H:%M"), "key": key, "args": args, "kind": kind})
            del self._history[HISTORY_MAX:]

    def _entry(self, e: dict, lang: str) -> dict:
        args = {}
        for name, value in e["args"].items():
            if name == "champ":
                value = self._name(value, lang)
            elif name == "spells":
                spells = self._cat(lang).get("spells", {})
                value = " + ".join(spells.get(str(x), [str(x)])[0] for x in value)
            elif name == "roles":
                value = " + ".join(text(lang, f"role.{r}") for r in value)
            else:
                value = local(lang, value)
            args[name] = value
        return {"time": e["time"], "text": text(lang, e["key"], **args), "kind": e["kind"]}

    def _t(self, key: str, **args) -> str:
        return text(self._lang, key, **args)

    def _refused(self, code: int) -> str:
        return self._t("err.refused" if code else "err.no_conn")

    def _cat(self, lang: str | None = None) -> dict:
        """Champion data in the wanted language. While that one is still loading: the one already there."""
        cats = self._catalogs
        for candidate in (lang or self._lang, *LANGS):
            if candidate in cats:
                return cats[candidate]
        return {"version": "", "lang": "", "champions": {}, "spells": {}, "runes": {}}

    def _load_catalog(self, lang: str) -> dict:
        cat = load_catalog(lang)
        self._catalogs[lang] = cat
        self._publish()
        return cat

    def _set(self, status: str, detail: int = 0):
        with self._lock:
            changed = (status, detail) != (self._status, self._detail)
            self._status, self._detail = status, detail
            if status != "champ_select":
                self._session = None
                self._choices = _empty_choices()
            if status != "ready":
                self._ready_response = ""
            if status not in ("waiting", "queue"):
                self._lobby = {"invites": [], "lobby": None, "at": 0.0}
        if changed:
            self._publish()

    def _publish(self):
        try:
            self._on_change(self.snapshot())
        except Exception:
            pass

    def _name(self, cid, lang: str | None = None) -> str:
        hit = self._cat(lang)["champions"].get(str(cid))
        return hit[0] if hit else text(lang or self._lang, "name.champion", id=cid)

    def _reset_round(self):
        self._last_champ = None
        self._accepted_this_check = False

    def _run(self):
        # Until the first look at the client: what the process list says (the catalog may take a moment)
        client = bool(running_processes(CLIENT_EXES))
        self._set_client(client)
        self._set("connecting" if client else "no_client")
        if not self._load_catalog(self._lang)["champions"]:
            self._event("ev.no_data", "warn")
            self._publish()
        while not self._stop.is_set():
            delay = self._tick()
            self._stop.wait(delay)

    def _set_client(self, running: bool):
        with self._lock:
            changed = running != self._client
            self._client = running
        if changed:
            self._publish()

    def _update_loop(self):
        """Looks for a newer version at app start and every UPDATE_EVERY seconds, on its own thread so
        the engine never waits for the network. Never while sleeping or while a game is running: a check
        that falls into a game is made up for after waking. No history entry, nothing is stored."""
        self._stop.wait(UPDATE_FIRST_DELAY)
        next_at = 0.0
        while not self._stop.is_set():
            if time.time() >= next_at and self._sleep_since is None and not game_running():
                found = check_update()
                next_at = time.time() + UPDATE_EVERY
                with self._lock:
                    changed = bool(found) and found != self._update
                    if changed:
                        self._update = found
                if changed:
                    self._publish()
            self._stop.wait(30)

    def _tick(self) -> float:
        # Process list only (names): is the client open, is a game running?
        procs = running_processes(CLIENT_EXES | {GAME_EXE})
        self._set_client(bool(procs & CLIENT_EXES))
        game = GAME_EXE in procs

        # 1) Sleeping: only the process list, never the client.
        if self._sleep_since is not None:
            if game:
                self._sleep_saw_game = True
                return TICK_IDLE
            timed_out = time.time() - self._sleep_since > SLEEP_NO_GAME_TIMEOUT
            if self._sleep_saw_game or timed_out:
                self._sleep_since = None
                self._sleep_saw_game = False
                self._reset_round()
                self._event("ev.game_over", "system")
                self._set("waiting")
                return TICK_IDLE  # give the client a moment before the next request
            return TICK_IDLE

        # 2) Game process up (e.g. app opened mid-game): sleep without asking the client.
        if game:
            return self._enter_sleep(saw_game=True)

        # 3) Talk to the client (from app start on: the Watcher switch only decides about accepting).
        code, phase = lcu("GET", "/lol-gameflow/v1/gameflow-phase")
        if code == 0:
            # Client process up but API not ready yet (still starting) vs. not running at all
            self._set("connecting" if self._client else "no_client")
            return TICK_IDLE

        self._phase = phase if isinstance(phase, str) else ""
        if phase in GAME_PHASES:
            return self._enter_sleep(saw_game=False)

        if phase == "ReadyCheck":
            self._set("ready")
            self._handle_ready_check()
        elif phase == "ChampSelect":
            self._handle_champ_select()
        elif phase == "Matchmaking":
            self._accepted_this_check = False
            self._set("queue")
        else:
            if self._last_champ is not None:
                self._reset_round()
            self._set("waiting")
        if phase in LOBBY_PHASES:
            with self._lock:
                due = self._phone_active and time.time() - self._lobby["at"] > LOBBY_REFRESH
            if due:
                self._read_lobby(phase)
        return TICK_ACTIVE

    def _enter_sleep(self, saw_game: bool) -> float:
        self._sleep_since = time.time()
        self._sleep_saw_game = saw_game
        if self._last_champ:
            self._event("ev.game_start_with", "sleep", champ=self._last_champ)
        else:
            self._event("ev.game_start", "sleep")
        self._set("sleeping")
        return TICK_IDLE

    def _handle_ready_check(self):
        """Watcher on: accept at once. Off: only remember my answer so far, the phone shows the buttons."""
        _, rc = lcu("GET", "/lol-matchmaking/v1/ready-check")
        if not rc or rc.get("state") != "InProgress":
            return
        response = rc.get("playerResponse") or ""
        with self._lock:
            self._ready_response = response
            auto = self._enabled
        if auto and response == "None":
            code, _ = lcu("POST", "/lol-matchmaking/v1/ready-check/accept")
            if 200 <= code < 300 and not self._accepted_this_check:
                self._accepted_this_check = True
                self._event("ev.accepted", "accept")
                self._publish()

    def _handle_champ_select(self):
        self._accepted_this_check = False
        _, s = lcu("GET", "/lol-champ-select/v1/session")
        if not s or "myTeam" not in s:
            self._set("champ_select")
            return
        self._store_session(s)
        me = next((p for p in s["myTeam"] if p.get("cellId") == s.get("localPlayerCellId")), None)
        mine = me.get("championId") if me else 0
        if mine and mine != self._last_champ:
            self._last_champ = mine
            self._event("ev.champ", "champ", champ=mine)
        self._set("champ_select", mine or 0)

    # ---- phone (champ select remote) ----------------------------------------
    # The phone server (phone.py) calls these from its own threads. All client
    # requests stay inside champ select: outside of it they are refused, so the
    # no-contact rule for loading screen and game is never touched.

    def _store_session(self, s: dict):
        now = time.time()
        with self._lock:
            self._session, self._session_at = s, now
            phone = self._phone_active
            stale = now - self._choices["at"] > 5
            need_mode = self._choices["mode"] is None
            pages_stale = now - self._choices["pages_at"] > PAGES_REFRESH
            cards_due = now - self._choices["cards_at"] > (5 if self._choices["cards"] else CARDS_RETRY)
        if not phone:
            return
        if pages_stale:
            self._read_rune_pages()
        # Game mode decides which summoner spells are allowed (asked once per champ select)
        if need_mode:
            _, flow = lcu("GET", "/lol-gameflow/v1/session")
            mode = (((flow or {}).get("gameData") or {}).get("queue") or {}).get("gameMode") or ""
            with self._lock:
                if self._session is not None:
                    self._choices["mode"] = mode
        # Owned/free champions only matter if the phone may pick or ban
        actions = _my_open_actions(s)
        if stale and actions:
            _, pick = lcu("GET", "/lol-champ-select/v1/pickable-champion-ids")
            _, ban = lcu("GET", "/lol-champ-select/v1/bannable-champion-ids")
            with self._lock:
                if self._session is not None:
                    self._choices.update(pick=pick or [], ban=ban or [], at=time.time())
        # ARAM and Mayhem start with 2-3 champion cards per player. The session does not name them and
        # the pickable list holds every owned champion: the cards have a list of their own. It can still
        # be empty right after champ select opens, so it is looked at again every second until it is there.
        if cards_due and s.get("benchEnabled") and any(a.get("type") == "pick" for a in actions):
            code, raw = lcu("GET", "/lol-lobby-team-builder/champ-select/v1/subset-champion-list")
            cards = _champion_ids(raw) if code == 200 else []
            with self._lock:
                if self._session is not None:
                    self._choices.update(cards=cards, cards_at=time.time())

    def champion_catalog(self, lang: str | None = None) -> dict:
        """Names and image ids for the phone (Data Dragon version, champions, spells). "lang" is the
        language the names are really in: the phone asks again when it differs from the view's."""
        cat = self._cat(lang)
        return {
            "version": cat.get("version", ""),
            "lang": cat.get("lang", ""),
            "champions": [[int(k), v[0], v[1] if len(v) > 1 else ""] for k, v in cat["champions"].items()],
            "spells": {k: v[:2] for k, v in cat.get("spells", {}).items()},
            "runes": cat.get("runes", {}),
        }

    def phone_view(self, lang: str | None = None) -> dict:
        """Everything the phone shows: watcher status and, in champ select, the session."""
        lang = lang or self._lang
        loc = lambda value: local(lang, value)
        with self._lock:
            view = {
                "version": VERSION,
                "lang": lang,
                "enabled": self._enabled,
                "client": self._client,
                "status": self._status,
                "detail": self._detail,
                "ready": self._ready_response if self._status == "ready" else "",
                "champ_select": None,
                "lobby": None,
            }
            if self._status in ("waiting", "queue"):
                in_lobby = self._phase in ("Lobby", "Matchmaking")
                own = self._lobby["lobby"]
                view["lobby"] = {
                    "phase": self._phase,
                    "post_game": self._phase in POST_GAME_PHASES,
                    "play_again": self._phase in PLAY_AGAIN_PHASES,
                    "invites": [{**i, "from": loc(i["from"]), "queue": loc(i["queue"])} for i in self._lobby["invites"]],
                    "modes": ([{**m, "group": loc(m["group"])} for m in self._modes["list"]]
                              if self._phase in ("None", "Lobby") else []),
                    "friends": ([{**f, "name": loc(f["name"]), "status": loc(f["status"])}
                                 for f in self._friends["list"]] if in_lobby else []),
                    "lobby": {**own, "queue": loc(own["queue"])} if own else None,
                }
            s, at, choices = self._session, self._session_at, dict(self._choices)
        view["detail"] = self._name(view["detail"], lang) if view["detail"] else ""
        if s is not None and view["status"] == "champ_select":
            cs = _champ_select_view(s, at, choices)
            cs["spells"]["allowed"] = self._allowed_spells(choices.get("mode"), cs["bench"] is not None)
            cs["spells"]["editable"] = bool(cs["spells"]["allowed"]) and cs["timer"]["phase"] != "GAME_STARTING"
            runes_ok = (choices.get("mode") or "") not in NO_RUNE_MODES
            pages = [{**p, "name": loc(p["name"])} for p in choices.get("pages") or []]
            cs["runes"] = {
                "pages": pages if runes_ok else [],
                "editable": runes_ok and bool(pages) and cs["timer"]["phase"] != "GAME_STARTING",
            }
            view["champ_select"] = cs
        return view

    def _allowed_spells(self, mode: str | None, bench: bool) -> list[int]:
        """Summoner spells allowed in this game mode (Data Dragon lists the modes per spell).
        Unknown mode: the normal set (ARAM set in bench modes)."""
        spells = self._cat().get("spells", {})
        by_mode = lambda m: sorted(int(k) for k, v in spells.items() if len(v) > 2 and m in v[2])
        found = by_mode(mode) if mode else []
        return found or by_mode("ARAM" if bench else "CLASSIC")

    def _champ_select_ready(self) -> str:
        """Empty string if the phone may act now, otherwise the reason (in the app's language)."""
        with self._lock:
            if self._status != "champ_select" or self._sleep_since is not None or self._session is None:
                return self._t("err.no_cs")
        if game_running():
            return self._t("err.game_starting")
        return ""

    def _refresh_session(self):
        code, s = lcu("GET", "/lol-champ-select/v1/session")
        if code == 200 and s and "myTeam" in s:
            with self._lock:
                if self._status == "champ_select":
                    self._session, self._session_at = s, time.time()

    def phone_pick(self, champ: int, lock: bool, action: int | None = None) -> tuple[bool, str]:
        """Hover (lock=False) or lock in / ban (lock=True) a champion for my open action.

        "action" is the id of the action the phone showed when it was tapped. If my turn has changed
        since (the ban is over, now it is the pick), the tap is refused instead of landing on the other
        turn. A lock-in or ban only counts once the client itself reports it: its "OK" is not enough."""
        reason = self._champ_select_ready()
        if reason:
            return False, reason
        with self._lock:
            s = self._session
        actions = _my_open_actions(s)
        current = _my_due_action(s, actions)
        # Before my turn the pick can already be declared (pick intent), like in the client
        target = current or next((a for a in actions if a.get("type") == "pick"), None)
        if not target:
            return False, self._t("err.nothing")
        if action is not None and target.get("id") != action:
            return False, self._t("err.turn_changed")
        with self._lock:
            cards = list(self._choices["cards"])
        if cards and target.get("type") == "pick" and int(champ or 0) not in cards:
            return False, self._t("err.not_card")
        if lock and not (current and target is current):
            return False, self._t("err.not_turn")
        if not champ:
            return False, self._t("err.no_champ")
        body = {"championId": int(champ)}
        if lock:
            body["completed"] = True
        code, _ = lcu("PATCH", f"/lol-champ-select/v1/session/actions/{target['id']}", body)
        if not 200 <= code < 300:
            return False, self._refused(code)
        if not lock:
            self._refresh_session()
            return True, ""
        ban = target.get("type") == "ban"
        seen = self._confirm_lock(target["id"], int(champ))
        if seen == "done":
            self._event("ev.phone_ban" if ban else "ev.phone_lock", "phone", champ=int(champ))
        self._publish()  # the phone shows what the client really has, confirmed or not
        if seen == "done":
            return True, ""
        if seen == "other":
            return False, self._t("err.turn_changed")
        return False, self._t("err.ban_unconfirmed" if ban else "err.lock_unconfirmed")

    def _confirm_lock(self, action_id, champ: int) -> str:
        """Reads the session back after a lock-in or ban. "done": the client reports this action as
        completed with this champion. "other": completed, but with another champion (a click on the PC
        was quicker). "open": the client does not show it within about a second.
        Stops at once when champ select is over: no client contact from the loading screen on."""
        for pause in LOCK_CONFIRM_PAUSES:
            time.sleep(pause)
            if self._champ_select_ready():
                break
            code, s = lcu("GET", "/lol-champ-select/v1/session")
            if code != 200 or not s or "myTeam" not in s:
                continue
            with self._lock:
                if self._status == "champ_select":
                    self._session, self._session_at = s, time.time()
            mine = next((a for group in s.get("actions") or [] for a in group if a.get("id") == action_id), None)
            if mine and mine.get("completed"):
                return "done" if mine.get("championId") == champ else "other"
        return "open"

    def phone_spells(self, spell1: int, spell2: int) -> tuple[bool, str]:
        """Set both summoner spells (D and F)."""
        reason = self._champ_select_ready()
        if reason:
            return False, reason
        info = (self.phone_view().get("champ_select") or {}).get("spells") or {}
        if not info.get("editable"):
            return False, self._t("err.spells_locked")
        allowed = set(info.get("allowed") or [])
        if spell1 == spell2 or spell1 not in allowed or spell2 not in allowed:
            return False, self._t("err.spells_bad")
        code, _ = lcu("PATCH", "/lol-champ-select/v1/session/my-selection",
                      {"spell1Id": int(spell1), "spell2Id": int(spell2)})
        if not 200 <= code < 300:
            return False, self._refused(code)
        self._event("ev.phone_spells", "phone", spells=[int(spell1), int(spell2)])
        self._publish()
        self._refresh_session()
        return True, ""

    # ---- phone (lobby: invitations, roles, search) ----------------------------
    def _summoner_name(self, invite: dict) -> str:
        name = invite.get("fromSummonerName") or ""
        sid = invite.get("fromSummonerId")
        if not name and sid:
            if sid not in self._summoner_names:
                _, who = lcu("GET", f"/lol-summoner/v1/summoners/{int(sid)}")
                who = who or {}
                tag = f"#{who['tagLine']}" if who.get("tagLine") else ""
                self._summoner_names[sid] = (who.get("gameName") or who.get("displayName") or "") + tag
            name = self._summoner_names[sid]
        return name or token("name.someone")

    def _queue_name(self, config: dict) -> str:
        qid = config.get("queueId")
        if qid and qid > 0:
            if qid not in self._queue_names:
                _, q = lcu("GET", f"/lol-game-queues/v1/queues/{int(qid)}")
                q = q or {}
                self._queue_names[qid] = q.get("description") or q.get("name") or q.get("shortName") or ""
            if self._queue_names[qid]:
                return self._queue_names[qid]
        mode = config.get("gameMode") or ""
        if mode in MODE_NAMES:
            return token(f"mode.{mode}")
        return token("mode.custom") if config.get("isCustom") else ""

    def _read_lobby(self, phase: str):
        """Pending invitations and, inside a lobby, its queue, roles and search state."""
        _, raw = lcu("GET", "/lol-lobby/v2/received-invitations")
        invites = []
        for inv in raw if isinstance(raw, list) else []:
            if not isinstance(inv, dict) or inv.get("state") != "Pending" or not inv.get("invitationId"):
                continue
            invites.append({"id": str(inv["invitationId"]), "from": self._summoner_name(inv),
                            "queue": self._queue_name(inv.get("gameConfig") or {})})
        if phase in ("None", "Lobby") and time.time() - self._modes["at"] > MODES_REFRESH:
            self._read_modes()
        lobby = None
        if phase in ("Lobby", "Matchmaking"):
            code, lb = lcu("GET", "/lol-lobby/v2/lobby")
            if code == 200 and isinstance(lb, dict):
                cfg = lb.get("gameConfig") or {}
                me = lb.get("localMember") or {}
                if phase == "Lobby" and time.time() - self._friends["at"] > FRIENDS_REFRESH:
                    members = {m.get("summonerId") for m in lb.get("members") or [] if isinstance(m, dict)}
                    self._read_friends(members)
                lobby = {
                    "queue_id": cfg.get("queueId") or 0,
                    "queue": self._queue_name(cfg),
                    "positions": bool(cfg.get("showPositionSelector")),
                    "first": me.get("firstPositionPreference") or "UNSELECTED",
                    "second": me.get("secondPositionPreference") or "UNSELECTED",
                    "leader": bool(me.get("isLeader")),
                    "can_search": bool(lb.get("canStartActivity")),
                    "members": len(lb.get("members") or []),
                    "size": cfg.get("maxLobbySize") or 0,
                    "searching": phase == "Matchmaking",
                }
        with self._lock:
            if self._status in ("waiting", "queue"):
                self._lobby = {"invites": invites, "lobby": lobby, "at": time.time()}

    def _read_modes(self):
        """Game modes the client offers right now (PvP, available, not custom), grouped by map."""
        code, raw = lcu("GET", "/lol-game-queues/v1/queues")
        if code != 200 or not isinstance(raw, list):
            return
        modes = []
        for q in raw:
            if not isinstance(q, dict) or not q.get("id"):
                continue
            if q.get("queueAvailability") != "Available" or q.get("category") != "PvP" or q.get("isCustom"):
                continue
            if q.get("isVisible") is False:
                continue
            name = q.get("description") or q.get("name") or q.get("shortName") or ""
            if not name:
                continue
            self._queue_names[q["id"]] = name
            modes.append({"id": q["id"], "name": name, "map": q.get("mapId") or 0,
                          "group": token(f"map.{q['mapId']}" if q.get("mapId") in MAP_GROUPS else "map.other"),
                          "ranked": bool(q.get("isRanked"))})
        order = list(MAP_GROUPS)
        modes.sort(key=lambda m: (order.index(m["map"]) if m["map"] in order else 99, m["ranked"], m["name"]))
        self._modes = {"list": modes, "at": time.time()}

    def _read_friends(self, members: set):
        """Online League friends with status, and whether they are invited or already in the lobby."""
        _, raw = lcu("GET", "/lol-chat/v1/friends")
        _, sent = lcu("GET", "/lol-lobby/v2/lobby/invitations")
        invited = {i.get("toSummonerId"): i.get("state") for i in sent or [] if isinstance(i, dict)}
        friends = []
        for f in raw if isinstance(raw, list) else []:
            if not isinstance(f, dict) or not f.get("summonerId"):
                continue
            if f.get("availability") in ("offline", "mobile", None) or f.get("product") not in ("league_of_legends", None):
                continue
            game = (f.get("lol") or {}).get("gameStatus") or "outOfGame"
            status = game if game in FRIEND_STATUS else ("hosting" if game.startswith("hosting") else "outOfGame")
            if f.get("availability") == "away" and game == "outOfGame":
                status = "away"
            sid = f["summonerId"]
            state = "member" if sid in members else {"Pending": "invited", "Accepted": "member",
                                                     "Declined": "declined"}.get(invited.get(sid), "")
            tag = f"#{f['gameTag']}" if f.get("gameTag") else ""
            name = f.get("gameName") or f.get("name") or ""
            friends.append({"id": sid, "name": name + tag if name else token("name.friend"),
                            "status": token(f"friend.{status}"), "online": status == "outOfGame",
                            "can": game not in FRIEND_BUSY, "state": state})
        friends.sort(key=lambda f: (f["state"] == "member", not f["can"], f["name"].lower()))
        self._friends = {"list": friends, "at": time.time()}

    def phone_create_lobby(self, queue_id: int) -> tuple[bool, str]:
        """Open a lobby for a game mode, or change the mode of the own lobby (leader only)."""
        reason = self._lobby_ready({"None", "Lobby"})
        if reason:
            return False, reason
        mode = next((m for m in self._modes["list"] if m["id"] == queue_id), None)
        if not mode:
            return False, self._t("err.no_mode")
        with self._lock:
            lobby = self._lobby["lobby"]
        if lobby and not lobby.get("leader"):
            return False, self._t("err.leader_mode")
        code, _ = lcu("POST", "/lol-lobby/v2/lobby", {"queueId": int(queue_id)})
        if not 200 <= code < 300:
            return False, self._refused(code)
        self._event("ev.phone_mode" if lobby else "ev.phone_lobby", "phone", mode=mode["name"])
        self._publish()
        with self._lock:
            self._lobby["at"] = 0.0
        self._friends["at"] = 0.0
        return True, ""

    def phone_invite_friend(self, summoner_id: int) -> tuple[bool, str]:
        """Invite one online friend into the own lobby."""
        reason = self._lobby_ready({"Lobby"})
        if reason:
            return False, reason
        friend = next((f for f in self._friends["list"] if f["id"] == summoner_id), None)
        if not friend:
            return False, self._t("err.friend_gone")
        if not friend["can"]:
            return False, self._t("err.friend_busy", name=local(self._lang, friend["name"]))
        code, _ = lcu("POST", "/lol-lobby/v2/lobby/invitations", [{"toSummonerId": int(summoner_id)}])
        if not 200 <= code < 300:
            return False, self._refused(code)
        self._event("ev.phone_invited", "phone", name=friend["name"])
        self._publish()
        self._friends["at"] = 0.0
        with self._lock:
            self._lobby["at"] = 0.0
        return True, ""

    def phone_leave_lobby(self) -> tuple[bool, str]:
        reason = self._lobby_ready({"Lobby"})
        if reason:
            return False, reason
        code, _ = lcu("DELETE", "/lol-lobby/v2/lobby")
        if not 200 <= code < 300:
            return False, self._refused(code)
        self._event("ev.phone_left", "phone")
        self._publish()
        with self._lock:
            self._lobby["at"] = 0.0
        return True, ""

    def _lobby_ready(self, phases: set) -> str:
        """Empty string if the phone may act in the lobby now, otherwise the reason (in the app's language)."""
        with self._lock:
            if self._sleep_since is not None or self._status not in ("waiting", "queue"):
                return self._t("err.not_now")
            phase = self._phase
        if game_running():
            return self._t("err.game_running")
        if phase not in phases:
            return self._t("err.not_now")
        return ""

    def phone_ready(self, accept: bool) -> tuple[bool, str]:
        """Accept or decline the found match (only when tapped on the phone, Watcher switch off or on)."""
        with self._lock:
            if self._sleep_since is not None or self._status != "ready":
                return False, self._t("err.no_ready")
            response = self._ready_response
        if game_running():
            return False, self._t("err.game_running")
        if response in ("Accepted", "Declined"):
            return False, self._t("err.ready_done")
        code, _ = lcu("POST", "/lol-matchmaking/v1/ready-check/" + ("accept" if accept else "decline"))
        if not 200 <= code < 300:
            return False, self._refused(code)
        with self._lock:
            self._ready_response = "Accepted" if accept else "Declined"
            if accept:
                self._accepted_this_check = True  # the automatic accept has nothing left to do
        self._event("ev.phone_accept" if accept else "ev.phone_decline", "phone")
        self._publish()
        return True, ""

    def phone_play_again(self) -> tuple[bool, str]:
        """After the game: back into the lobby of the same mode, like "Play again" in the client."""
        reason = self._lobby_ready(PLAY_AGAIN_PHASES)
        if reason:
            return False, reason
        code, _ = lcu("POST", "/lol-lobby/v2/play-again")
        if not 200 <= code < 300:
            return False, self._refused(code)
        self._event("ev.phone_again", "phone")
        self._publish()
        with self._lock:
            self._lobby["at"] = 0.0
        return True, ""

    def phone_invite(self, invite_id: str, accept: bool) -> tuple[bool, str]:
        """Accept or decline one pending invitation (only when tapped on the phone)."""
        reason = self._lobby_ready({"None", "Lobby"})
        if reason:
            return False, reason
        with self._lock:
            invite = next((i for i in self._lobby["invites"] if i["id"] == invite_id), None)
        if not invite:
            return False, self._t("err.invite_gone")
        verb = "accept" if accept else "decline"
        code, _ = lcu("POST", f"/lol-lobby/v2/received-invitations/{urllib.parse.quote(invite_id, safe='')}/{verb}")
        if not 200 <= code < 300:
            return False, self._refused(code)
        self._event("ev.phone_inv_yes" if accept else "ev.phone_inv_no", "phone", name=invite["from"])
        self._publish()
        with self._lock:
            self._lobby["at"] = 0.0  # read again on the next tick
        return True, ""

    def phone_positions(self, first: str, second: str) -> tuple[bool, str]:
        """Set the role wishes in a lobby with role selection (Summoner's Rift)."""
        reason = self._lobby_ready({"Lobby"})
        if reason:
            return False, reason
        with self._lock:
            lobby = self._lobby["lobby"] or {}
        if not lobby.get("positions"):
            return False, self._t("err.no_roles")
        first, second = (first or "").upper(), (second or "").upper()
        if first not in POSITIONS_LCU:
            return False, self._t("err.bad_role")
        if first == "FILL":
            second = "UNSELECTED"
        elif second not in POSITIONS_LCU or second == first:
            return False, self._t("err.two_roles")
        code, _ = lcu("PUT", "/lol-lobby/v1/lobby/members/localMember/position-preferences",
                      {"firstPreference": first, "secondPreference": second})
        if not 200 <= code < 300:
            return False, self._refused(code)
        self._event("ev.phone_roles", "phone", roles=[first] + ([second] if second in POSITIONS_LCU else []))
        self._publish()
        with self._lock:
            self._lobby["at"] = 0.0
        return True, ""

    def phone_search(self, start: bool) -> tuple[bool, str]:
        """Start (lobby leader only) or cancel the queue search."""
        reason = self._lobby_ready({"Lobby"} if start else {"Matchmaking"})
        if reason:
            return False, reason
        with self._lock:
            lobby = self._lobby["lobby"] or {}
        if start and not lobby.get("leader"):
            return False, self._t("err.leader_search")
        if start and not lobby.get("can_search"):
            return False, self._t("err.cant_search")
        code, _ = lcu("POST" if start else "DELETE", "/lol-lobby/v2/lobby/matchmaking/search")
        if not 200 <= code < 300:
            return False, self._refused(code)
        self._event("ev.phone_search" if start else "ev.phone_cancel", "phone")
        self._publish()
        with self._lock:
            self._lobby["at"] = 0.0
        return True, ""

    def _read_rune_pages(self):
        """Own rune pages, reduced to what the phone shows. Invalid pages are left out."""
        code, raw = lcu("GET", "/lol-perks/v1/pages")
        if code != 200 or not isinstance(raw, list):
            return
        pages = []
        for page in raw:
            if not isinstance(page, dict) or not page.get("isValid", True):
                continue
            if page.get("isTemporary") and not page.get("isActive"):
                continue  # temporary pages only matter while they are the active one
            perks = page.get("selectedPerkIds") or []
            pages.append({
                "id": page.get("id"),
                "name": page.get("name") or token("name.rune_page"),
                "active": bool(page.get("isActive")),
                "primary": page.get("primaryStyleId") or 0,
                "sub": page.get("subStyleId") or 0,
                "keystone": perks[0] if perks else 0,
            })
        with self._lock:
            if self._session is not None:
                self._choices.update(pages=pages, pages_at=time.time())

    def phone_rune_page(self, page_id: int) -> tuple[bool, str]:
        """Make one of the existing rune pages the active one (no editing)."""
        reason = self._champ_select_ready()
        if reason:
            return False, reason
        info = (self.phone_view().get("champ_select") or {}).get("runes") or {}
        if not info.get("editable"):
            return False, self._t("err.runes_locked")
        page = next((p for p in info.get("pages") or [] if p["id"] == page_id), None)
        if not page:
            return False, self._t("err.page_gone")
        if not page["active"]:
            code, _ = lcu("PUT", "/lol-perks/v1/currentpage", int(page_id))
            if not 200 <= code < 300:
                return False, self._refused(code)
            self._event("ev.phone_runes", "phone", page=page["name"])
            self._publish()
        self._read_rune_pages()
        return True, ""

    def phone_bench(self, champ: int) -> tuple[bool, str]:
        """Take a champion from the bench (ARAM, Mayhem)."""
        reason = self._champ_select_ready()
        if reason:
            return False, reason
        with self._lock:
            s = self._session
        bench = [b.get("championId") for b in (s.get("benchChampions") or [])]
        if int(champ) not in bench:
            return False, self._t("err.bench_gone")
        code, _ = lcu("POST", f"/lol-champ-select/v1/session/bench/swap/{int(champ)}")
        if not 200 <= code < 300:
            return False, self._t("err.swap_no" if code else "err.no_conn")
        self._event("ev.phone_swap", "phone", champ=int(champ))
        self._publish()
        self._refresh_session()
        return True, ""


POSITIONS = {"top": "Top", "jungle": "Jungle", "middle": "Mid", "bottom": "Bot", "utility": "Support"}


def _empty_choices() -> dict:
    """What the phone may choose from in champ select, before anything is read."""
    return {"pick": [], "ban": [], "at": 0.0, "cards": [], "cards_at": 0.0,
            "mode": None, "pages": None, "pages_at": 0.0}


def _champion_ids(raw) -> list[int]:
    """Champion ids from a list of numbers (or of objects carrying "championId")."""
    out = []
    for item in raw if isinstance(raw, list) else []:
        cid = item.get("championId") if isinstance(item, dict) else item
        if isinstance(cid, int) and not isinstance(cid, bool) and cid > 0:
            out.append(cid)
    return out


def _my_open_actions(s: dict | None) -> list[dict]:
    if not s:
        return []
    cell = s.get("localPlayerCellId")
    return [a for group in s.get("actions") or [] for a in group
            if a.get("actorCellId") == cell and not a.get("completed")]


def _my_due_action(s: dict | None, open_actions: list[dict]) -> dict | None:
    """My action that is really due now. In the planning phase (ranked, draft) the client already
    reports the ban as in progress but ignores whatever is sent for it: nothing is due there, only the
    pick can be declared in advance."""
    if ((s or {}).get("timer") or {}).get("phase") == "PLANNING":
        return None
    return next((a for a in open_actions if a.get("isInProgress")), None)


def _champ_select_view(s: dict, fetched_at: float, choices: dict) -> dict:
    """Compact, phone-friendly form of /lol-champ-select/v1/session (no player names)."""
    cell = s.get("localPlayerCellId")
    t = s.get("timer") or {}
    left = t.get("adjustedTimeLeftInPhase") or 0
    if t.get("internalNowInEpochMs"):
        left -= time.time() * 1000 - t["internalNowInEpochMs"]
    else:
        left -= (time.time() - fetched_at) * 1000

    actions = [a for group in s.get("actions") or [] for a in group]
    bans = {"mine": [], "theirs": []}
    taken = set()
    for a in actions:
        if a.get("completed") and a.get("championId"):
            taken.add(a["championId"])
            if a.get("type") == "ban":
                bans["mine" if a.get("isAllyAction") else "theirs"].append(a["championId"])

    def player(p, mine_side):
        champ = p.get("championId") or 0
        out = {"cell": p.get("cellId"), "champ": champ,
               "pos": POSITIONS.get((p.get("assignedPosition") or "").lower(), "")}
        if mine_side:
            out["intent"] = p.get("championPickIntent") or 0
            out["spells"] = [p.get("spell1Id") or 0, p.get("spell2Id") or 0]
            out["me"] = p.get("cellId") == cell
        elif champ:
            taken.add(champ)  # enemy champions are only visible once locked in
        return out

    my_team = [player(p, True) for p in s.get("myTeam") or []]
    me = next((p for p in my_team if p["me"]), None)
    their_team = [player(p, False) for p in s.get("theirTeam") or []]

    open_actions = _my_open_actions(s)
    current = _my_due_action(s, open_actions)
    # Not my turn yet: the phone can declare the pick in advance (same rule as phone_pick)
    nxt = current or next((a for a in open_actions if a.get("type") == "pick"), None)
    action = None
    if nxt:
        action = {"id": nxt.get("id"), "type": nxt.get("type"), "active": nxt is current,
                  "champ": nxt.get("championId") or 0}
        taken.discard(action["champ"])
    my_pick_done = any(a.get("actorCellId") == cell and a.get("type") == "pick" and a.get("completed")
                       for a in actions)

    bench = None
    if s.get("benchEnabled") or s.get("benchChampions"):
        bench = [b.get("championId") for b in s.get("benchChampions") or [] if b.get("championId")]

    return {
        "timer": {"phase": t.get("phase", ""), "left": max(0, int(left))},
        "my_team": my_team,
        "their_team": their_team,
        "bans": bans,
        "bench": bench,
        "action": action,
        "pick_done": my_pick_done,
        "taken": sorted(taken),
        "spells": {"mine": me["spells"] if me else [0, 0]},  # allowed/editable: phone_view
        "pickable": choices.get("pick") or [],
        "bannable": choices.get("ban") or [],
        # ARAM / Mayhem: the 2-3 champion cards of my open pick (empty in every other champ select)
        "cards": (choices.get("cards") or []) if action and action["type"] == "pick" else [],
    }


if __name__ == "__main__":
    # Console mode for debugging: python watcher.py
    import sys
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    seen = set()

    def show(state):
        print(time.strftime("%H:%M:%S"), state["status"], state["detail"], flush=True)
        for h in reversed(state["history"]):
            key = (h["time"], h["text"])
            if key not in seen:
                seen.add(key)
                print("   ", h["time"], h["text"], flush=True)

    w = Watcher(show, lang=start_language())
    w.start()
    w.set_enabled(True)
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        w.stop()
