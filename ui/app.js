"use strict";

// Labels of the window in German and English. History entries arrive ready-made from the engine
// (texts.py), in the same language: state.lang decides both.
const TEXT = {
  de: {
    status: {
      no_client:    ["Kein Client",     "Starte League of Legends"],
      connecting:   ["Verbinde",        "League-Client startet noch"],
      waiting:      ["Bereit",          "Wartet auf die Spielsuche"],
      queue:        ["Suche läuft",     "Nimmt das Match automatisch an"],
      ready:        ["Match gefunden",  "Wird angenommen"],
      champ_select: ["Championauswahl", "Wähle deinen Champion"],
      sleeping:     ["Schläft",         "Spiel läuft, keine Verbindung zum Client"],
    },
    queueManual: "Annehmen am Handy oder im Client",
    readyManual: "Am Handy oder im Client annehmen",
    playing: (name) => `Du spielst ${name}`,
    update: (version) => `Version ${version} verfügbar`,
    clientFound: "League-Client gefunden",
    clientMissing: "League-Client nicht gefunden",
    on: "Eingeschaltet",
    off: "Ausgeschaltet",
    watcherTip: "Nimmt gefundene Matches automatisch an. Ausgeschaltet nimmst du selbst an, am Handy oder im Client.",
    phone: "Handy",
    phoneSub: "Championauswahl live auf dem Handy",
    phones: (n) => (n > 1 ? `${n} Handys verbunden` : "Handy verbunden"),
    scan: "Mit dem Handy scannen",
    hintLive: "Die Championauswahl erscheint dort live.",
    hintWifi: "Handy im selben WLAN. Fragt Windows nach der Firewall: „Private Netzwerke“ erlauben.",
    history: "Verlauf",
    historyEmpty: "Hier erscheint, was der Watcher in dieser Sitzung tut.",
    localOnly: "Nur lokal",
    paused: "Pausiert im Spiel",
    legalLine: "Von Riot Games weder unterstützt noch gesponsert",
    legalLabel: "Rechtlicher Hinweis",
    close: "Schließen",
    minimize: "Minimieren",
    toWebsite: "Zur Webseite",
    hideNotice: "Hinweis ausblenden",
    qrAlt: "QR-Code zum Verbinden des Handys",
    language: "Sprache",
  },
  en: {
    status: {
      no_client:    ["No client",      "Start League of Legends"],
      connecting:   ["Connecting",     "League client is still starting"],
      waiting:      ["Ready",          "Waiting for the queue"],
      queue:        ["In queue",       "Accepts the match automatically"],
      ready:        ["Match found",    "Accepting"],
      champ_select: ["Champ select",   "Pick your champion"],
      sleeping:     ["Sleeping",       "Game running, no connection to the client"],
    },
    queueManual: "Accept on your phone or in the client",
    readyManual: "Accept on your phone or in the client",
    playing: (name) => `You're playing ${name}`,
    update: (version) => `Version ${version} available`,
    clientFound: "League client found",
    clientMissing: "League client not found",
    on: "Switched on",
    off: "Switched off",
    watcherTip: "Accepts found matches automatically. When it's off, you accept yourself, on your phone or in the client.",
    phone: "Phone",
    phoneSub: "Champ select live on your phone",
    phones: (n) => (n > 1 ? `${n} phones connected` : "Phone connected"),
    scan: "Scan with your phone",
    hintLive: "Champ select shows up there live.",
    hintWifi: "Phone on the same Wi-Fi. If Windows asks about the firewall: allow “Private networks”.",
    history: "History",
    historyEmpty: "What the Watcher does in this session shows up here.",
    localOnly: "Local only",
    paused: "Paused in game",
    legalLine: "Not endorsed or sponsored by Riot Games",
    legalLabel: "Legal notice",
    close: "Close",
    minimize: "Minimize",
    toWebsite: "Go to website",
    hideNotice: "Hide notice",
    qrAlt: "QR code to connect the phone",
    language: "Language",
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

const KIND_ICON = {
  accept: "i-check", champ: "i-user", sleep: "i-moon",
  system: "i-power", warn: "i-alert", info: "i-bolt", phone: "i-phone",
};

const $ = (id) => document.getElementById(id);
let lang = "";             // set by the first state from the app ("de" or "en")
let T = TEXT.de;
let enabled = false;
let phoneEnabled = false;
let lastTopKey = null;
let updateVersion = "";    // newer version named by the website ("" = none)
let updateDismissed = "";  // version whose notice was closed; only for this session, nothing is stored

function api() {
  return window.pywebview && window.pywebview.api;
}

// Fixed labels in the page: data-t = text, data-t-label = aria-label, data-t-alt = alt text,
// data-t-title = tooltip
function applyLang(next) {
  if (next === lang || !TEXT[next]) return false;
  lang = next;
  T = TEXT[lang];
  document.documentElement.lang = lang;
  document.querySelectorAll("[data-t]").forEach((el) => { el.textContent = T[el.dataset.t]; });
  document.querySelectorAll("[data-t-label]").forEach((el) => { el.setAttribute("aria-label", T[el.dataset.tLabel]); });
  document.querySelectorAll("[data-t-alt]").forEach((el) => { el.setAttribute("alt", T[el.dataset.tAlt]); });
  document.querySelectorAll("[data-t-title]").forEach((el) => { el.setAttribute("title", T[el.dataset.tTitle]); });
  document.querySelectorAll("[data-only]").forEach((el) => { el.hidden = el.dataset.only !== lang; });
  document.querySelectorAll(".lang-btn").forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.lang === lang)));
  return true;
}

