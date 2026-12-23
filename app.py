"""FoodCrew - classifica ristoranti del gruppo.
Avvio locale:  python app.py   ->  http://localhost:3000
"""
import os, re, json, math, time, sqlite3, secrets, threading, urllib.request, urllib.parse
from datetime import datetime, timedelta, timezone
from functools import wraps
from flask import Flask, request, jsonify, session, send_from_directory, g
from werkzeug.security import generate_password_hash, check_password_hash
try:  # usa i certificati di sistema (reti aziendali con proxy): serve per inviare le notifiche push
    import truststore
    truststore.inject_into_ssl()
except Exception:
    pass

BASE = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.environ.get("FOODCREW_DB", os.path.join(BASE, "foodcrew.db"))
UA = "FoodCrew/1.0 (group restaurant ranking)"

app = Flask(__name__, static_folder=os.path.join(BASE, "static"), static_url_path="/static")
_key_file = os.path.join(BASE, ".secret_key")
if not os.path.exists(_key_file):
    with open(_key_file, "w") as f:
        f.write(secrets.token_hex(32))
with open(_key_file) as secret:
    app.secret_key = secret.read().strip()
app.config.update(PERMANENT_SESSION_LIFETIME=timedelta(days=365), SESSION_COOKIE_SAMESITE="Lax")

SCHEMA = """
CREATE TABLE IF NOT EXISTS users(
  id INTEGER PRIMARY KEY, name TEXT NOT NULL UNIQUE COLLATE NOCASE, phone TEXT,
  pw_hash TEXT NOT NULL, created TEXT);
CREATE TABLE IF NOT EXISTS groups(
  id INTEGER PRIMARY KEY, name TEXT NOT NULL UNIQUE COLLATE NOCASE, city TEXT,
  lat REAL, lng REAL, pw_hash TEXT NOT NULL, code TEXT UNIQUE, created TEXT);
CREATE TABLE IF NOT EXISTS memberships(
  user_id INTEGER, group_id INTEGER, role TEXT DEFAULT 'member', PRIMARY KEY(user_id, group_id));
CREATE TABLE IF NOT EXISTS super_admins(
  user_id INTEGER PRIMARY KEY REFERENCES users(id) ON DELETE RESTRICT,
  display_name TEXT NOT NULL);
CREATE VIEW IF NOT EXISTS account_names AS
  SELECT u.id, COALESCE(s.display_name || ' SuperAdmin', u.name) AS name,
         s.display_name AS alias, (s.user_id IS NOT NULL) AS super_admin
  FROM users u LEFT JOIN super_admins s ON s.user_id=u.id;
CREATE TRIGGER IF NOT EXISTS protect_super_admin BEFORE DELETE ON users
WHEN EXISTS (SELECT 1 FROM super_admins WHERE user_id=OLD.id)
BEGIN SELECT RAISE(ABORT, 'Super Admin protetto'); END;
CREATE TRIGGER IF NOT EXISTS prevent_super_membership BEFORE INSERT ON memberships
WHEN EXISTS (SELECT 1 FROM super_admins WHERE user_id=NEW.user_id)
BEGIN SELECT RAISE(ABORT, 'Super Admin esterno ai gruppi'); END;
CREATE TABLE IF NOT EXISTS hidden_cuisines(
  group_id INTEGER, tag TEXT, PRIMARY KEY(group_id, tag));
CREATE TABLE IF NOT EXISTS cuisine_catalog(
  group_id INTEGER, tag TEXT, PRIMARY KEY(group_id, tag));
CREATE TABLE IF NOT EXISTS restaurants(
  id INTEGER PRIMARY KEY, group_id INTEGER NOT NULL, name TEXT NOT NULL, type TEXT DEFAULT 'altro',
  tags TEXT,
  city TEXT, address TEXT, lat REAL, lng REAL, approx INTEGER DEFAULT 0, maps_url TEXT,
  tripadvisor TEXT, proposed_by TEXT, geo_done INTEGER DEFAULT 0, created TEXT);
CREATE TABLE IF NOT EXISTS polls(
  id INTEGER PRIMARY KEY, group_id INTEGER NOT NULL, restaurant_id INTEGER NOT NULL,
  created_by INTEGER, created TEXT, closes_at TEXT, token TEXT UNIQUE, closed INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS push_subs(
  id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL, endpoint TEXT NOT NULL UNIQUE, p256dh TEXT, auth TEXT, created TEXT);
CREATE TABLE IF NOT EXISTS poll_invites(poll_id INTEGER, user_id INTEGER, PRIMARY KEY(poll_id, user_id));
CREATE TABLE IF NOT EXISTS votes(
  id INTEGER PRIMARY KEY, group_id INTEGER NOT NULL, restaurant_id INTEGER NOT NULL, poll_id INTEGER,
  user_id INTEGER, guest_name TEXT, experience REAL, qp REAL, price REAL, price_pp REAL,
  review TEXT, created TEXT, updated TEXT);
"""


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def db():
    if "db" not in g:
        g.db = sqlite3.connect(DB_PATH, timeout=20)
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys=ON")
    return g.db


@app.teardown_appcontext
def _close(_):
    d = g.pop("db", None)
    if d:
        d.close()


def init_db():
    c = sqlite3.connect(DB_PATH)
    c.executescript(SCHEMA)
    cols = {r[1] for r in c.execute("PRAGMA table_info(restaurants)")}
    if "tags" not in cols:
        c.execute("ALTER TABLE restaurants ADD COLUMN tags TEXT")
        c.execute("UPDATE restaurants SET tags=type WHERE tags IS NULL OR tags='' ")
    if "image" not in cols:
        c.execute("ALTER TABLE restaurants ADD COLUMN image TEXT")
        c.execute("ALTER TABLE restaurants ADD COLUMN img_done INTEGER DEFAULT 0")
    if "avatar" not in {r[1] for r in c.execute("PRAGMA table_info(users)")}:
        c.execute("ALTER TABLE users ADD COLUMN avatar TEXT")
    vcols = {r[1] for r in c.execute("PRAGMA table_info(votes)")}
    for col in ("location", "service", "food"):  # criteri di voto: location, servizio, cibo (+ qualità/prezzo)
        if col not in vcols:
            c.execute(f"ALTER TABLE votes ADD COLUMN {col} REAL")
    if "description" not in {r[1] for r in c.execute("PRAGMA table_info(groups)")}:
        c.execute("ALTER TABLE groups ADD COLUMN description TEXT")
    for rid, name, city in c.execute("SELECT id,name,city FROM restaurants").fetchall():
        n, ci = cap((name or "").strip()), cap((city or "").strip())
        if n != name or ci != (city or ""):
            c.execute("UPDATE restaurants SET name=?,city=? WHERE id=?", (n, ci, rid))
    c.commit()
    c.close()


def rows(sql, *a):
    return [dict(r) for r in db().execute(sql, a).fetchall()]


def one(sql, *a):
    r = db().execute(sql, a).fetchone()
    return dict(r) if r else None


def err(msg, code=400):
    return jsonify(error=msg), code


def cap(s):
    """Iniziale maiuscola per ogni parola: 'agriturismo la castagna' -> 'Agriturismo La Castagna'."""
    s = s or ""
    if s and s == s.lower():  # tutto minuscolo (es. da Google): maiuscola su ogni parola importante
        small = {"da", "di", "del", "della", "dei", "delle", "dello", "e", "a", "al", "alla", "in", "con", "lo", "il", "la", "le", "l", "d"}
        parts = re.split(r"(\s+|['(\-])", s)
        out, first = [], True
        for p in parts:
            if p and p[0].isalnum():
                out.append(p if (not first and p in small) else p[0].upper() + p[1:])
                first = False
            else:
                out.append(p)
        return "".join(out)
    return s[:1].upper() + s[1:]


