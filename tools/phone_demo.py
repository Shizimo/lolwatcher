"""Try the phone page without League: a simulated League client.

    .venv\\Scripts\\python.exe tools\\phone_demo.py          (draft: bans and picks)
    .venv\\Scripts\\python.exe tools\\phone_demo.py aram     (ARAM with bench)
    add "auto" to switch the Watcher on (accepts by itself); without it you accept on the phone

Then open http://127.0.0.1:47823/#k=demo in a browser (phone size via dev tools).
Only reachable from this PC (127.0.0.1), the real client is never contacted.
Flow: invitation from a friend -> lobby (you are the leader here, roles in draft) -> search
started from the phone -> ready check (accept or decline on the phone) -> champ select (ARAM: 3
champion cards first, then bench) -> game (engine sleeps) -> result screens -> "play again" from
the phone -> back in the lobby.
"""
from __future__ import annotations

import random
import sys
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import phone  # noqa: E402
import watcher  # noqa: E402

MODE = "aram" if "aram" in sys.argv[1:] else "draft"
AUTO = "auto" in sys.argv[1:]
ME = 2
POS = ["top", "jungle", "middle", "bottom", "utility"]
# id, name, map, game mode, ranked, role selection, category, available
QUEUES = [
    (400, "Normal (Draft)", 11, "CLASSIC", False, True, "PvP", "Available"),
    (420, "Ranked Solo/Duo", 11, "CLASSIC", True, True, "PvP", "Available"),
    (440, "Ranked Flex", 11, "CLASSIC", True, True, "PvP", "Available"),
    (480, "Swiftplay", 11, "SWIFTPLAY", False, True, "PvP", "Available"),
    (450, "ARAM", 12, "ARAM", False, False, "PvP", "Available"),
    (2400, "ARAM: Mayhem", 12, "KIWI", False, False, "PvP", "Available"),
    (1700, "Arena", 30, "CHERRY", False, False, "PvP", "Available"),
    (870, "Koop vs. KI (Einführung)", 11, "CLASSIC", False, False, "VersusAi", "Available"),  # filtered out
    (1300, "Nexus Blitz", 21, "NEXUSBLITZ", False, False, "PvP", "PlatformDisabled"),          # filtered out
]
FRIENDS = [
    {"summonerId": 777, "gameName": "Freund", "gameTag": "EUW", "availability": "chat",
     "product": "league_of_legends", "lol": {"gameStatus": "outOfGame"}},
    {"summonerId": 778, "gameName": "Nox", "gameTag": "EUW", "availability": "chat",
     "product": "league_of_legends", "lol": {"gameStatus": "outOfGame"}},
    {"summonerId": 779, "gameName": "Max", "gameTag": "1234", "availability": "dnd",
     "product": "league_of_legends", "lol": {"gameStatus": "inGame"}},
    {"summonerId": 780, "gameName": "Kai", "gameTag": "EUW", "availability": "away",
     "product": "league_of_legends", "lol": {"gameStatus": "outOfGame"}},
    {"summonerId": 781, "gameName": "Schlafmütze", "gameTag": "EUW", "availability": "offline",
     "product": "league_of_legends", "lol": {}},
    {"summonerId": 782, "gameName": "Valo", "gameTag": "EUW", "availability": "chat",
     "product": "valorant", "lol": {}},
]
# Rune pages carry the names a player typed. The English recording of the website demo shows these instead.
PAGE_NAMES_EN = {"ADC Eroberer": "ADC Conqueror", "Mid Komet": "Mid Comet", "Tank Nachbeben": "Tank Aftershock",
                 "Halb fertig": "Half done", "Elektrisieren Jungle": "Electrocute Jungle"}
# Player names are whatever the player chose. The made-up inviter carries a German word, so the English
# recording shows the English one (wherever it appears: invitation, friends list, history).
PLAYER_NAMES_EN = {"Freund#EUW": "Friend#EUW"}
SPELLS = ([(4, 14), (4, 32), (4, 32), (4, 7), (4, 13)] if MODE == "aram"
          else [(4, 14), (4, 11), (4, 12), (4, 7), (4, 3)])


