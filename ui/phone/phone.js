"use strict";
// League Watcher (phone). Talks only to the League Watcher on the PC, never to the League client.

const $ = (id) => document.getElementById(id);
const CDN = "https://ddragon.leagueoflegends.com/cdn";

// ---- language ------------------------------------------------------------
// German and English. The PC decides (view.lang, the language chosen in the app window); until the
// first view arrives the phone's own language is used. Names of champions, spells and runes come
// from the PC in the same language (catalog.lang).
const TEXT = {
  de: {
    status: {
      no_client:    ["Kein Client",     "Starte League of Legends am PC."],
      connecting:   ["Verbinde",        "Der League-Client startet noch."],
      waiting:      ["Bereit",          "Starte die Suche im Client. Die Championauswahl erscheint hier von selbst."],
      queue:        ["Suche läuft",     "Das Match wird automatisch angenommen."],
      ready:        ["Match gefunden",  "Wird angenommen."],
      champ_select: ["Championauswahl", "Lade die Auswahl."],
      sleeping:     ["Im Spiel",        "Der Watcher schläft, bis das Spiel vorbei ist. Viel Glück!"],
    },
    acceptManual: "Wird ein Match gefunden, nimmst du es hier an.",
    readyAsk: "Nimm das Match an oder lehne es ab.", readyAccepted: "Angenommen. Warte auf die anderen.",
    readyDeclined: "Abgelehnt.",
    gameOver: "Spiel vorbei", statsWait: "Das Ergebnis wird berechnet.",
    againText: "Zurück in die Lobby, gleicher Modus.", playAgain: "Nochmal spielen",
    phases: { PLANNING: "Planung", BAN_PICK: "Bannen und Wählen", FINALIZATION: "Letzte Vorbereitung", GAME_STARTING: "Spiel startet" },
    connecting: "Verbinde", moment: "Einen Moment.", connected: "Verbunden", disconnected: "Getrennt",
    notConnected: "Nicht verbunden", scanTitle: "QR-Code scannen",
    keyExpired: "Der Schlüssel ist abgelaufen (die App am PC wurde neu gestartet). Scanne den QR-Code im League Watcher am PC neu.",
    scanText: "Schalte im League Watcher am PC „Handy“ ein und scanne den QR-Code mit der Kamera.",
    pcDownTitle: "PC nicht erreichbar",
    pcDownText: "Läuft der League Watcher mit eingeschaltetem „Handy“? Handy und PC müssen im selben WLAN sein. Versuche es weiter.",
    noPc: "Keine Verbindung zum PC.",
    champSelect: "Championauswahl", picking: "Wählt noch", unknown: "Unbekannt", you: "Du",
    benchTake: (n) => `${n} von der Bank nehmen`,
    card: "Wähle eine Karte", turnBan: "Du bist dran: bannen", turnPick: "Du bist dran: wählen",
    soonBan: "Gleich bannst du", prePick: "Wähle schon vor",
    playing: (n) => `Du spielst ${n}`, lockedIn: (n) => `Festgelegt: ${n}`,
    noChamp: "Kein Champion", tapChamp: "Tippe einen Champion an", readyBan: "Bereit zum Bannen",
    readyLock: "Bereit zum Festlegen", hovered: "Vorgemerkt, du bist noch nicht dran", ban: "Bannen", lock: "Festlegen",
    noSpell: "Kein Zauber", spellHint: "Platz antippen zum Ändern", fixed: "Nicht mehr änderbar",
    spellChange: (k, n) => `${k}: ${n} ändern`,
    fill: "Egal",
    searching: "Suche läuft", inLobby: "In der Lobby", invite: "Einladung", ready: "Bereit",
    acceptAuto: "Das Match wird automatisch angenommen.", rolesThenSearch: "Wähle deine Rollen und starte die Suche.",
    startWhenReady: "Starte die Suche, wenn alle bereit sind.", invited: "Du wurdest eingeladen.",
    createOrWait: "Erstelle eine Lobby oder warte auf eine Einladung.",
    invitesYou: (n) => `${n} lädt dich ein`, game: "Spiel", decline: "Ablehnen", accept: "Annehmen",
    players: (m, s) => `${m}/${s} Spieler`, cancelSearch: "Suche abbrechen", startSearch: "Suche starten",
    leaderStarts: "Der Lobby-Leiter startet die Suche.", bothRoles: "Erst beide Rollen wählen.",
    cantStart: "Die Suche kann noch nicht starten.", changeMode: "Modus ändern", createLobby: "Lobby erstellen",
    current: "Aktuell", online: (n) => `${n} online`,
    fInLobby: "In der Lobby", fInvited: "Eingeladen", fBusy: "Beschäftigt", fAgain: "Nochmal", fInvite: "Einladen",
    noPage: "Keine aktive Seite", runeHint: "Antippen zum Wechseln",
    runeLabel: (n, can) => `Runenseite ${n}${can ? " wechseln" : ""}`,
    invites: "Einladungen", yourLobby: "Deine Lobby", mode: "Modus", leave: "Verlassen", role1: "Erste Rolle",
    role2: "Zweite Rolle", inviteFriends: "Freunde einladen", noFriends: "Gerade ist kein Freund in League online.",
    teamMine: "Dein Team", teamTheirs: "Gegner", yourSpells: "Deine Zauber", swapDF: "D und F tauschen",
    runePage: "Runenseite", bench: "Bank", benchHint: "Tippen zum Tauschen", benchEmpty: "Die Bank ist leer.",
    searchPh: "Champion suchen", clearSearch: "Suche leeren", noneFound: "Kein Champion gefunden.",
    alertTurnOn: "Benachrichtigung einschalten", alertTurnOff: "Benachrichtigung ausschalten",
    alertOn: "Benachrichtigung an. Der Bildschirm bleibt an, solange diese Seite offen ist.",
    alertOff: "Benachrichtigung aus.", alertLost: "Benachrichtigung aus. Tippe die Glocke neu an.",
    alertNone: "Dieser Browser kann weder Ton noch Vibration.",
  },
  en: {
    status: {
      no_client:    ["No client",       "Start League of Legends on the PC."],
      connecting:   ["Connecting",      "The League client is still starting."],
      waiting:      ["Ready",           "Start the queue in the client. Champ select shows up here by itself."],
      queue:        ["In queue",        "The match is accepted automatically."],
      ready:        ["Match found",     "Accepting."],
      champ_select: ["Champ select",    "Loading champ select."],
      sleeping:     ["In game",         "The Watcher sleeps until the game is over. Good luck!"],
    },
    acceptManual: "When a match is found, you accept it here.",
    readyAsk: "Accept the match or decline it.", readyAccepted: "Accepted. Waiting for the others.",
    readyDeclined: "Declined.",
    gameOver: "Game over", statsWait: "The result is being calculated.",
    againText: "Back to the lobby, same mode.", playAgain: "Play again",
    phases: { PLANNING: "Planning", BAN_PICK: "Bans and picks", FINALIZATION: "Final preparation", GAME_STARTING: "Game starting" },
    connecting: "Connecting", moment: "One moment.", connected: "Connected", disconnected: "Disconnected",
    notConnected: "Not connected", scanTitle: "Scan the QR code",
    keyExpired: "The key has expired (the app on the PC was restarted). Scan the QR code in League Watcher on the PC again.",
    scanText: "Switch on “Phone” in League Watcher on the PC and scan the QR code with your camera.",
    pcDownTitle: "PC not reachable",
    pcDownText: "Is League Watcher running with “Phone” switched on? Phone and PC must be on the same Wi-Fi. Still trying.",
    noPc: "No connection to the PC.",
    champSelect: "Champ select", picking: "Picking", unknown: "Unknown", you: "You",
    benchTake: (n) => `Take ${n} from the bench`,
    card: "Choose a card", turnBan: "Your turn: ban", turnPick: "Your turn: pick",
    soonBan: "You ban next", prePick: "Pick ahead",
    playing: (n) => `You're playing ${n}`, lockedIn: (n) => `Locked in: ${n}`,
    noChamp: "No champion", tapChamp: "Tap a champion", readyBan: "Ready to ban",
    readyLock: "Ready to lock in", hovered: "Hovered, it's not your turn yet", ban: "Ban", lock: "Lock in",
    noSpell: "No spell", spellHint: "Tap a slot to change", fixed: "Can no longer be changed",
    spellChange: (k, n) => `${k}: change ${n}`,
    fill: "Fill",
    searching: "In queue", inLobby: "In the lobby", invite: "Invite", ready: "Ready",
    acceptAuto: "The match is accepted automatically.", rolesThenSearch: "Pick your roles and start the queue.",
    startWhenReady: "Start the queue when everyone is ready.", invited: "You've been invited.",
    createOrWait: "Create a lobby or wait for an invite.",
    invitesYou: (n) => `${n} invites you`, game: "Game", decline: "Decline", accept: "Accept",
    players: (m, s) => `${m}/${s} players`, cancelSearch: "Cancel queue", startSearch: "Start queue",
    leaderStarts: "The lobby leader starts the queue.", bothRoles: "Pick both roles first.",
    cantStart: "The queue can't start yet.", changeMode: "Change mode", createLobby: "Create a lobby",
    current: "Current", online: (n) => `${n} online`,
    fInLobby: "In the lobby", fInvited: "Invited", fBusy: "Busy", fAgain: "Again", fInvite: "Invite",
    noPage: "No active page", runeHint: "Tap to switch",
    runeLabel: (n, can) => `${can ? "Switch rune page" : "Rune page"} ${n}`,
    invites: "Invites", yourLobby: "Your lobby", mode: "Mode", leave: "Leave", role1: "First role",
    role2: "Second role", inviteFriends: "Invite friends", noFriends: "No friend is online in League right now.",
    teamMine: "Your team", teamTheirs: "Enemies", yourSpells: "Your spells", swapDF: "Swap D and F",
    runePage: "Rune page", bench: "Bench", benchHint: "Tap to swap", benchEmpty: "The bench is empty.",
    searchPh: "Search champion", clearSearch: "Clear search", noneFound: "No champion found.",
    alertTurnOn: "Turn notifications on", alertTurnOff: "Turn notifications off",
    alertOn: "Notifications on. The screen stays on while this page is open.",
    alertOff: "Notifications off.", alertLost: "Notifications off. Tap the bell again.",
    alertNone: "This browser can do neither sound nor vibration.",
  },
};
const STATUS = {
  no_client:    { icon: "i-plug-off", tone: "warn" },
  connecting:   { icon: "i-plug-off", tone: "warn" },
  waiting:      { icon: "i-bolt",     tone: "active" },
  queue:        { icon: "i-search",   tone: "active" },
  ready:        { icon: "i-check",    tone: "hot" },
  champ_select: { icon: "i-user",     tone: "hot" },
  sleeping:     { icon: "i-moon",     tone: "sleep" },
};
let lang = "";
let T = TEXT.de;