def body():
    return request.get_json(silent=True) or {}


# ---------------------------------------------------------------- geo
def http_get(url, timeout=10):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "it"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.geturl(), r.read().decode("utf-8", "ignore")


def nominatim(q, near=None):
    """near=(lat,lng): cerca solo in un raggio di ~130 km dalla città del gruppo."""
    params = {"q": q, "format": "json", "limit": 1, "countrycodes": "it"}
    if near and near[0] is not None:
        la, ln = near
        params.update(viewbox=f"{ln-1.6},{la+1.2},{ln+1.6},{la-1.2}", bounded=1)
    url = "https://nominatim.openstreetmap.org/search?" + urllib.parse.urlencode(params)
    try:
        _, txt = http_get(url)
        res = json.loads(txt)
        if res:
            return float(res[0]["lat"]), float(res[0]["lon"]), res[0].get("display_name", "")
    except Exception:
        pass
    return None


PREVIEW_UA = "WhatsApp/2.23.20.0"  # Google/TripAdvisor danno l'anteprima con foto ai "link preview"


def fetch_image(url):
    """Ricava la foto del locale (og:image) da un link Google Maps o TripAdvisor."""
    if not url or not re.match(r"^https?://", url):
        return None
    try:
        req = urllib.request.Request(url, headers={"User-Agent": PREVIEW_UA, "Accept-Language": "it"})
        with urllib.request.urlopen(req, timeout=12) as r:
            page = r.read(600000).decode("utf-8", "ignore")
    except Exception:
        return None
    for pat in (r'<meta[^>]+content="([^"]+)"[^>]+property="og:image"',
                r'<meta[^>]+property="og:image"[^>]+content="([^"]+)"'):
        m = re.search(pat, page)
        if m:
            img = m.group(1).replace("&amp;", "&")
            if "staticmap" not in img and img.startswith("https://"):
                return img
    return None


def google_search(query, near=None):
    """Pagina dei risultati di Google Maps; near=(lat,lng) cerca attorno a quel punto."""
    u = "https://www.google.com/search?tbm=map&hl=it&q=" + urllib.parse.quote(query)
    if near:
        u += "&pb=" + urllib.parse.quote(f"!4m12!1m3!1d150000!2d{near[1]}!3d{near[0]}!2m3!1f0!2f0!3f0!3m2!1i1024!2i768!4f13.1!7i20!10b1")
    req = urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120 Safari/537.36"})
    with urllib.request.urlopen(req, timeout=12) as r:
        return r.read().decode("utf-8", "ignore")


def google_places(query, near=None):
    """Locali trovati su Google Maps: nome, indirizzo, città e coordinate."""
    out = []
    try:
        page = google_search(query, near)
        found = list(re.finditer(r'\[null,null,(-?\d+(?:\.\d+)?),(-?\d+(?:\.\d+)?)\],"(0x[0-9a-f]+:0x[0-9a-f]+)",("(?:[^"\\]|\\.)*")', page))
        for i, m in enumerate(found):
            part = page[m.end():found[i + 1].start() if i + 1 < len(found) else len(page)]
            full = re.search('"' + re.escape(m[4][1:-1]) + r', ((?:[^"\\]|\\.)*)"', part)
            address = json.loads('"' + full[1] + '"') if full else ""
            city = re.search(r"\b\d{5} (.+?)(?: [A-Z]{2})?(?:, Italia)?$", address)
            p = dict(name=json.loads(m[4]), place=m[3], address=address, city=city[1] if city else "", lat=float(m[1]), lng=float(m[2]))
            if p not in out:
                out.append(p)
    except Exception as e:
        print("google_places:", e)
    return out


def google_place_image(query):
    """Cerca il locale su Google Maps (nome + città) e ne prende la foto."""
    try:
        page = google_search(query)
        m = re.search(r"0x[0-9a-f]{6,16}:0x[0-9a-f]{6,16}", page)
        if m:
            return fetch_image("https://www.google.com/maps/place/x/data=!4m2!3m1!1s" + m.group(0))
    except Exception:
        pass
    return None


def find_image(maps_url, tripadvisor=None, name=None, city=None):
    return (fetch_image(maps_url) or fetch_image(tripadvisor)
            or (google_place_image(f"{name} {city or ''}".strip()) if name else None))


def parse_maps_url(url, name="", near=None):
    """Estrae nome e coordinate da un link Google Maps (anche short link maps.app.goo.gl).
    name: testo scritto dall'utente, usato se il link non si può aprire."""
    out = {"name": None, "lat": None, "lng": None, "url": url}
    final, page = url, ""
    if urllib.parse.urlsplit(url).hostname in ("maps.app.goo.gl", "goo.gl", "share.google", "g.co"):
        try:
            final, page = http_get(url, timeout=6)
        except Exception:
            pass
    if "consent.google" in final:
        final = urllib.parse.parse_qs(urllib.parse.urlsplit(final).query).get("continue", [url])[0]
    params = urllib.parse.parse_qs(urllib.parse.urlsplit(final).query)
    query = next((params[k][0] for k in ("query", "q", "destination", "ll") if k in params), "")
    path = urllib.parse.unquote_plus(urllib.parse.urlsplit(final).path)
    place = re.search(r"/maps/(?:place|search)/([^/@]+)", path)
    point = r"(-?\d+(?:\.\d+)?)"
    for src, pattern in [(urllib.parse.unquote(final), "!3d"+point+"!4d"+point),
                         (query, r"^(?:loc:)?"+point+r",\s*"+point),
                         (urllib.parse.unquote(page[:200000]), "!3d"+point+"!4d"+point),
                         (path, "@"+point+","+point)]:
        match = re.search(pattern, src)
        if match:
            lat, lng = map(float, match.groups())
            if abs(lat) <= 90 and abs(lng) <= 180:
                out.update(lat=lat, lng=lng)
                break
    label = place[1] if place else query
    if label and not re.match(r"^(?:loc:)?-?\d+(?:\.\d+)?,|^place_id:", label):
        out["name"] = label.split(",")[0].strip()
        if out["lat"] is None:
            hit = nominatim(label)
            if hit:
                out.update(lat=hit[0], lng=hit[1], address=hit[2])
    # PythonAnywhere gratuito blocca goo.gl: si cerca il locale per nome su google.com.
    if out["lat"] is None and name:
        found = google_places(name)
        if len(found) == 1:
            out.update(found[0], by_name=True)
        else:  # OpenStreetMap: valido solo se la località trovata è scritta nel nome, per evitare omonimi
            hit = nominatim(name)
            places = [p.strip().lower() for p in hit[2].split(",")[1:]] if hit else []
            if any(len(p) > 2 and re.search(r"\b" + re.escape(p) + r"\b", name.lower()) for p in places):
                out.update(lat=hit[0], lng=hit[1], name=hit[2].split(",")[0].strip(), by_name=True)
            elif near:  # più omonimi: sceglie l'utente tra quelli vicini al gruppo
                out["choices"] = google_places(name, near)[:8]
    # I link condivisi da Maps spesso non espongono l'indirizzo nell'URL:
    # ricaviamo la città dalle coordinate, con un fallback sul testo della pagina.
    if out["lat"] is not None:
        try:
            rev = "https://nominatim.openstreetmap.org/reverse?" + urllib.parse.urlencode({
                "lat": out["lat"], "lon": out["lng"], "format": "json", "zoom": 18,
                "addressdetails": 1, "accept-language": "it"})
            _, txt = http_get(rev)
            addr = json.loads(txt).get("address", {})
            out["city"] = addr.get("city") or addr.get("town") or addr.get("village") or addr.get("municipality")
            out["address"] = json.loads(txt).get("display_name")
        except Exception:
            pass
    if not out.get("name"):
        m = re.search(r'<meta[^>]+property=["\']og:title["\'][^>]+content=["\']([^"\']+)', page, re.I)
        if m: out["name"] = re.sub(r"\s+-\s+Google Maps$", "", m.group(1)).strip()
    out["url"] = url
    out["image"] = None  # Ricerca foto in background
    return out


