/* FoodCrew – frontend (vanilla JS, Leaflet + OpenStreetMap) */
const $ = (s, el = document) => el.querySelector(s);
const $$ = (s, el = document) => [...el.querySelectorAll(s)];
const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const fmt = (n, d = 1) => n == null || isNaN(n) ? "–" : Number(n).toFixed(d);
const initial = s => (String(s || "?").trim()[0] || "?").toUpperCase();
const avg = a => { const v = a.filter(x => x != null); return v.length ? v.reduce((p, c) => p + c, 0) / v.length : null; };
const euros = p => p == null ? "–" : "€".repeat(Math.floor(p)) + (p % 1 ? "½" : "");

const I = {
  fork:'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"><path d="M5 3v7a2 2 0 0 0 4 0V3M7 3v18M17 21V3c-2 1-3 4-3 7s1 4 3 4"/></svg>',
  pin:'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 22s7-6.2 7-12a7 7 0 1 0-14 0c0 5.8 7 12 7 12z"/><circle cx="12" cy="10" r="2.5"/></svg>',
  trend:'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M3 17l6-6 4 4 8-8"/><path d="M15 7h6v6"/></svg>',
  vote:'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="4" y="3" width="16" height="18" rx="2"/><path d="M8 12l3 3 5-6"/></svg>',
  users:'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="9" cy="8" r="3.5"/><path d="M3 20c0-3.3 2.7-6 6-6s6 2.7 6 6M16 4.5a3.5 3.5 0 0 1 0 7M21 20c0-2.7-1.6-5-4-5.7"/></svg>',
  plus:'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round"><path d="M12 5v14M5 12h14"/></svg>',
  bell:'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M6 8a6 6 0 0 1 12 0c0 7 3 9 3 9H3s3-2 3-9M10.3 21a2 2 0 0 0 3.4 0"/></svg>',
  gear:'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.7 1.7 0 0 0 .3 1.8l.1.1a2 2 0 1 1-2.8 2.8l-.1-.1a1.7 1.7 0 0 0-1.8-.3 1.7 1.7 0 0 0-1 1.5V21a2 2 0 1 1-4 0v-.1a1.7 1.7 0 0 0-1.1-1.5 1.7 1.7 0 0 0-1.8.3l-.1.1a2 2 0 1 1-2.8-2.8l.1-.1a1.7 1.7 0 0 0 .3-1.8 1.7 1.7 0 0 0-1.5-1H3a2 2 0 1 1 0-4h.1a1.7 1.7 0 0 0 1.5-1.1 1.7 1.7 0 0 0-.3-1.8l-.1-.1a2 2 0 1 1 2.8-2.8l.1.1a1.7 1.7 0 0 0 1.8.3H9a1.7 1.7 0 0 0 1-1.5V3a2 2 0 1 1 4 0v.1a1.7 1.7 0 0 0 1 1.5 1.7 1.7 0 0 0 1.8-.3l.1-.1a2 2 0 1 1 2.8 2.8l-.1.1a1.7 1.7 0 0 0-.3 1.8V9a1.7 1.7 0 0 0 1.5 1H21a2 2 0 1 1 0 4h-.1a1.7 1.7 0 0 0-1.5 1z"/></svg>',
  out:'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4M16 17l5-5-5-5M21 12H9"/></svg>',
  ext:'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6M15 3h6v6M10 14L21 3"/></svg>',
  link:'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M10 13a5 5 0 0 0 7.5.5l3-3a5 5 0 0 0-7-7l-1.7 1.7M14 11a5 5 0 0 0-7.5-.5l-3 3a5 5 0 0 0 7 7l1.7-1.7"/></svg>',
  starP:'M12 2.5l2.9 6.1 6.6.8-4.9 4.6 1.3 6.6L12 17.3l-5.9 3.3 1.3-6.6-4.9-4.6 6.6-.8z',
};
const starSvg = '<svg viewBox="0 0 24 24" fill="currentColor"><path d="' + I.starP + '"/></svg>';
const euroSvg = '<svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="11" fill="currentColor"/><text x="12" y="17" text-anchor="middle" font-size="14" font-weight="700" fill="#fff" font-family="DM Sans,Arial">€</text></svg>';
const TYPES = [["carne","Carne"],["pesce","Pesce"],["burger","Burger"],["pizza","Pizza"],["misto","Misto"],["altro","Altro"]];
const typeLabel = t => (TYPES.find(x => x[0] === t) || [, "Altro"])[1];

/* ---------------- api ---------------- */
async function api(path, method = "GET", data) {
  const r = await fetch("/api" + path, { method, headers: data ? { "Content-Type": "application/json" } : {}, body: data ? JSON.stringify(data) : undefined, credentials: "same-origin" });
  const j = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error(j.error || "Errore di rete");
  return j;
}
function toast(t) { const d = document.createElement("div"); d.className = "toast"; d.textContent = t; document.body.append(d); setTimeout(() => d.remove(), 2600); }
async function copy(text) { try { await navigator.clipboard.writeText(text); } catch { const t = document.createElement("textarea"); t.value = text; document.body.append(t); t.select(); document.execCommand("copy"); t.remove(); } toast("Link copiato"); }

/* ---------------- state ---------------- */
const LOGO = () => `${I.fork}<b>FOOD<span>CREW</span></b>`;
const S = { me: null, groups: [], gid: null, G: null, view: "map", map: null, q: "", ftype: "", fvis: "all", rsort: "experience", actR: "" };

function tileHTML(r) {
  return r.image ? `<div class="tile ph" style="background-image:url('${esc(r.image)}')"></div>` : `<div class="tile">${esc(initial(r.name))}</div>`;
}
function aggregates() {
  const by = {};
  for (const r of S.G.restaurants) by[r.id] = { ...r, votes: [] };
  for (const v of S.G.votes) by[v.restaurant_id] && by[v.restaurant_id].votes.push(v);
  for (const r of Object.values(by)) {
    r.n = r.votes.length; r.experience = avg(r.votes.map(v => v.experience)); r.qp = avg(r.votes.map(v => v.qp));
    r.price = avg(r.votes.map(v => v.price)); r.price_pp = avg(r.votes.map(v => v.price_pp));
    r.last = r.votes.length ? r.votes.map(v => v.updated || v.created).sort().pop() : "";
  }
  return by;
}
const isAdmin = () => S.G && S.G.role === "admin";
const isGuest = () => S.G && S.G.role === "guest";
const ROLE_L = { admin: "Admin", member: "Membro", guest: "Ospite" };
const roleTag = r => r === "admin" ? '<span class="tag o">admin</span>' : r === "guest" ? '<span class="tag gu">ospite</span>' : '<span class="tag g">membro</span>';
const roleOpts = sel => Object.entries(ROLE_L).map(([k, l]) => `<option value="${k}" ${k === (sel || "member") ? "selected" : ""}>${l}</option>`).join("");
const memberName = id => (S.G.members.find(m => m.id === id) || {}).name || "?";

/* ---------------- routing ---------------- */
async function boot() {
  const path = location.pathname;
  if (path.startsWith("/v/")) return guestPage(path.split("/")[2]);
  const r = await api("/me"); S.me = r.user; S.groups = r.groups || [];
  if (path.startsWith("/join/")) return joinPage(path.split("/")[2]);
  if (!S.me) return authPage();
  route();
}
window.addEventListener("hashchange", () => { $$(".overlay").forEach(o => o.remove()); closeDropdown(); S.me && route(); });
document.addEventListener("keydown", e => { if (e.key === "Escape") { const o = $$(".overlay").pop(); o ? o.remove() : closeDropdown(); } });