// Fixed labels in the page: data-t text, data-t-first the text before a child element, data-t-label
// aria-label, data-t-ph placeholder. Returns true when the language really changed.
function setLang(next) {
  if (next === lang || !TEXT[next]) return false;
  lang = next;
  T = TEXT[lang];
  document.documentElement.lang = lang;
  document.querySelectorAll("[data-t]").forEach((el) => { el.textContent = T[el.dataset.t]; });
  document.querySelectorAll("[data-t-first]").forEach((el) => { el.firstChild.nodeValue = T[el.dataset.tFirst] + " "; });
  document.querySelectorAll("[data-t-label]").forEach((el) => { el.setAttribute("aria-label", T[el.dataset.tLabel]); });
  document.querySelectorAll("[data-t-ph]").forEach((el) => { el.setAttribute("placeholder", T[el.dataset.tPh]); });
  return true;
}
setLang((navigator.language || "de").toLowerCase().startsWith("de") ? "de" : "en");

// ---- key (from the QR code; new on every app start, kept only on this phone) ----
let key = "";
try { key = localStorage.getItem("lw-key") || ""; } catch (_) {}
function takeKeyFromHash() {
  const fromHash = new URLSearchParams(location.hash.slice(1)).get("k");
  if (!fromHash) return false;
  key = fromHash;
  try { localStorage.setItem("lw-key", key); } catch (_) {}
  history.replaceState(null, "", location.pathname);  // don't leave the key in the address bar
  return true;
}
takeKeyFromHash();
// Scanning a new QR code while the page is open only changes the part after "#": no reload happens
window.addEventListener("hashchange", () => { if (takeKeyFromHash()) connect(); });

// ---- state -------------------------------------------------------------
let catalog = null;          // {version, lang, byId: Map(id -> {id, name, img, search}), spells, runes}
let catalogBusy = false;     // asking the PC for the names in another language
let catalogTried = 0;
let view = null;             // last view from the PC
let viewAt = 0;              // when it arrived (for the timer)
let selected = 0;            // champion chosen on this phone (optimistic)
let selectedAt = 0;
let pending = false;
let locking = false;         // lock-in or ban sent, the PC is waiting for the client to confirm it
let lastAction = "";         // id:type of my current action, to notice a new turn
let spellSlot = -1;          // spell slot (0 = D, 1 = F) whose choices are open
let spellsLocal = null;      // [D, F] chosen on this phone until the PC confirms it
let spellsLocalAt = 0;
let runesOpen = false;       // rune page list unfolded
let runeLocal = 0;           // page chosen on this phone until the PC confirms it
let runeLocalAt = 0;
let rolesLocal = null;       // {first, second} chosen on this phone until the PC confirms it
let rolesLocalAt = 0;
const busyInvites = new Set();
const busyFriends = new Set();
let modesOpen = false;       // "change mode" list unfolded inside a lobby
let lobbyBusy = false;       // create / change / leave in progress
let answerBusy = false;      // accept / decline / play again sent, waiting for the PC
let tiles = new Map();       // id -> tile element
let gridKind = "";

// ---- small helpers -------------------------------------------------------
const norm = (s) => (s || "").normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase().replace(/[^a-z0-9]/g, "");

function champ(id) {
  return (catalog && catalog.byId.get(id)) || { id, name: id ? `Champion ${id}` : "", img: "" };
}

function portrait(id, cls = "", intent = false) {
  const el = document.createElement("span");
  el.className = "portrait " + cls;
  if (!id) { el.classList.add("empty"); return el; }
  const c = champ(id);
  if (intent) el.classList.add("intent");
  if (c.img && catalog) {
    const img = document.createElement("img");
    img.alt = "";
    img.loading = "lazy";
    img.decoding = "async";
    img.src = `${CDN}/${catalog.version}/img/champion/${c.img}.png`;
    img.onerror = () => { img.remove(); el.append(initials(c.name)); };
    el.append(img);
  } else {
    el.append(initials(c.name));
  }
  return el;
}

function initials(name) {
  const s = document.createElement("span");
  s.className = "initials";
  s.textContent = (name || "?").slice(0, 2);
  return s;
}

function spellIcon(spellId) {
  const sp = catalog && catalog.spells[String(spellId)];
  if (!sp) return document.createElement("span");
  const img = document.createElement("img");
  img.alt = sp[0];
  img.title = sp[0];
  img.src = `${CDN}/${catalog.version}/img/spell/${sp[1]}.png`;
  return img;
}

let toastTimer = 0;
function toast(text) {
  const t = $("toast");
  t.textContent = text;
  t.classList.add("show");
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => t.classList.remove("show"), 3200);
}

function setConn(state, text) {
  $("conn").dataset.state = state;
  $("conn-text").textContent = text;
}

// buttons: [[label, primary, onClick, disabled]] below the text (match found, game over), else none
function message(title, text, icon, tone, buttons = []) {
  document.body.dataset.view = "message";
  document.body.dataset.tone = tone;
  $("msg-title").textContent = title;
  $("msg-text").textContent = text;
  $("msg-icon").setAttribute("href", "#" + icon);
  $("lockbar").hidden = true;
  const box = $("msg-actions");
  box.hidden = !buttons.length;
  box.classList.toggle("single", buttons.length === 1);
  const sig = JSON.stringify(buttons.map(([label, primary, , disabled]) => [label, primary, disabled]));
  if (box.dataset.sig === sig) return;
  box.dataset.sig = sig;
  box.replaceChildren(...buttons.map(([label, primary, onClick, disabled]) => {
    const b = document.createElement("button");
    b.type = "button";
    b.className = "btn " + (primary ? "btn-primary" : "btn-ghost");
    b.textContent = label;
    b.disabled = !!disabled;
    b.addEventListener("click", onClick);
    return b;
  }));
}

// ---- talking to the PC ----------------------------------------------------
async function call(path, body) {
  const res = await fetch(path, {
    method: body ? "POST" : "GET",
    headers: Object.assign({ "X-Key": key }, body ? { "Content-Type": "application/json" } : {}),
    body: body ? JSON.stringify(body) : undefined,
    cache: "no-store",
  });
  if (res.status === 401) { unauthorized(); throw new Error("401"); }
  return res.json();
}

function unauthorized() {
  try { localStorage.removeItem("lw-key"); } catch (_) {}
  key = "";
  setConn("bad", T.notConnected);
  message(T.scanTitle, T.keyExpired, "i-qr", "warn");
}

function setCatalog(data) {
  const byId = new Map();
  for (const [id, name, img] of data.champions) byId.set(id, { id, name, img, search: norm(name) + " " + norm(img) });
  catalog = { version: data.version, lang: data.lang || "", byId, spells: data.spells || {}, runes: data.runes || {} };
  resetDrawn();  // rebuild everything that shows names and pictures
}

async function loadCatalog() {
  if (catalog) return;
  setCatalog(await call("/api/catalog"));
}