def haversine(a, b, c, d):
    if None in (a, b, c, d):
        return None
    r = 6371
    p1, p2 = math.radians(a), math.radians(c)
    dp, dl = math.radians(c - a), math.radians(d - b)
    h = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return round(2 * r * math.asin(math.sqrt(h)), 1)


def geocoder_loop():
    """Geolocalizza in background i ristoranti senza coordinate (1 richiesta/s, policy Nominatim)."""
    while True:
        try:
            c = sqlite3.connect(DB_PATH)
            c.row_factory = sqlite3.Row
            todo = c.execute("""SELECT r.id,r.name,r.city,g.lat glat,g.lng glng FROM restaurants r JOIN groups g ON g.id=r.group_id
                                WHERE r.geo_done=0 AND r.lat IS NULL AND g.lat IS NOT NULL LIMIT 5""").fetchall()
            gtodo = c.execute("SELECT id,city FROM groups WHERE lat IS NULL AND city IS NOT NULL AND city!=''").fetchall()
            for gr in gtodo:
                r = nominatim(gr["city"])
                time.sleep(1.1)
                if r:
                    c.execute("UPDATE groups SET lat=?,lng=? WHERE id=?", (r[0], r[1], gr["id"]))
                c.commit()
            for t in todo:
                city = (t["city"] or "").strip()
                near = (t["glat"], t["glng"])
                r = nominatim(f"{t['name']}, {city}", near) if city else nominatim(t["name"], near)
                time.sleep(1.1)
                approx = 0
                if not r and city:
                    r = nominatim(re.sub(r"\(.*?\)", "", city).strip(), near)
                    time.sleep(1.1)
                    approx = 1
                if r:
                    c.execute("UPDATE restaurants SET lat=?,lng=?,approx=?,geo_done=1 WHERE id=?",
                              (r[0], r[1], approx, t["id"]))
                else:
                    c.execute("UPDATE restaurants SET geo_done=1 WHERE id=?", (t["id"],))
                c.commit()
            itodo = c.execute("""SELECT id,name,city,maps_url,tripadvisor FROM restaurants WHERE COALESCE(img_done,0)=0 LIMIT 5""").fetchall()
            for t in itodo:
                img = find_image(t["maps_url"], t["tripadvisor"], t["name"], t["city"])
                c.execute("UPDATE restaurants SET image=COALESCE(?,image),img_done=1 WHERE id=?", (img, t["id"]))
                c.commit()
                time.sleep(1)
            c.close()
            if not todo and not gtodo and not itodo:
                time.sleep(10)
        except Exception as e:
            print("geocoder:", e)
            time.sleep(15)


# ---------------------------------------------------------------- notifiche push (PWA)
_vapid_file = os.path.join(BASE, ".vapid.json")


def vapid_keys():
    """Genera una volta sola la coppia di chiavi VAPID per le notifiche push."""
    if not os.path.exists(_vapid_file):
        from py_vapid import Vapid01
        from py_vapid.utils import b64urlencode
        from cryptography.hazmat.primitives import serialization
        v = Vapid01()
        v.generate_keys()
        priv = v.private_pem().decode()
        pub = b64urlencode(v.public_key.public_bytes(serialization.Encoding.X962,
                                                     serialization.PublicFormat.UncompressedPoint))
        with open(_vapid_file, "w") as f:
            json.dump({"private_pem": priv, "public": pub}, f)
    with open(_vapid_file) as file:
        return json.load(file)


def push_to(user_ids, title, body_txt, url="/", tag=None, *, test_endpoint=None):
    """Invia una notifica 'classica' ai dispositivi degli utenti (in background, non blocca la richiesta)."""
    ids = sorted({int(u) for u in user_ids if u})
    if not ids:
        return
    subs = rows(f"SELECT id,endpoint,p256dh,auth FROM push_subs WHERE user_id IN ({','.join('?' * len(ids))})", *ids)
    if test_endpoint is not None:
        subs = [s for s in subs if s["endpoint"] == test_endpoint]
    if not subs:
        return
    payload = json.dumps({"title": title, "body": body_txt, "url": url, "tag": tag})

    def run():
        try:
            from pywebpush import webpush, WebPushException
            from py_vapid import Vapid01
            keys = vapid_keys()
            vap = Vapid01.from_pem(keys["private_pem"].encode())
        except Exception as e:
            print("push non disponibile:", e)
            return
        dead, sent = [], 0
        for sub in subs:
            try:
                webpush({"endpoint": sub["endpoint"], "keys": {"p256dh": sub["p256dh"], "auth": sub["auth"]}},
                        payload, vapid_private_key=vap, vapid_claims={"sub": "mailto:noreply@foodcrew.app"}, ttl=86400, timeout=10)
                sent += 1
            except WebPushException as e:
                code = getattr(e.response, "status_code", None)
                if code in (404, 410):  # iscrizione scaduta: la tolgo
                    dead.append(sub["id"])
                else:
                    print("push:", e)
            except Exception as e:
                print("push:", e)
        if dead:
            c = sqlite3.connect(DB_PATH)
            c.executemany("DELETE FROM push_subs WHERE id=?", [(d,) for d in dead])
            c.commit()
            c.close()
        return sent

    if test_endpoint is not None:
        return run()
    threading.Thread(target=run, daemon=True).start()


# ---------------------------------------------------------------- auth helpers
def current_user():
    uid = session.get("uid")
    return one("""SELECT u.id,a.name,u.phone,u.avatar,a.super_admin
                  FROM users u JOIN account_names a ON a.id=u.id WHERE u.id=?""", uid) if uid else None


def reserved_account(name):
    return one("SELECT 1 FROM account_names WHERE super_admin AND name=? COLLATE NOCASE", name)


def login_required(f):
    @wraps(f)
    def w(*a, **k):
        u = current_user()
        if not u:
            return err("Non autenticato", 401)
        g.user = u
        return f(*a, **k)
    return w


def group_access(admin=False):
    def deco(f):
        @wraps(f)
        @login_required
        def w(gid, *a, **k):
            if g.user["super_admin"]:
                if not one("SELECT 1 FROM groups WHERE id=?", gid):
                    return err("Gruppo non trovato", 404)
                g.role = "admin"
                return f(gid, *a, **k)
            m = one("SELECT role FROM memberships WHERE user_id=? AND group_id=?", g.user["id"], gid)
            if not m:
                # Un utente di un altro gruppo può accedere solo alla votazione
                # per cui è stato invitato, senza diventare membro del gruppo.
                if request.endpoint not in ("group_state", "member_vote") or not one(
                        """SELECT 1 FROM poll_invites i JOIN polls p ON p.id=i.poll_id
                           WHERE i.user_id=? AND p.group_id=?""", g.user["id"], gid):
                    return err("Non fai parte di questo gruppo", 403)
                g.external = True
                g.role = "guest"
                return f(gid, *a, **k)
            if admin and m["role"] != "admin":
                return err("Solo gli admin possono farlo", 403)
            g.role = m["role"]
            return f(gid, *a, **k)
        return w
    return deco


def poll_open(p):
    return not p["closed"]


def close_expired():
    pass  # nessuna scadenza a tempo


# ---------------------------------------------------------------- pages
@app.route("/")
@app.route("/v/<token>")
@app.route("/join/<code>")
def index(**_):
    return send_from_directory(app.static_folder, "index.html")


@app.get("/sw.js")
def service_worker():
    r = send_from_directory(app.static_folder, "sw.js", mimetype="application/javascript")
    r.headers["Service-Worker-Allowed"] = "/"
    r.headers["Cache-Control"] = "no-cache"
    return r


