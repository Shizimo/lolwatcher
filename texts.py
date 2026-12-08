"""Texts the engine and the phone server produce, in German and English (standard library only).

The pages in ui/ carry their own labels (ui/app.js, ui/phone/phone.js). This file holds what is put
together on the PC: history entries, answers to the phone, and names the client does not supply.
"""
from __future__ import annotations

LANGS = ("de", "en")
DEFAULT = "de"
DD_LOCALE = {"de": "de_DE", "en": "en_US"}   # Data Dragon: champion, spell and rune names
TOKEN = "@@"   # a stored name starting with this is a key from this file, not a name from the client

_T = {
    "de": {
        # history
        "ev.on": "Watcher eingeschaltet: nimmt Matches automatisch an",
        "ev.off": "Watcher ausgeschaltet: du nimmst selbst an",
        "ev.no_data": "Champion-Daten nicht verfügbar (offline?)",
        "ev.game_over": "Spiel vorbei, Watcher wieder wach",
        "ev.game_start": "Spiel startet, Watcher schläft",
        "ev.game_start_with": "Spiel startet mit {champ}, Watcher schläft",
        "ev.accepted": "Match angenommen",
        "ev.champ": "Dein Champion: {champ}",
        "ev.phone_ban": "Vom Handy gebannt: {champ}",
        "ev.phone_lock": "Vom Handy festgelegt: {champ}",
        "ev.phone_spells": "Vom Handy Zauber: {spells}",
        "ev.phone_mode": "Vom Handy: Modus geändert ({mode})",
        "ev.phone_lobby": "Vom Handy: Lobby erstellt ({mode})",
        "ev.phone_invited": "Vom Handy eingeladen: {name}",
        "ev.phone_left": "Vom Handy: Lobby verlassen",
        "ev.phone_inv_yes": "Vom Handy: Einladung von {name} angenommen",
        "ev.phone_inv_no": "Vom Handy: Einladung von {name} abgelehnt",
        "ev.phone_roles": "Vom Handy Rollen: {roles}",
        "ev.phone_search": "Vom Handy: Suche gestartet",
        "ev.phone_cancel": "Vom Handy: Suche abgebrochen",
        "ev.phone_runes": "Vom Handy Runenseite: {page}",
        "ev.phone_swap": "Vom Handy getauscht: {champ}",
        "ev.phone_accept": "Vom Handy: Match angenommen",
        "ev.phone_decline": "Vom Handy: Match abgelehnt",
        "ev.phone_again": "Vom Handy: Nochmal spielen",
        # answers to the phone
        "err.no_cs": "Gerade läuft keine Championauswahl.",
        "err.game_starting": "Das Spiel startet schon.",
        "err.nothing": "Du hast gerade nichts zu wählen.",
        "err.not_turn": "Du bist noch nicht dran.",
        "err.turn_changed": "Dein Zug hat sich geändert. Bitte neu wählen.",
        "err.lock_unconfirmed": "Nicht festgelegt: Der Client hat es nicht bestätigt.",
        "err.ban_unconfirmed": "Nicht gebannt: Der Client hat es nicht bestätigt.",
        "err.no_champ": "Kein Champion gewählt.",
        "err.not_card": "Wähle eine deiner Karten.",
        "err.no_ready": "Gerade ist kein Match zum Annehmen da.",
        "err.ready_done": "Du hast schon geantwortet.",
        "err.refused": "Der Client hat das abgelehnt.",
        "err.no_conn": "Keine Verbindung zum Client.",
        "err.spells_locked": "Zauber können gerade nicht geändert werden.",
        "err.spells_bad": "Diese Zauber sind hier nicht erlaubt.",
        "err.no_mode": "Diesen Modus gibt es gerade nicht.",
        "err.leader_mode": "Nur der Lobby-Leiter kann den Modus ändern.",
        "err.friend_gone": "Dieser Freund ist nicht mehr online.",
        "err.friend_busy": "{name} ist gerade beschäftigt.",
        "err.not_now": "Gerade nicht möglich.",
        "err.game_running": "Das Spiel läuft.",
        "err.invite_gone": "Diese Einladung gibt es nicht mehr.",
        "err.no_roles": "In diesem Modus gibt es keine Rollenwahl.",
        "err.bad_role": "Unbekannte Rolle.",
        "err.two_roles": "Wähle zwei verschiedene Rollen.",
        "err.leader_search": "Nur der Lobby-Leiter kann die Suche starten.",
        "err.cant_search": "Die Suche kann noch nicht starten (Rollen gewählt?).",
        "err.runes_locked": "Runenseiten können hier gerade nicht gewechselt werden.",
        "err.page_gone": "Diese Runenseite gibt es nicht mehr.",
        "err.bench_gone": "Der Champion liegt nicht mehr auf der Bank.",
        "err.swap_no": "Tausch gerade nicht möglich (Abklingzeit?).",
        "err.key": "Schlüssel ungültig. Scanne den QR-Code am PC neu.",
        "err.phone_start": "Handy-Verbindung konnte nicht gestartet werden.",
        "err.running": "League Watcher läuft bereits.",
        # names the client does not supply
        "map.11": "Kluft der Beschwörer",
        "map.12": "Heulende Schlucht",
        "map.30": "Arena",
        "map.other": "Weitere Modi",
        "mode.CLASSIC": "Kluft der Beschwörer",
        "mode.ARAM": "ARAM",
        "mode.KIWI": "ARAM: Mayhem",
        "mode.CHERRY": "Arena",
        "mode.URF": "URF",
        "mode.SWIFTPLAY": "Swiftplay",
        "mode.custom": "Eigenes Spiel",
        "friend.outOfGame": "Online",
        "friend.inQueue": "In der Suche",
        "friend.championSelect": "In der Auswahl",
        "friend.inGame": "Im Spiel",
        "friend.spectating": "Schaut zu",
        "friend.hosting": "In einer Lobby",
        "friend.away": "Abwesend",
        "role.TOP": "Top",
        "role.JUNGLE": "Jungle",
        "role.MIDDLE": "Mid",
        "role.BOTTOM": "Bot",
        "role.UTILITY": "Support",
        "role.FILL": "Egal",
        "name.someone": "Jemand",
        "name.friend": "Freund",
        "name.rune_page": "Runenseite",
        "name.champion": "Champion {id}",
    },
    "en": {
        "ev.on": "Watcher switched on: accepts matches automatically",
        "ev.off": "Watcher switched off: you accept yourself",
        "ev.no_data": "Champion data unavailable (offline?)",
        "ev.game_over": "Game over, Watcher is awake again",
        "ev.game_start": "Game starting, Watcher sleeps",
        "ev.game_start_with": "Game starting with {champ}, Watcher sleeps",
        "ev.accepted": "Match accepted",
        "ev.champ": "Your champion: {champ}",
        "ev.phone_ban": "Banned from phone: {champ}",
        "ev.phone_lock": "Locked in from phone: {champ}",
        "ev.phone_spells": "Spells from phone: {spells}",
        "ev.phone_mode": "From phone: mode changed ({mode})",
        "ev.phone_lobby": "From phone: lobby created ({mode})",
        "ev.phone_invited": "Invited from phone: {name}",
        "ev.phone_left": "From phone: left the lobby",
        "ev.phone_inv_yes": "From phone: accepted invite from {name}",
        "ev.phone_inv_no": "From phone: declined invite from {name}",
        "ev.phone_roles": "Roles from phone: {roles}",
        "ev.phone_search": "From phone: queue started",
        "ev.phone_cancel": "From phone: queue cancelled",
        "ev.phone_runes": "Rune page from phone: {page}",
        "ev.phone_swap": "Swapped from phone: {champ}",
        "ev.phone_accept": "From phone: match accepted",
        "ev.phone_decline": "From phone: match declined",
        "ev.phone_again": "From phone: play again",
        "err.no_cs": "There is no champ select right now.",
        "err.game_starting": "The game is already starting.",
        "err.nothing": "You have nothing to pick right now.",
        "err.not_turn": "It's not your turn yet.",
        "err.turn_changed": "Your turn has changed. Please choose again.",
        "err.lock_unconfirmed": "Not locked in: the client did not confirm it.",
        "err.ban_unconfirmed": "Not banned: the client did not confirm it.",
        "err.no_champ": "No champion selected.",
        "err.not_card": "Choose one of your cards.",
        "err.no_ready": "There is no match to accept right now.",
        "err.ready_done": "You have already answered.",
        "err.refused": "The client refused that.",
        "err.no_conn": "No connection to the client.",
        "err.spells_locked": "Spells can't be changed right now.",
        "err.spells_bad": "These spells aren't allowed here.",
        "err.no_mode": "This mode isn't available right now.",
        "err.leader_mode": "Only the lobby leader can change the mode.",
        "err.friend_gone": "This friend is no longer online.",
        "err.friend_busy": "{name} is busy right now.",
        "err.not_now": "Not possible right now.",
        "err.game_running": "The game is running.",
        "err.invite_gone": "This invite no longer exists.",
        "err.no_roles": "This mode has no role selection.",
        "err.bad_role": "Unknown role.",
        "err.two_roles": "Choose two different roles.",
        "err.leader_search": "Only the lobby leader can start the queue.",
        "err.cant_search": "The queue can't start yet (roles chosen?).",
        "err.runes_locked": "Rune pages can't be switched here right now.",
        "err.page_gone": "This rune page no longer exists.",
        "err.bench_gone": "That champion is no longer on the bench.",
        "err.swap_no": "Can't swap right now (cooldown?).",
        "err.key": "Invalid key. Scan the QR code on the PC again.",
        "err.phone_start": "Could not start the phone connection.",
        "err.running": "League Watcher is already running.",
        "map.11": "Summoner's Rift",
        "map.12": "Howling Abyss",
        "map.30": "Arena",
        "map.other": "Other modes",
        "mode.CLASSIC": "Summoner's Rift",
        "mode.ARAM": "ARAM",
        "mode.KIWI": "ARAM: Mayhem",
        "mode.CHERRY": "Arena",
        "mode.URF": "URF",
        "mode.SWIFTPLAY": "Swiftplay",
        "mode.custom": "Custom game",
        "friend.outOfGame": "Online",
        "friend.inQueue": "In queue",
        "friend.championSelect": "In champ select",
        "friend.inGame": "In game",
        "friend.spectating": "Spectating",
        "friend.hosting": "In a lobby",
        "friend.away": "Away",
        "role.TOP": "Top",
        "role.JUNGLE": "Jungle",
        "role.MIDDLE": "Mid",
        "role.BOTTOM": "Bot",
        "role.UTILITY": "Support",
        "role.FILL": "Fill",
        "name.someone": "Someone",
        "name.friend": "Friend",
        "name.rune_page": "Rune page",
        "name.champion": "Champion {id}",
    },
}


def text(lang: str, key: str, **args) -> str:
    """The text for a key in the given language (German if the language or the key is unknown)."""
    table = _T.get(lang) or _T[DEFAULT]
    found = table.get(key) or _T[DEFAULT].get(key) or key
    return found.format(**args) if args else found


def has(key: str) -> bool:
    return key in _T[DEFAULT]


def token(key: str) -> str:
    """Marks a key so it can be stored where a name from the client would stand (see local())."""
    return TOKEN + key


def local(lang: str, value):
    """Names from the client pass through unchanged; stored keys become text in the given language."""
    if isinstance(value, str) and value.startswith(TOKEN):
        return text(lang, value[len(TOKEN):])
    return value


def system_language() -> str:
    """"de" on a German Windows, otherwise "en", read from the display language. Used until the user
    picks a language in the window (watcher.start_language() prefers the remembered choice)."""
    try:
        import ctypes
        primary = ctypes.windll.kernel32.GetUserDefaultUILanguage() & 0x3FF
        return "de" if primary == 0x07 else "en"
    except Exception:
        return DEFAULT