// The app window switched language: fetch the names again. The PC may still be loading them, then it
// answers in the old language and the next view tries again.
function refreshCatalog() {
  if (catalogBusy || performance.now() - catalogTried < 2500) return;
  catalogBusy = true;
  call("/api/catalog").then((data) => {
    if (catalog && data.lang && data.lang !== catalog.lang) {
      setCatalog(data);
      if (view) render(view);
    } else {
      catalogTried = performance.now();
    }
  }).catch(() => { catalogTried = performance.now(); }).finally(() => { catalogBusy = false; });
}

// Parts of the page are only redrawn when their data changed. After a new language or new names
// everything has to be drawn again.
function resetDrawn() {
  document.querySelectorAll("[data-sig]").forEach((el) => { el.dataset.sig = ""; });
  $("bench-wrap").dataset.key = "-";
  $("spell-slot-0").dataset.spell = $("spell-slot-1").dataset.spell = "";
  gridKind = "";
}

let streamCtrl = null;
let retryTimer = 0;
let failures = 0;

async function connect() {
  clearTimeout(retryTimer);
  if (!key) {
    setConn("bad", T.notConnected);
    message(T.scanTitle, T.scanText, "i-qr", "warn");
    return;
  }
  if (streamCtrl) streamCtrl.abort();
  const ctrl = new AbortController();
  streamCtrl = ctrl;
  try {
    await loadCatalog();
    const res = await fetch("/api/events", { headers: { "X-Key": key }, cache: "no-store", signal: ctrl.signal });
    if (res.status === 401) return unauthorized();
    if (!res.ok || !res.body) throw new Error("stream");
    failures = 0;
    setConn("ok", T.connected);
    const reader = res.body.getReader();
    const decoder = new TextDecoder();
    let buf = "";
    for (;;) {
      const { value, done } = await reader.read();
      if (done) break;
      buf += decoder.decode(value, { stream: true });
      let cut;
      while ((cut = buf.indexOf("\n\n")) >= 0) {
        const chunk = buf.slice(0, cut);
        buf = buf.slice(cut + 2);
        const data = chunk.split("\n").filter((l) => l.startsWith("data: ")).map((l) => l.slice(6)).join("\n");
        if (data) render(JSON.parse(data));
      }
    }
    throw new Error("closed");
  } catch (e) {
    if (ctrl.signal.aborted || e.message === "401") return;
    failures++;
    setConn("bad", T.disconnected);
    if (failures > 1 || !view) {
      message(T.pcDownTitle, T.pcDownText, "i-plug-off", "warn");
    }
    retryTimer = setTimeout(connect, Math.min(1500 * failures, 6000));
  } finally {
    if (streamCtrl === ctrl) streamCtrl = null;
  }
}

document.addEventListener("visibilitychange", () => {
  if (document.visibilityState === "visible" && !streamCtrl) connect();
});

// ---- notification: sound, vibration, screen stays on -------------------------
// Switched on with the bell and always off after loading the page (browsers allow sound only after a
// tap anyway), nothing is stored. It only works while this page is open and visible: a locked phone
// pauses the page, and real push messages would need a service on the internet.
// The screen is kept on with the Wake Lock API where the browser offers it (secure pages only, so not
// over http in the home network), otherwise with a tiny silent video that keeps playing (the usual
// "NoSleep" way). Its sound track is silent but present: a muted video does not keep an iPhone awake.
// Made with: ffmpeg -f lavfi -i color=c=black:s=32x32:r=2 -f lavfi -i anullsrc=r=8000:cl=mono -t 10
//   -c:v libx264 -profile:v baseline -level 3.0 -pix_fmt yuv420p -g 20 -c:a aac -b:a 8k
//   -map_metadata -1 -movflags +faststart awake.mp4
const AWAKE_VIDEO = "data:video/mp4;base64,AAAAIGZ0eXBpc29tAAACAGlzb21pc28yYXZjMW1wNDEAAAesbW9vdgAAAGxtdmhkAAAAAAAAAAAAAAAAAAAD6AAAJxAAAQAAAQAAAAAAAAAAAAAAAAEAAAAAAAAAAAAAAAAAAAABAAAAAAAAAAAAAAAAAABAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAwAAAul0cmFrAAAAXHRraGQAAAADAAAAAAAAAAAAAAABAAAAAAAAJxAAAAAAAAAAAAAAAAAAAAAAAAEAAAAAAAAAAAAAAAAAAAABAAAAAAAAAAAAAAAAAABAAAAAACAAAAAgAAAAAAAkZWR0cwAAABxlbHN0AAAAAAAAAAEAACcQAAAAAAABAAAAAAJhbWRpYQAAACBtZGhkAAAAAAAAAAAAAAAAAABAAAACgABVxAAAAAAALWhkbHIAAAAAAAAAAHZpZGUAAAAAAAAAAAAAAABWaWRlb0hhbmRsZXIAAAACDG1pbmYAAAAUdm1oZAAAAAEAAAAAAAAAAAAAACRkaW5mAAAAHGRyZWYAAAAAAAAAAQAAAAx1cmwgAAAAAQAAAcxzdGJsAAAAuHN0c2QAAAAAAAAAAQAAAKhhdmMxAAAAAAAAAAEAAAAAAAAAAAAAAAAAAAAAACAAIABIAAAASAAAAAAAAAABFUxhdmM2Mi4yOC4xMDAgbGlieDI2NAAAAAAAAAAAAAAAGP//AAAALmF2Y0MBQsAe/+EAFmdCwB7ZCWwEQAAAAwBAAAADAQPFi5IBAAVoy4PLIAAAABBwYXNwAAAAAQAAAAEAAAAUYnRydAAAAAAAAAKdAAAAAAAAABhzdHRzAAAAAAAAAAEAAAAUAAAgAAAAABRzdHNzAAAAAAAAAAEAAAABAAAAHHN0c2MAAAAAAAAAAQAAAAEAAAABAAAAAQAAAGRzdHN6AAAAAAAAAAAAAAAUAAAChwAAAAoAAAAKAAAACgAAAAoAAAAKAAAACgAAAAoAAAAKAAAACgAAAAoAAAAKAAAACgAAAAoAAAAKAAAACgAAAAoAAAAKAAAACgAAAAoAAABgc3RjbwAAAAAAAAAUAAAH8QAACogAAAqiAAAKvAAACtYAAArwAAALCgAACyQAAAs+AAALWAAAC3IAAAuIAAALogAAC7wAAAvWAAAL8AAADAoAAAwkAAAMPgAADFgAAAPtdHJhawAAAFx0a2hkAAAAAwAAAAAAAAAAAAAAAgAAAAAAACcQAAAAAAAAAAAAAAABAQAAAAABAAAAAAAAAAAAAAAAAAAAAQAAAAAAAAAAAAAAAAAAQAAAAAAAAAAAAAAAAAAAJGVkdHMAAAAcZWxzdAAAAAAAAAABAAAnEAAABAAAAQAAAAADZW1kaWEAAAAgbWRoZAAAAAAAAAAAAAAAAAAAH0AAATyAVcQAAAAAAC1oZGxyAAAAAAAAAABzb3VuAAAAAAAAAAAAAAAAU291bmRIYW5kbGVyAAAAAxBtaW5mAAAAEHNtaGQAAAAAAAAAAAAAACRkaW5mAAAAHGRyZWYAAAAAAAAAAQAAAAx1cmwgAAAAAQAAAtRzdGJsAAAAfnN0c2QAAAAAAAAAAQAAAG5tcDRhAAAAAAAAAAEAAAAAAAAAAAABABAAAAAAH0AAAAAAADZlc2RzAAAAAAOAgIAlAAIABICAgBdAFQAAAAAAH0AAAAEKBYCAgAUViFblAAaAgIABAgAAABRidHJ0AAAAAAAAH0AAAAEKAAAAIHN0dHMAAAAAAAAAAgAAAE8AAAQAAAAAAQAAAIAAAABAc3RzYwAAAAAAAAAEAAAAAQAAAAEAAAABAAAAAgAAAAQAAAABAAAADAAAAAMAAAABAAAADQAAAAQAAAABAAABVHN0c3oAAAAAAAAAAAAAAFAAAAAVAAAABAAAAAQAAAAEAAAABAAAAAQAAAAEAAAABAAAAAQAAAAEAAAABAAAAAQAAAAEAAAABAAAAAQAAAAEAAAABAAAAAQAAAAEAAAABAAAAAQAAAAEAAAABAAAAAQAAAAEAAAABAAAAAQAAAAEAAAABAAAAAQAAAAEAAAABAAAAAQAAAAEAAAABAAAAAQAAAAEAAAABAAAAAQAAAAEAAAABAAAAAQAAAAEAAAABAAAAAQAAAAEAAAABAAAAAQAAAAEAAAABAAAAAQAAAAEAAAABAAAAAQAAAAEAAAABAAAAAQAAAAEAAAABAAAAAQAAAAEAAAABAAAAAQAAAAEAAAABAAAAAQAAAAEAAAABAAAAAQAAAAEAAAABAAAAAQAAAAEAAAABAAAAAQAAAAEAAAABAAAAAQAAAAEAAAABAAAAGRzdGNvAAAAAAAAABUAAAfcAAAKeAAACpIAAAqsAAAKxgAACuAAAAr6AAALFAAACy4AAAtIAAALYgAAC3wAAAuSAAALrAAAC8YAAAvgAAAL+gAADBQAAAwuAAAMSAAADGIAAAAac2dwZAEAAAByb2xsAAAAAgAAAAH//wAAABxzYmdwAAAAAHJvbGwAAAABAAAAUAAAAAEAAABidWR0YQAAAFptZXRhAAAAAAAAACFoZGxyAAAAAAAAAABtZGlyYXBwbAAAAAAAAAAAAAAAAC1pbHN0AAAAJal0b28AAAAdZGF0YQAAAAEAAAAATGF2ZjYyLjEyLjEwMAAAAAhmcmVlAAAEnm1kYXTeAgBMYXZjNjIuMjguMTAwAAIwQA4AAAJvBgX//2vcRem95tlIt5Ys2CDZI+7veDI2NCAtIGNvcmUgMTY1IHIzMjIzIDA0ODBjYjAgLSBILjI2NC9NUEVHLTQgQVZDIGNvZGVjIC0gQ29weWxlZnQgMjAwMy0yMDI1IC0gaHR0cDovL3d3dy52aWRlb2xhbi5vcmcveDI2NC5odG1sIC0gb3B0aW9uczogY2FiYWM9MCByZWY9MyBkZWJsb2NrPTE6MDowIGFuYWx5c2U9MHgxOjB4MTExIG1lPWhleCBzdWJtZT03IHBzeT0xIHBzeV9yZD0xLjAwOjAuMDAgbWl4ZWRfcmVmPTEgbWVfcmFuZ2U9MTYgY2hyb21hX21lPTEgdHJlbGxpcz0xIDh4OGRjdD0wIGNxbT0wIGRlYWR6b25lPTIxLDExIGZhc3RfcHNraXA9MSBjaHJvbWFfcXBfb2Zmc2V0PS0yIHRocmVhZHM9MSBsb29rYWhlYWRfdGhyZWFkcz0xIHNsaWNlZF90aHJlYWRzPTAgbnI9MCBkZWNpbWF0ZT0xIGludGVybGFjZWQ9MCBibHVyYXlfY29tcGF0PTAgY29uc3RyYWluZWRfaW50cmE9MCBiZnJhbWVzPTAgd2VpZ2h0cD0wIGtleWludD0yMCBrZXlpbnRfbWluPTIgc2NlbmVjdXQ9NDAgaW50cmFfcmVmcmVzaD0wIHJjX2xvb2thaGVhZD0yMCByYz1jcmYgbWJ0cmVlPTEgY3JmPTIzLjAgcWNvbXA9MC42MCBxcG1pbj0wIHFwbWF4PTY5IHFwc3RlcD00IGlwX3JhdGlvPTEuNDAgYXE9MToxLjAwAIAAAAAQZYiEBX///w9FAAFC3yddeAEYIAcBGCAHARggBwEYIAcAAAAGQZo4CvlgARggBwEYIAcBGCAHARggBwAAAAZBmlQCvlgBGCAHARggBwEYIAcBGCAHAAAABkGaYBXywAEYIAcBGCAHARggBwEYIAcAAAAGQZqAFfLAARggBwEYIAcBGCAHARggBwAAAAZBmqAV8sABGCAHARggBwEYIAcBGCAHAAAABkGawBXywAEYIAcBGCAHARggBwEYIAcAAAAGQZrgFfLAARggBwEYIAcBGCAHARggBwAAAAZBmwAV8sABGCAHARggBwEYIAcBGCAHAAAABkGbIBXywAEYIAcBGCAHARggBwEYIAcAAAAGQZtAFfLAARggBwEYIAcBGCAHAAAABkGbYBXywAEYIAcBGCAHARggBwEYIAcAAAAGQZuAFfLAARggBwEYIAcBGCAHARggBwAAAAZBm6AV8sABGCAHARggBwEYIAcBGCAHAAAABkGbwBXywAEYIAcBGCAHARggBwEYIAcAAAAGQZvgFfLAARggBwEYIAcBGCAHARggBwAAAAZBmgAU8sABGCAHARggBwEYIAcBGCAHAAAABkGaIBTywAEYIAcBGCAHARggBwEYIAcAAAAGQZpAFPLAARggBwEYIAcBGCAHARggBwAAAAZBmmAS8sABGCAHARggBwEYIAcBGCAH";
// file: the sound (served by the PC next to this page).
// notes: plain tones as a stand-in if the file can't be loaded or decoded, [frequency in Hz, start in s,
// length in s]. buzz: vibration pattern in ms (Android only).
const SIGNALS = {
  match: { file: "match.mp3",
           notes: [[659.25, 0, .16], [830.61, .15, .16], [987.77, .3, .16], [1318.51, .45, .5],
                   [659.25, 1.05, .16], [830.61, 1.2, .16], [987.77, 1.35, .16], [1318.51, 1.5, .7]],
           buzz: [250, 100, 250, 100, 500] },
  turn:  { file: "turn.mp3", notes: [[880, 0, .14], [1174.66, .16, .32]], buzz: [100, 70, 100] },
};
const soundFiles = {};       // kind -> Promise of the file's bytes (null if it could not be loaded)
const sounds = {};           // kind -> decoded sound, ready to play
let soundsReady = null;      // Promise: decoding finished (started with the first tap on the bell)
let alertsOn = false;
let audioCtx = null;
let wakeLock = null;
let awakeVideo = null;
let lastStatus = null;       // null until the first view: no signal for what was already going on
let lastTurn = "";           // id:type of the action I am due for
let matchAt = -Infinity;     // when "match found" was signalled last