@app.get("/manifest.webmanifest")
def manifest():
    return send_from_directory(app.static_folder, "manifest.webmanifest", mimetype="application/manifest+json")


@app.get("/api/push/key")
def push_key():
    try:
        return jsonify(key=vapid_keys()["public"])
    except Exception as e:
        return err("Notifiche non disponibili sul server: " + str(e), 500)


@app.post("/api/push/subscribe")
@login_required
def push_subscribe():
    b = body()
    ep, keys = b.get("endpoint"), b.get("keys") or {}
    if not ep or not keys.get("p256dh") or not keys.get("auth"):
        return err("Iscrizione non valida")
    db().execute("DELETE FROM push_subs WHERE endpoint=?", (ep,))
    db().execute("INSERT INTO push_subs(user_id,endpoint,p256dh,auth,created) VALUES(?,?,?,?,?)",
                 (g.user["id"], ep, keys["p256dh"], keys["auth"], now()))
    db().commit()
    return jsonify(ok=True)


@app.post("/api/push/unsubscribe")
@login_required
def push_unsubscribe():
    db().execute("DELETE FROM push_subs WHERE endpoint=? AND user_id=?", (body().get("endpoint"), g.user["id"]))
    db().commit()
    return jsonify(ok=True)


@app.post("/api/push/status")
@login_required
def push_status():
    return jsonify(active=bool(one("SELECT id FROM push_subs WHERE user_id=? AND endpoint=?",
                                   g.user["id"], body().get("endpoint"))))


@app.post("/api/push/test")
@login_required
def push_test():
    endpoint = body().get("endpoint")
    if not endpoint:
        return err("Attiva le notifiche su questo dispositivo")
    if not push_to([g.user["id"]], "FoodCrew 🍽", "Le notifiche funzionano!", test_endpoint=endpoint):
        return err("Prova non riuscita. Controlla la connessione e riattiva le notifiche.", 502)
    return jsonify(ok=True)


# ---------------------------------------------------------------- account
@app.post("/api/register")
def register():
    b = body()
    name, pw = (b.get("name") or "").strip(), b.get("password") or ""
    if len(name) < 2 or len(pw) < 4:
        return err("Nome (min 2) e password (min 4 caratteri) obbligatori")
    if reserved_account(name) or one("SELECT id FROM users WHERE name=?", name):
        return err("Nome utente già in uso")
    cur = db().execute("INSERT INTO users(name,phone,pw_hash,created) VALUES(?,?,?,?)",
                       (name, (b.get("phone") or "").strip(), generate_password_hash(pw), now()))
    db().commit()
    session.permanent = True
    session["uid"] = cur.lastrowid
    return me()


@app.post("/api/login/suggestions")
def login_suggestions():
    prefix = (body().get("prefix") or "").strip()
    if len(prefix) < 3 or not any(c.isalpha() for c in prefix):
        return jsonify(names=[])
    matches = rows("""SELECT DISTINCT name COLLATE NOCASE AS label FROM account_names
        WHERE substr(name,1,length(?)) = ? COLLATE NOCASE
        ORDER BY label LIMIT 6""", prefix, prefix)
    return jsonify(names=[m["label"] for m in matches])


@app.post("/api/login")
def login():
    b = body()
    ident = (b.get("name") or "").strip()
    candidates = rows("""SELECT u.id,u.pw_hash FROM users u
        JOIN account_names a ON a.id=u.id
        WHERE u.name=? OR a.name=? COLLATE NOCASE OR a.alias=? COLLATE NOCASE
        ORDER BY (u.name=?) DESC, a.super_admin""", ident, ident, ident, ident)
    if not candidates and ident:
        candidates = rows("SELECT id,pw_hash FROM users WHERE phone=? LIMIT 1", ident)
    # In caso di password uguali prevale il nome di accesso esatto.
    matches = [u for u in candidates if check_password_hash(u["pw_hash"], b.get("password") or "")]
    if not matches:
        return err("Credenziali non valide", 401)
    u = matches[0]
    session.permanent = True
    session["uid"] = u["id"]
    return me()


@app.post("/api/logout")
def logout():
    session.clear()
    return jsonify(ok=True)


@app.get("/api/me")
def me():
    u = current_user()
    if not u:
        return jsonify(user=None)
    groups = rows("""SELECT gr.id,gr.name,gr.city,gr.description,gr.created,
        CASE WHEN ? THEN 'admin' ELSE m.role END AS role,
        (SELECT COUNT(*) FROM memberships x WHERE x.group_id=gr.id) members,
        (SELECT COUNT(*) FROM restaurants x WHERE x.group_id=gr.id) restaurants,
        (SELECT COUNT(*) FROM votes x WHERE x.group_id=gr.id) votes
        FROM groups gr LEFT JOIN memberships m ON m.group_id=gr.id AND m.user_id=?
        WHERE ? OR m.user_id IS NOT NULL ORDER BY gr.name""", u["super_admin"], u["id"], u["super_admin"])
    u["invitations"] = [] if u["super_admin"] else rows("""
        SELECT gr.id,gr.name,COUNT(*) AS total FROM poll_invites i
        JOIN polls p ON p.id=i.poll_id JOIN groups gr ON gr.id=p.group_id
        WHERE i.user_id=? AND p.closed=0 AND NOT EXISTS (
            SELECT 1 FROM memberships m WHERE m.user_id=i.user_id AND m.group_id=gr.id)
        GROUP BY gr.id ORDER BY gr.name""", u["id"])
    u["global_members"] = rows("""SELECT a.id,a.name,u.avatar FROM account_names a
        JOIN users u ON u.id=a.id WHERE a.super_admin""")
    return jsonify(user=u, groups=groups)


@app.patch("/api/me")
@login_required
def update_me():
    b = body()
    if b.get("password"):
        if len(b["password"]) < 4:
            return err("Password troppo corta")
        db().execute("UPDATE users SET pw_hash=? WHERE id=?", (generate_password_hash(b["password"]), g.user["id"]))
    if "phone" in b:
        db().execute("UPDATE users SET phone=? WHERE id=?", ((b["phone"] or "").strip(), g.user["id"]))
    if "avatar" in b:  # foto profilo: data URL già ridimensionata dal browser, "" per toglierla
        a = b["avatar"] or None
        if a and (not re.match(r"^data:image/(jpeg|png|webp);base64,", a) or len(a) > 400000):
            return err("Immagine non valida o troppo grande")
        db().execute("UPDATE users SET avatar=? WHERE id=?", (a, g.user["id"]))
    db().commit()
    return me()


# ---------------------------------------------------------------- groups
@app.post("/api/groups")
@login_required
def create_group():
    b = body()
    name, city, pw = (b.get("name") or "").strip(), (b.get("city") or "").strip(), b.get("password") or ""
    if len(name) < 2 or len(pw) < 4:
        return err("Nome gruppo e password (min 4) obbligatori")
    if one("SELECT id FROM groups WHERE name=?", name):
        return err("Esiste già un gruppo con questo nome")
    ll = nominatim(city) if city else None
    cur = db().execute("INSERT INTO groups(name,city,lat,lng,pw_hash,code,created,description) VALUES(?,?,?,?,?,?,?,?)",
                       (name, city, ll and ll[0], ll and ll[1], generate_password_hash(pw), secrets.token_urlsafe(6), now(),
                        (b.get("description") or "").strip()))
    if not g.user["super_admin"]:
        db().execute("INSERT INTO memberships VALUES(?,?,'admin')", (g.user["id"], cur.lastrowid))
    db().commit()
    return jsonify(id=cur.lastrowid)


@app.get("/api/join/<code>")
def join_info(code):
    gr = one("SELECT id,name,city FROM groups WHERE code=?", code)
    return jsonify(group=gr) if gr else err("Link non valido", 404)