async function route() {
  const m = location.hash.match(/^#\/g\/(\d+)\/?(\w+)?/);
  if (!m) {
    if (S.groups.length === 1 && !location.hash) { location.hash = `#/g/${S.groups[0].id}/map`; return; }
    return groupsPage();
  }
  const gid = +m[1]; S.view = m[2] || "map";
  if (gid !== S.gid || !S.G) { S.gid = gid; try { await reload(false); } catch (e) { location.hash = "#/"; return; } }
  render();
}
async function reload(draw = true) { S.G = await api(`/g/${S.gid}`); if (draw) render(); }

/* ---------------- auth ---------------- */
function authPage(note = "") {
  $("#app").innerHTML = `<div class="center"><div class="auth">
    <div class="logo">${LOGO()}</div>
    <div class="card">
      <div class="tabs"><button class="on" data-t="login">Accedi</button><button data-t="reg">Registrati</button></div>
      ${note ? `<p class="msg">${note}</p>` : ""}
      <form id="af">
        <label class="f">Nome utente <span class="lr hidden">o numero di telefono</span></label>
        <input class="inp" name="name" autocomplete="username" required>
        <div class="regonly hidden"><label class="f">Telefono (facoltativo)</label><input class="inp" name="phone" inputmode="tel"></div>
        <label class="f">Password</label><input class="inp" type="password" name="password" autocomplete="current-password" required>
        <div class="msg err" id="ae"></div>
        <button class="btn lg" style="margin-top:22px">Accedi</button>
      </form>
    </div></div></div>`;
  let mode = "login";
  $$(".tabs button").forEach(b => b.onclick = () => {
    mode = b.dataset.t; $$(".tabs button").forEach(x => x.classList.toggle("on", x === b));
    $(".regonly").classList.toggle("hidden", mode !== "reg"); $("#af .btn").textContent = mode === "reg" ? "Crea account" : "Accedi";
  });
  $("#af").onsubmit = async e => {
    e.preventDefault(); const f = Object.fromEntries(new FormData(e.target));
    try { const r = await api(mode === "reg" ? "/register" : "/login", "POST", f); S.me = r.user; S.groups = r.groups; boot(); }
    catch (x) { $("#ae").textContent = x.message; }
  };
}

async function joinPage(code) {
  let info; try { info = await api(`/join/${code}`); } catch { history.replaceState(0, "", "/"); return boot(); }
  if (!S.me) return authPage(`Accedi o registrati per entrare nel gruppo <b>${esc(info.group.name)}</b>.`);
  if (S.groups.some(g => g.id === info.group.id)) { history.replaceState(0, "", "/"); location.hash = `#/g/${info.group.id}/map`; return route(); }
  $("#app").innerHTML = `<div class="center"><div class="auth"><div class="logo">${LOGO()}</div>
    <div class="card"><h2>Unisciti a ${esc(info.group.name)}</h2><p class="sub">${esc(info.group.city || "")} · Ciao ${esc(S.me.name)}, inserisci la password del gruppo.</p>
    <form id="jf"><input class="inp" type="password" name="password" placeholder="Password del gruppo" required>
    <div class="msg err" id="je"></div><button class="btn lg" style="margin-top:18px">Entra nel gruppo</button></form></div></div></div>`;
  $("#jf").onsubmit = async e => {
    e.preventDefault();
    try { const r = await api("/groups/join", "POST", { code, password: e.target.password.value }); history.replaceState(0, "", "/"); await refreshMe(); location.hash = `#/g/${r.id}/map`; route(); }
    catch (x) { $("#je").textContent = x.message; }
  };
}
async function refreshMe() { const r = await api("/me"); S.me = r.user; S.groups = r.groups || []; }

function groupsPage() {
  $("#app").innerHTML = `<div class="center"><div class="auth" style="max-width:560px">
    <div class="logo">${LOGO()}</div>
    <div class="card"><h2>Ciao ${esc(S.me.name)}</h2><p class="sub">Scegli un gruppo, creane uno nuovo o unisciti a uno esistente.</p>
      <div class="glist">${S.groups.map(g => `<a class="ritem" href="#/g/${g.id}/map" style="text-decoration:none;color:inherit">
        <div class="tile">${esc(initial(g.name))}</div><div class="rbody"><div class="rname">${esc(g.name)}</div>
        <div class="rmeta">${esc(g.city || "")} · ${g.members} membri ${g.role === "admin" ? '<span class="tag o">admin</span>' : ""}</div></div></a>`).join("") || '<div class="empty">Non fai ancora parte di nessun gruppo.</div>'}</div>
      <div class="tabs" style="margin-top:24px"><button class="on" data-t="join">Unisciti</button><button data-t="new">Crea gruppo</button></div>
      <form id="gf"><label class="f">Nome del gruppo</label><input class="inp" name="name" required>
        <div class="newonly hidden"><label class="f">Città del gruppo</label><input class="inp" name="city" placeholder="es. Civitanova Marche"></div>
        <label class="f">Password del gruppo</label><input class="inp" type="password" name="password" required>
        <div class="msg err" id="ge"></div><button class="btn lg" style="margin-top:20px">Entra nel gruppo</button></form>
      <p style="text-align:center;margin-top:20px"><a href="#" id="lo">Esci</a></p>
    </div></div></div>`;
  let mode = "join";
  $$(".tabs button").forEach(b => b.onclick = () => {
    mode = b.dataset.t; $$(".tabs button").forEach(x => x.classList.toggle("on", x === b));
    $(".newonly").classList.toggle("hidden", mode !== "new"); $("#gf .btn").textContent = mode === "new" ? "Crea gruppo" : "Entra nel gruppo";
  });
  $("#gf").onsubmit = async e => {
    e.preventDefault(); const f = Object.fromEntries(new FormData(e.target));
    try { const r = await api(mode === "new" ? "/groups" : "/groups/join", "POST", f); await refreshMe(); location.hash = `#/g/${r.id}/map`; }
    catch (x) { $("#ge").textContent = x.message; }
  };
  $("#lo").onclick = logout;
}
async function logout(e) { e && e.preventDefault(); await api("/logout", "POST"); S.me = null; S.G = null; S.gid = null; location.hash = ""; authPage(); }

/* ---------------- shell ---------------- */
function pendingPolls() {
  return S.G.polls.filter(p => p.open && p.invited.includes(S.G.me.id) && !S.G.votes.some(v => v.poll_id === p.id && v.user_id === S.G.me.id));
}
function render() {
  if (S.map) { S.map.remove(); S.map = null; }
  const nav = [["map", "Mappa", I.pin], ["rank", "Classifica", I.trend], ["polls", "Votazioni", I.vote], ["activity", "Attività", I.users]];
  const pend = pendingPolls().length;
  $("#app").innerHTML = `<header>
    <a class="logo" href="#/g/${S.gid}/map">${LOGO()}</a>
    <nav>${nav.map(([k, l, ic]) => `<a href="#/g/${S.gid}/${k}" class="${S.view === k ? "active" : ""}">${ic}${l}${k === "polls" && S.G.polls.some(p => p.open) ? ` <span class="tag o">${S.G.polls.filter(p => p.open).length}</span>` : ""}</a>`).join("")}</nav>
    <div class="hright">
      ${isGuest() ? "" : `<button class="btn" id="newbtn">${I.plus}<span class="lbl">${isAdmin() ? "Nuova votazione" : "Aggiungi locale"}</span></button>`}
      <button class="iconbtn" id="bell" title="Notifiche">${I.bell}${pend ? `<span class="badge">${pend}</span>` : ""}</button>
      <button class="iconbtn" id="gear" title="Impostazioni">${I.gear}</button>
      <button class="iconbtn" id="logout" title="Esci">${I.out}</button>
      <button class="avatar${S.me.avatar ? " ph" : ""}" id="av" title="${esc(S.me.name)}" ${S.me.avatar ? `style="background-image:url('${S.me.avatar}')"` : ""}>${S.me.avatar ? "" : esc(initial(S.me.name))}</button>
    </div></header><main id="main"></main>`;
  $("#newbtn") && ($("#newbtn").onclick = () => newModal());
  $("#bell").onclick = e => bellMenu(e);
  $("#gear").onclick = () => settingsModal();
  $("#logout").onclick = logout;
  $("#av").onclick = e => groupMenu(e);
  ({ map: mapView, rank: rankView, polls: pollsView, activity: activityView }[S.view] || mapView)();
}

function dropdown(html, anchor) {
  closeDropdown();
  const d = document.createElement("div"); d.className = "dropdown"; d.id = "dd"; d.innerHTML = html; document.body.append(d);
  setTimeout(() => document.addEventListener("click", closeDropdown, { once: true }), 0);
  return d;
}
function closeDropdown() { $("#dd")?.remove(); }

function bellMenu(e) {
  e.stopPropagation();
  const pend = pendingPolls(), by = aggregates();
  const recent = S.G.votes.slice(0, 6);
  const d = dropdown(`<div class="dh">Da votare</div>${pend.map(p => `<div class="di" data-p="${p.id}"><div class="tile" style="width:38px;height:38px;font-size:18px">${esc(initial(by[p.restaurant_id]?.name))}</div><div><b>${esc(by[p.restaurant_id]?.name)}</b><div class="countdown">${missing(p)}</div></div></div>`).join("") || '<div class="di muted">Nessuna votazione in attesa 🎉</div>'}`);
  $$("[data-p]", d).forEach(x => x.onclick = () => voteModal(S.G.polls.find(p => p.id == x.dataset.p)));
  $$("[data-r]", d).forEach(x => x.onclick = () => restaurantModal(+x.dataset.r));
}
/* ---------------- notifiche push (app installata) ---------------- */
if ("serviceWorker" in navigator) navigator.serviceWorker.register("/sw.js", { scope: "/" }).catch(() => {});
const isStandalone = () => matchMedia("(display-mode: standalone)").matches || navigator.standalone === true;
const isIOS = () => /iphone|ipad|ipod/i.test(navigator.userAgent);
const pushSupported = () => "serviceWorker" in navigator && "PushManager" in window && "Notification" in window;
function b64ToBytes(b64) {
  const s = atob((b64 + "=".repeat((4 - b64.length % 4) % 4)).replace(/-/g, "+").replace(/_/g, "/"));
  return Uint8Array.from(s, c => c.charCodeAt(0));
}
async function pushState() {
  if (!pushSupported()) return isIOS() && !isStandalone() ? "ios-install" : "unsupported";
  if (Notification.permission === "denied") return "denied";
  const reg = await navigator.serviceWorker.ready;
  return (await reg.pushManager.getSubscription()) ? "on" : "off";
}
async function enablePush() {
  if (!pushSupported()) throw new Error(isIOS() ? "Su iPhone prima installa l'app: Condividi → Aggiungi a schermata Home, poi aprila dall'icona" : "Questo browser non supporta le notifiche");
  const perm = await Notification.requestPermission();
  if (perm !== "granted") throw new Error("Notifiche non autorizzate: abilitale dalle impostazioni del telefono/browser");
  const reg = await navigator.serviceWorker.ready;
  const { key } = await api("/push/key");
  let sub = await reg.pushManager.getSubscription();
  if (!sub) sub = await reg.pushManager.subscribe({ userVisibleOnly: true, applicationServerKey: b64ToBytes(key) });
  await api("/push/subscribe", "POST", sub.toJSON());
}
async function disablePush() {
  const reg = await navigator.serviceWorker.ready, sub = await reg.pushManager.getSubscription();
  if (sub) { await api("/push/unsubscribe", "POST", { endpoint: sub.endpoint }).catch(() => {}); await sub.unsubscribe(); }
}
async function pushPanel(box) {
  const st = await pushState();
  const txt = {
    on: "✅ Attive su questo dispositivo. Riceverai un avviso quando ti invitano a votare e quando una votazione si chiude.",
    off: "Ricevi una notifica sul telefono quando ti invitano a votare, anche ad app chiusa.",
    denied: "⛔ Le notifiche sono bloccate. Riabilitale dalle impostazioni del browser/telefono per questo sito, poi riprova.",
    "ios-install": "Su iPhone: tocca Condividi → <b>Aggiungi a schermata Home</b>, apri FoodCrew dall'icona e torna qui per attivarle.",
    unsupported: "Questo browser non supporta le notifiche. Su Android usa Chrome, su iPhone installa l'app sulla schermata Home.",
  }[st];
  box.innerHTML = `<label class="f">Notifiche sul telefono</label><p class="sub" style="margin:4px 0 10px">${txt}</p>
    <div class="row" style="gap:8px">${st === "off" ? '<button class="btn" id="pon">🔔 Attiva notifiche</button>' : ""}
    ${st === "on" ? '<button class="btn ghost" id="ptest">Invia notifica di prova</button><button class="btn ghost" id="poff">Disattiva</button>' : ""}</div>`;
  const act = (id, fn) => $(id, box) && ($(id, box).onclick = async () => { try { await fn(); } catch (x) { toast(x.message); } pushPanel(box); });
  act("#pon", async () => { await enablePush(); toast("Notifiche attivate"); });
  act("#poff", async () => { await disablePush(); toast("Notifiche disattivate"); });
  act("#ptest", async () => { await api("/push/test", "POST"); toast("Notifica di prova inviata"); });
}

function avatarHTML(name, url, cls = "sm") {
  return url ? `<span class="avatar ${cls} ph" style="background-image:url('${url}')"></span>` : `<span class="avatar ${cls}">${esc(initial(name || "?"))}</span>`;
}
/* legge un file immagine e lo ridimensiona: square=true ritaglio quadrato (avatar), altrimenti lato max */
function readImage(file, { square = false, max = 256 } = {}) {
  return new Promise(res => {
    if (!file || !file.type.startsWith("image/")) { toast("Scegli un file immagine"); return res(null); }
    const img = new Image();
    img.onload = () => {
      const c = document.createElement("canvas"); let sx = 0, sy = 0, sw = img.width, sh = img.height, w, h;
      if (square) { const sz = Math.min(sw, sh); sx = (sw - sz) / 2; sy = (sh - sz) / 2; sw = sh = sz; w = h = max; }
      else { const k = Math.min(1, max / Math.max(sw, sh)); w = Math.round(sw * k); h = Math.round(sh * k); }
      c.width = w; c.height = h; c.getContext("2d").drawImage(img, sx, sy, sw, sh, 0, 0, w, h);
      URL.revokeObjectURL(img.src); res(c.toDataURL("image/jpeg", 0.82));
    };
    img.onerror = () => { toast("Immagine non leggibile"); res(null); };
    img.src = URL.createObjectURL(file);
  });
}
function pickFile() {
  return new Promise(res => { const f = document.createElement("input"); f.type = "file"; f.accept = "image/*"; f.onchange = () => res(f.files[0] || null); f.click(); });
}
async function pickPhoto() { const f = await pickFile(); return f ? readImage(f, { square: true, max: 256 }) : null; }
async function setAvatar(data) {
  try { const r = await api("/me", "PATCH", { avatar: data }); S.me = r.user; S.groups = r.groups || S.groups; await reload(); toast(data ? "Foto profilo aggiornata" : "Foto rimossa"); }
  catch (x) { toast(x.message); }
}
function groupMenu(e) {
  e.stopPropagation();
  const cur = S.groups.find(g => g.id === S.gid);
  const d = dropdown(`<div class="profile">
      <span class="avatar xl${S.me.avatar ? " ph" : ""}" ${S.me.avatar ? `style="background-image:url('${S.me.avatar}')"` : ""}>${S.me.avatar ? "" : esc(initial(S.me.name))}</span>
      <div class="pinfo"><div class="pname">${esc(S.me.name)}</div>
        ${cur ? `<div class="pgroup">${esc(cur.name)} · ${roleTag(cur.role)}</div>` : ""}
        <div class="row" style="gap:6px;margin-top:8px"><button class="btn sm ghost" id="pchg">${S.me.avatar ? "Cambia foto" : "Aggiungi foto"}</button>${S.me.avatar ? '<button class="btn sm ghost" id="pdel">Rimuovi</button>' : ""}</div></div></div>
    <div class="di" id="pnot">${I.bell}<div><b>Notifiche sul telefono</b><div class="hint">Attiva o prova le notifiche</div></div></div>
    <div class="dh">I tuoi gruppi</div>${S.groups.map(g => `<a class="di" href="#/g/${g.id}/map" style="text-decoration:none;color:inherit"><span class="avatar sm">${esc(initial(g.name))}</span><div><b>${esc(g.name)}</b> ${g.id === S.gid ? '<span class="tag">attivo</span>' : ""}<div class="hint">${esc(g.city || "")}</div></div></a>`).join("")}`);
  $$("a[href^='#/']", d).forEach(a => a.addEventListener("click", () => { if (a.getAttribute("href") === "#/") { S.gid = null; } }));
  const change = async ev => { ev.stopPropagation(); const data = await pickPhoto(); if (data) { closeDropdown(); setAvatar(data); } };
  $("#pchg", d).onclick = change;
  $("#pnot", d).onclick = () => { closeDropdown(); settingsModal("account"); };
  $("#pdel", d) && ($("#pdel", d).onclick = ev => { ev.stopPropagation(); closeDropdown(); setAvatar(""); });
}

/* ---------------- map view ---------------- */
function filtered(list) {
  const q = S.q.trim().toLowerCase();
  return list.filter(r => (!q || (r.name + " " + (r.city || "")).toLowerCase().includes(q)) && (!S.ftype || r.type === S.ftype)
    && (S.fvis === "all" || (S.fvis === "yes" ? r.n > 0 : r.n === 0)));
}
function ritem(r, extra = "") {
  return `<div class="ritem" data-r="${r.id}">${extra}${tileHTML(r)}
    <div class="rbody"><div class="rname">${esc(r.name)}</div>
      <div class="rmeta">${typeLabel(r.type)}${r.city ? " · " + esc(r.city) : ""}${r.distance != null ? ` · ${Math.round(r.distance)} km` : ""}</div>
      <div class="rscore">${r.n ? `<span class="star">★</span><b>${fmt(r.experience)}</b> · ${r.n} recension${r.n === 1 ? "e" : "i"}${r.price ? ` · ${euros(Math.round(r.price * 2) / 2)}` : ""}` : '<span class="tag g">da provare</span>'}</div></div>
    ${r.maps_url || r.tripadvisor ? `<a class="ext" href="${esc(r.maps_url || r.tripadvisor)}" target="_blank" rel="noopener" title="Apri">${I.ext}</a>` : ""}</div>`;
}
function bindItems(root) { $$(".ritem[data-r]", root).forEach(x => x.onclick = e => { if (!e.target.closest("a")) restaurantModal(+x.dataset.r); }); }
function chipsHTML() {
  return `<div class="chips filters" id="fchips"><button class="chip ${!S.ftype ? "on" : ""}" data-t="">Tutti</button>${TYPES.map(([k, l]) => `<button class="chip ${S.ftype === k ? "on" : ""}" data-t="${k}">${l}</button>`).join("")}</div>`;
}
function bindChips(cb) { $$("#fchips .chip").forEach(c => c.onclick = () => { S.ftype = c.dataset.t; cb(); }); }

function mapView() {
  const by = aggregates(), all = Object.values(by);
  $("#main").innerHTML = `<div class="mapwrap"><div style="position:relative"><div id="map"></div>
      <div class="maptag">${I.pin}<span id="mcount"></span></div></div>
    <div><div class="searchrow"><input class="inp search" id="q" placeholder="Cerca un ristorante…" value="${esc(S.q)}">
      <select class="inp search fsel" id="ft"><option value="">Tutti i tipi</option>${TYPES.map(([k, l]) => `<option value="${k}" ${S.ftype === k ? "selected" : ""}>${l}</option>`).join("")}</select>
      <select class="inp search fsel" id="fv">${[["all", "Tutti i locali"], ["yes", "Già visitati"], ["no", "Da provare"]].map(([k, l]) => `<option value="${k}" ${S.fvis === k ? "selected" : ""}>${l}</option>`).join("")}</select></div>
      <div class="listhead">Ristoranti del gruppo <span class="n" id="lc"></span></div><div id="list"></div></div></div>`;
  const map = S.map = L.map("map", { zoomControl: true }).setView([S.G.group.lat || 43.3, S.G.group.lng || 13.7], 11);
  L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", { maxZoom: 19, attribution: "© OpenStreetMap contributors" }).addTo(map);
  const layer = L.layerGroup().addTo(map);
  const draw = (fit) => {
    const list = filtered(all).sort((a, b) => (b.last || "").localeCompare(a.last || "") || a.name.localeCompare(b.name));
    $("#lc").textContent = list.length;
    $("#list").innerHTML = list.map(r => ritem(r)).join("") || '<div class="empty">Nessun ristorante trovato.</div>';
    bindItems($("#list"));
    layer.clearLayers(); const pts = [];
    for (const r of list) {
      if (r.lat == null) continue;
      const jit = r.approx ? ((r.id * 9301 % 100) / 100 - .5) * .01 : 0;
      const ll = [r.lat + jit, r.lng + jit * 1.3]; pts.push(ll);
      const icon = L.divIcon({ className: "", iconSize: [40, 40], iconAnchor: [20, 44], html: `<div class="pin ${r.n ? "" : "nov"} ${r.approx ? "approx" : ""}"><span>${r.n ? fmt(r.experience) : "·"}</span></div>` });
      L.marker(ll, { icon, title: r.name }).addTo(layer).on("click", () => restaurantModal(r.id));
    }
    $("#mcount").textContent = `${pts.length} locali del gruppo`;
    if (fit && pts.length) map.fitBounds(pts, { padding: [40, 40], maxZoom: 14 });
  };
  draw(true);
  $("#q").oninput = e => { S.q = e.target.value; draw(false); };
  $("#ft").onchange = e => { S.ftype = e.target.value; draw(true); };
  $("#fv").onchange = e => { S.fvis = e.target.value; draw(true); };
  setTimeout(() => map.invalidateSize(), 100);
}

/* ---------------- stats helpers ---------------- */
function kpis(items) {
  return `<div class="kpis">${items.map(([l, v, s]) => `<div class="kpi"><div class="kl">${l}</div><div class="kv">${v}</div>${s ? `<div class="ks">${s}</div>` : ""}</div>`).join("")}</div>`;
}
function bars(title, rows, max, fmtv = v => fmt(v)) {
  // rows: [label, value, tooltip, sub]
  if (!rows.length) return `<div class="scard"><h4>${title}</h4><div class="empty">Nessun dato.</div></div>`;
  return `<div class="scard"><h4>${title}</h4>${rows.map(([l, v, tip, sub]) => `<div class="bar" title="${esc(tip || l + ": " + fmtv(v))}">
    <div class="bl">${esc(l)}${sub ? `<span class="hint"> ${sub}</span>` : ""}</div>
    <div class="bt"><div class="bf" style="width:${max ? Math.max(2, v / max * 100) : 0}%"></div></div>
    <div class="bv">${fmtv(v)}</div></div>`).join("")}</div>`;
}
function memberStats() {
  const by = {};
  for (const v of S.G.votes) {
    if (!v.user_id) continue;
    const m = by[v.user_id] ||= { name: v.author, n: 0, e: [] };
    m.n++; m.e.push(v.experience);
  }
  return Object.values(by).map(m => ({ ...m, avg: avg(m.e) }));
}

/* ---------------- ranking ---------------- */
function rankView() {
  const by = aggregates();
  const sorts = [["experience", "Esperienza"], ["qp", "Qualità/prezzo"], ["n", "N° voti"], ["cheap", "Più economici"]];
  const draw = () => {
    let list = filtered(Object.values(by)).filter(r => r.n > 0);
    const k = S.rsort;
    list.sort((a, b) => k === "cheap" ? (a.price ?? 9) - (b.price ?? 9) : (b[k] ?? -1) - (a[k] ?? -1) || b.n - a.n);
    $("#rl").innerHTML = list.map((r, i) => ritem(r, `<div class="rank ${i < 3 ? "top" : ""}">${String(i + 1).padStart(2, "0")}</div>`).replace(/<a class="ext"[\s\S]*?<\/a>/, "").replace(/<\/div>$/, `<div class="cols rank-cols"><div><b>${fmt(r.experience)}</b>Esperienza</div><div class="hide-m"><b>${fmt(r.qp)}</b>Qualità/€</div><div class="hide-m"><b>${euros(r.price == null ? null : Math.round(r.price * 2) / 2)}</b>Prezzo</div><div><b>${r.n}/${(S.G.polls.find(p => p.restaurant_id === r.id) || {}).invited?.length || S.G.members.length}</b>Voti</div></div></div>`)).join("") || '<div class="empty">Ancora nessun voto.</div>';
    bindItems($("#rl"));
  };
  const all = Object.values(by), vis = all.filter(r => r.n);
  const V = S.G.votes, ms = memberStats();
  const best = [...vis].sort((a, b) => b.experience - a.experience || b.n - a.n)[0];
  const value = [...vis].filter(r => r.qp != null).sort((a, b) => b.qp - a.qp || b.n - a.n)[0];
  const typeRows = TYPES.map(([k, l]) => { const rs = vis.filter(r => r.type === k); return [l, avg(rs.map(r => r.experience)), `${l}: media ${fmt(avg(rs.map(r => r.experience)))} su ${rs.length} locali`, `(${rs.length})`]; }).filter(r => r[1] != null).sort((a, b) => b[1] - a[1]);
  const dist = [0, 1, 2, 3, 4].map(i => { const lo = i * 2, hi = lo + 2; const n = V.filter(v => v.experience != null && v.experience >= lo && (i === 4 ? v.experience <= hi : v.experience < hi)).length; return [`${lo}–${hi}`, n, `Voti tra ${lo} e ${hi}: ${n}`]; }).reverse();
  const prices = [1, 2, 3, 4, 5].map(p => { const rs = vis.filter(r => r.price != null && Math.round(r.price) === p); return ["€".repeat(p), rs.length, `${"€".repeat(p)}: ${rs.length} locali`]; });
  const voters = [...ms].sort((a, b) => b.n - a.n).map(m => [m.name, m.n, `${m.name}: ${m.n} recensioni, media data ${fmt(m.avg)}`]);
  const critics = [...ms].filter(m => m.n >= 2).sort((a, b) => b.avg - a.avg).map(m => [m.name, m.avg, `${m.name}: dà in media ${fmt(m.avg)} (${m.n} voti)`, `(${m.n})`]);
  const tab = S.rtab || "rank";
  $("#main").innerHTML = `<div class="wrap">
    <div class="card">
    <div class="cardtop"><div><h2>${tab === "stats" ? "Statistiche del gruppo" : "Classifica del gruppo"}</h2><p class="sub">${tab === "stats" ? "I numeri delle vostre uscite." : "I preferiti secondo le vostre recensioni."}</p></div>
      <div class="tabs seg"><button data-v="rank" class="${tab === "rank" ? "on" : ""}">${I.trend} Classifica</button><button data-v="stats" class="${tab === "stats" ? "on" : ""}">${I.vote} Statistiche</button></div>
      <div class="hfilters">${tab === "stats" ? "" : `<select class="inp sel" id="tsel"><option value="">Tutti i tipi</option>${TYPES.map(([k, l]) => `<option value="${k}" ${S.ftype === k ? "selected" : ""}>${l}</option>`).join("")}</select>
      <select class="inp sel" id="ssel">${sorts.map(([k, l]) => `<option value="${k}" ${S.rsort === k ? "selected" : ""}>Ordina: ${l}</option>`).join("")}</select>`}</div></div>
    ${tab === "stats" ? `<div>    ${kpis([["Locali visitati", `${vis.length}<small>/${all.length}</small>`, `${Math.round(vis.length / Math.max(1, all.length) * 100)}% della lista`],
      ["Media del gruppo", `${fmt(avg(V.map(v => v.experience)))}<small class="star">★</small>`, `${V.length} recensioni`],
      ["Il migliore", best ? esc(best.name) : "–", best ? `★ ${fmt(best.experience)} · ${best.n} voti` : ""],
      ["Miglior qualità/prezzo", value ? esc(value.name) : "–", value ? `${fmt(value.qp)}/10` : ""],
      ["Prezzo medio", euros(Math.round((avg(vis.map(r => r.price)) || 0) * 2) / 2 || null), "per locale votato"]])}
    <div class="sgrid">${bars("Media per tipo di cucina", typeRows, 10)}${bars("Distribuzione dei voti", dist, Math.max(...dist.map(d => d[1]), 1), v => v)}      ${bars("Locali per fascia di prezzo", prices, Math.max(...prices.map(d => d[1]), 1), v => v)}${bars("Chi recensisce di più", voters, Math.max(...voters.map(d => d[1]), 1), v => v)}      ${bars("Il più generoso → il più severo", critics, 10)}</div></div>` : `
      <div id="rl" class="scrollbox"></div>`}
</div></div>`;
  $$(".seg button").forEach(b => b.onclick = () => { S.rtab = b.dataset.v; rankView(); });
  if (tab === "stats") return;
  draw();
  $("#ssel").onchange = e => { S.rsort = e.target.value; draw(); };
  $("#tsel").onchange = e => { S.ftype = e.target.value; draw(); };
}

/* ---------------- polls ---------------- */
function missing(p) {
  const n = p.invited.filter(u => !S.G.votes.some(v => v.poll_id === p.id && v.user_id === u)).length;
  return n ? `Mancano ${n} vot${n === 1 ? "o" : "i"} su ${p.invited.length}` : "Hanno votato tutti";
}
function countdown(iso) {
  const ms = new Date(iso) - new Date(); if (ms <= 0) return "Chiusa";
  const h = Math.floor(ms / 36e5), d = Math.floor(h / 24);
  return "Chiude tra " + (d ? `${d}g ${h % 24}h` : h ? `${h}h` : `${Math.ceil(ms / 6e4)} min`);
}
const guestLink = p => `${location.origin}/v/${p.token}`;
function pollCard(p, by) {
  const r = by[p.restaurant_id] || { name: "?" }, votes = S.G.votes.filter(v => v.poll_id === p.id);
  const voted = new Set(votes.filter(v => v.user_id).map(v => v.user_id)), guests = votes.filter(v => v.guest);
  const mine = p.invited.includes(S.G.me.id) || isAdmin();
  const done = p.invited.filter(u => voted.has(u)).length, pct = p.invited.length ? Math.round(done / p.invited.length * 100) : 0;
  const e = avg(votes.map(v => v.experience));
  const dots = p.invited.map(u => `<i class="dot ${voted.has(u) ? "ok" : ""}" title="${esc(memberName(u))}${voted.has(u) ? " ha votato" : " deve votare"}">${esc(initial(memberName(u)))}</i>`).join("")
    + guests.map(g => `<i class="dot ok guest" title="${esc(g.guest_name)} (ospite) ha votato">${esc(initial(g.guest_name))}</i>`).join("");
  const ib = (a, t, ic) => `<button class="iconbtn sm" data-a="${a}" title="${t}">${ic}</button>`;
  return `<div class="poll pcompact" data-p="${p.id}">${tileHTML(r)}
    <div class="rbody"><div class="rname">${esc(r.name)}</div>
      <div class="rmeta"><span class="countdown">${missing(p)}</span>${e != null ? ` · <b class="star">★ ${fmt(e)}</b>` : ""}</div>
      <div class="pline"><div class="bt" title="${done}/${p.invited.length} hanno votato"><div class="bf" style="width:${pct}%"></div></div><div class="dots">${dots}</div></div></div>
    <div class="pact">${p.token ? ib("link", "Condividi link per ospiti", I.link) : ""}
      ${p.open && mine ? `<button class="btn sm" data-a="vote">${voted.has(S.G.me.id) ? "Modifica" : "Vota"}</button>` : ""}</div></div>`;
}
function pollRow(p, by) {
  const r = by[p.restaurant_id] || { name: "?" }, votes = S.G.votes.filter(v => v.poll_id === p.id);
  const voted = new Set(votes.filter(v => v.user_id).map(v => v.user_id));
  const done = p.invited.filter(u => voted.has(u)).length, guests = votes.filter(v => v.guest).length;
  const e = avg(votes.map(v => v.experience)), q = avg(votes.map(v => v.qp)), pr = avg(votes.map(v => v.price));
  const names = votes.map(v => v.author).join(", ");
  return `<div class="poll prow" data-p="${p.id}" data-r="${p.restaurant_id}" title="Hanno votato: ${esc(names)}">${tileHTML(r)}
    <div class="rbody"><div class="rname">${esc(r.name)} <span class="tag">${typeLabel(r.type)}</span></div>
      <div class="rmeta">${new Date(p.closes_at).toLocaleDateString("it")} · <b>${done}/${p.invited.length}</b> hanno votato${guests ? ` + ${guests} ospit${guests === 1 ? "e" : "i"}` : ""}</div></div>
    <div class="cols"><div><b class="star">★ ${fmt(e)}</b>Esperienza</div><div class="hide-m"><b>${fmt(q)}</b>Qualità/€</div><div class="hide-m"><b>${pr == null ? "–" : euros(Math.round(pr * 2) / 2)}</b>Prezzo</div></div>
    ${isAdmin() ? `<button class="iconbtn" data-a="del" title="Elimina votazione">×</button>` : ""}</div>`;
}
function pollsView() {
  const by = aggregates(), P = S.G.polls, open = P.filter(p => p.open), closed = P.filter(p => !p.open);
  const pv = S.G.votes.filter(v => v.poll_id);
  const inv = P.reduce((s, p) => s + p.invited.length, 0);
  const done = P.reduce((s, p) => s + p.invited.filter(u => pv.some(v => v.poll_id === p.id && v.user_id === u)).length, 0);
  const guests = pv.filter(v => v.guest).length;
  const part = S.G.members.map(m => { const i = P.filter(p => p.invited.includes(m.id)); const d = i.filter(p => pv.some(v => v.poll_id === p.id && v.user_id === m.id)).length; return [m.name, i.length ? d / i.length * 100 : 0, `${m.name}: ha votato ${d} su ${i.length} votazioni`, `(${d}/${i.length})`, i.length]; }).filter(r => r[4]).sort((a, b) => b[1] - a[1]);
  const res = closed.map(p => [by[p.restaurant_id]?.name || "?", avg(pv.filter(v => v.poll_id === p.id).map(v => v.experience))]).filter(r => r[1] != null).sort((a, b) => b[1] - a[1]).slice(0, 8);
  $("#main").innerHTML = `<div class="wrap">
    ${kpis([["Ristoranti", S.G.restaurants.length, `${Object.values(by).filter(r => r.n).length} già votati`],
      ["Votazioni totali", P.length, `${closed.length} concluse`],
      ["Partecipazione", inv ? Math.round(done / inv * 100) + "%" : "–", `${done} vot${done===1?"o":"i"} su ${inv} inviti`],
      ["Voti da ospiti", guests, "tramite link"],
      ["Media delle votazioni", `${fmt(avg(pv.map(v => v.experience)))}<small class="star">★</small>`, `${pv.length} vot${pv.length===1?"o":"i"}`]])}
    <div class="page" style="margin-top:22px"><div class="card"><h2>Votazioni in corso</h2><p class="sub">Chi ha già votato e chi no. Una votazione si chiude da sola quando hanno votato tutti gli invitati.</p><div class="scrollbox polls-scroll">
      ${open.map(p => pollCard(p, by)).join("") || '<div class="empty">Nessuna votazione aperta.' + (isAdmin() ? ' Creane una con <b>+ Nuova votazione</b>.' : `<br>Le votazioni le crea un admin del gruppo (${esc(S.G.members.filter(m => m.role === "admin").map(m => m.name).join(", "))}): quando ti invita, la trovi qui e nella 🔔.`) + "</div>"}
      </div></div>
    <div class="side-stats">${bars("Partecipazione per persona", part, 100, v => Math.round(v) + "%")}${bars("Risultati delle votazioni concluse", res, 10)}</div></div></div>`;
  $$(".poll").forEach(el => {
    const p = S.G.polls.find(x => x.id == el.dataset.p);
    $$("[data-a]", el).forEach(b => b.onclick = async () => {
      const a = b.dataset.a;
      if (a === "vote") voteModal(p);
      if (a === "link") copy(guestLink(p));
      if (a === "add") inviteModal(p);
      if (a === "close" && confirm("Chiudere la votazione adesso?")) { await api(`/g/${S.gid}/polls/${p.id}/close`, "POST"); reload(); }
      if (a === "del" && confirm("Eliminare la votazione e i suoi voti?")) { await api(`/g/${S.gid}/polls/${p.id}`, "DELETE"); reload(); }
    });
  });
  $$(".prow").forEach(el => el.addEventListener("click", e => { if (!e.target.closest("[data-a]")) restaurantModal(+el.dataset.r); }));
}

/* ---------------- activity (storico voti) ---------------- */
function activityView() {
  const by = aggregates();
  const opts = Object.values(by).filter(r => r.n).sort((a, b) => a.name.localeCompare(b.name));
  const draw = () => {
    const list = S.G.votes.filter(v => !S.actR || v.restaurant_id == S.actR);
    $("#al").innerHTML = list.map(v => voteRow(v, by)).join("") || '<div class="empty">Nessuna attività.</div>';
    $$("#al [data-r]").forEach(x => x.onclick = () => restaurantModal(+x.dataset.r));
  };
  $("#main").innerHTML = `<div class="card centered"><div class="cardhead"><div><h2>Attività degli amici</h2>
      <p class="sub" style="margin:0">Storico di tutti i voti, anche del singolo ristorante.</p></div>
      <div class="hfilters"><select class="inp sel" id="ar" style="max-width:300px"><option value="">Tutti i ristoranti</option>${opts.map(r => `<option value="${r.id}" ${S.actR == r.id ? "selected" : ""}>${esc(r.name)} (${r.n})</option>`).join("")}</select></div></div>
      <div id="al" class="scrollbox"></div></div>`;
  $("#ar").onchange = e => { S.actR = e.target.value; draw(); };
  draw();
}

function voteRow(v, by, showR = true) {
  const r = by[v.restaurant_id] || {};
  const st = Math.round((v.experience ?? 0) / 2);
  return `<div class="act">${avatarHTML(v.author, v.author_avatar)}<div style="flex:1">
    <div class="t"><b>${esc(v.author)}</b>${v.guest ? ' <span class="tag g">ospite</span>' : ""}${showR ? ` ha recensito <b style="cursor:pointer" data-r="${v.restaurant_id}">${esc(r.name)}</b>` : ""}</div>
    <div class="stars">${"★".repeat(st)}<span style="color:#e4e3dd">${"★".repeat(5 - st)}</span></div>
    <div class="scorepills"><span class="sp">Esperienza <b>${fmt(v.experience)}</b></span>${v.qp != null ? `<span class="sp">Qualità/€ <b>${fmt(v.qp)}</b></span>` : ""}${v.price != null ? `<span class="sp">Prezzo <b>${euros(v.price)}</b></span>` : ""}${v.price_pp ? `<span class="sp"><b>${fmt(v.price_pp, 0)} €</b> a persona</span>` : ""}</div>
    <div class="s">${v.review ? esc(v.review) : "Nessun commento"}</div></div>
    <div class="hint">${v.poll_id ? new Date(v.updated || v.created).toLocaleDateString("it") : "storico"}</div></div>`;
}

/* ---------------- modals ---------------- */
function modal(html, cls = "") {
  const o = document.createElement("div"); o.className = "overlay";
  o.innerHTML = `<div class="modal ${cls}"><button class="x" aria-label="Chiudi">×</button>${html}</div>`;
  document.body.append(o);
  const close = () => o.remove();
  $(".x", o).onclick = close; o.addEventListener("mousedown", e => { if (e.target === o) close(); });
  return { el: $(".modal", o), close };
}

function rateInput(el, kind, init) {
  // 5 icone, passo mezza icona. stelle -> 0..10 ; euro -> 0.5..5
  let u = init == null ? null : (kind === "star" ? init / 2 : init);
  el.className = "rate" + (kind === "euro" ? " euro" : "");
  el.innerHTML = [1, 2, 3, 4, 5].map(i => `<span class="s" data-i="${i}"><span class="bg">${kind === "star" ? starSvg : euroSvg}</span><span class="fg">${kind === "star" ? starSvg : euroSvg}</span></span>`).join("") + (kind === "star" ? `<input class="inp rnum" type="number" min="0" max="10" step="0.1" inputmode="decimal" placeholder="–" title="Scrivi un voto da 0 a 10, anche con decimali (es. 6.3)"><span class="hint">/10</span>` : `<span class="val"></span>`) + `<button type="button" class="clr">azzera</button>`;
  const paint = (x) => {
    $$(".s", el).forEach(s => { const i = +s.dataset.i; const f = x == null ? 0 : Math.max(0, Math.min(1, x - (i - 1))); $(".fg", s).style.clipPath = `inset(0 ${100 - f * 100}% 0 0)`; });
    if (kind === "star") { const n = $(".rnum", el); if (document.activeElement !== n) n.value = x == null ? "" : +(x * 2).toFixed(1); }
    else $(".val", el).textContent = x == null ? "" : euros(x);
  };
  const num = $(".rnum", el);
  if (num) num.oninput = () => {
    const v = parseFloat(num.value.replace(",", "."));
    u = isNaN(v) ? null : Math.max(0, Math.min(10, Math.round(v * 10) / 10)) / 2; paint(u);
  };
  if (num) num.onblur = () => paint(u);
  $$(".s", el).forEach(s => {
    const pos = e => { const b = s.getBoundingClientRect(); return +s.dataset.i - (e.clientX - b.left < b.width / 2 ? .5 : 0); };
    s.onmousemove = e => paint(pos(e)); s.onmouseleave = () => paint(u);
    s.onclick = e => { u = pos(e); paint(u); };
  });
  $(".clr", el).onclick = () => { u = null; paint(u); };
  paint(u);
  return () => u == null ? null : kind === "star" ? u * 2 : u;
}

function voteFields(prev = {}) {
  return `<label class="f">Voto esperienza (0–10)</label><div id="rx"></div>
    <label class="f">Qualità / prezzo (0–10)</label><div id="rq"></div>
    <label class="f">Prezzo (da € a €€€€€)</label><div id="rp"></div>
    <label class="f">Commento</label><textarea class="inp" id="rv" placeholder="Cosa ti è rimasto?">${esc(prev.review || "")}</textarea>
    <label class="f">Prezzo a persona (€)</label><input class="inp" id="rpp" type="number" min="0" step="1" value="${prev.price_pp ?? ""}">`;
}
function bindVoteFields(m, prev = {}) {
  const gx = rateInput($("#rx", m), "star", prev.experience), gq = rateInput($("#rq", m), "star", prev.qp), gp = rateInput($("#rp", m), "euro", prev.price);
  return () => ({ experience: gx(), qp: gq(), price: gp(), review: $("#rv", m).value, price_pp: $("#rpp", m).value || null });
}

function voteModal(p) {
  closeDropdown();
  const r = aggregates()[p.restaurant_id];
  const prev = S.G.votes.find(v => v.poll_id === p.id && v.user_id === S.G.me.id) || {};
  const { el, close } = modal(`<div class="kicker">Nuova visita · <span class="countdown">${missing(p)}</span></div><h3>Com'è andata?</h3>
    <p class="sub" style="margin:0">${esc(r.name)} · ${typeLabel(r.type)}</p>${voteFields(prev)}
    <div class="msg err" id="ve"></div><button class="btn lg" id="vs" style="margin-top:22px">${prev.id ? "Aggiorna voto" : "Pubblica recensione"}</button>`);
  const get = bindVoteFields(el, prev);
  $("#vs", el).onclick = async () => {
    try { await api(`/g/${S.gid}/polls/${p.id}/vote`, "POST", get()); close(); toast("Voto salvato!"); reload(); }
    catch (x) { $("#ve", el).textContent = x.message; }
  };
}

function membersPick(sel = null, exclude = []) {
  return `<div class="chips" id="mp">${S.G.members.filter(m => !exclude.includes(m.id)).map(m => `<button type="button" class="chip ${sel === null || sel.includes(m.id) ? "on" : ""}" data-u="${m.id}">${esc(m.name)}</button>`).join("")}</div>
   <div class="row" style="margin-top:8px"><a href="#" id="mall" class="hint">Tutti</a><a href="#" id="mnone" class="hint">Nessuno</a></div>`;
}
function bindMembersPick(el) {
  $$("#mp .chip", el).forEach(c => c.onclick = () => c.classList.toggle("on"));
  $("#mall", el).onclick = e => { e.preventDefault(); $$("#mp .chip", el).forEach(c => c.classList.add("on")); };
  $("#mnone", el).onclick = e => { e.preventDefault(); $$("#mp .chip", el).forEach(c => c.classList.remove("on")); };
  return () => $$("#mp .chip.on", el).map(c => +c.dataset.u);
}

function inviteModal(p) {
  const r = aggregates()[p.restaurant_id];
  const { el, close } = modal(`<div class="kicker">Votazione · ${esc(r.name)}</div><h3>Aggiungi persone</h3>
    <p class="sub">Puoi aggiungere membri fino alla scadenza. Gli ospiti votano con il link.</p>
    ${p.invited.length === S.G.members.length ? '<div class="empty">Tutti i membri sono già invitati.</div>' : membersPick([], p.invited)}
    <div class="row" style="margin-top:22px"><button class="btn" id="ia">Invita</button><button class="btn ghost" id="il">${I.link} Copia link ospiti</button></div>`);
  const get = $("#mp", el) ? bindMembersPick(el) : () => [];
  $("#ia", el).onclick = async () => { await api(`/g/${S.gid}/polls/${p.id}/invite`, "POST", { user_ids: get() }); close(); reload(); };
  $("#il", el).onclick = () => copy(guestLink(p));
}

/* "Nuova votazione" (admin) / "Aggiungi locale" (membro) */
function newModal(preset) {
  const admin = isAdmin(), by = aggregates(), list = Object.values(by);
  let picked = preset ? by[preset] : null, geo = null, type = picked?.type || "";
  const { el, close } = modal(`<div class="kicker">${admin ? "Nuova votazione" : "Nuovo locale"}</div><h3>${admin ? "Dove siete stati?" : "Proponi un locale"}</h3>
    <label class="f">Ristorante (nome e città)</label>
    <div class="row" style="position:relative"><input class="inp" id="nn" placeholder="es. Borgo Antico, Civitanova" autocomplete="off" value="${esc(picked?.name || "")}"><button class="btn" id="gm">Apri Google Maps</button><div class="suggest hidden" id="sg"></div></div>
    <div id="newpart">
      <label class="f">Incolla qui il link del locale trovato</label>
      <div class="row"><input class="inp" id="nl" placeholder="Link Google Maps"><button class="btn" id="as">Associa</button></div>
      <div class="msg" id="am"></div>
      <label class="f">Tipo di cucina</label><div class="chips" id="tc">${TYPES.map(([k, l]) => `<button type="button" class="chip" data-t="${k}">${l}</button>`).join("")}</div>
      <label class="f">Città</label><input class="inp" id="nc" placeholder="es. Civitanova Marche (MC)">
      <label class="f">Link TripAdvisor (facoltativo)</label><input class="inp" id="nt" placeholder="https://www.tripadvisor.it/…">
    </div>
    <div class="msg" id="pk"></div>
    ${admin ? `<label class="f">Invita al voto</label>${membersPick()}` : ""}
    <div class="msg err" id="ne"></div>
    <button class="btn lg" id="ns" style="margin-top:22px">${admin ? "Crea votazione e invia" : "Aggiungi alla lista"}</button>`);
  const nn = $("#nn", el), sg = $("#sg", el);
  const getM = admin ? bindMembersPick(el) : null;
  const setPicked = r => {
    picked = r; $("#newpart", el).classList.toggle("hidden", !!r);
    $("#pk", el).innerHTML = r ? `✓ Già nella lista: <b>${esc(r.name)}</b> ${r.n ? `(★ ${fmt(r.experience)}, ${r.n} voti)` : ""} · <a href="#" id="unp">cambia</a>` : "";
    if (r) $("#unp", el).onclick = e => { e.preventDefault(); nn.value = ""; setPicked(null); nn.focus(); };
  };
  setPicked(picked);
  const paintType = () => $$("#tc .chip", el).forEach(c => c.classList.toggle("on", c.dataset.t === type));
  $$("#tc .chip", el).forEach(c => c.onclick = () => { type = c.dataset.t; paintType(); });
  nn.oninput = () => {
    if (picked) setPicked(null);
    const q = nn.value.trim().toLowerCase(); const m = q ? list.filter(r => r.name.toLowerCase().includes(q)).slice(0, 8) : [];
    sg.innerHTML = m.map(r => `<div data-r="${r.id}">${esc(r.name)}</div>`).join(""); sg.classList.toggle("hidden", !m.length);
    $$("div", sg).forEach(d => d.onmousedown = e => { e.preventDefault(); nn.value = by[d.dataset.r].name; sg.classList.add("hidden"); setPicked(by[d.dataset.r]); });
  };
  nn.onblur = () => setTimeout(() => sg.classList.add("hidden"), 150);
  $("#gm", el).onclick = () => window.open("https://www.google.com/maps/search/?api=1&query=" + encodeURIComponent(nn.value.trim() || "ristorante"), "_blank");
  $("#as", el).onclick = async () => {
    $("#am", el).textContent = "Sto leggendo il link…"; $("#am", el).classList.remove("err");
    try {
      geo = await api("/resolve", "POST", { url: $("#nl", el).value.trim() });
      if (geo.name && (!nn.value.trim() || nn.value.trim().length < geo.name.length / 2)) nn.value = geo.name;
      if (!nn.value.trim() && geo.name) nn.value = geo.name;
      $("#am", el).textContent = "Locale associato. Completa la recensione.";
    } catch (x) { geo = null; $("#am", el).textContent = x.message; $("#am", el).classList.add("err"); }
  };
  $("#ns", el).onclick = async () => {
    const btn = $("#ns", el); btn.disabled = true;
    try {
      let rid = picked?.id;
      if (!rid) {
        const name = nn.value.trim(); if (!name) throw new Error("Scrivi il nome del ristorante");
        const ex = list.find(r => r.name.toLowerCase() === name.toLowerCase());
        if (ex) rid = ex.id;
        else rid = (await api(`/g/${S.gid}/restaurants`, "POST", { name, type: type || "altro", city: $("#nc", el).value, tripadvisor: $("#nt", el).value,
          lat: geo?.lat ?? null, lng: geo?.lng ?? null, maps_url: geo?.url || null, image: geo?.image || null })).id;
      }
      if (admin) {
        const users = getM();
        const pid = (await api(`/g/${S.gid}/polls`, "POST", { restaurant_id: rid, user_ids: users })).id;
        close(); await reload(false); location.hash = `#/g/${S.gid}/polls`; render();
        const p = S.G.polls.find(x => x.id === pid);
        toast("Votazione creata");
        if (p && p.invited.includes(S.G.me.id)) setTimeout(() => voteModal(p), 120);
      } else { close(); toast("Locale aggiunto alla lista"); reload(); }
    } catch (x) { $("#ne", el).textContent = x.message; btn.disabled = false; }
  };
}

function restaurantModal(rid) {
  closeDropdown();
  const by = aggregates(), r = by[rid]; if (!r) return;
  const open = S.G.polls.find(p => p.open && p.restaurant_id === rid);
  const { el, close } = modal(`<div class="kicker">${typeLabel(r.type)}${r.city ? " · " + esc(r.city) : ""}${r.distance != null ? ` · ${Math.round(r.distance)} km da ${esc(S.G.group.city)}` : ""}</div>
    ${isGuest() ? (r.image ? `<div class="rcover" style="background-image:url('${esc(r.image)}')"></div>` : "")
      : `<div class="rcover drop${r.image ? "" : " empty"}" id="rdrop" ${r.image ? `style="background-image:url('${esc(r.image)}')"` : ""} title="Trascina una foto o clicca per caricarla">
          <div class="dropmsg">${r.image ? "Cambia foto" : "Trascina qui una foto<br><small>oppure clicca per caricarla dal dispositivo</small>"}</div></div>`}
    <h3>${esc(r.name)}</h3>
    <div class="row" style="flex-wrap:wrap;margin:12px 0 4px">
      <a class="btn sm ghost" target="_blank" rel="noopener" href="${esc(r.maps_url || "https://www.google.com/maps/search/?api=1&query=" + encodeURIComponent(r.name + " " + (r.city || "")))}">${I.pin} Google Maps</a>
      ${r.tripadvisor ? `<a class="btn sm ghost" target="_blank" rel="noopener" href="${esc(r.tripadvisor)}">${I.ext} TripAdvisor</a>` : ""}
      ${isAdmin() && !open ? `<button class="btn sm" id="inv">${I.plus} Invita al voto</button>` : ""}
      ${open ? `<button class="btn sm orange" id="gopoll">Votazione in corso</button>` : ""}
      ${isGuest() ? "" : '<button class="btn sm ghost" id="edit">Modifica</button>'}
    </div>
    ${r.n ? `<div class="scorepills" style="margin:14px 0"><span class="sp">Esperienza <b>★ ${fmt(r.experience)}</b></span><span class="sp">Qualità/€ <b>${fmt(r.qp)}</b></span><span class="sp">Prezzo <b>${euros(r.price == null ? null : Math.round(r.price * 2) / 2)}</b></span>${r.price_pp ? `<span class="sp"><b>${fmt(r.price_pp, 0)} €</b> a persona</span>` : ""}<span class="sp"><b>${r.n}</b> vot${r.n === 1 ? "o" : "i"}</span></div>` : `<p class="sub" style="margin-top:14px">Non ci siete ancora stati.${r.proposed_by ? ` Proposto da ${esc(r.proposed_by)}.` : ""}</p>`}
    <div id="ed" class="hidden">
      <label class="f">Nome</label><input class="inp" id="en" value="${esc(r.name)}">
      <label class="f">Tipo</label><div class="chips" id="et">${TYPES.map(([k, l]) => `<button type="button" class="chip ${r.type === k ? "on" : ""}" data-t="${k}">${l}</button>`).join("")}</div>
      <label class="f">Città</label><input class="inp" id="ec" value="${esc(r.city || "")}">
      <label class="f">Link Google Maps (per la posizione esatta)</label><input class="inp" id="eg" value="${esc(r.maps_url || "")}" placeholder="Incolla il link da Condividi">
      <label class="f">TripAdvisor</label><input class="inp" id="eta" value="${esc(r.tripadvisor || "")}">
      <div class="msg err" id="ee"></div>
      <div class="row" style="margin-top:16px"><button class="btn" id="es">Salva</button>${isAdmin() ? '<button class="btn danger" id="ex">Elimina ristorante</button>' : ""}</div>
    </div>
    <div id="hist">${r.votes.map(v => `<div class="vrow"><span class="avatar sm">${esc(initial(v.author))}</span>
      <div class="vname"><b>${esc(v.author)}</b>${v.guest ? ' <span class="tag g">ospite</span>' : ""}${v.review ? `<div class="hint" title="${esc(v.review)}">${esc(v.review)}</div>` : ""}</div>
      <div class="cols"><div><b class="star">★ ${fmt(v.experience)}</b>Esperienza</div><div><b>${fmt(v.qp)}</b>Qualità/€</div><div><b>${v.price == null ? "–" : euros(v.price)}</b>Prezzo</div></div></div>`).join("")}</div>`, "wide rmodal");
  $("#inv", el) && ($("#inv", el).onclick = () => { close(); newModal(rid); });
  const drop = $("#rdrop", el);
  if (drop) {
    const upload = async file => {
      const data = await readImage(file, { max: 1200 }); if (!data) return;
      drop.classList.remove("empty"); drop.style.backgroundImage = `url('${data}')`; $(".dropmsg", drop).textContent = "Caricamento…";
      try { await api(`/g/${S.gid}/restaurants/${rid}`, "PATCH", { image: data }); toast("Foto salvata"); $(".dropmsg", drop).textContent = "Cambia foto"; reload(); }
      catch (x) { toast(x.message); $(".dropmsg", drop).textContent = "Riprova"; }
    };
    drop.onclick = async () => { const f = await pickFile(); f && upload(f); };
    drop.ondragover = e => { e.preventDefault(); drop.classList.add("over"); };
    drop.ondragleave = () => drop.classList.remove("over");
    drop.ondrop = e => { e.preventDefault(); drop.classList.remove("over"); const f = e.dataTransfer.files[0]; f && upload(f); };
  }
  $("#gopoll", el) && ($("#gopoll", el).onclick = () => { close(); location.hash = `#/g/${S.gid}/polls`; });
  let t = r.type;
  $$("#et .chip", el).forEach(c => c.onclick = () => { t = c.dataset.t; $$("#et .chip", el).forEach(x => x.classList.toggle("on", x === c)); });
  $("#edit", el) && ($("#edit", el).onclick = () => $("#ed", el).classList.toggle("hidden"));
  $("#es", el).onclick = async () => {
    try {
      const data = { name: $("#en", el).value.trim(), type: t, city: $("#ec", el).value.trim(), tripadvisor: $("#eta", el).value.trim() || null };
      const g = $("#eg", el).value.trim();
      if (g && g !== r.maps_url) { const info = await api("/resolve", "POST", { url: g }); Object.assign(data, { maps_url: g, lat: info.lat, lng: info.lng, image: info.image || null }); }
      await api(`/g/${S.gid}/restaurants/${rid}`, "PATCH", data); close(); toast("Salvato"); reload();
    } catch (x) { $("#ee", el).textContent = x.message; }
  };
  $("#ex", el) && ($("#ex", el).onclick = async () => { if (confirm("Eliminare il ristorante e tutti i suoi voti?")) { await api(`/g/${S.gid}/restaurants/${rid}`, "DELETE"); close(); reload(); } });
}

function settingsModal(tab = "members") {
  const by = aggregates();
  const tabs = [["members", "👥 Membri"], ["groups", "🏷 Gruppi"], ["rest", "🍽 Ristoranti"], ["link", "🔗 Link di condivisione"], ["account", "👤 Il mio account"]];
  const { el, close } = modal(`<h3 style="margin-top:0;font-size:26px">Impostazioni</h3><div class="set" style="margin-top:20px"><div class="side">${tabs.map(([k, l]) => `<button data-k="${k}" class="${k === tab ? "on" : ""}">${l}</button>`).join("")}</div><div id="sb"></div></div>`, "wide");
  const show = async k => {
    $$(".side button", el).forEach(b => b.classList.toggle("on", b.dataset.k === k));
    const sb = $("#sb", el);
    if (k === "members") {
      await refreshMe();
      const states = await Promise.all(S.groups.map(g => g.id === S.gid ? S.G : api(`/g/${g.id}`)));
      const rowsM = states.flatMap(G => G.members.map(m => ({ ...m, G })));
      rowsM.sort((a, b) => a.name.localeCompare(b.name) || a.G.group.name.localeCompare(b.G.group.name));
      const anyAdmin = states.some(G => G.role === "admin");
      const adminGroups = S.groups.filter(g => g.role === "admin");
      sb.innerHTML = `<div class="row" style="justify-content:space-between;align-items:center"><h4>Membri (${rowsM.length})</h4>${adminGroups.length ? '<button class="btn sm" id="madd">+ Aggiungi membro</button>' : ""}</div>
        <div id="mform" class="gcard hidden"><b>Nuovo membro</b>
          <div class="mgrid"><div><label class="f">Nome</label><input class="inp" id="an" placeholder="es. Marco (o un utente già registrato)"></div>
          <div><label class="f">Gruppo</label><select class="inp" id="ag">${adminGroups.map(g => `<option value="${g.id}" ${g.id === S.gid ? "selected" : ""}>${esc(g.name)}</option>`).join("")}</select></div>
          <div><label class="f">Ruolo</label><select class="inp" id="ar2">${roleOpts("member")}</select></div>
          <div><label class="f">Password (solo se è un utente nuovo)</label><input class="inp" id="apw" type="password" placeholder="min 4 caratteri"></div></div>
          <div class="msg err" id="aer"></div>
          <div class="row" style="margin-top:12px"><button class="btn sm" id="aok">Aggiungi</button><button class="btn sm ghost" id="ano">Annulla</button></div></div>
        <table class="mtable"><thead><tr><th>Nome</th><th>Gruppo</th><th>Ruolo</th>${anyAdmin ? "<th></th>" : ""}</tr></thead><tbody>
        ${rowsM.map((m, i) => { const adm = m.G.role === "admin", dis = adm ? "" : "disabled"; return `<tr data-i="${i}">
          <td><div class="mname">${avatarHTML(m.name, m.avatar)}${adm ? `<input class="inp" data-f="name" value="${esc(m.name)}" title="Modifica e premi Invio">` : `<b>${esc(m.name)}</b>`}${m.id === m.G.me.id ? ' <span class="hint">(tu)</span>' : ""}</div></td>
          <td><select class="inp" data-f="group" ${dis} title="${adm ? "Sposta in un altro gruppo" : "Solo un admin può cambiarlo"}">${S.groups.map(g => `<option value="${g.id}" ${g.id === m.G.group.id ? "selected" : ""}>${esc(g.name)}</option>`).join("")}</select></td>
          <td><select class="inp" data-f="role" ${dis}>${roleOpts(m.role)}</select></td>
          ${anyAdmin ? `<td class="act-c">${adm ? `<button class="ibtn" data-a="pw" title="Reset password" aria-label="Reset password"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="7.5" cy="15.5" r="4.5"/><path d="M10.7 12.3 21 2M16 7l3 3M18.5 4.5l2 2"/></svg></button>${m.role === "admin" || m.id === m.G.me.id ? `<button class="ibtn" disabled title="${m.id === m.G.me.id ? "Non puoi rimuovere te stesso" : "Gli admin non si possono eliminare: prima rendilo Membro"}"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M3 6h18M8 6V4h8v2M19 6l-1 14H6L5 6M10 11v6M14 11v6"/></svg></button>` : `<button class="ibtn danger" data-a="rm" title="Rimuovi dal gruppo" aria-label="Rimuovi"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M3 6h18M8 6V4h8v2M19 6l-1 14H6L5 6M10 11v6M14 11v6"/></svg></button>`}` : ""}</td>` : ""}</tr>`; }).join("")}
        </tbody></table>`;
      const after = async () => { await reload(false); await refreshMe(); show("members"); };
      if ($("#madd", sb)) {
        $("#madd", sb).onclick = () => { $("#mform", sb).classList.toggle("hidden"); $("#an", sb).focus(); };
        $("#ano", sb).onclick = () => $("#mform", sb).classList.add("hidden");
        $("#aok", sb).onclick = async () => {
          try {
            const r = await api(`/g/${$("#ag", sb).value}/members`, "POST", { name: $("#an", sb).value, role: $("#ar2", sb).value, password: $("#apw", sb).value });
            toast(r.existing ? "Utente esistente aggiunto al gruppo" : "Nuovo membro creato: può accedere con nome e password"); await after();
          } catch (x) { $("#aer", sb).textContent = x.message; }
        };
      }
      $$(".mtable tbody tr", sb).forEach(tr => {
        const m = rowsM[+tr.dataset.i], gid = m.G.group.id, url = `/g/${gid}/members/${m.id}`;
        const call = async (data, msg, revert) => { try { await api(url, "PATCH", data); toast(msg); await after(); } catch (x) { toast(x.message); revert && revert(); } };
        const inp = $("[data-f=name]", tr), sg = $("[data-f=group]", tr), sr = $("[data-f=role]", tr);
        inp && (inp.onkeydown = e => { if (e.key === "Enter") call({ name: inp.value }, "Nome aggiornato"); });
        sg.onchange = () => { const to = S.groups.find(g => g.id === +sg.value); if (!confirm(`Spostare ${m.name} da ${m.G.group.name} a ${to.name}?`)) { sg.value = gid; return; } call({ group_id: +sg.value }, `${m.name} spostato in ${to.name}`, () => sg.value = gid); };
        sr.onchange = () => call({ role: sr.value }, `${m.name} ora è ${ROLE_L[sr.value].toLowerCase()}`, () => sr.value = m.role);
        $$("[data-a]", tr).forEach(b => b.onclick = async () => {
          try {
            if (b.dataset.a === "pw") {
              const c = modal(`<div class="kicker">Reset password</div><h3>${esc(m.name)}</h3>
                <label class="f">Nuova password</label><input class="inp" id="np1" type="password" placeholder="min 4 caratteri" autocomplete="new-password">
                <label class="f">Ripeti password</label><input class="inp" id="np2" type="password" autocomplete="new-password">
                <div class="msg err" id="npe"></div>
                <div class="row" style="margin-top:16px"><button class="btn" id="npok">Salva</button><button class="btn ghost" id="npno">Annulla</button></div>`, "small");
              const p1 = $("#np1", c.el), p2 = $("#np2", c.el); p1.focus();
              const go = async () => {
                if (p1.value.length < 4) return $("#npe", c.el).textContent = "Almeno 4 caratteri";
                if (p1.value !== p2.value) return $("#npe", c.el).textContent = "Le password non coincidono";
                try { await api(url, "PATCH", { password: p1.value }); c.close(); toast(`Password di ${m.name} aggiornata`); } catch (x) { $("#npe", c.el).textContent = x.message; }
              };
              $("#npok", c.el).onclick = go; [p1, p2].forEach(i => i.onkeydown = e => e.key === "Enter" && go()); $("#npno", c.el).onclick = c.close;
              return;
            }
            const c = modal(`<div class="kicker">Conferma</div><h3>Rimuovere ${esc(m.name)}?</h3>
              <p class="sub">Verrà tolto dal gruppo <b>${esc(m.G.group.name)}</b>. Per confermare scrivi la <b>tua</b> password.</p>
              <input class="inp" id="cpw" type="password" placeholder="La tua password" autocomplete="current-password">
              <div class="msg err" id="cer"></div>
              <div class="row" style="margin-top:16px"><button class="btn danger" id="cok">Rimuovi</button><button class="btn ghost" id="cno">Annulla</button></div>`);
            const pw = $("#cpw", c.el); pw.focus();
            const go = async () => { try { await api(url, "DELETE", { password: pw.value }); c.close(); toast(`${m.name} rimosso`); await after(); } catch (x) { $("#cer", c.el).textContent = x.message; pw.select(); } };
            $("#cok", c.el).onclick = go; pw.onkeydown = e => e.key === "Enter" && go(); $("#cno", c.el).onclick = c.close;
          } catch (x) { toast(x.message); }
        });
      });
    }
    if (k === "groups") {
      await refreshMe();
      const card = g => `<div class="gcard" data-g="${g.id}">
          <div class="row" style="justify-content:space-between;align-items:flex-start"><div><b style="font-size:17px">${esc(g.name)}</b> ${g.id === S.gid ? '<span class="tag">attivo</span>' : ""} ${roleTag(g.role)}
            <div class="hint">${esc(g.city || "città non indicata")}${g.created ? " · creato il " + new Date(g.created).toLocaleDateString("it-IT") : ""}</div></div>
            <div class="row" style="gap:8px">${g.id !== S.gid ? `<a class="btn sm ghost" href="#/g/${g.id}/map">Apri</a>` : ""}${g.role === "admin" ? '<button class="btn sm ghost" data-a="edit">Modifica</button>' : ""}</div></div>
          ${g.description ? `<p class="sub" style="margin:8px 0 0">${esc(g.description)}</p>` : ""}
          <div class="gstats"><span><b>${g.members}</b> membri</span><span><b>${g.restaurants}</b> ristoranti</span><span><b>${g.votes}</b> voti</span></div>
          <div class="gedit hidden">
            <label class="f">Nome</label><input class="inp" data-f="name" value="${esc(g.name)}">
            <label class="f">Città (per calcolare le distanze)</label><input class="inp" data-f="city" value="${esc(g.city || "")}">
            <label class="f">Descrizione</label><input class="inp" data-f="description" value="${esc(g.description || "")}" placeholder="es. Cene del venerdì">
            <label class="f">Nuova password del gruppo</label><input class="inp" data-f="password" type="password" placeholder="lascia vuoto per non cambiarla">
            <button class="btn sm" data-a="save" style="margin-top:12px">Salva</button></div></div>`;
      sb.innerHTML = `<div class="row" style="justify-content:space-between"><h4>I tuoi gruppi (${S.groups.length})</h4><button class="btn sm" id="gnew">+ Nuovo gruppo</button></div>
        <div id="gform" class="gcard hidden"><b>Nuovo gruppo</b>
          <label class="f">Nome</label><input class="inp" id="nn">
          <label class="f">Città</label><input class="inp" id="nc" placeholder="es. Civitanova Marche">
          <label class="f">Descrizione</label><input class="inp" id="nd" placeholder="facoltativa">
          <label class="f">Password del gruppo</label><input class="inp" id="np" type="password" placeholder="min 4 caratteri">
          <div class="msg err" id="ne"></div><button class="btn sm" id="ncreate" style="margin-top:12px">Crea gruppo</button></div>
        ${S.groups.map(card).join("")}`;
      $("#gnew", sb).onclick = () => $("#gform", sb).classList.toggle("hidden");
      $("#ncreate", sb).onclick = async () => {
        try {
          const r = await api("/groups", "POST", { name: $("#nn", sb).value, city: $("#nc", sb).value, description: $("#nd", sb).value, password: $("#np", sb).value });
          toast("Gruppo creato: ne sei admin"); await refreshMe(); show("groups");
        } catch (x) { $("#ne", sb).textContent = x.message; }
      };
      $$(".gcard[data-g]", sb).forEach(c => {
        const gid = +c.dataset.g;
        $$("[data-a]", c).forEach(b => b.onclick = async () => {
          if (b.dataset.a === "edit") return $(".gedit", c).classList.toggle("hidden");
          const d = {}; $$("[data-f]", c).forEach(i => d[i.dataset.f] = i.value);
          try { await api(`/g/${gid}`, "PATCH", d); toast("Gruppo salvato"); if (gid === S.gid) await reload(); show("groups"); } catch (x) { toast(x.message); }
        });
      });
      $$("a[href^='#/g/']", sb).forEach(a => a.addEventListener("click", () => close()));
    }
    if (k === "rest") {
      const all = Object.values(aggregates()).sort((a, b) => (b.experience ?? -1) - (a.experience ?? -1) || a.name.localeCompare(b.name));
      sb.innerHTML = `<div class="row" style="justify-content:space-between;align-items:center;gap:12px;margin-bottom:6px"><h4 style="margin:0">Ristoranti (<span id="rcnt">${all.length}</span>)</h4>
        <input class="inp" id="rsq" placeholder="Cerca ristorante…" style="max-width:260px;height:38px"></div><div id="rsl"></div>`;
      const draw = () => {
        const q = $("#rsq", sb).value.trim().toLowerCase();
        const list = all.filter(r => !q || (r.name + " " + (r.city || "")).toLowerCase().includes(q));
        $("#rcnt", sb).textContent = q ? `${list.length}/${all.length}` : all.length;
        $("#rsl", sb).innerHTML = list.map(r => `<div class="mrow" style="cursor:pointer" data-r="${r.id}"><span class="grow">${esc(r.name)} <span class="tag">${typeLabel(r.type)}</span>${r.lat == null ? ' <span class="tag g">senza posizione</span>' : ""}</span><b>${r.n ? fmt(r.experience) + ' <span class="star">★</span>' : "–"}</b>
          ${isAdmin() ? `<button class="ibtn danger" data-del="${r.id}" title="Elimina ristorante e voti"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M3 6h18M8 6V4h8v2M19 6l-1 14H6L5 6M10 11v6M14 11v6"/></svg></button>` : ""}</div>`).join("") || '<div class="empty">Nessun ristorante trovato.</div>';
        $$("[data-r]", sb).forEach(x => x.onclick = e => { if (e.target.closest("[data-del]")) return; close(); restaurantModal(+x.dataset.r); });
        $$("[data-del]", sb).forEach(btn => btn.onclick = e => {
          e.stopPropagation();
          const r = all.find(x => x.id === +btn.dataset.del), np = S.G.polls.filter(p => p.restaurant_id === r.id).length;
          const c = modal(`<div class="kicker">Elimina ristorante</div><h3>${esc(r.name)}</h3>
            <p class="sub">Verranno eliminati anche <b>${r.n} vot${r.n === 1 ? "o" : "i"}</b> e <b>${np} votazion${np === 1 ? "e" : "i"}</b> associate. Non si può annullare.</p>
            <div class="row" style="margin-top:16px"><button class="btn danger" id="dok">Elimina</button><button class="btn ghost" id="dno">Annulla</button></div>`, "small");
          $("#dno", c.el).onclick = c.close;
          $("#dok", c.el).onclick = async () => {
            try { await api(`/g/${S.gid}/restaurants/${r.id}`, "DELETE"); c.close(); toast(`${r.name} eliminato`); await reload(); all.splice(all.indexOf(r), 1); draw(); }
            catch (x) { toast(x.message); }
          };
        });
      };
      $("#rsq", sb).oninput = draw; draw();
    }
    if (k === "link") {
      const url = `${location.origin}/join/${S.G.group.code}`;
      sb.innerHTML = `<h4>Link di condivisione</h4><p class="sub">Condividi questo indirizzo con il gruppo. Chi lo apre si registra e entra con la password del gruppo.</p>
        <div class="row"><input class="inp" readonly value="${esc(url)}"><button class="btn ghost" id="cp">Copia</button></div>
        <a class="btn" style="margin-top:14px" target="_blank" href="https://wa.me/?text=${encodeURIComponent("Entra nel gruppo " + S.G.group.name + " su FoodCrew: " + url)}">Invia su WhatsApp</a>`;
      $("#cp", sb).onclick = () => copy(url);
    }
    if (k === "account") {
      sb.innerHTML = `<h4>${esc(S.G.me.name)}</h4><label class="f">Telefono (puoi usarlo per accedere)</label><input class="inp" id="ap" value="${esc(S.me.phone || "")}">
        <label class="f">Nuova password</label><input class="inp" id="aw" type="password" placeholder="lascia vuoto per non cambiarla">
        <div class="row" style="margin-top:16px"><button class="btn" id="as">Salva</button><button class="btn danger" id="al">Esci dal gruppo</button></div><div id="pushbox" style="margin-top:26px;padding-top:18px;border-top:1px solid var(--line)"></div>`;
      pushPanel($("#pushbox", sb));
      $("#as", sb).onclick = async () => { try { const r = await api("/me", "PATCH", { phone: $("#ap", sb).value, password: $("#aw", sb).value }); S.me = r.user; toast("Salvato"); } catch (x) { toast(x.message); } };
      $("#al", sb).onclick = async () => { if (confirm("Uscire dal gruppo?")) { await api(`/g/${S.gid}/leave`, "POST"); close(); await refreshMe(); S.gid = null; S.G = null; location.hash = "#/"; } };
    }
  };
  const safeShow = k => show(k).catch(x => { $("#sb", el).innerHTML = `<div class="empty">Impossibile caricare i dati: ${esc(x.message)}.<br>Controlla che il server FoodCrew sia acceso e ricarica la pagina.</div>`; });
  $$(".side button", el).forEach(b => b.onclick = () => safeShow(b.dataset.k));
  safeShow(tab);
}

/* ---------------- guest page ---------------- */
async function guestPage(token) {
  let d; try { d = await api(`/guest/${token}`); } catch (x) { $("#app").innerHTML = `<div class="center"><div class="card">${esc(x.message)}</div></div>`; return; }
  const r = d.restaurant;
  $("#app").innerHTML = `<div class="center"><div class="auth" style="max-width:600px"><div class="logo">${LOGO()}</div>
    <div class="modal" style="box-shadow:var(--shadow)"><div class="kicker">Invito al voto · ${esc(d.group.name)} ${d.poll.open ? `· <span class="countdown">aperta</span>` : ""}</div>
    <h3>Com'è andata?</h3><p class="sub" style="margin:0">${esc(r.name)} · ${typeLabel(r.type)}${r.city ? " · " + esc(r.city) : ""}</p>
    ${d.poll.open ? `<label class="f">Il tuo nome</label><input class="inp" id="gn" value="${esc(localStorage.fcGuest || "")}" placeholder="Come ti chiami?">${voteFields()}
      <div class="msg err" id="ve"></div><button class="btn lg" id="vs" style="margin-top:22px">Pubblica recensione</button>` : '<p class="msg err">Questa votazione è chiusa.</p>'}
    </div><p style="text-align:center"><a href="/">Fai parte del gruppo? Accedi</a></p></div></div>`;
  if (!d.poll.open) return;
  const get = bindVoteFields($(".modal"));
  $("#vs").onclick = async () => {
    try {
      localStorage.fcGuest = $("#gn").value.trim();
      await api(`/guest/${token}`, "POST", { guest_name: $("#gn").value, ...get() });
      $(".modal").innerHTML = `<div class="kicker">Grazie!</div><h3>Voto registrato 🎉</h3><p class="sub">Puoi modificarlo riaprendo il link fino alla chiusura (usa lo stesso nome).</p>`;
    } catch (x) { $("#ve").textContent = x.message; }
  };
}

/* occhio mostra/nascondi su tutti i campi password */
const EYE = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M2 12s3.5-7 10-7 10 7 10 7-3.5 7-10 7S2 12 2 12z"/><circle cx="12" cy="12" r="3"/></svg>';
const EYE_OFF = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M17.9 17.9A10.4 10.4 0 0 1 12 19c-6.5 0-10-7-10-7a18 18 0 0 1 4.1-5M9.9 5.2A9.6 9.6 0 0 1 12 5c6.5 0 10 7 10 7a18 18 0 0 1-2.2 3.2M14.1 14.1a3 3 0 1 1-4.2-4.2M2 2l20 20"/></svg>';
function addEyes() {
  $$('input[type="password"]:not([data-eye])').forEach(inp => {
    inp.dataset.eye = 1;
    const w = document.createElement("div"); w.className = "pwwrap";
    inp.parentNode.insertBefore(w, inp); w.append(inp);
    const b = document.createElement("button"); b.type = "button"; b.className = "eye"; b.title = "Mostra password"; b.innerHTML = EYE;
    b.onclick = () => { const show = inp.type === "password"; inp.type = show ? "text" : "password"; b.innerHTML = show ? EYE_OFF : EYE; b.title = show ? "Nascondi password" : "Mostra password"; inp.focus(); };
    w.append(b);
  });
}
new MutationObserver(addEyes).observe(document.body, { childList: true, subtree: true });

boot().catch(e => { $("#app").innerHTML = `<div class="center"><div class="card">Errore: ${esc(e.message)}</div></div>`; });