// The files are fetched right away (small, and a tap should not have to wait for them), decoded on the
// first tap on the bell, because only then there is something to decode them with.
for (const [kind, s] of Object.entries(SIGNALS)) {
  soundFiles[kind] = fetch(s.file).then((res) => (res.ok ? res.arrayBuffer() : null)).catch(() => null);
}

function prepareSounds() {
  if (soundsReady || !audioCtx) return soundsReady || Promise.resolve();
  const ctx = audioCtx;
  soundsReady = Promise.all(Object.keys(SIGNALS).map((kind) => soundFiles[kind].then((bytes) => {
    if (!bytes) return null;
    // callback form: older iPhones know no other
    return new Promise((done) => {
      try { ctx.decodeAudioData(bytes.slice(0), (sound) => { sounds[kind] = sound; done(); }, () => done()); }
      catch (_) { done(); }
    });
  })));
  return soundsReady;
}

function signal(kind) {
  if (!alertsOn) return;
  const s = SIGNALS[kind];
  if (audioCtx && sounds[kind]) {
    try {
      const src = audioCtx.createBufferSource();
      src.buffer = sounds[kind];
      src.connect(audioCtx.destination);
      src.start();
    } catch (_) {}
  } else if (audioCtx) {
    try {
      const t0 = audioCtx.currentTime + 0.03;
      for (const [freq, at, dur] of s.notes) {
        const osc = audioCtx.createOscillator();
        const gain = audioCtx.createGain();
        osc.type = "triangle";
        osc.frequency.value = freq;
        gain.gain.setValueAtTime(0.0001, t0 + at);
        gain.gain.exponentialRampToValueAtTime(0.5, t0 + at + 0.02);
        gain.gain.exponentialRampToValueAtTime(0.0001, t0 + at + dur);
        osc.connect(gain);
        gain.connect(audioCtx.destination);
        osc.start(t0 + at);
        osc.stop(t0 + at + dur + 0.05);
      }
    } catch (_) {}
  }
  try { if (navigator.vibrate) navigator.vibrate(s.buzz); } catch (_) {}
}

function keepAwake(on) {
  if (!on) {
    if (wakeLock) { wakeLock.release().catch(() => {}); wakeLock = null; }
    if (awakeVideo) awakeVideo.pause();
    return;
  }
  if (navigator.wakeLock) {
    navigator.wakeLock.request("screen").then((lock) => {
      if (alertsOn) wakeLock = lock; else lock.release().catch(() => {});
    }).catch(() => {});
    return;
  }
  if (!awakeVideo) {
    const v = document.createElement("video");
    v.className = "awake";  // has to be part of the page on newer iPhones (out of sight, see phone.css)
    v.setAttribute("playsinline", "");
    v.setAttribute("title", "League Watcher");
    v.loop = true;
    v.src = AWAKE_VIDEO;
    // jump back long before the end, so the video never stops at the seam of a loop
    v.addEventListener("timeupdate", () => { if (v.currentTime > 5) v.currentTime = Math.random(); });
    document.body.append(v);
    awakeVideo = v;
  }
  try {
    const playing = awakeVideo.play();  // must start inside the tap on the bell
    if (playing && playing.catch) playing.catch(() => {});
  } catch (_) {}
}