@app.post("/api/groups/join")
@login_required
def join_group():
    if g.user["super_admin"]:
        return err("Il Super Admin ha già accesso a tutti i gruppi", 403)
    b = body()
    gr = one("SELECT * FROM groups WHERE code=?", b.get("code")) if b.get("code") else \
        one("SELECT * FROM groups WHERE name=?", (b.get("name") or "").strip())
    if not gr or not check_password_hash(gr["pw_hash"], b.get("password") or ""):
        return err("Gruppo o password errati", 401)
    db().execute("INSERT OR IGNORE INTO memberships VALUES(?,?,'member')", (g.user["id"], gr["id"]))
    db().commit()
    return jsonify(id=gr["id"])


@app.patch("/api/g/<int:gid>")
@group_access(admin=True)
def update_group(gid):
    b = body()
    if b.get("city") is not None:
        ll = nominatim(b["city"].strip()) or (None, None)
        db().execute("UPDATE groups SET city=?,lat=?,lng=? WHERE id=?", (b["city"].strip(), ll[0], ll[1], gid))
    if b.get("password"):
        db().execute("UPDATE groups SET pw_hash=? WHERE id=?", (generate_password_hash(b["password"]), gid))
    if b.get("name") is not None:
        n = b["name"].strip()
        if len(n) < 2:
            return err("Nome gruppo troppo corto")
        if one("SELECT id FROM groups WHERE name=? AND id!=?", n, gid):
            return err("Esiste già un gruppo con questo nome")
        db().execute("UPDATE groups SET name=? WHERE id=?", (n, gid))
    if b.get("description") is not None:
        db().execute("UPDATE groups SET description=? WHERE id=?", (b["description"].strip(), gid))
    db().commit()
    return jsonify(ok=True)


@app.post("/api/g/<int:gid>/leave")
@group_access()
def leave_group(gid):
    if g.user["super_admin"]:
        return err("Il Super Admin non è un membro del gruppo", 403)
    db().execute("DELETE FROM memberships WHERE user_id=? AND group_id=?", (g.user["id"], gid))
    db().commit()
    return jsonify(ok=True)


@app.get("/api/g/<int:gid>")
@group_access()
def group_state(gid):
    close_expired()
    gr = one("SELECT id,name,city,lat,lng,code,description,created FROM groups WHERE id=?", gid)
    members = rows("""SELECT u.id,u.name,u.avatar,m.role FROM users u JOIN memberships m ON m.user_id=u.id
                      WHERE m.group_id=? ORDER BY u.name""", gid)
    rests = rows("SELECT * FROM restaurants WHERE group_id=? ORDER BY name", gid)
    votes = rows("""SELECT v.*, COALESCE(a.name, v.guest_name) AS author, u.avatar AS author_avatar, (v.user_id IS NULL) AS guest
                    FROM votes v LEFT JOIN users u ON u.id=v.user_id LEFT JOIN account_names a ON a.id=u.id WHERE v.group_id=?
                    ORDER BY COALESCE(v.updated,v.created) DESC""", gid)
    polls = rows("SELECT * FROM polls WHERE group_id=? ORDER BY created DESC", gid)
    inv = rows("""SELECT pi.poll_id, pi.user_id FROM poll_invites pi JOIN polls p ON p.id=pi.poll_id
                  WHERE p.group_id=?""", gid)
    if g.get("external"):
        gr = {"id": gid, "name": gr["name"], "lat": None, "lng": None}
        allowed = {i["poll_id"] for i in inv if i["user_id"] == g.user["id"]}
        polls = [p for p in polls if p["id"] in allowed]
        votes = [v for v in votes if v["poll_id"] in allowed]
        rests = [r for r in rests if r["id"] in {p["restaurant_id"] for p in polls}]
        inv = [i for i in inv if i["poll_id"] in allowed]
        members = []
    known = {m["id"] for m in members}
    for uid in {i["user_id"] for i in inv} - known:
        person = one("SELECT id,name,'guest' role FROM account_names WHERE id=?", uid)
        if person:
            person["external"] = True
            members.append(person)
    for r in rests:
        r["distance"] = haversine(gr["lat"], gr["lng"], r["lat"], r["lng"])
    for p in polls:
        p["open"] = poll_open(p)
        p["invited"] = [i["user_id"] for i in inv if i["poll_id"] == p["id"]]
        if not p["open"] or (g.role != "admin" and g.user["id"] not in p["invited"]):
            p["token"] = None
    hidden = [] if g.get("external") else [r["tag"] for r in rows("SELECT tag FROM hidden_cuisines WHERE group_id=?", gid)]
    return jsonify(group=gr, role=g.role, me=g.user, members=members, restaurants=rests, votes=votes, polls=polls,
                   hidden_cuisines=hidden,
                   cuisine_catalog=[] if g.get("external") else [r["tag"] for r in rows("SELECT tag FROM cuisine_catalog WHERE group_id=? ORDER BY tag", gid)])


# ---------------------------------------------------------------- members (admin)
@app.patch("/api/g/<int:gid>/members/<int:uid>")
@group_access(admin=True)
def update_member(gid, uid):
    if not one("SELECT 1 FROM memberships WHERE user_id=? AND group_id=?", uid, gid):
        return err("Membro non trovato", 404)
    b = body()
    if b.get("role") in ROLES:
        if b["role"] != "admin" and uid == g.user["id"] and \
                one("SELECT COUNT(*) n FROM memberships WHERE group_id=? AND role='admin'", gid)["n"] < 2:
            return err("Deve restare almeno un admin")
        db().execute("UPDATE memberships SET role=? WHERE group_id=? AND user_id=?", (b["role"], gid, uid))
    if b.get("name"):
        n = b["name"].strip()
        ex = one("SELECT id FROM users WHERE name=? AND id!=?", n, uid)
        if ex or reserved_account(n):
            return err("Nome già in uso")
        db().execute("UPDATE users SET name=? WHERE id=?", (n, uid))
    if b.get("password"):
        db().execute("UPDATE users SET pw_hash=? WHERE id=?", (generate_password_hash(b["password"]), uid))
    if "group_id" in b and b["group_id"] is None:
        cur = one("SELECT role FROM memberships WHERE user_id=? AND group_id=?", uid, gid)
        if cur["role"] == "admin" and not g.user["super_admin"] and one(
                "SELECT COUNT(*) n FROM memberships WHERE group_id=? AND role='admin'", gid)["n"] < 2:
            return err("Deve restare almeno un admin nel gruppo", 409)
        db().execute("DELETE FROM memberships WHERE user_id=? AND group_id=?", (uid, gid))
    elif b.get("group_id") and int(b["group_id"]) != gid:  # sposta il membro in un altro gruppo
        to = int(b["group_id"])
        if not one("SELECT 1 FROM groups WHERE id=?", to):
            return err("Gruppo non trovato", 404)
        if not g.user["super_admin"] and not one("SELECT 1 FROM memberships WHERE user_id=? AND group_id=?", g.user["id"], to):
            return err("Puoi spostare i membri solo nei tuoi gruppi", 403)
        cur = one("SELECT role FROM memberships WHERE user_id=? AND group_id=?", uid, gid)
        if cur and cur["role"] == "admin" and \
                one("SELECT COUNT(*) n FROM memberships WHERE group_id=? AND role='admin'", gid)["n"] < 2:
            return err("Deve restare almeno un admin nel gruppo di partenza")
        db().execute("DELETE FROM memberships WHERE user_id=? AND group_id=?", (uid, gid))
        db().execute("INSERT OR IGNORE INTO memberships VALUES(?,?,?)", (uid, to, (b.get("role") if b.get("role") in ROLES else None) or (cur and cur["role"]) or "member"))
    db().commit()
    return jsonify(ok=True)