function renderUpdate(version) {
  updateVersion = version;
  const show = !!version && version !== updateDismissed;
  $("update-bar").hidden = !show;
  if (show) $("update-text").textContent = T.update(version);
}

function renderHistory(history, langChanged) {
  const list = $("history");
  const topKey = history.length ? history[0].time + history[0].text + history.length : null;
  if (topKey === lastTopKey) return;
  const isUpdate = lastTopKey !== null && !langChanged;  // a new language rewrites the list, nothing is new
  lastTopKey = topKey;

  list.replaceChildren(...history.map((h, i) => {
    const li = document.createElement("li");
    li.className = "entry" + (isUpdate && i === 0 ? " new" : "");
    li.dataset.kind = h.kind;

    const icon = document.createElement("span");
    icon.className = "entry-icon";
    icon.innerHTML = `<svg><use href="#${KIND_ICON[h.kind] || "i-bolt"}"/></svg>`;

    const text = document.createElement("span");
    text.className = "entry-text";
    text.textContent = h.text;
    text.title = h.text;

    const time = document.createElement("time");
    time.className = "entry-time";
    time.textContent = h.time;

    li.append(icon, text, time);
    return li;
  }));
  $("history-empty").hidden = history.length > 0;
  list.classList.toggle("scrolls", list.scrollHeight > list.clientHeight + 1);
}

function renderPhone(phone) {
  phoneEnabled = !!phone.enabled;
  $("toggle-phone").setAttribute("aria-checked", String(phoneEnabled));
  $("toggle-phone-sub").textContent = phone.error || T.phoneSub;
  $("toggle-phone").classList.toggle("has-error", !!phone.error);

  const card = $("phone-card");
  card.hidden = !phoneEnabled;
  if (!phoneEnabled) return;
  const connected = phone.clients > 0;
  card.dataset.connected = String(connected);
  if (phone.qr && $("phone-qr").getAttribute("src") !== phone.qr) $("phone-qr").src = phone.qr;
  $("phone-title").textContent = connected ? T.phones(phone.clients) : T.scan;
  $("phone-hint").textContent = connected ? T.hintLive : T.hintWifi;
  $("phone-url").textContent = phone.url || "";
}

window.render = function render(state) {
  const langChanged = applyLang(state.lang || lang || "de");
  const key = STATUS[state.status] ? state.status : "connecting";
  const s = STATUS[key];
  enabled = !!state.enabled;
  const [label, auto] = T.status[key];
  // Watcher off: queue and ready check wait for the player (phone or client)
  const hint = enabled ? auto : key === "queue" ? T.queueManual : key === "ready" ? T.readyManual : auto;

  document.body.dataset.status = state.status;
  document.body.dataset.tone = s.tone;
  document.body.dataset.enabled = String(enabled);

  $("status-label").textContent = label;
  $("status-detail").textContent = state.status === "champ_select" && state.detail ? T.playing(state.detail) : hint;
  $("status-icon").setAttribute("href", "#" + s.icon);

  const clientFound = !!state.client;
  $("client-line").dataset.found = String(clientFound);
  $("client-text").textContent = clientFound ? T.clientFound : T.clientMissing;

  $("toggle").setAttribute("aria-checked", String(enabled));
  $("toggle-sub").textContent = enabled ? T.on : T.off;
  if (state.version) $("version").textContent = "v" + state.version;

  renderUpdate(state.update || "");
  renderPhone(state.phone || {});

  renderHistory(state.history || [], langChanged);
};

$("toggle").addEventListener("click", async () => {
  if (!api()) return;
  window.render(await api().set_enabled(!enabled));
});
$("toggle-phone").addEventListener("click", async () => {
  if (!api()) return;
  window.render(await api().set_phone_enabled(!phoneEnabled));
});
document.querySelectorAll(".lang-btn").forEach((b) => b.addEventListener("click", async () => {
  if (!api() || b.dataset.lang === lang) return;
  window.render(await api().set_language(b.dataset.lang));
}));
$("update-open").addEventListener("click", () => api() && api().open_update());
$("update-close").addEventListener("click", () => {
  updateDismissed = updateVersion;
  $("update-bar").hidden = true;
});

function setLegal(open) {
  $("legal-sheet").hidden = !open;
  $("legal-toggle").setAttribute("aria-expanded", String(open));
  if (open) $("legal-close").focus(); else $("legal-toggle").focus();
}
$("legal-toggle").addEventListener("click", () => setLegal($("legal-sheet").hidden));
$("legal-close").addEventListener("click", () => setLegal(false));
document.addEventListener("keydown", (e) => {
  if (e.key === "Escape" && !$("legal-sheet").hidden) setLegal(false);
});

$("btn-min").addEventListener("click", () => api() && api().minimize());
$("btn-close").addEventListener("click", () => api() && api().close());

window.addEventListener("pywebviewready", async () => {
  window.render(await api().get_state());
});