class FakeClient:
    def __init__(self):
        self.lock = threading.RLock()
        self.champs = [int(k) for k in watcher.load_catalog()["champions"]] or list(range(1, 170))
        self.owned = [c for c in self.champs if random.random() < 0.8]
        self.game_until = 0.0
        page = lambda pid, name, primary, sub, keystone, valid=True: {
            "id": pid, "name": name, "isActive": False, "isValid": valid, "isEditable": True,
            "isTemporary": False, "primaryStyleId": primary, "subStyleId": sub,
            "selectedPerkIds": [keystone, 0, 0, 0, 0, 0, 5008, 5008, 5002]}
        self.pages = [
            page(101, "ADC Eroberer", 8000, 8400, 8010),
            page(102, "Mid Komet", 8200, 8300, 8229),
            page(103, "Tank Nachbeben", 8400, 8000, 8439),
            page(104, "Halb fertig", 8100, 0, 0, valid=False),  # invalid: must not show up
            page(105, "Elektrisieren Jungle", 8100, 8200, 8112),
        ]
        self.pages[0]["isActive"] = True
        self.invites = []
        self.next_invite = time.time() + 2
        self.lobby = None
        self.new_round("None")

    # ---- round flow ---------------------------------------------------------
    def new_round(self, phase="Matchmaking"):
        self.phase = phase
        self.phase_since = time.time()
        self.session = None
        self.accepted = False
        self.declined = False

    def make_lobby(self, queue_id=None, members=None):
        q = next(q for q in QUEUES if q[0] == (queue_id or (400 if MODE == "draft" else 450)))
        self.lobby = {
            "gameConfig": {"queueId": q[0], "gameMode": q[3], "showPositionSelector": q[5],
                           "maxLobbySize": 5, "isCustom": False},
            "localMember": {"summonerId": 1, "isLeader": True, "firstPositionPreference": "UNSELECTED",
                            "secondPositionPreference": "UNSELECTED"},
            "members": members or [{"summonerId": 1}],
            "canStartActivity": not q[5],
        }
        self.sent = {}

    def update_can_start(self):
        me = self.lobby["localMember"]
        if self.lobby["gameConfig"]["showPositionSelector"]:
            first, second = me["firstPositionPreference"], me["secondPositionPreference"]
            self.lobby["canStartActivity"] = first == "FILL" or ("UNSELECTED" not in (first, second))
    def start_champ_select(self):
        pool = random.sample(self.champs, 40)
        my_team = [{"cellId": i, "championId": 0, "championPickIntent": 0, "assignedPosition": "",
                    "spell1Id": SPELLS[i][0], "spell2Id": SPELLS[i][1]} for i in range(5)]
        their = [{"cellId": 5 + i, "championId": 0, "assignedPosition": ""} for i in range(5)]
        s = {"localPlayerCellId": ME, "myTeam": my_team, "theirTeam": their, "actions": [],
             "benchEnabled": False, "benchChampions": [], "timer": {}}
        if MODE == "aram":
            for p in my_team + their:
                p["championId"] = pool.pop()
            my_team[ME]["championId"] = 0
            # Like the real client: 3 cards in a list of their own, the pickable list holds every owned
            # champion, the bench stays empty until the cards are over (15 s), then 30 s to swap
            self.cards = [pool.pop(), pool.pop(), pool.pop()]
            self.bench_later = [pool.pop() for _ in range(3)]
            s["actions"] = [[dict(self.action(1, ME, "pick"), isInProgress=True)]]
            s["benchEnabled"] = True
            s["benchChampions"] = []
            self.groups = []
            self.set_timer(s, "BAN_PICK", 15_000)
        else:
            for i, p in enumerate(my_team):
                p["assignedPosition"] = POS[i]
            aid = iter(range(1, 100))
            # Like the real client: the bans count as "in progress" already in the planning phase,
            # but nothing sent for them is taken until BAN_PICK starts (see the PATCH below)
            ban_group = [dict(self.action(next(aid), c, "ban"), isInProgress=True) for c in range(10)]
            order = [[0], [5, 6], [1, 2], [7, 8], [3, 4], [9]]
            pick_groups = [[self.action(next(aid), c, "pick") for c in g] for g in order]
            s["actions"] = [ban_group] + pick_groups
            self.groups = s["actions"]
            self.pool = pool
            self.set_timer(s, "PLANNING", 8_000)
        self.session = s
        self.group = -1 if MODE == "draft" else None
        self.phase = "ChampSelect"
        self.phase_since = time.time()

    @staticmethod
    def action(aid, cell, kind):
        return {"id": aid, "actorCellId": cell, "championId": 0, "completed": False,
                "isAllyAction": cell < 5, "isInProgress": False, "type": kind}

    @staticmethod
    def set_timer(s, phase, ms):
        s["timer"] = {"phase": phase, "adjustedTimeLeftInPhase": ms,
                      "internalNowInEpochMs": int(time.time() * 1000), "totalTimeInPhase": ms}

    def time_left(self) -> float:
        t = self.session["timer"]
        return t["adjustedTimeLeftInPhase"] - (time.time() * 1000 - t["internalNowInEpochMs"])

    def step(self):
        """Moves the simulated world forward (called on every request)."""
        with self.lock:
            now = time.time()
            if self.phase == "None" and not self.invites and now > self.next_invite:
                self.invites = [{"invitationId": "demo-invite-1", "fromSummonerId": 777, "state": "Pending",
                                 "gameConfig": {"queueId": 400 if MODE == "draft" else 450,
                                                "gameMode": "CLASSIC" if MODE == "draft" else "ARAM"}}]
            elif self.phase == "Lobby" and self.lobby:
                for sid, inv in self.sent.items():  # invited friends accept after 3 s
                    if inv["state"] == "Pending" and now - inv["at"] > 3:
                        inv["state"] = "Accepted"
                        self.lobby["members"].append({"summonerId": sid})
            elif self.phase == "Matchmaking" and now - self.phase_since > 4:
                self.phase, self.phase_since = "ReadyCheck", now
            elif self.phase == "ReadyCheck" and self.accepted and now - self.phase_since > 1:
                self.start_champ_select()
            elif self.phase == "ChampSelect":
                self.step_champ_select(now)
            elif self.phase == "GameStart" and now - self.phase_since > 2:
                self.phase = "InProgress"
                self.game_until = now + 12
            elif self.phase == "InProgress" and now > self.game_until:
                self.phase, self.phase_since = "WaitingForStats", now
            elif self.phase == "WaitingForStats" and now - self.phase_since > 2:
                self.phase, self.phase_since = "PreEndOfGame", now   # honor screen
            elif self.phase == "PreEndOfGame" and now - self.phase_since > 4:
                self.phase, self.phase_since = "EndOfGame", now      # stays until "play again"
            elif self.phase == "ReadyCheck" and self.declined and now - self.phase_since > 1:
                self.new_round("Lobby")  # declined: out of the queue, back in the lobby

    def step_champ_select(self, now):
        s = self.session
        if MODE == "aram":
            card = s["actions"][0][0] if s["actions"] else None
            if s["timer"]["phase"] == "BAN_PICK" and self.time_left() <= 0:  # card time is up
                if card and not card["completed"]:
                    card["championId"] = card["championId"] or self.cards[0]
                    self.complete(card)
                s["benchChampions"] += [{"championId": c} for c in self.bench_later]
                self.set_timer(s, "FINALIZATION", 30_000)
            elif s["timer"]["phase"] == "FINALIZATION" and self.time_left() <= 0:
                self.phase, self.phase_since = "GameStart", now
            elif random.random() < 0.003 and s["benchChampions"]:  # a teammate takes from the bench
                s["benchChampions"].pop(0)
            return
        if s["timer"]["phase"] == "FINALIZATION":
            if self.time_left() <= 0:
                self.phase, self.phase_since = "GameStart", now
            return
        if self.group == -1:
            if self.time_left() <= 0:
                self.open_group(0)
            return
        group = self.groups[self.group]
        for a in group:
            if a["completed"] or a["actorCellId"] == ME:
                continue
            if now - self.group_since > a.setdefault("_delay", random.uniform(1.5, 6)):
                a["championId"] = self.pool.pop()
                self.complete(a)
        if self.time_left() <= 0:  # time is up: like the client, lock whatever is hovered
            for a in group:
                if not a["completed"]:
                    if not a["championId"]:
                        a["championId"] = self.pool.pop()
                    self.complete(a)
        if all(a["completed"] for a in group):
            if self.group + 1 < len(self.groups):
                self.open_group(self.group + 1)
            else:
                self.set_timer(s, "FINALIZATION", 15_000)

    def open_group(self, i):
        self.group = i
        self.group_since = time.time()
        for a in self.groups[i]:
            a["isInProgress"] = True
        self.set_timer(self.session, "BAN_PICK", 30_000)

    def complete(self, a):
        a["completed"], a["isInProgress"] = True, False
        if MODE == "aram" and a["actorCellId"] == ME:  # the cards not taken go to the bench
            self.session["benchChampions"] += [{"championId": c} for c in self.cards if c != a["championId"]]
        if a["type"] == "pick":
            for p in self.session["myTeam"] + self.session["theirTeam"]:
                if p["cellId"] == a["actorCellId"]:
                    p["championId"] = a["championId"]
                    p["championPickIntent"] = 0

    # ---- fake LCU ---------------------------------------------------------------
    def lcu(self, method, path, body=None):
        self.step()
        with self.lock:
            if path == "/lol-gameflow/v1/gameflow-phase":
                return 200, self.phase
            if path == "/lol-perks/v1/pages":
                return 200, self.pages
            if path == "/lol-lobby/v2/received-invitations":
                return 200, self.invites
            if path.startswith("/lol-lobby/v2/received-invitations/") and method == "POST":
                inv_id, verb = path.split("/")[-2:]
                if not any(i["invitationId"] == inv_id for i in self.invites):
                    return 404, None
                self.invites = []
                if verb == "accept":
                    self.make_lobby(members=[{"summonerId": 1}, {"summonerId": 777}])
                    self.new_round("Lobby")
                else:
                    self.next_invite = time.time() + 8
                return 204, None
            if path == "/lol-summoner/v1/summoners/777":
                return 200, {"gameName": "Freund", "tagLine": "EUW"}
            if path == "/lol-game-queues/v1/queues":
                return 200, [{"id": q[0], "description": q[1], "mapId": q[2], "gameMode": q[3], "isRanked": q[4],
                              "category": q[6], "queueAvailability": q[7], "isCustom": False} for q in QUEUES]
            if path.startswith("/lol-game-queues/v1/queues/"):
                qid = int(path.rsplit("/", 1)[1])
                return 200, {"description": next((q[1] for q in QUEUES if q[0] == qid), "")}
            if path == "/lol-chat/v1/friends":
                return 200, FRIENDS
            if path == "/lol-lobby/v2/lobby" and method == "POST":
                if self.phase not in ("None", "Lobby"):
                    return 400, None
                members = self.lobby["members"] if self.lobby and self.phase == "Lobby" else None
                self.make_lobby(body["queueId"], members)
                self.invites = []
                self.new_round("Lobby")
                return 200, self.lobby
            if path == "/lol-lobby/v2/lobby" and method == "DELETE":
                if self.phase != "Lobby":
                    return 400, None
                self.lobby = None
                self.next_invite = time.time() + 20
                self.new_round("None")
                return 204, None
            if path == "/lol-lobby/v2/lobby/invitations":
                if method == "POST" and self.phase == "Lobby" and self.lobby:
                    for inv in body:
                        self.sent[inv["toSummonerId"]] = {"toSummonerId": inv["toSummonerId"], "state": "Pending",
                                                          "at": time.time()}
                    return 200, list(self.sent.values())
                return 200, [{"toSummonerId": i["toSummonerId"], "state": i["state"]} for i in self.sent.values()]
            if path == "/lol-lobby/v2/lobby":
                return (200, self.lobby) if self.lobby and self.phase in ("Lobby", "Matchmaking") else (404, None)
            if path == "/lol-lobby/v1/lobby/members/localMember/position-preferences" and method == "PUT":
                if self.phase != "Lobby" or not self.lobby:
                    return 400, None
                me = self.lobby["localMember"]
                me["firstPositionPreference"] = body["firstPreference"]
                me["secondPositionPreference"] = body["secondPreference"]
                self.update_can_start()
                return 201, None
            if path == "/lol-lobby/v2/lobby/matchmaking/search":
                if method == "POST" and self.phase == "Lobby" and self.lobby and self.lobby["canStartActivity"]:
                    self.new_round("Matchmaking")
                    return 204, None
                if method == "DELETE" and self.phase == "Matchmaking":
                    self.new_round("Lobby")
                    return 204, None
                return 400, None
            if path == "/lol-perks/v1/currentpage" and method == "PUT":
                hit = next((p for p in self.pages if p["id"] == body and p["isValid"]), None)
                if not hit:
                    return 400, None
                for p in self.pages:
                    p["isActive"] = p is hit
                return 201, hit
            if path == "/lol-matchmaking/v1/ready-check":
                if self.phase != "ReadyCheck":
                    return 404, None
                answer = "Accepted" if self.accepted else "Declined" if self.declined else "None"
                return 200, {"state": "InProgress", "playerResponse": answer}
            if path in ("/lol-matchmaking/v1/ready-check/accept", "/lol-matchmaking/v1/ready-check/decline"):
                if self.phase != "ReadyCheck" or self.accepted or self.declined:
                    return 400, None
                if path.endswith("accept"):
                    self.accepted = True
                else:
                    self.declined = True
                return 204, None
            if path == "/lol-lobby/v2/play-again" and method == "POST":
                if self.phase not in ("PreEndOfGame", "EndOfGame") or not self.lobby:
                    return 400, None
                self.new_round("Lobby")
                return 204, None
            if self.phase != "ChampSelect" or not self.session:
                return 404, None
            s = self.session
            if path == "/lol-champ-select/v1/session":
                return 200, s
            if path == "/lol-gameflow/v1/session":
                return 200, {"gameData": {"queue": {"gameMode": "ARAM" if MODE == "aram" else "CLASSIC"}}}
            if path == "/lol-champ-select/v1/session/my-selection" and method == "PATCH":
                if s["timer"].get("phase") == "GAME_STARTING":
                    return 400, None
                me = s["myTeam"][ME]
                me["spell1Id"] = body.get("spell1Id", me["spell1Id"])
                me["spell2Id"] = body.get("spell2Id", me["spell2Id"])
                return 204, None
            if path == "/lol-champ-select/v1/pickable-champion-ids":
                return 200, self.owned
            if path == "/lol-lobby-team-builder/champ-select/v1/subset-champion-list":
                return 200, self.cards if MODE == "aram" else []
            if path == "/lol-champ-select/v1/bannable-champion-ids":
                return 200, self.champs
            if path.startswith("/lol-champ-select/v1/session/actions/") and method == "PATCH":
                aid = int(path.rsplit("/", 1)[1])
                a = next((a for g in s["actions"] for a in g if a["id"] == aid), None)
                if not a or a["actorCellId"] != ME or a["completed"]:
                    return 400, None
                if body.get("completed") and not a["isInProgress"]:
                    return 400, None
                if MODE == "aram" and body["championId"] not in self.cards:
                    return 400, None  # only one of the own cards
                if a["type"] == "ban" and s["timer"].get("phase") == "PLANNING":
                    return 204, None  # answered, but ignored
                a["championId"] = body["championId"]
                if a["type"] == "pick":
                    s["myTeam"][ME]["championPickIntent"] = body["championId"]
                    if a["isInProgress"]:
                        s["myTeam"][ME]["championId"] = body["championId"]
                if body.get("completed"):
                    self.complete(a)
                return 204, None
            if path.startswith("/lol-champ-select/v1/session/bench/swap/"):
                cid = int(path.rsplit("/", 1)[1])
                bench = s["benchChampions"]
                hit = next((b for b in bench if b["championId"] == cid), None)
                if not hit:
                    return 400, None
                hit["championId"], s["myTeam"][ME]["championId"] = s["myTeam"][ME]["championId"], cid
                return 204, None
            return 404, None

    def processes(self, names):
        out = {"leagueclientux.exe"}
        if self.phase == "InProgress":
            out.add(watcher.GAME_EXE)
        return out & names


def main():
    fake = FakeClient()
    watcher.lcu = fake.lcu
    watcher.running_processes = fake.processes
    w = watcher.Watcher()
    server = phone.PhoneServer(w, ROOT / "ui" / "phone", icon=ROOT / "assets" / "icon.png",
                               host="127.0.0.1", key="demo")
    w.start(check_updates=False)  # the demo stays on this PC
    if AUTO:
        w.set_enabled(True)
    if not server.start():
        sys.exit(server.error_text())
    print(f"Demo ({MODE}, {'Watcher an' if AUTO else 'annehmen am Handy'}) läuft: {server.pair_url}", flush=True)
    try:
        while True:
            time.sleep(1)
            fake.step()
    except KeyboardInterrupt:
        server.stop()
        w.stop()


if __name__ == "__main__":
    main()
