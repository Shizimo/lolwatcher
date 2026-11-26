"""League Watcher — desktop app (window + watcher engine).

Start with the shortcut "League Watcher.lnk" or:  .venv\\Scripts\\pythonw.exe app.pyw
Closing the window ends everything; nothing keeps running in the background.
"""
import ctypes
import json
import sys
import webbrowser
from pathlib import Path

import segno
import webview

from phone import PhoneServer
from texts import LANGS, text
from watcher import UPDATE_PAGE, Watcher, save_language, start_language

# In the packed .exe, bundled files live in PyInstaller's _MEIPASS folder
ROOT = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
ICON = ROOT / "assets" / "icon.ico"
APP_ID = "TFRCommunity.LeagueWatcher"


_kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
_kernel32.CreateMutexW.restype = ctypes.c_void_p
_kernel32.CloseHandle.argtypes = [ctypes.c_void_p]
_mutex = None


def single_instance() -> bool:
    """False if another League Watcher is already running."""
    global _mutex
    # Session-local name; the installer checks the same mutex (AppMutex) to close the app first
    _mutex = _kernel32.CreateMutexW(None, False, "TFR_League_Watcher")  # held until release_instance()
    return ctypes.get_last_error() != 183  # ERROR_ALREADY_EXISTS


def release_instance():
    global _mutex
    if _mutex:
        _kernel32.CloseHandle(_mutex)
        _mutex = None


class Api:
    """Exposed to the page as window.pywebview.api (underscored members stay private)."""

    def __init__(self):
        self._window = None
        self._watcher = None
        self._phone = None
        self._qr = ("", "")  # (url, data uri)

    def _state(self):
        state = self._watcher.snapshot()
        p = self._phone
        url = p.pair_url if p.running else ""
        if url and self._qr[0] != url:
            qr = segno.make(url, error="m")
            self._qr = (url, qr.svg_data_uri(scale=4, border=2, omitsize=True,  # viewBox: scales instead of being cropped
                                               dark="#150c1e", light="#f6efff"))
        state["phone"] = {
            "enabled": p.running,
            "url": p.url if p.running else "",
            "qr": self._qr[1] if url else "",
            "clients": p.clients,
            "error": p.error_text(),
        }
        return state

    def get_state(self):
        return self._state()

    def set_enabled(self, on):
        self._watcher.set_enabled(bool(on))
        return self._state()

    def set_phone_enabled(self, on):
        if on:
            self._phone.start()
        else:
            self._phone.stop()
        return self._state()

    def set_language(self, lang):
        """German or English, chosen in the title bar. Applies to window, history and phone page and
        is remembered for the next start (the only setting the app keeps)."""
        lang = str(lang)
        if lang in LANGS:
            self._watcher.set_language(lang)
            save_language(lang)
        return self._state()

    def open_update(self):
        """Update notice clicked: opens the website in the default browser. The address is fixed in
        the app; nothing is downloaded or installed from here."""
        webbrowser.open(UPDATE_PAGE)

    def minimize(self):
        self._window.minimize()

    def close(self):
        self._window.destroy()


def main():
    lang = start_language()  # the choice from last time, else German on a German Windows, otherwise English
    if not single_instance():
        release_instance()
        ctypes.windll.user32.MessageBoxW(None, text(lang, "err.running"), "League Watcher", 0x40)
        return
    # Own taskbar entry and icon instead of Python's
    ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(APP_ID)

    api = Api()
    window = webview.create_window(
        "League Watcher",
        url=str(ROOT / "ui" / "index.html"),
        js_api=api,
        width=380, height=680, min_size=(340, 480),
        frameless=True, easy_drag=False, resizable=True,
        background_color="#150c1e",
    )
    loaded = {"ok": False}

    def push(*_):
        if loaded["ok"]:
            try:
                state = api._state()
                window.evaluate_js(f"window.render({json.dumps(state, ensure_ascii=False)})")
            except Exception:
                pass

    watcher = Watcher(on_change=push, lang=lang)
    phone = PhoneServer(watcher, ROOT / "ui" / "phone", icon=ROOT / "assets" / "icon.png", on_change=push)
    api._window, api._watcher, api._phone = window, watcher, phone

    def on_loaded():
        loaded["ok"] = True
        push()

    def on_closing():
        # From now on nothing is sent to the page: evaluate_js on a closing window can block
        loaded["ok"] = False

    window.events.loaded += on_loaded
    window.events.closing += on_closing
    watcher.start()
    try:
        webview.start(gui="edgechromium", icon=str(ICON) if ICON.exists() else None)
    finally:
        # Shut down in reverse order: phone server (port, connections, threads), engine, mutex
        loaded["ok"] = False
        phone.stop()
        watcher.stop()
        release_instance()


if __name__ == "__main__":
    main()
    sys.exit(0)
