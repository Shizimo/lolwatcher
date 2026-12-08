"""Phone remote for the League Watcher (standard library only).

A small web server in the home network. The phone opens the page from the QR
code shown in the app window, which carries a random key. Every API request has
to send that key; the pages themselves contain nothing secret.

The phone never talks to the League client: it asks this server, and the
engine (watcher.py) decides whether a client request is allowed right now.
The key is made new on every app start and is never stored or logged.
"""
from __future__ import annotations

import hmac
import json
import secrets
import socket
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from texts import text

PORT = 47823            # fixed, so a bookmark keeps working; falls back to a free port
PUSH_INTERVAL = 0.25    # seconds between change checks while a phone is connected
RESYNC_EVERY = 5.0      # also resend now and then (timer), even without changes
KEEPALIVE_EVERY = 15.0
MAX_BODY = 4096

STATIC = {  # url path -> (file in the phone folder, content type)
    "/": ("index.html", "text/html; charset=utf-8"),
    "/index.html": ("index.html", "text/html; charset=utf-8"),
    "/phone.css": ("phone.css", "text/css; charset=utf-8"),
    "/phone.js": ("phone.js", "text/javascript; charset=utf-8"),
    "/icon.png": ("icon.png", "image/png"),
    "/match.mp3": ("match.mp3", "audio/mpeg"),  # notification sounds (bell on the phone page)
    "/turn.mp3": ("turn.mp3", "audio/mpeg"),
}
CACHED = {"icon.png", "match.mp3", "turn.mp3"}  # never change while the app runs


def lan_ip() -> str:
    """IPv4 address of this PC in the local network (no packet is sent)."""
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        try:
            s.connect(("10.255.255.255", 1))
            return s.getsockname()[0]
        except OSError:
            return "127.0.0.1"


def _without_timer(view: dict) -> dict:
    cs = view.get("champ_select")
    if not cs:
        return view
    return {**view, "champ_select": {**cs, "timer": cs["timer"]["phase"]}}