@app.post("/api/g/<int:gid>/members")
@group_access(admin=True)
def add_member(gid):
    """L'admin aggiunge un membro: utente esistente (per nome) oppure nuovo utente con password."""
    b = body()
    name = (b.get("name") or "").strip()
    role = b.get("role") if b.get("role") in ROLES else "member"
    if len(name) < 2:
        return err("Nome obbligatorio (min 2 caratteri)")
    if reserved_account(name):
        return err("Account riservato", 403)
    u = one("SELECT id FROM users WHERE name=?", name)
    if u:
        if one("SELECT 1 FROM super_admins WHERE user_id=?", u["id"]):
            return err("Account riservato", 403)
        if one("SELECT 1 FROM memberships WHERE user_id=? AND group_id=?", u["id"], gid):
            return err(f"{name} è già nel gruppo")
        uid = u["id"]
    else:
        pw = b.get("password") or ""
        if len(pw) < 4:
            return err("Nuovo utente: serve una password di almeno 4 caratteri")
        uid = db().execute("INSERT INTO users(name,phone,pw_hash,created) VALUES(?,?,?,?)",
                           (name, (b.get("phone") or "").strip(), generate_password_hash(pw), now())).lastrowid
    db().execute("INSERT INTO memberships VALUES(?,?,?)", (uid, gid, role))
    db().commit()
    return jsonify(id=uid, existing=bool(u))


@app.delete("/api/g/<int:gid>/members/<int:uid>")
@group_access(admin=True)
def remove_member(gid, uid):
    if one("SELECT 1 FROM super_admins WHERE user_id=?", uid):
        return err("Super Admin protetto", 403)
    if uid == g.user["id"]:
        return err("Non puoi rimuovere te stesso")
    if one("SELECT 1 FROM memberships WHERE group_id=? AND user_id=? AND role='admin'", gid, uid):
        return err("Gli admin non si possono eliminare: prima rendilo Membro")
    me_ = one("SELECT pw_hash FROM users WHERE id=?", g.user["id"])
    if not check_password_hash(me_["pw_hash"], body().get("password") or ""):
        return err("Password errata: membro non rimosso", 403)
    db().execute("DELETE FROM memberships WHERE group_id=? AND user_id=?", (gid, uid))
    db().commit()
    return jsonify(ok=True)


# ---------------------------------------------------------------- restaurants
ROLES = ("admin", "member", "guest")  # guest = ospite: vede e vota, non aggiunge/modifica locali


def no_guest():
    return err("Gli ospiti possono solo vedere e votare", 403) if g.role == "guest" else None


def cuisine_tags(b):
    values = b.get("tags", [b["type"]] if b.get("type") else [])
    if not isinstance(values, list) or len(values) > 30:
        raise ValueError
    tags = []
    for value in values:
        if not isinstance(value, str):
            raise ValueError
        tag = " ".join(value.lower().split())
        if not re.fullmatch(r"[\w '&+/-]{1,32}", tag):
            raise ValueError
        if tag not in tags:
            tags.append(tag)
    return tags


DEFAULT_TAGS = ("carne", "pesce", "pizza", "burger", "sushi", "etnico", "altro")


def known_cuisines(gid):
    hidden = {r["tag"] for r in rows("SELECT tag FROM hidden_cuisines WHERE group_id=?", gid)}
    known = {t for t in DEFAULT_TAGS if t not in hidden}
    known |= {r["tag"] for r in rows("SELECT tag FROM cuisine_catalog WHERE group_id=?", gid)}
    for r in rows("SELECT tags FROM restaurants WHERE group_id=?", gid):
        known |= set(filter(None, (r["tags"] or "").split(",")))
    return known


def saved_cuisines(gid, tags):
    """Solo gli admin creano tag nuovi: i membri scelgono tra quelli esistenti."""
    if g.role != "admin" and set(tags) - known_cuisines(gid):
        raise PermissionError
    if not tags and not one("SELECT 1 FROM hidden_cuisines WHERE group_id=? AND tag='altro'", gid):
        return ["altro"]
    db().executemany("DELETE FROM hidden_cuisines WHERE group_id=? AND tag=?", [(gid, t) for t in tags])
    db().executemany("INSERT OR IGNORE INTO cuisine_catalog VALUES(?,?)", [(gid, t) for t in tags])
    return tags


@app.post("/api/g/<int:gid>/cuisines")
@group_access(admin=True)
def create_cuisine(gid):
    try:
        tag, = cuisine_tags({"tags": [body().get("tag")]})
    except ValueError:
        return err("Tag non valido (massimo 32 caratteri)")
    saved_cuisines(gid, [tag])
    db().commit()
    return jsonify(ok=True, tag=tag)


@app.delete("/api/g/<int:gid>/cuisines")
@group_access(admin=True)
def delete_cuisine(gid):
    try:
        tag, = cuisine_tags({"tags": [body().get("tag")]})
    except ValueError:
        return err("Tag non valido")
    db().execute("INSERT OR IGNORE INTO hidden_cuisines VALUES(?,?)", (gid, tag))
    changes = []
    for r in rows("SELECT id,tags,type FROM restaurants WHERE group_id=?", gid):
        tags = (r["tags"] or r["type"] or "").split(",")
        if tag in tags:
            remaining = [t for t in tags if t != tag]
            changes.append((",".join(remaining), remaining[0] if remaining else "", r["id"]))
    if len(changes) != body().get("count"):
        db().rollback()
        return err("La lista è cambiata. Ricarica la pagina e riprova.", 409)
    db().executemany("UPDATE restaurants SET tags=?,type=? WHERE id=?", changes)
    db().execute("DELETE FROM cuisine_catalog WHERE group_id=? AND tag=?", (gid, tag))
    db().commit()
    return jsonify(ok=True)


@app.post("/api/resolve")
@login_required
def resolve():
    match = re.search(r"https?://[^\s<>]+", str(body().get("url") or ""), re.I)
    url = match[0].rstrip(".,;)") if match else ""
    if not re.match(r"^https?://(?:(?:maps\.app\.goo\.gl|goo\.gl|share\.google|g\.co|maps\.google\.(?:com|it))/|(?:www\.)?google\.(?:com|it)/maps(?:[/?]|$))", url, re.I):
        return err("Incolla un link valido di Google Maps")
    try:
        near = tuple(float(x) for x in body().get("near") or ())
        near = near if len(near) == 2 else None
    except (TypeError, ValueError):
        near = None
    info = parse_maps_url(url, str(body().get("name") or "").strip()[:120], near)
    return jsonify(info)  # senza coordinate il link resta comunque associabile


def image_now(rid, place=None):
    """Senza thread in background (PythonAnywhere) la foto si cerca subito."""
    if os.environ.get("FOODCREW_NO_GEOCODER") != "1":
        return
    r = one("SELECT name,city,image,tripadvisor,maps_url FROM restaurants WHERE id=?", rid)
    if r["image"]:
        return
    img = None
    if re.fullmatch(r"0x[0-9a-f]+:0x[0-9a-f]+", str(place or "")):  # codice Google del locale scelto
        link = "https://www.google.com/maps/place/x/data=!4m2!3m1!1s" + place
        img = fetch_image(link) or fetch_image(link)  # ogni tanto Google non risponde al primo colpo
    img = img or find_image(r["maps_url"], r["tripadvisor"], r["name"] if r["city"] else None, r["city"])
    if img:
        db().execute("UPDATE restaurants SET image=?,img_done=1 WHERE id=?", (img, rid))
        db().commit()