function updateBell() {
  const b = $("bell");
  b.setAttribute("aria-pressed", String(alertsOn));
  b.setAttribute("aria-label", alertsOn ? T.alertTurnOff : T.alertTurnOn);
  $("bell-icon").setAttribute("href", alertsOn ? "#i-bell" : "#i-bell-off");
}

function setAlerts(on, note) {
  if (on) {
    const Ctx = window.AudioContext || window.webkitAudioContext;
    try {
      if (!audioCtx && Ctx) audioCtx = new Ctx();
      if (audioCtx && audioCtx.state !== "running") {
        const resumed = audioCtx.resume();
        if (resumed && resumed.catch) resumed.catch(() => {});
      }
    } catch (_) {
      audioCtx = null;
    }
    if (!audioCtx && !navigator.vibrate) { toast(T.alertNone); return; }
  }
  alertsOn = on;
  keepAwake(on);
  updateBell();
  if (on) prepareSounds().then(() => signal("turn"));  // short sample: this is how it sounds
  toast(note || (on ? T.alertOn : T.alertOff));
}

// Back on the page: the wake lock ended and the video paused while the page was hidden. If the browser
// took the sound away as well (iPhone), the bell goes off, so it never looks armed while it is silent.
document.addEventListener("visibilitychange", () => {
  if (document.visibilityState !== "visible" || !alertsOn) return;
  keepAwake(true);
  if (!audioCtx) return;
  try {
    const resumed = audioCtx.resume();
    if (resumed && resumed.catch) resumed.catch(() => {});
  } catch (_) {}
  setTimeout(() => {
    if (alertsOn && audioCtx.state !== "running") setAlerts(false, T.alertLost);
  }, 800);
});

// Match found: the ready check appeared (or champ select began without one being seen).
// My turn: an action of mine became due (ban, pick, ARAM card).
function watchForSignals(v) {
  const status = v.status;
  const a = status === "champ_select" && v.champ_select ? v.champ_select.action : null;
  const turn = a && a.active ? `${a.id}:${a.type}` : "";
  if (lastStatus !== null) {
    const now = performance.now();
    if (status !== lastStatus && (status === "ready" || (status === "champ_select" && now - matchAt > 30000))) {
      matchAt = now;
      signal("match");
    } else if (turn && turn !== lastTurn) {
      signal("turn");
    }
  }
  lastStatus = status;
  lastTurn = turn;
}

// ---- rendering ---------------------------------------------------------
function render(v) {
  if (v !== view) watchForSignals(v);
  view = v;
  viewAt = performance.now();
  if (v.lang && setLang(v.lang)) {
    resetDrawn();
    updateBell();
    if (!streamCtrl) setConn("bad", T.disconnected); else setConn("ok", T.connected);
  }
  if (catalog && v.lang && catalog.lang && catalog.lang !== v.lang) refreshCatalog();
  if (v.status === "champ_select" && v.champ_select) return renderChampSelect(v.champ_select);
  selected = 0;
  spellSlot = -1;
  spellsLocal = null;
  runesOpen = false;
  runeLocal = 0;
  const lb = v.lobby;
  if (lb && lb.post_game) return renderPostGame(lb);
  if (lb && (lb.invites.length || lb.lobby || (lb.modes || []).length)) return renderLobby(v, lb);
  rolesLocal = null;
  if (v.status === "ready") return renderReady(v);
  const key = STATUS[v.status] ? v.status : "connecting";
  const s = STATUS[key];
  let [title, text] = T.status[key];
  if (v.status === "no_client" && v.client) text = T.status.connecting[1];
  if (v.status === "queue" && !v.enabled) text = T.acceptManual;
  message(title, text, s.icon, s.tone);
}

// Match found. Watcher on: the PC accepts by itself. Off: accept or decline here (the client still offers
// both as well). Older PCs send no "ready" field: then it is the automatic accept.
function renderReady(v) {
  const s = STATUS.ready;
  const answer = v.ready || "";
  if (v.enabled || answer === "" ) return message(T.status.ready[0], T.status.ready[1], s.icon, s.tone);
  if (answer === "Accepted") return message(T.status.ready[0], T.readyAccepted, s.icon, s.tone);
  if (answer === "Declined") return message(T.status.ready[0], T.readyDeclined, "i-x", "warn");
  message(T.status.ready[0], T.readyAsk, s.icon, s.tone, [
    [T.decline, false, () => answerReady(false), answerBusy],
    [T.accept, true, () => answerReady(true), answerBusy],
  ]);
}

// After the game: "play again" once the client shows the result (it refuses before that)
function renderPostGame(lb) {
  message(T.gameOver, lb.play_again ? T.againText : T.statsWait, "i-check", "active",
          [[answerBusy ? "…" : T.playAgain, true, playAgain, answerBusy || !lb.play_again]]);
}

async function answerReady(accept) {
  if (answerBusy) return;
  answerBusy = true;
  if (view) render(view);
  try {
    const r = await call("/api/ready", { accept });
    if (!r.ok) toast(r.error);
  } catch (e) {
    if (e.message !== "401") toast(T.noPc);
  }
  answerBusy = false;
  if (view) render(view);
}

async function playAgain() {
  if (answerBusy) return;
  answerBusy = true;
  if (view) render(view);
  try {
    const r = await call("/api/again", {});
    if (!r.ok) toast(r.error);
  } catch (e) {
    if (e.message !== "401") toast(T.noPc);
  }
  answerBusy = false;
  if (view) render(view);
}

function renderTeam(list, players, mine, cs) {
  const sig = JSON.stringify(players) + (catalog ? catalog.version : "");
  if (list.dataset.sig === sig) return;  // keep pictures steady between updates
  list.dataset.sig = sig;
  list.replaceChildren(...players.map((p) => {
    const li = document.createElement("li");
    li.className = "slot" + (p.me ? " me" : "");
    const shown = p.champ || (mine ? p.intent : 0);
    const isIntent = !p.champ && !!shown;
    li.append(portrait(shown, "", isIntent));

    const copy = document.createElement("div");
    copy.className = "slot-copy";
    const name = document.createElement("p");
    name.className = "slot-name" + (shown ? "" : " dim");
    name.textContent = shown ? champ(shown).name : (mine ? T.picking : T.unknown);
    const pos = document.createElement("p");
    pos.className = "slot-pos";
    pos.textContent = [p.me ? T.you : "", p.pos].filter(Boolean).join(" · ");
    copy.append(name, pos);
    if (mine && p.spells && p.spells.some(Boolean)) {
      const sp = document.createElement("div");
      sp.className = "spells";
      sp.append(...p.spells.map(spellIcon));
      copy.append(sp);
    }
    if (!pos.textContent) pos.remove();
    li.append(copy);
    return li;
  }));
}

function renderBans(row, ids) {
  const sig = ids.join(",");
  if (row.dataset.sig === sig) return;
  row.dataset.sig = sig;
  row.replaceChildren(...ids.map((id) => portrait(id)));
}

function renderBench(cs) {
  const wrap = $("bench-wrap");
  wrap.hidden = cs.bench === null || cs.bench === undefined;
  if (wrap.hidden) return;
  const key = cs.bench.join(",");
  if (wrap.dataset.key === key) return;
  wrap.dataset.key = key;
  $("bench-empty").hidden = cs.bench.length > 0;
  $("bench").replaceChildren(...cs.bench.map((id) => {
    const b = document.createElement("button");
    b.type = "button";
    b.className = "bench-item";
    b.setAttribute("aria-label", T.benchTake(champ(id).name));
    const name = document.createElement("span");
    name.className = "name";
    name.textContent = champ(id).name;
    b.append(portrait(id), name);
    b.addEventListener("click", () => benchSwap(id, b));
    return b;
  }));
}

function buildGrid(kind, cs) {
  const cards = isCardChoice(cs);
  const ids = kind === "ban" ? cs.bannable : cards ? cs.cards : cs.pickable;
  const all = catalog ? [...catalog.byId.keys()] : [];
  const list = (ids && ids.length ? ids : all).filter((id) => id > 0);
  // cards: the exact champions count (2-3 of them), otherwise only how many there are
  const sig = kind + ":" + (cards ? "cards:" + list.join(",") : list.length) + ":" + (catalog ? catalog.version : "");
  if (gridKind === sig) return;
  gridKind = sig;
  list.sort((a, b) => champ(a).name.localeCompare(champ(b).name, lang));
  tiles = new Map();
  $("grid").replaceChildren(...list.map((id) => {
    const t = document.createElement("button");
    t.type = "button";
    t.className = "tile";
    t.dataset.search = (catalog && catalog.byId.get(id) ? catalog.byId.get(id).search : String(id));
    const name = document.createElement("span");
    name.className = "name";
    name.textContent = champ(id).name;
    t.append(portrait(id), name);
    t.addEventListener("click", () => hover(id));
    tiles.set(id, t);
    return t;
  }));
  filterGrid();
}