class PhoneServer:
    def __init__(self, watcher, folder: Path, icon: Path | None = None, on_change=None,
                 host: str = "0.0.0.0", port: int = PORT, key: str | None = None):
        self.watcher = watcher
        self.folder = folder
        self.icon = icon
        self.on_change = on_change or (lambda: None)
        self.host, self.port = host, port   # tools/phone_demo.py uses 127.0.0.1 and a fixed key
        self.key = key or secrets.token_urlsafe(18)
        self.error = ""                     # key from texts.py ("" = fine); see error_text()
        self._httpd: ThreadingHTTPServer | None = None
        self._threads: list[threading.Thread] = []
        self._cond = threading.Condition()
        self._view_json = "{}"
        self._seq = 0
        self._clients = 0
        self._running = False

    # ---- control (UI thread) ----------------------------------------------
    @property
    def running(self) -> bool:
        return self._running

    @property
    def clients(self) -> int:
        return self._clients

    @property
    def url(self) -> str:
        if not self._httpd:
            return ""
        host = lan_ip() if self.host == "0.0.0.0" else self.host
        return f"http://{host}:{self._httpd.server_address[1]}/"

    @property
    def pair_url(self) -> str:
        """URL for the QR code. The key sits after '#', so it never reaches any server log."""
        return f"{self.url}#k={self.key}" if self._httpd else ""

    def error_text(self) -> str:
        """Why the phone connection could not start, in the app's language ("" = fine)."""
        return text(self.watcher.language, self.error) if self.error else ""

    def start(self) -> bool:
        if self._running:
            return True
        self.error = ""
        httpd = None
        for port in (self.port, 0):
            try:
                httpd = _Server((self.host, port), _Handler)
                break
            except OSError:
                continue
        if httpd is None:
            self.error = "err.phone_start"
            return False
        httpd.phone = self
        self._httpd = httpd
        self._running = True
        self._threads = [
            threading.Thread(target=httpd.serve_forever, kwargs={"poll_interval": 0.3},
                             name="phone-http", daemon=True),
            threading.Thread(target=self._watch, name="phone-push", daemon=True),
        ]
        for t in self._threads:
            t.start()
        return True

    def stop(self):
        if not self._running:
            return
        self._running = False
        with self._cond:
            self._cond.notify_all()
        httpd, self._httpd = self._httpd, None
        if httpd:
            httpd.shutdown()            # stop accepting new connections
            httpd.close_connections()   # end open ones cleanly (live streams, idle sockets)
            httpd.server_close()        # release the port
        for t in self._threads:
            t.join(timeout=2)
        self._threads = []
        self._set_clients(0, force=True)

    # ---- internals ----------------------------------------------------------
    def check_key(self, given: str | None) -> bool:
        return bool(given) and hmac.compare_digest(given.encode(), self.key.encode())

    def _set_clients(self, delta: int, force: bool = False):
        with self._cond:
            self._clients = 0 if force else max(0, self._clients + delta)
            count = self._clients
        self.watcher.set_phone_active(count > 0)
        self.on_change()

    def _watch(self):
        """Pushes the view to connected phones whenever it changes."""
        last_key, last_push = None, 0.0
        while self._running:
            if self._clients:
                view = self.watcher.phone_view()
                key = json.dumps(_without_timer(view), sort_keys=True)
                now = time.time()
                if key != last_key or now - last_push > RESYNC_EVERY:
                    last_key, last_push = key, now
                    with self._cond:
                        self._view_json = json.dumps(view, ensure_ascii=False)
                        self._seq += 1
                        self._cond.notify_all()
            else:
                last_key = None
            time.sleep(PUSH_INTERVAL)

    def stream(self, write) -> None:
        """Server-sent events for one phone until it disconnects or the server stops."""
        self._set_clients(+1)
        try:
            write(f"data: {json.dumps(self.watcher.phone_view(), ensure_ascii=False)}\n\n")
            seen = self._seq
            while self._running:
                with self._cond:
                    self._cond.wait_for(lambda: self._seq != seen or not self._running,
                                        timeout=KEEPALIVE_EVERY)
                    seq, payload = self._seq, self._view_json
                if not self._running:
                    break
                if seq != seen:
                    seen = seq
                    write(f"data: {payload}\n\n")
                else:
                    write(": ping\n\n")
        except OSError:
            pass  # phone gone
        finally:
            self._set_clients(-1)