@app.post("/api/g/<int:gid>/restaurants")
@group_access()
def add_restaurant(gid):
    if no_guest():
        return no_guest()
    b = body()
    name = cap((b.get("name") or "").strip())
    if len(name) < 2:
        return err("Nome ristorante obbligatorio")
    b["city"] = cap((b.get("city") or "").strip())
    try:
        tags = cuisine_tags(b)
    except ValueError:
        return err("Tag non valido (massimo 32 caratteri)")
    lat, lng = b.get("lat"), b.get("lng")
    approx = 0
    if lat is None:  # nessun link Google: cerca per nome+città su OpenStreetMap
        city = (b.get("city") or "").strip()
        gr = one("SELECT lat,lng FROM groups WHERE id=?", gid)
        near = (gr["lat"], gr["lng"])
        # con un link ma senza città la ricerca per solo nome darebbe un omonimo: meglio nessuna posizione
        r = None if b.get("maps_url") and not city else nominatim(f"{name}, {city}" if city else name, near) or (nominatim(city, near) if city else None)
        if r:
            lat, lng = r[0], r[1]
            approx = 1
    img = b.get("image") if str(b.get("image") or "").startswith("https://") else None  # altrimenti la cerca il thread in background
    try:
        tags = saved_cuisines(gid, tags)
    except PermissionError:
        return err("Solo gli admin possono creare nuovi tag", 403)
    t = tags[0] if tags else ""
    cur = db().execute("""INSERT INTO restaurants(group_id,name,type,tags,city,lat,lng,maps_url,tripadvisor,proposed_by,geo_done,created,image,img_done)
                          VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                       (gid, name, t, ",".join(tags), (b.get("city") or "").strip(), lat, lng, b.get("maps_url"),
                        (b.get("tripadvisor") or "").strip() or None, g.user["name"], 1, now(), img, 1 if img else 0))
    db().execute("UPDATE restaurants SET approx=? WHERE id=?", (approx, cur.lastrowid))
    db().commit()
    image_now(cur.lastrowid, b.get("place"))
    return jsonify(id=cur.lastrowid)


@app.patch("/api/g/<int:gid>/restaurants/<int:rid>")
@group_access()
def edit_restaurant(gid, rid):
    if no_guest():
        return no_guest()
    b = body()
    r = one("SELECT * FROM restaurants WHERE id=? AND group_id=?", rid, gid)
    if not r:
        return err("Non trovato", 404)
    if "tags" in b or "type" in b:
        try:
            tags = cuisine_tags(b)
        except ValueError:
            return err("Tag non valido (massimo 32 caratteri)")
        try:
            tags = saved_cuisines(gid, tags)
        except PermissionError:
            return err("Solo gli admin possono creare nuovi tag", 403)
        db().execute("UPDATE restaurants SET type=?,tags=? WHERE id=?", (tags[0] if tags else "", ",".join(tags), rid))
    for k in ("name", "city", "tripadvisor", "maps_url", "lat", "lng"):
        if k in b:
            v = b[k]
            if k in ("name", "city") and v:
                v = cap(v.strip())
            db().execute(f"UPDATE restaurants SET {k}=? WHERE id=?", (v, rid))
    if "lat" in b:
        db().execute("UPDATE restaurants SET approx=0,geo_done=1 WHERE id=?", (rid,))
    im = str(b.get("image") or "")
    if im.startswith("data:"):  # foto caricata dal dispositivo (già ridimensionata dal browser)
        if not re.match(r"^data:image/(jpeg|png|webp);base64,", im) or len(im) > 900000:
            return err("Immagine non valida o troppo grande")
        db().execute("UPDATE restaurants SET image=?,img_done=1 WHERE id=?", (im, rid))
    elif im.startswith("https://"):
        db().execute("UPDATE restaurants SET image=?,img_done=1 WHERE id=?", (im, rid))
    elif "maps_url" in b or "tripadvisor" in b or "name" in b or "city" in b:
        db().execute("UPDATE restaurants SET img_done=0 WHERE id=?", (rid,))  # la ricerca in background riprova
    db().commit()
    if "name" in b or "city" in b or "maps_url" in b or "tripadvisor" in b:
        image_now(rid, b.get("place"))
    return jsonify(ok=True)


@app.delete("/api/g/<int:gid>/restaurants/<int:rid>")
@group_access(admin=True)
def delete_restaurant(gid, rid):
    db().execute("DELETE FROM votes WHERE restaurant_id=? AND group_id=?", (rid, gid))
    db().execute("DELETE FROM poll_invites WHERE poll_id IN (SELECT id FROM polls WHERE restaurant_id=?)", (rid,))
    db().execute("DELETE FROM polls WHERE restaurant_id=? AND group_id=?", (rid, gid))
    db().execute("DELETE FROM restaurants WHERE id=? AND group_id=?", (rid, gid))
    db().commit()
    return jsonify(ok=True)


# ---------------------------------------------------------------- polls
@app.post("/api/g/<int:gid>/polls")
@group_access()
def create_poll(gid):
    if no_guest():
        return no_guest()
    b = body()
    r = one("SELECT id FROM restaurants WHERE id=? AND group_id=?", b.get("restaurant_id"), gid)
    if not r:
        return err("Scegli un ristorante della lista")
    cur = db().execute("INSERT INTO polls(group_id,restaurant_id,created_by,created,token) VALUES(?,?,?,?,?)",
                       (gid, r["id"], g.user["id"], now(), secrets.token_urlsafe(8)))
    if not _invite(gid, cur.lastrowid, b.get("user_ids")):
        db().rollback()
        return err("Seleziona almeno una persona disponibile per il voto")
    db().commit()
    return jsonify(id=cur.lastrowid)


def invite_candidates():
    # Only genuinely unassigned accounts belong to the separate category.
    return rows("""SELECT u.id,u.name,m.group_id,gr.name AS group_name FROM account_names u
        LEFT JOIN memberships m ON m.user_id=u.id
        LEFT JOIN groups gr ON gr.id=m.group_id
        WHERE (m.user_id IS NULL OR ? OR m.group_id IN (
            SELECT group_id FROM memberships WHERE user_id=?))
        ORDER BY gr.name COLLATE NOCASE,u.name COLLATE NOCASE""", g.user["super_admin"], g.user["id"])


@app.get("/api/g/<int:gid>/invite-options")
@group_access()
def invite_options(gid):
    if no_guest():
        return no_guest()
    groups, ungrouped = {}, []
    for row in invite_candidates():
        person = dict(id=row["id"], name=row["name"])
        key = row["group_id"]
        if key is None:
            ungrouped.append(person)
        else:
            entry = groups.setdefault(key, dict(id=key, name=row["group_name"], members=[]))
            entry["members"].append(person)
    return jsonify(groups=list(groups.values()), ungrouped=ungrouped)


def _invite(gid, pid, uids):
    valid = {m["id"] for m in invite_candidates()}
    if uids is None:
        uids = [m["user_id"] for m in rows("SELECT user_id FROM memberships WHERE group_id=?", gid)]
    if not isinstance(uids, list) or not uids or any(type(u) != int or u not in valid for u in uids):
        return False
    already = {r["user_id"] for r in rows("SELECT user_id FROM poll_invites WHERE poll_id=?", pid)}
    new = set(uids) - already
    db().executemany("INSERT INTO poll_invites VALUES(?,?)", [(pid, u) for u in new])
    db().commit()
    new.discard(g.user["id"])
    if new:
        r = one("SELECT r.name FROM polls p JOIN restaurants r ON r.id=p.restaurant_id WHERE p.id=?", pid)
        push_to(new, "Nuova votazione 🗳", f"{g.user['name']} ti invita a votare {r['name'] if r else 'un locale'}",
                f"/#/g/{gid}/polls", tag=f"poll-{pid}")
    return True


@app.post("/api/g/<int:gid>/polls/<int:pid>/invite")
@group_access()
def poll_invite(gid, pid):
    if no_guest():
        return no_guest()
    p = one("SELECT * FROM polls WHERE id=? AND group_id=?", pid, gid)
    if not p or not poll_open(p):
        return err("Votazione chiusa")
    if not _invite(gid, pid, body().get("user_ids") or []):
        return err("Invitati non validi")
    db().commit()
    return jsonify(ok=True)


@app.post("/api/g/<int:gid>/polls/<int:pid>/close")
@group_access(admin=True)
def poll_close(gid, pid):
    if not finish_poll(gid, pid):
        return err("La votazione si chiude solo quando tutti hanno votato", 409)
    return jsonify(ok=True)


def finish_poll(gid, pid):
    changed = db().execute("""UPDATE polls SET closed=1,closes_at=? WHERE id=? AND group_id=? AND closed=0
        AND EXISTS (SELECT 1 FROM poll_invites WHERE poll_id=polls.id)
        AND NOT EXISTS (
            SELECT 1 FROM poll_invites i WHERE i.poll_id=polls.id AND NOT EXISTS (
                SELECT 1 FROM votes v WHERE v.poll_id=i.poll_id AND v.user_id=i.user_id
            )
        )""",
                           (now(), pid, gid)).rowcount
    db().commit()
    if not changed:
        return
    r = one("""SELECT r.name, AVG(v.experience) e FROM polls p JOIN restaurants r ON r.id=p.restaurant_id
               LEFT JOIN votes v ON v.poll_id=p.id WHERE p.id=? GROUP BY p.id""", pid)
    inv = [x["user_id"] for x in rows("SELECT user_id FROM poll_invites WHERE poll_id=?", pid)]
    if r:
        result = f"media ★ {r['e']:.1f}" if r["e"] is not None else "nessun voto"
        push_to(inv, "Votazione conclusa ✅", f"{r['name']}: {result}", f"/#/g/{gid}/polls", tag=f"poll-{pid}")
    return True


@app.delete("/api/g/<int:gid>/polls/<int:pid>")
@group_access(admin=True)
def poll_delete(gid, pid):
    if not one("SELECT id FROM polls WHERE id=? AND group_id=?", pid, gid):
        return err("Non trovata", 404)
    db().execute("DELETE FROM votes WHERE poll_id=?", (pid,))
    db().execute("DELETE FROM poll_invites WHERE poll_id=?", (pid,))
    db().execute("DELETE FROM polls WHERE id=?", (pid,))
    db().commit()
    return jsonify(ok=True)


def clean_vote(b):
    def num(k, lo, hi):
        v = b.get(k)
        if v in (None, ""):
            return None
        v = float(v)
        if not lo <= v <= hi:
            raise ValueError(k)
        return v
    v = dict(location=num("location", 0, 10), service=num("service", 0, 10), food=num("food", 0, 10),
             qp=num("qp", 0, 10), price=None, price_pp=num("price_pp", 0, 10000),
             review=(b.get("review") or "").strip()[:2000] or None)
    if None in (v["location"], v["service"], v["food"], v["qp"]):
        raise ValueError("criteri")
    # il voto che conta è la media dei quattro criteri
    v["experience"] = round((v["location"] + v["service"] + v["food"] + v["qp"]) / 4, 2)
    return v


def save_vote(p, v, user_id=None, guest_name=None):
    if user_id:
        ex = one("SELECT id FROM votes WHERE poll_id=? AND user_id=?", p["id"], user_id)
    else:
        ex = one("SELECT id FROM votes WHERE poll_id=? AND user_id IS NULL AND guest_name=? COLLATE NOCASE",
                 p["id"], guest_name)
    if ex:
        db().execute("""UPDATE votes SET experience=?,location=?,service=?,food=?,qp=?,price=?,price_pp=?,review=?,updated=?
                        WHERE id=?""", (v["experience"], v["location"], v["service"], v["food"], v["qp"], v["price"],
                                        v["price_pp"], v["review"], now(), ex["id"]))
    else:
        db().execute("""INSERT INTO votes(group_id,restaurant_id,poll_id,user_id,guest_name,experience,location,service,food,
                        qp,price,price_pp,review,created) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                     (p["group_id"], p["restaurant_id"], p["id"], user_id, guest_name, v["experience"], v["location"],
                      v["service"], v["food"], v["qp"], v["price"], v["price_pp"], v["review"], now()))
    db().commit()