function filterGrid() {
  const q = norm($("search").value);
  $("search-clear").hidden = !q;
  let shown = 0;
  for (const t of tiles.values()) {
    const hit = !q || t.dataset.search.includes(q);
    t.hidden = !hit;
    if (hit) shown++;
  }
  $("grid-empty").hidden = shown > 0 || tiles.size === 0;
}

function renderChampSelect(cs) {
  document.body.dataset.view = "cs";
  document.body.dataset.tone = "hot";
  const a = cs.action;

  // what this phone shows as chosen: own tap first, then what the client has
  const actionKey = a ? `${a.id}:${a.type}` : "";
  if (actionKey !== lastAction) {  // new turn (e.g. ban done, now pick): start fresh
    lastAction = actionKey;
    selected = 0;
    selectedAt = 0;
    $("search").value = "";
    filterGrid();
  }
  if (!a) selected = 0;
  else if (a.champ && (!selected || performance.now() - selectedAt > 1500)) selected = a.champ;

  const turn = !a ? (cs.pick_done ? "done" : "none") : (a.active ? "active" : "wait");
  document.body.dataset.turn = turn;
  // Bench modes (ARAM, Mayhem) have no bans or picks, their phase names would only confuse
  $("phase-label").textContent = cs.bench ? T.champSelect : (T.phases[cs.timer.phase] || T.champSelect);
  const me = cs.my_team.find((p) => p.me);
  $("turn").textContent =
    turn === "active" && isCardChoice(cs) ? T.card
    : turn === "active" ? (a.type === "ban" ? T.turnBan : T.turnPick)
    : turn === "wait" ? (a.type === "ban" ? T.soonBan : T.prePick)
    : cs.bench ? (me && me.champ ? T.playing(champ(me.champ).name) : "")
    : (me && me.champ ? T.lockedIn(champ(me.champ).name) : "");

  renderTeam($("team-mine"), cs.my_team, true, cs);
  renderTeam($("team-theirs"), cs.their_team, false, cs);
  renderBans($("bans-mine"), cs.bans.mine);
  renderBans($("bans-theirs"), cs.bans.theirs);
  $("bans").classList.toggle("none", !cs.bans.mine.length && !cs.bans.theirs.length);
  renderSpells(cs);
  renderRunes(cs);
  renderBench(cs);

  // picker
  const picking = !!a;
  $("picker").hidden = !picking;
  $("picker").classList.toggle("cards", isCardChoice(cs));
  $("lockbar").hidden = !picking;
  if (picking) {
    buildGrid(a.type, cs);
    const taken = new Set(cs.taken);
    for (const [id, t] of tiles) {
      t.classList.toggle("taken", taken.has(id));
      t.classList.toggle("selected", id === selected);
    }
    const sel = selected ? champ(selected) : null;
    if ($("sel-portrait").dataset.id !== String(selected)) {
      const pic = portrait(selected, "sel-portrait");
      pic.id = "sel-portrait";
      pic.dataset.id = String(selected);
      $("sel-portrait").replaceWith(pic);
    }
    $("sel-name").textContent = sel ? sel.name : T.noChamp;
    $("sel-sub").textContent = !sel ? T.tapChamp
      : a.active ? (a.type === "ban" ? T.readyBan : T.readyLock)
      : T.hovered;
    const btn = $("lock");
    btn.textContent = locking ? "…" : a.type === "ban" ? T.ban : T.lock;
    btn.classList.toggle("ban", a.type === "ban");
    btn.disabled = !a.active || !selected || pending || taken.has(selected);
  }
  tickTimer();
}

function tickTimer() {
  const cs = view && view.champ_select;
  if (!cs || document.body.dataset.view !== "cs") return;
  const left = Math.max(0, cs.timer.left - (performance.now() - viewAt));
  const sec = Math.ceil(left / 1000);
  $("timer").textContent = `${Math.floor(sec / 60)}:${String(sec % 60).padStart(2, "0")}`;
  $("timer").classList.toggle("low", sec <= 10 && document.body.dataset.turn === "active");
}
setInterval(tickTimer, 250);

// ---- actions -------------------------------------------------------------
async function hover(id) {
  const a = view && view.champ_select && view.champ_select.action;
  if (!a || pending) return;
  selected = id;
  selectedAt = performance.now();
  renderChampSelect(view.champ_select);
  // ARAM cards: only chosen here, the client gets the card with "Lock in" (nothing to hover there)
  if (isCardChoice(view.champ_select)) return;
  // "action" names the turn this tap was meant for: the PC refuses it if my turn has changed meanwhile
  try {
    const r = await call("/api/hover", { champ: id, action: a.id });
    if (!r.ok) { toast(r.error); dropTap(id); }
  } catch (e) {
    if (e.message !== "401") toast(T.noPc);
    dropTap(id);
  }
}

// The PC did not take the tap: show what the client really has again (unless another tap came after it)
function dropTap(id) {
  if (selected !== id) return;
  const cs = view && view.champ_select;
  selected = cs && cs.action ? cs.action.champ : 0;
  selectedAt = 0;
  if (cs && document.body.dataset.view === "cs") renderChampSelect(cs);
}

async function lockIn() {
  const a = view && view.champ_select && view.champ_select.action;
  if (!a || !a.active || !selected || pending) return;
  pending = locking = true;
  renderChampSelect(view.champ_select);
  // The PC answers only after it has read the lock-in or ban back from the client (about a second at most)
  try {
    const r = await call("/api/lock", { champ: selected, action: a.id });
    if (!r.ok) toast(r.error);
    else $("search").value = "";
  } catch (e) {
    if (e.message !== "401") toast(T.noPc);
  } finally {
    pending = locking = false;
    if (view && view.champ_select && document.body.dataset.view === "cs") renderChampSelect(view.champ_select);
  }
}

// ---- summoner spells ------------------------------------------------------
function spellName(id) {
  const sp = catalog && catalog.spells[String(id)];
  return sp ? sp[0] : T.noSpell;
}

function spellPic(id) {
  const box = document.createElement("span");
  box.className = "spell-pic";
  const sp = catalog && catalog.spells[String(id)];
  if (sp) {
    const img = document.createElement("img");
    img.alt = "";
    img.src = `${CDN}/${catalog.version}/img/spell/${sp[1]}.png`;
    box.append(img);
  }
  return box;
}

function currentSpells() {
  const cs = view && view.champ_select;
  return spellsLocal || (cs && cs.spells ? cs.spells.mine : [0, 0]);
}

function renderSpells(cs) {
  const info = cs.spells || {};
  const box = $("spellbox");
  box.hidden = !info.allowed || !info.allowed.length;
  if (box.hidden) return;
  // the own choice wins until the PC reports it (or after 2.5 s, if the client ignored it)
  if (spellsLocal && ((info.mine[0] === spellsLocal[0] && info.mine[1] === spellsLocal[1])
                      || performance.now() - spellsLocalAt > 2500)) spellsLocal = null;
  const mine = currentSpells();
  const editable = !!info.editable;
  if (!editable) spellSlot = -1;
  $("spell-hint").textContent = editable ? T.spellHint : T.fixed;

  [0, 1].forEach((i) => {
    const slot = $("spell-slot-" + i);
    slot.disabled = !editable;
    slot.setAttribute("aria-expanded", String(spellSlot === i));
    slot.setAttribute("aria-label", T.spellChange(i ? "F" : "D", spellName(mine[i])));
    if (slot.dataset.spell !== String(mine[i]) || slot.dataset.version !== (catalog ? catalog.version : "")) {
      slot.dataset.spell = String(mine[i]);
      slot.dataset.version = catalog ? catalog.version : "";
      slot.querySelector(".spell-pic").replaceWith(spellPic(mine[i]));
      slot.querySelector(".spell-name").textContent = spellName(mine[i]);
    }
  });
  $("spell-swap").disabled = !editable;

  const choices = $("spell-choices");
  choices.hidden = spellSlot < 0;
  if (spellSlot < 0) { choices.dataset.sig = ""; return; }
  const sig = spellSlot + ":" + mine.join(",") + ":" + info.allowed.join(",");
  if (choices.dataset.sig === sig) return;
  choices.dataset.sig = sig;
  const other = mine[1 - spellSlot];
  choices.replaceChildren(...info.allowed.map((id) => {
    const b = document.createElement("button");
    b.type = "button";
    b.className = "spell-choice";
    if (id === mine[spellSlot]) b.classList.add("current");
    if (id === other) {  // picking the other slot's spell swaps both, like in the client
      b.classList.add("other");
      b.dataset.other = spellSlot === 0 ? "(F)" : "(D)";
    }
    const label = document.createElement("span");
    label.className = "label";
    label.textContent = spellName(id);
    b.append(spellPic(id), label);
    b.addEventListener("click", () => chooseSpell(id));
    return b;
  }));
}