class _Server(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = False  # on Windows this would let another program share the port

    def __init__(self, *args, **kwargs):
        self._conns: set[socket.socket] = set()  # open connections, closed cleanly on stop
        self._conns_lock = threading.Lock()
        super().__init__(*args, **kwargs)

    def process_request(self, request, client_address):
        with self._conns_lock:
            self._conns.add(request)
        super().process_request(request, client_address)

    def shutdown_request(self, request):
        with self._conns_lock:
            self._conns.discard(request)
        super().shutdown_request(request)

    def handle_error(self, request, client_address):
        # Nothing is logged (like log_message). Broken connections are normal here:
        # the phone left the WLAN, the browser was closed, or the app is shutting down.
        pass

    def close_connections(self, wait: float = 1.0):
        """Ends every open connection gracefully (FIN instead of a reset when the process exits).
        The handler threads see the closed socket and finish on their own."""
        with self._conns_lock:
            conns = list(self._conns)
        for conn in conns:
            try:
                conn.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass
        deadline = time.time() + wait
        while time.time() < deadline:
            with self._conns_lock:
                if not self._conns:
                    return
            time.sleep(0.02)


class _Handler(BaseHTTPRequestHandler):
    server_version = "LeagueWatcher"
    sys_version = ""
    timeout = 20  # socket timeout: a stuck or vanished phone can't block a thread forever

    def log_message(self, *args):  # nothing is logged (pythonw has no console anyway)
        pass

    @property
    def phone(self) -> PhoneServer:
        return self.server.phone

    # ---- helpers ----------------------------------------------------------
    def _send(self, code: int, body: bytes, ctype: str, cache: bool = False):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "max-age=300" if cache else "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.end_headers()
        self.wfile.write(body)

    def _json(self, code: int, data):
        self._send(code, json.dumps(data, ensure_ascii=False).encode(), "application/json; charset=utf-8")

    def _authorized(self) -> bool:
        if self.phone.check_key(self.headers.get("X-Key")):
            return True
        self._json(401, {"ok": False, "error": text(self.phone.watcher.language, "err.key")})
        return False

    def _body(self) -> dict:
        try:
            length = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            length = 0
        if not 0 < length <= MAX_BODY:
            return {}
        try:
            data = json.loads(self.rfile.read(length))
            return data if isinstance(data, dict) else {}
        except ValueError:
            return {}

    # ---- routes -----------------------------------------------------------
    def do_GET(self):
        path = self.path.split("?", 1)[0]
        if path in STATIC:
            name, ctype = STATIC[path]
            file = self.phone.icon if name == "icon.png" and self.phone.icon else self.phone.folder / name
            try:
                body = file.read_bytes()
            except OSError:
                return self._send(404, b"", "text/plain")
            return self._send(200, body, ctype, cache=name in CACHED)
        if path == "/api/catalog":
            if self._authorized():
                self._json(200, self.phone.watcher.champion_catalog())
            return
        if path == "/api/events":
            if not self._authorized():
                return
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Accel-Buffering", "no")
            self.end_headers()

            def write(text: str):
                self.wfile.write(text.encode())
                self.wfile.flush()

            self.close_connection = True
            return self.phone.stream(write)
        self._send(404, b"", "text/plain")

    def do_POST(self):
        path = self.path.split("?", 1)[0]
        if path not in ("/api/hover", "/api/lock", "/api/bench", "/api/spells", "/api/runes",
                        "/api/invite", "/api/positions", "/api/search",
                        "/api/lobby", "/api/friend", "/api/leave", "/api/ready", "/api/again"):
            return self._send(404, b"", "text/plain")
        if not self._authorized():
            return
        body = self._body()

        def number(name: str) -> int:
            try:
                return int(body.get(name) or 0)
            except (TypeError, ValueError):
                return 0

        def text(name: str) -> str:
            value = body.get(name)
            return value[:100] if isinstance(value, str) else ""

        champ = number("champ")
        w = self.phone.watcher
        if path == "/api/ready":
            ok, error = w.phone_ready(body.get("accept") is True)
        elif path == "/api/again":
            ok, error = w.phone_play_again()
        elif path == "/api/lobby":
            ok, error = w.phone_create_lobby(number("queue"))
        elif path == "/api/friend":
            ok, error = w.phone_invite_friend(number("id"))
        elif path == "/api/leave":
            ok, error = w.phone_leave_lobby()
        elif path == "/api/invite":
            ok, error = w.phone_invite(text("id"), body.get("accept") is True)
        elif path == "/api/positions":
            ok, error = w.phone_positions(text("first"), text("second"))
        elif path == "/api/search":
            ok, error = w.phone_search(body.get("start") is True)
        elif path == "/api/spells":
            ok, error = w.phone_spells(number("spell1"), number("spell2"))
        elif path == "/api/runes":
            ok, error = w.phone_rune_page(number("page"))
        elif path == "/api/bench":
            ok, error = w.phone_bench(champ)
        else:
            # The action the phone showed when it was tapped (ids may start at 0, so "missing" is None)
            action = body.get("action")
            action = action if isinstance(action, int) and not isinstance(action, bool) else None
            ok, error = w.phone_pick(champ, lock=path == "/api/lock", action=action)
        self._json(200, {"ok": ok, "error": error})