@app.post("/api/g/<int:gid>/polls/<int:pid>/vote")
@group_access()
def member_vote(gid, pid):
    p = one("SELECT * FROM polls WHERE id=? AND group_id=?", pid, gid)
    if not p or not poll_open(p):
        return err("La votazione è chiusa")
    if not g.user["super_admin"] and not one("SELECT 1 x FROM poll_invites WHERE poll_id=? AND user_id=?", pid, g.user["id"]):
        return err("Non sei stato invitato a questa votazione", 403)
    try:
        v = clean_vote(body())
    except ValueError:
        return err("Dai un voto (0-10) a location, servizio, cibo e qualità/prezzo")
    save_vote(p, v, user_id=g.user["id"])
    finish_poll(gid, pid)
    return jsonify(ok=True, closed=bool(one("SELECT closed FROM polls WHERE id=?", pid)["closed"]))


@app.get("/api/guest/<token>")
def guest_info(token):
    close_expired()
    p = one("SELECT * FROM polls WHERE token=?", token)
    if not p:
        return err("Link non valido", 404)
    r = one("SELECT id,name,type,tags,city,lat,lng,maps_url,tripadvisor FROM restaurants WHERE id=?", p["restaurant_id"])
    gr = one("SELECT name FROM groups WHERE id=?", p["group_id"])
    return jsonify(poll=dict(id=p["id"], closes_at=p["closes_at"], open=poll_open(p), group_id=p["group_id"]),
                   restaurant=r, group=gr)


@app.post("/api/guest/<token>")
def guest_vote(token):
    p = one("SELECT * FROM polls WHERE token=?", token)
    if not p or not poll_open(p):
        return err("La votazione è chiusa")
    name = (body().get("guest_name") or "").strip()
    if len(name) < 2:
        return err("Inserisci il tuo nome")
    try:
        v = clean_vote(body())
    except ValueError:
        return err("Dai un voto (0-10) a location, servizio, cibo e qualità/prezzo")
    save_vote(p, v, guest_name=name[:40])
    return jsonify(ok=True)


# ---------------------------------------------------------------- Excel (admin / Super Admin)
def excel_scope():
    """Gruppi gestibili: None = tutto (Super Admin), altrimenti i gruppi di cui si è admin."""
    if g.user["super_admin"]:
        return None
    return [r["group_id"] for r in rows("SELECT group_id FROM memberships WHERE user_id=? AND role='admin'", g.user["id"])]


@app.get("/api/excel")
@login_required
def excel_export():
    import excel_sync
    scope = excel_scope()
    if scope == []:
        return err("Solo admin e Super Admin", 403)
    data = excel_sync.export_xlsx(db(), scope)
    db().row_factory = sqlite3.Row
    from flask import Response
    return Response(data, mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    headers={"Content-Disposition": f"attachment; filename=FoodCrew_{datetime.now():%Y-%m-%d}.xlsx"})


@app.post("/api/excel")
@login_required
def excel_import():
    import excel_sync
    scope = excel_scope()
    if scope == []:
        return err("Solo admin e Super Admin", 403)
    f = request.files.get("file")
    if not f:
        return err("Scegli il file Excel")
    try:
        stats, errors = excel_sync.import_xlsx(db(), f.read(), scope, g.user["name"])
    except Exception as e:
        db().rollback()
        return err(f"File non leggibile: {e}")
    finally:
        db().row_factory = sqlite3.Row
    if errors:
        return jsonify(error="Nessuna modifica salvata. Correggi: " + " · ".join(errors[:8]), errors=errors), 400
    return jsonify(ok=True, stats=stats)


init_db()
if os.environ.get("FOODCREW_NO_GEOCODER") != "1":
    threading.Thread(target=geocoder_loop, daemon=True).start()

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 3000))
    print(f"FoodCrew attivo su http://localhost:{port}")
    app.run(host="0.0.0.0", port=port, debug=False, threaded=True)