function openSpellSlot(i) {
  spellSlot = spellSlot === i ? -1 : i;
  if (view && view.champ_select) renderSpells(view.champ_select);
}

function chooseSpell(id) {
  const slot = spellSlot;
  if (slot < 0) return;
  const next = currentSpells().slice();
  const other = 1 - slot;
  if (next[other] === id) next[other] = next[slot];
  next[slot] = id;
  spellSlot = -1;
  setSpells(next);
}

async function setSpells(pair) {
  const now = currentSpells();
  if (pair[0] === now[0] && pair[1] === now[1]) {
    if (view && view.champ_select) renderSpells(view.champ_select);
    return;
  }
  spellsLocal = pair;
  spellsLocalAt = performance.now();
  if (view && view.champ_select) renderSpells(view.champ_select);
  try {
    const r = await call("/api/spells", { spell1: pair[0], spell2: pair[1] });
    if (!r.ok) {
      toast(r.error);
      spellsLocal = null;
    }
  } catch (e) {
    spellsLocal = null;
    if (e.message !== "401") toast(T.noPc);
  }
  if (view && view.champ_select) renderSpells(view.champ_select);
}

// In ARAM / Mayhem the start offers 2-3 champion cards (a list of their own, cs.cards): shown big
// instead of the search grid
function isCardChoice(cs) {
  const a = cs.action;
  return !!a && a.type === "pick" && Array.isArray(cs.cards) && cs.cards.length > 0;
}

// ---- lobby: invitations, roles, search ---------------------------------------
const ROLES = [["TOP", "Top"], ["JUNGLE", "Jungle"], ["MIDDLE", "Mid"], ["BOTTOM", "Bot"], ["UTILITY", "Support"], ["FILL", ""]];
const roleName = (key, label) => (key === "FILL" ? T.fill : label);

function renderLobby(v, lb) {
  document.body.dataset.view = "lobby";
  $("lobby-wrap").hidden = !lb.lobby;
  $("invites-wrap").hidden = !lb.invites.length;
  const lobby = lb.lobby;
  const searching = lobby ? lobby.searching : v.status === "queue";
  document.body.dataset.tone = searching ? "active" : (lb.invites.length ? "hot" : "active");
  $("lobby-icon").setAttribute("href", searching ? "#i-search" : lb.invites.length && !lobby ? "#i-user" : "#i-bolt");
  $("lobby-title").textContent = searching ? T.searching : lobby ? T.inLobby : lb.invites.length ? T.invite : T.ready;
  $("lobby-text").textContent = searching ? (v.enabled ? T.acceptAuto : T.acceptManual)
    : lobby ? (lobby.positions ? T.rolesThenSearch : T.startWhenReady)
    : lb.invites.length ? T.invited
    : T.createOrWait;

  // invitations
  const sigInv = JSON.stringify(lb.invites) + [...busyInvites].join();
  if ($("invites").dataset.sig !== sigInv) {
    $("invites").dataset.sig = sigInv;
    $("invites").replaceChildren(...lb.invites.map((inv) => {
      const card = document.createElement("div");
      card.className = "invite";
      const head = document.createElement("div");
      head.className = "invite-head";
      head.innerHTML = '<span class="invite-avatar"><svg><use href="#i-user"/></svg></span>';
      const copy = document.createElement("div");
      copy.className = "invite-copy";
      const from = document.createElement("p");
      from.className = "invite-from";
      from.textContent = T.invitesYou(inv.from);
      const queue = document.createElement("p");
      queue.className = "invite-queue";
      queue.textContent = inv.queue || T.game;
      copy.append(from, queue);
      head.append(copy);
      const actions = document.createElement("div");
      actions.className = "invite-actions";
      const no = document.createElement("button");
      no.type = "button";
      no.className = "btn btn-ghost";
      no.textContent = T.decline;
      const yes = document.createElement("button");
      yes.type = "button";
      yes.className = "btn btn-primary";
      yes.textContent = T.accept;
      no.disabled = yes.disabled = busyInvites.has(inv.id);
      no.addEventListener("click", () => answerInvite(inv.id, false));
      yes.addEventListener("click", () => answerInvite(inv.id, true));
      actions.append(no, yes);
      card.append(head, actions);
      return card;
    }));
  }
  if (!lobby || searching) modesOpen = modesOpen && !!lobby && !searching;
  renderModes(lb, lobby, searching);
  renderFriends(lb, lobby, searching);
  if (!lobby) return;

  // own lobby
  const modeBtn = $("mode-btn");
  modeBtn.hidden = !lobby.leader || searching || !(lb.modes || []).length;
  modeBtn.setAttribute("aria-expanded", String(modesOpen));
  $("leave-btn").disabled = searching || lobbyBusy;
  $("lobby-queue").textContent = lobby.queue || "Lobby";
  $("lobby-meta").textContent = lobby.size ? T.players(lobby.members, lobby.size) : "";
  if (rolesLocal && ((rolesLocal.first === lobby.first && rolesLocal.second === lobby.second)
                     || performance.now() - rolesLocalAt > 3000)) rolesLocal = null;
  const roles = rolesLocal || { first: lobby.first, second: lobby.second };
  $("roles").hidden = !lobby.positions;
  if (lobby.positions) {
    renderRoleRow($("role-first"), roles, "first", searching);
    renderRoleRow($("role-second"), roles, "second", searching || roles.first === "FILL" || roles.first === "UNSELECTED");
  }
  const btn = $("search-btn");
  btn.classList.toggle("cancel", searching);
  btn.textContent = searching ? T.cancelSearch : T.startSearch;
  btn.disabled = !searching && (!lobby.leader || !lobby.can_search);
  $("lobby-note").textContent = searching ? ""
    : !lobby.leader ? T.leaderStarts
    : !lobby.can_search ? (lobby.positions ? T.bothRoles : T.cantStart)
    : "";
}

function renderModes(lb, lobby, searching) {
  const modes = lb.modes || [];
  const show = !searching && modes.length > 0 && (!lobby || (modesOpen && lobby.leader));
  $("modes-wrap").hidden = !show;
  if (!show) { $("modes").dataset.sig = ""; return; }
  $("modes-title").textContent = lobby ? T.changeMode : T.createLobby;
  const current = lobby ? lobby.queue_id : 0;
  const sig = JSON.stringify(modes) + current + lobbyBusy;
  if ($("modes").dataset.sig === sig) return;
  $("modes").dataset.sig = sig;
  const items = [];
  let group = "";
  for (const m of modes) {
    if (m.group !== group) {
      group = m.group;
      const h = document.createElement("p");
      h.className = "mode-group";
      h.textContent = group;
      items.push(h);
    }
    const b = document.createElement("button");
    b.type = "button";
    b.className = "mode-row" + (m.id === current ? " current" : "");
    b.disabled = lobbyBusy;
    const name = document.createElement("span");
    name.textContent = m.name;
    b.append(name);
    if (m.ranked || m.id === current) {
      const tag = document.createElement("span");
      tag.className = "tag";
      tag.textContent = m.id === current ? T.current : "Ranked";
      b.append(tag);
    }
    if (m.id !== current) b.addEventListener("click", () => createLobby(m.id));
    items.push(b);
  }
  $("modes").replaceChildren(...items);
}

function renderFriends(lb, lobby, searching) {
  const friends = lb.friends || [];
  const show = !!lobby && !searching;
  $("friends-wrap").hidden = !show;
  if (!show) return;
  $("friends-meta").textContent = friends.length ? T.online(friends.length) : "";
  $("friends-empty").hidden = friends.length > 0;
  const sig = JSON.stringify(friends) + [...busyFriends].join();
  if ($("friends").dataset.sig === sig) return;
  $("friends").dataset.sig = sig;
  $("friends").replaceChildren(...friends.map((f) => {
    const row = document.createElement("div");
    row.className = "friend";
    const av = document.createElement("span");
    av.className = "friend-avatar";
    av.textContent = f.name.slice(0, 1).toUpperCase();
    const copy = document.createElement("div");
    copy.className = "friend-copy";
    const name = document.createElement("p");
    name.className = "friend-name";
    name.textContent = f.name;
    const st = document.createElement("p");
    st.className = "friend-status" + (f.online ? " online" : "");
    st.textContent = f.status;
    copy.append(name, st);
    const b = document.createElement("button");
    b.type = "button";
    const label = f.state === "member" ? T.fInLobby : f.state === "invited" ? T.fInvited
      : !f.can ? T.fBusy : f.state === "declined" ? T.fAgain : T.fInvite;
    const active = !f.state || f.state === "declined";
    b.className = "btn " + (active && f.can ? "btn-primary" : "btn-ghost");
    b.textContent = busyFriends.has(f.id) ? "…" : label;
    b.disabled = !active || !f.can || busyFriends.has(f.id);
    b.addEventListener("click", () => inviteFriend(f.id));
    row.append(av, copy, b);
    return row;
  }));
}

async function createLobby(queue) {
  lobbyBusy = true;
  modesOpen = false;
  if (view) render(view);
  try {
    const r = await call("/api/lobby", { queue });
    if (!r.ok) toast(r.error);
  } catch (e) {
    if (e.message !== "401") toast(T.noPc);
  }
  lobbyBusy = false;
  if (view) render(view);
}

async function inviteFriend(id) {
  busyFriends.add(id);
  if (view) render(view);
  try {
    const r = await call("/api/friend", { id });
    if (!r.ok) toast(r.error);
  } catch (e) {
    if (e.message !== "401") toast(T.noPc);
  }
  setTimeout(() => { busyFriends.delete(id); if (view) render(view); }, 1500);  // until the list shows "Eingeladen"
}

async function leaveLobby() {
  lobbyBusy = true;
  if (view) render(view);
  try {
    const r = await call("/api/leave", {});
    if (!r.ok) toast(r.error);
  } catch (e) {
    if (e.message !== "401") toast(T.noPc);
  }
  lobbyBusy = false;
  if (view) render(view);
}

function renderRoleRow(row, roles, slot, disabled) {
  const sig = JSON.stringify(roles) + slot + disabled;
  if (row.dataset.sig === sig) return;
  row.dataset.sig = sig;
  row.replaceChildren(...ROLES.map(([key, label]) => {
    const b = document.createElement("button");
    b.type = "button";
    b.className = "role-chip" + (roles[slot] === key ? " on" : "");
    b.textContent = roleName(key, label);
    b.disabled = disabled;
    b.setAttribute("aria-pressed", String(roles[slot] === key));
    b.addEventListener("click", () => chooseRole(slot, key));
    return b;
  }));
}

function chooseRole(slot, key) {
  const lb = view && view.lobby && view.lobby.lobby;
  if (!lb) return;
  const cur = rolesLocal || { first: lb.first, second: lb.second };
  const next = { ...cur };
  const other = slot === "first" ? "second" : "first";
  if (next[other] === key) next[other] = cur[slot];  // picking the other row's role swaps them
  next[slot] = key;
  if (next.first === "FILL") next.second = "UNSELECTED";
  if (next.second === "UNSELECTED" && next.first !== "FILL") {  // first role set, second still open: show it
    rolesLocal = next;
    rolesLocalAt = performance.now() + 60000;  // keep until the second role is chosen
    renderLobby(view, view.lobby);
    return;
  }
  sendRoles(next);
}

async function sendRoles(next) {
  rolesLocal = next;
  rolesLocalAt = performance.now();
  renderLobby(view, view.lobby);
  try {
    const r = await call("/api/positions", { first: next.first, second: next.second });
    if (!r.ok) { toast(r.error); rolesLocal = null; }
  } catch (e) {
    rolesLocal = null;
    if (e.message !== "401") toast(T.noPc);
  }
  if (view && view.lobby) render(view);
}

async function answerInvite(id, accept) {
  busyInvites.add(id);
  if (view) render(view);
  try {
    const r = await call("/api/invite", { id, accept });
    if (!r.ok) toast(r.error);
  } catch (e) {
    if (e.message !== "401") toast(T.noPc);
  }
  busyInvites.delete(id);
  if (view) render(view);
}

async function toggleSearch() {
  const lb = view && view.lobby && view.lobby.lobby;
  if (!lb) return;
  const btn = $("search-btn");
  btn.disabled = true;
  try {
    const r = await call("/api/search", { start: !lb.searching });
    if (!r.ok) toast(r.error);
  } catch (e) {
    if (e.message !== "401") toast(T.noPc);
  }
  if (view) render(view);
}

// ---- rune pages (choose only, no editor) -----------------------------------
function runeImg(id) {
  const r = catalog && catalog.runes[String(id)];
  if (!r) return null;
  const img = document.createElement("img");
  img.alt = "";
  img.src = `${CDN}/img/${r[1]}`;
  return img;
}

function runeName(id) {
  const r = catalog && catalog.runes[String(id)];
  return r ? r[0] : "";
}

function fillRuneRow(row, page, end) {
  const key = document.createElement("span");
  key.className = "rune-keystone";
  const ks = runeImg(page.keystone) || runeImg(page.primary);
  if (ks) key.append(ks);
  const subImg = runeImg(page.sub);
  if (subImg) {
    const sub = document.createElement("span");
    sub.className = "rune-sub";
    sub.append(subImg);
    key.append(sub);
  }
  const copy = document.createElement("span");
  copy.className = "rune-copy";
  const name = document.createElement("span");
  name.className = "rune-name";
  name.textContent = page.name;
  const trees = document.createElement("span");
  trees.className = "rune-trees";
  trees.textContent = [runeName(page.keystone), [runeName(page.primary), runeName(page.sub)].filter(Boolean).join(" + ")]
    .filter(Boolean).join(" · ");
  copy.append(name, trees);
  const tail = document.createElement("span");
  tail.className = "rune-end";
  tail.innerHTML = end ? `<svg><use href="#${end}"/></svg>` : "";
  row.replaceChildren(key, copy, tail);
}

function renderRunes(cs) {
  const info = cs.runes || {};
  const pages = info.pages || [];
  const box = $("runebox");
  box.hidden = !pages.length;
  if (box.hidden) { runesOpen = false; return; }
  const serverActive = (pages.find((p) => p.active) || {}).id || 0;
  if (runeLocal && (runeLocal === serverActive || performance.now() - runeLocalAt > 3000)) runeLocal = 0;
  const activeId = runeLocal || serverActive;
  const editable = !!info.editable;
  if (!editable) runesOpen = false;
  $("rune-hint").textContent = editable ? (pages.length > 1 ? T.runeHint : "") : T.fixed;

  const current = pages.find((p) => p.id === activeId) || { id: 0, name: T.noPage, keystone: 0, primary: 0, sub: 0 };
  const btn = $("rune-current");
  btn.disabled = !editable || pages.length < 2;
  btn.setAttribute("aria-expanded", String(runesOpen));
  btn.setAttribute("aria-label", T.runeLabel(current.name, !btn.disabled));
  const sigCur = JSON.stringify(current) + (catalog ? catalog.version : "") + btn.disabled;
  if (btn.dataset.sig !== sigCur) {
    btn.dataset.sig = sigCur;
    fillRuneRow(btn, current, btn.disabled ? "" : "i-chevron");
  }

  const list = $("rune-list");
  list.hidden = !runesOpen;
  if (!runesOpen) { list.dataset.sig = ""; return; }
  const sig = JSON.stringify(pages) + activeId;
  if (list.dataset.sig === sig) return;
  list.dataset.sig = sig;
  list.replaceChildren(...pages.map((page) => {
    const row = document.createElement("button");
    row.type = "button";
    row.className = "rune-row" + (page.id === activeId ? " active" : "");
    fillRuneRow(row, page, page.id === activeId ? "i-check" : "");
    row.addEventListener("click", () => chooseRunePage(page.id));
    return row;
  }));
}

async function chooseRunePage(id) {
  runesOpen = false;
  const cs = view && view.champ_select;
  const active = cs && cs.runes ? ((cs.runes.pages || []).find((p) => p.active) || {}).id : 0;
  if (id === (runeLocal || active)) { if (cs) renderRunes(cs); return; }
  runeLocal = id;
  runeLocalAt = performance.now();
  if (cs) renderRunes(cs);
  try {
    const r = await call("/api/runes", { page: id });
    if (!r.ok) { toast(r.error); runeLocal = 0; }
  } catch (e) {
    runeLocal = 0;
    if (e.message !== "401") toast(T.noPc);
  }
  if (view && view.champ_select) renderRunes(view.champ_select);
}

async function benchSwap(id, btn) {
  if (pending) return;
  pending = true;
  btn.classList.add("busy");
  try {
    const r = await call("/api/bench", { champ: id });
    if (!r.ok) toast(r.error);
  } catch (e) {
    if (e.message !== "401") toast(T.noPc);
  } finally {
    pending = false;
    btn.classList.remove("busy");
  }
}

$("bell").addEventListener("click", () => setAlerts(!alertsOn));
$("lock").addEventListener("click", lockIn);
$("spell-slot-0").addEventListener("click", () => openSpellSlot(0));
$("search-btn").addEventListener("click", toggleSearch);
$("mode-btn").addEventListener("click", () => { modesOpen = !modesOpen; if (view) render(view); });
$("leave-btn").addEventListener("click", leaveLobby);
$("rune-current").addEventListener("click", () => {
  runesOpen = !runesOpen;
  if (view && view.champ_select) renderRunes(view.champ_select);
});
$("spell-slot-1").addEventListener("click", () => openSpellSlot(1));
$("spell-swap").addEventListener("click", () => { const m = currentSpells(); spellSlot = -1; setSpells([m[1], m[0]]); });
$("search").addEventListener("input", filterGrid);
$("search-clear").addEventListener("click", () => { $("search").value = ""; filterGrid(); $("search").focus(); });

connect();
