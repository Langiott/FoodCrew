"""FoodCrew <-> Excel: esporta il database in un file .xlsx a più fogli e reimporta le modifiche.

Dall'app: Impostazioni -> Excel (admin: i propri gruppi, Super Admin: tutto).
Da riga di comando (accesso completo, come Super Admin):
    python excel_sync.py export [FoodCrew.xlsx]
    python excel_sync.py import [FoodCrew.xlsx]

Regole del file:
- le colonne con l'intestazione grigia sono calcolate e vengono ignorate in importazione;
- riga con ID = modifica, riga senza ID = nuovo elemento;
- scrivi "x" nella colonna ELIMINA per cancellare la riga dal database;
- il foglio "Riepilogo" è solo da leggere (si rigenera a ogni esportazione).
"""
import io, sys, sqlite3, secrets
from datetime import datetime, timezone
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter
from werkzeug.security import generate_password_hash

EDIT = PatternFill("solid", fgColor="E8590C")
CALC = PatternFill("solid", fgColor="9A9A9A")
ROLES = ("admin", "member", "guest")

# foglio: [(intestazione, campo, modificabile)]
SHEETS = {
    "Gruppi": [("ID", "id", 0), ("Nome", "name", 1), ("Città", "city", 1), ("Descrizione", "description", 1),
               ("Nuova password", "password", 1), ("ELIMINA", "delete", 1)],
    "Utenti": [("ID", "id", 0), ("Nome", "name", 1), ("Telefono", "phone", 1), ("Nuova password", "password", 1),
               ("Super Admin", "super", 0)],
    "Membri": [("Utente ID", "user_id", 1), ("Utente", "user", 0), ("Gruppo ID", "group_id", 1), ("Gruppo", "group", 0),
               ("Ruolo (admin/member/guest)", "role", 1), ("ELIMINA", "delete", 1)],
    "Tag": [("Gruppo ID", "group_id", 1), ("Gruppo", "group", 0), ("Tag", "tag", 1), ("ELIMINA", "delete", 1)],
    "Ristoranti": [("ID", "id", 0), ("Gruppo ID", "group_id", 1), ("Nome", "name", 1), ("Tag (separati da virgola)", "tags", 1),
                   ("Città", "city", 1), ("Indirizzo", "address", 1), ("Lat", "lat", 1), ("Lng", "lng", 1),
                   ("Link Google Maps", "maps_url", 1), ("Link TripAdvisor", "tripadvisor", 1), ("Proposto da", "proposed_by", 1),
                   ("ELIMINA", "delete", 1)],
    "Votazioni": [("ID", "id", 0), ("Gruppo ID", "group_id", 0), ("Ristorante ID", "restaurant_id", 1), ("Ristorante", "restaurant", 0),
                  ("Creata il", "created", 0), ("Chiusa (1/0)", "closed", 1), ("Invitati (ID separati da virgola)", "invited", 1),
                  ("ELIMINA", "delete", 1)],
    "Voti": [("ID", "id", 0), ("Votazione ID", "poll_id", 1), ("Ristorante", "restaurant", 0), ("Utente ID", "user_id", 1),
             ("Autore", "author", 0), ("Nome ospite", "guest_name", 1), ("Location", "location", 1), ("Servizio", "service", 1),
             ("Cibo", "food", 1), ("Qualità/prezzo", "qp", 1), ("Media voto", "experience", 0), ("Spesa a persona €", "price_pp", 1),
             ("Commento", "review", 1), ("Data", "created", 0), ("ELIMINA", "delete", 1)],
}


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _in(ids):
    return "(" + ",".join(str(int(i)) for i in ids) + ")" if ids else "(NULL)"


def _all_groups(c):
    return [r[0] for r in c.execute("SELECT id FROM groups")]


def score(v):
    vals = [v[k] for k in ("location", "service", "food", "qp")]
    return round(sum(vals) / 4, 2) if None not in vals else v["experience"]


def export_xlsx(c, gids=None):
    """gids=None -> tutto il database (Super Admin)."""
    c.row_factory = sqlite3.Row
    full = gids is None
    gids = _all_groups(c) if full else list(gids)
    G = _in(gids)
    wb = openpyxl.Workbook()
    info = wb.active
    info.title = "Istruzioni"
    for line in [
        "FOODCREW - file di modifica del database", "",
        "Colonne ARANCIONI: modificabili. Colonne GRIGIE: calcolate, ignorate in importazione.",
        "Riga con ID = modifica. Riga senza ID = nuovo elemento. Scrivi x in ELIMINA per cancellare.",
        "Voti: Media voto = media di Location, Servizio, Cibo e Qualità/prezzo (si ricalcola da sola).",
        "Riepilogo: media ponderata sul numero di voti di ogni votazione (solo lettura).",
        "Password: lascia vuoto per non cambiarle.",
        "Dopo le modifiche: salva il file e caricalo da Impostazioni -> Excel nell'app.",
        f"Esportato il {datetime.now():%d/%m/%Y %H:%M} · " + ("tutto il database" if full else f"gruppi: {', '.join(map(str, gids))}"),
    ]:
        info.append([line])
    info["A1"].font = Font(bold=True, size=14)
    info.column_dimensions["A"].width = 110

    users = c.execute(f"""SELECT u.id,u.name,u.phone,(s.user_id IS NOT NULL) super FROM users u
        LEFT JOIN super_admins s ON s.user_id=u.id
        WHERE {1 if full else 0} OR u.id IN (SELECT user_id FROM memberships WHERE group_id IN {G})
           OR u.id IN (SELECT user_id FROM poll_invites i JOIN polls p ON p.id=i.poll_id WHERE p.group_id IN {G})
        ORDER BY u.name""").fetchall()
    uname = {u["id"]: u["name"] for u in users}
    gname = {r["id"]: r["name"] for r in c.execute(f"SELECT id,name FROM groups WHERE id IN {G}")}
    rname = {r["id"]: r["name"] for r in c.execute(f"SELECT id,name FROM restaurants WHERE group_id IN {G}")}
    invited = {}
    for r in c.execute(f"SELECT i.* FROM poll_invites i JOIN polls p ON p.id=i.poll_id WHERE p.group_id IN {G}"):
        invited.setdefault(r["poll_id"], []).append(str(r["user_id"]))
    data = {
        "Gruppi": [dict(r) for r in c.execute(f"SELECT id,name,city,description FROM groups WHERE id IN {G} ORDER BY name")],
        "Utenti": [dict(u, super="sì" if u["super"] else "") for u in users],
        "Membri": [dict(r, user=uname.get(r["user_id"]), group=gname.get(r["group_id"])) for r in
                   c.execute(f"SELECT * FROM memberships WHERE group_id IN {G} ORDER BY group_id,role,user_id")],
        "Tag": [dict(r, group=gname.get(r["group_id"])) for r in
                c.execute(f"SELECT * FROM cuisine_catalog WHERE group_id IN {G} ORDER BY group_id,tag")],
        "Ristoranti": [dict(r) for r in c.execute(f"SELECT * FROM restaurants WHERE group_id IN {G} ORDER BY group_id,name")],
        "Votazioni": [dict(r, restaurant=rname.get(r["restaurant_id"]), invited=",".join(invited.get(r["id"], [])))
                      for r in c.execute(f"SELECT * FROM polls WHERE group_id IN {G} ORDER BY created DESC")],
        "Voti": [dict(r, restaurant=rname.get(r["restaurant_id"]), author=uname.get(r["user_id"]) or r["guest_name"],
                      experience=score(r)) for r in
                 c.execute(f"SELECT * FROM votes WHERE group_id IN {G} ORDER BY restaurant_id,created")],
    }
    for name, cols in SHEETS.items():
        ws = wb.create_sheet(name)
        ws.append([h for h, _, _ in cols])
        for i, (h, _, ed) in enumerate(cols, 1):
            cell = ws.cell(1, i)
            cell.fill = EDIT if ed else CALC
            cell.font = Font(bold=True, color="FFFFFF")
            cell.alignment = Alignment(wrap_text=True, vertical="center")
            ws.column_dimensions[get_column_letter(i)].width = max(12, min(40, len(h) + 4))
        for row in data[name]:
            ws.append([row.get(f) if f not in ("delete", "password") else None for _, f, _ in cols])
        ws.freeze_panes = "A2"
        ws.auto_filter.ref = ws.dimensions
    _summary(wb, c, G, gname)
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def _summary(wb, c, G, gname):
    ws = wb.create_sheet("Riepilogo", 1)
    head = ["Gruppo", "Ristorante", "Città", "Tag", "N° votazioni", "N° voti", "Location", "Servizio", "Cibo",
            "Qualità/prezzo", "VOTO (media ponderata)", "Spesa media a persona €"]
    ws.append(head)
    for i in range(1, len(head) + 1):
        ws.cell(1, i).fill, ws.cell(1, i).font = CALC, Font(bold=True, color="FFFFFF")
        ws.column_dimensions[get_column_letter(i)].width = 16
    ws.column_dimensions["B"].width = 32
    out = []
    for r in c.execute(f"SELECT * FROM restaurants WHERE group_id IN {G}").fetchall():
        votes = c.execute("SELECT * FROM votes WHERE restaurant_id=?", (r["id"],)).fetchall()
        # media ponderata: ogni votazione pesa quanto il numero dei suoi voti (= media di tutti i voti)
        by_poll = {}
        for v in votes:
            by_poll.setdefault(v["poll_id"], []).append(v)
        def wavg(k):
            parts = [(sum(x) / len(x), len(x)) for x in
                     ([(score(v) if k == "experience" else v[k]) for v in vs if (score(v) if k == "experience" else v[k]) is not None]
                      for vs in by_poll.values()) if x]
            n = sum(w for _, w in parts)
            return round(sum(m * w for m, w in parts) / n, 2) if n else None
        out.append([gname.get(r["group_id"]), r["name"], r["city"], r["tags"], len(by_poll), len(votes),
                    wavg("location"), wavg("service"), wavg("food"), wavg("qp"), wavg("experience"), wavg("price_pp")])
    out.sort(key=lambda x: (x[0] or "", -(x[10] if x[10] is not None else -1)))
    for row in out:
        ws.append(row)
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = ws.dimensions


# ------------------------------------------------------------------ import
def _rows(wb, name):
    if name not in wb.sheetnames:
        return []
    cols = SHEETS[name]
    ws = wb[name]
    head = [str(c.value or "").strip() for c in ws[1]]
    idx = {f: head.index(h) for h, f, _ in cols if h in head}
    out = []
    for n, row in enumerate(ws.iter_rows(min_row=2, values_only=True), 2):
        if not any(v not in (None, "") for v in row):
            continue
        d = {}
        for f, i in idx.items():
            v = row[i] if i < len(row) else None
            d[f] = v.strip() if isinstance(v, str) else v
            if d[f] == "":
                d[f] = None
        d["_row"] = n
        d["delete"] = str(d.get("delete") or "").strip().lower() in ("x", "si", "sì", "1", "elimina", "true")
        out.append(d)
    return out


def _int(v):
    try:
        return int(float(v)) if v not in (None, "") else None
    except (TypeError, ValueError):
        return None


def _num(v, lo=None, hi=None):
    if v in (None, ""):
        return None
    v = float(str(v).replace(",", "."))
    if (lo is not None and v < lo) or (hi is not None and v > hi):
        raise ValueError(f"valore {v} fuori intervallo {lo}-{hi}")
    return v


def import_xlsx(c, data, gids=None, actor="Excel"):
    """Applica il file al database in un'unica transazione. gids=None -> Super Admin (tutto).
    Ritorna (riepilogo modifiche, errori). Se ci sono errori non viene salvato nulla."""
    c.row_factory = sqlite3.Row
    wb = openpyxl.load_workbook(io.BytesIO(data), data_only=True)
    full = gids is None
    allowed = set(_all_groups(c) if full else gids)
    stats, errors = {}, []

    def bump(k):
        stats[k] = stats.get(k, 0) + 1

    def fail(sheet, r, msg):
        errors.append(f"{sheet} riga {r['_row']}: {msg}")

    def group_ok(sheet, r, gid):
        if gid not in allowed:
            fail(sheet, r, f"gruppo {gid} non valido o non tuo")
            return False
        return True

    try:
        # ---------- Gruppi
        for r in _rows(wb, "Gruppi"):
            gid = _int(r.get("id"))
            if gid is None:
                if not full:
                    fail("Gruppi", r, "solo il Super Admin crea gruppi da Excel"); continue
                if not r.get("name") or not r.get("password"):
                    fail("Gruppi", r, "nuovo gruppo: servono Nome e Nuova password"); continue
                gid = c.execute("INSERT INTO groups(name,city,description,pw_hash,code,created) VALUES(?,?,?,?,?,?)",
                                (r["name"], r.get("city"), r.get("description"), generate_password_hash(str(r["password"])),
                                 secrets.token_urlsafe(6), now())).lastrowid
                allowed.add(gid); bump("gruppi creati"); continue
            if not group_ok("Gruppi", r, gid):
                continue
            if r["delete"]:
                if not full:
                    fail("Gruppi", r, "solo il Super Admin elimina gruppi"); continue
                for sql in ["DELETE FROM votes WHERE group_id=?",
                            "DELETE FROM poll_invites WHERE poll_id IN (SELECT id FROM polls WHERE group_id=?)",
                            "DELETE FROM polls WHERE group_id=?", "DELETE FROM restaurants WHERE group_id=?",
                            "DELETE FROM memberships WHERE group_id=?", "DELETE FROM cuisine_catalog WHERE group_id=?",
                            "DELETE FROM hidden_cuisines WHERE group_id=?", "DELETE FROM groups WHERE id=?"]:
                    c.execute(sql, (gid,))
                bump("gruppi eliminati"); continue
            if not r.get("name"):
                fail("Gruppi", r, "nome obbligatorio"); continue
            cur = c.execute("SELECT name,city,description FROM groups WHERE id=?", (gid,)).fetchone()
            if (cur["name"], cur["city"] or None, cur["description"] or None) != (r["name"], r.get("city"), r.get("description")):
                c.execute("UPDATE groups SET name=?,description=? WHERE id=?", (r["name"], r.get("description"), gid))
                if (cur["city"] or None) != r.get("city"):
                    c.execute("UPDATE groups SET city=?,lat=NULL,lng=NULL WHERE id=?", (r.get("city"), gid))  # geolocalizza in background
                bump("gruppi modificati")
            if r.get("password"):
                c.execute("UPDATE groups SET pw_hash=? WHERE id=?", (generate_password_hash(str(r["password"])), gid))
                bump("password gruppo cambiate")

        # ---------- Utenti
        visible = {r[0] for r in c.execute("SELECT id FROM users")} if full else \
            {r[0] for r in c.execute(f"SELECT user_id FROM memberships WHERE group_id IN {_in(allowed)}")}
        for r in _rows(wb, "Utenti"):
            uid = _int(r.get("id"))
            name = str(r.get("name") or "").strip()
            if uid is None:
                if len(name) < 2 or not r.get("password") or len(str(r["password"])) < 4:
                    fail("Utenti", r, "nuovo utente: Nome (min 2) e Nuova password (min 4)"); continue
                if c.execute("SELECT 1 FROM users WHERE name=? COLLATE NOCASE", (name,)).fetchone():
                    fail("Utenti", r, f"nome '{name}' già in uso"); continue
                c.execute("INSERT INTO users(name,phone,pw_hash,created) VALUES(?,?,?,?)",
                          (name, r.get("phone"), generate_password_hash(str(r["password"])), now()))
                bump("utenti creati"); continue
            if uid not in visible:
                continue  # utente non gestibile da questo admin: ignorato
            if c.execute("SELECT 1 FROM super_admins WHERE user_id=?", (uid,)).fetchone() and not full:
                continue
            cur = c.execute("SELECT name,phone FROM users WHERE id=?", (uid,)).fetchone()
            if not cur:
                continue
            if len(name) < 2:
                fail("Utenti", r, "nome obbligatorio"); continue
            if (cur["name"], cur["phone"] or None) != (name, str(r["phone"]) if r.get("phone") else None):
                if c.execute("SELECT 1 FROM users WHERE name=? COLLATE NOCASE AND id!=?", (name, uid)).fetchone():
                    fail("Utenti", r, f"nome '{name}' già in uso"); continue
                c.execute("UPDATE users SET name=?,phone=? WHERE id=?", (name, str(r["phone"]) if r.get("phone") else None, uid))
                bump("utenti modificati")
            if r.get("password"):
                if len(str(r["password"])) < 4:
                    fail("Utenti", r, "password troppo corta"); continue
                c.execute("UPDATE users SET pw_hash=? WHERE id=?", (generate_password_hash(str(r["password"])), uid))
                bump("password utenti cambiate")

        # ---------- Membri
        for r in _rows(wb, "Membri"):
            uid, gid = _int(r.get("user_id")), _int(r.get("group_id"))
            if uid is None or gid is None:
                fail("Membri", r, "servono Utente ID e Gruppo ID"); continue
            if not group_ok("Membri", r, gid):
                continue
            if r["delete"]:
                c.execute("DELETE FROM memberships WHERE user_id=? AND group_id=?", (uid, gid)); bump("membri rimossi"); continue
            role = str(r.get("role") or "member").strip().lower()
            role = {"membro": "member", "ospite": "guest"}.get(role, role)
            if role not in ROLES:
                fail("Membri", r, "ruolo deve essere admin, member o guest"); continue
            if not c.execute("SELECT 1 FROM users WHERE id=?", (uid,)).fetchone():
                fail("Membri", r, f"utente {uid} inesistente"); continue
            cur = c.execute("SELECT role FROM memberships WHERE user_id=? AND group_id=?", (uid, gid)).fetchone()
            if not cur:
                c.execute("INSERT INTO memberships VALUES(?,?,?)", (uid, gid, role)); bump("membri aggiunti")
            elif cur["role"] != role:
                c.execute("UPDATE memberships SET role=? WHERE user_id=? AND group_id=?", (role, uid, gid)); bump("ruoli cambiati")
        for gid in allowed:
            if c.execute("SELECT 1 FROM groups WHERE id=?", (gid,)).fetchone() and \
                    c.execute("SELECT 1 FROM memberships WHERE group_id=?", (gid,)).fetchone() and \
                    not c.execute("SELECT 1 FROM memberships WHERE group_id=? AND role='admin'", (gid,)).fetchone():
                errors.append(f"Membri: il gruppo {gid} deve avere almeno un admin")

        # ---------- Tag
        for r in _rows(wb, "Tag"):
            gid = _int(r.get("group_id"))
            tag = " ".join(str(r.get("tag") or "").lower().split())
            if not tag or not group_ok("Tag", r, gid):
                continue
            if r["delete"]:
                c.execute("DELETE FROM cuisine_catalog WHERE group_id=? AND tag=?", (gid, tag))
                c.execute("INSERT OR IGNORE INTO hidden_cuisines VALUES(?,?)", (gid, tag)); bump("tag eliminati")
            elif c.execute("INSERT OR IGNORE INTO cuisine_catalog VALUES(?,?)", (gid, tag)).rowcount:
                c.execute("DELETE FROM hidden_cuisines WHERE group_id=? AND tag=?", (gid, tag)); bump("tag aggiunti")

        # ---------- Ristoranti
        fields = ("group_id", "name", "tags", "city", "address", "lat", "lng", "maps_url", "tripadvisor", "proposed_by")
        for r in _rows(wb, "Ristoranti"):
            rid = _int(r.get("id"))
            gid = _int(r.get("group_id"))
            old = c.execute(f"SELECT * FROM restaurants WHERE id=? AND group_id IN {_in(allowed)}", (rid,)).fetchone() if rid else None
            if rid and not old:
                fail("Ristoranti", r, f"ristorante {rid} non trovato"); continue
            if r["delete"]:
                if old:
                    c.execute("DELETE FROM votes WHERE restaurant_id=?", (rid,))
                    c.execute("DELETE FROM poll_invites WHERE poll_id IN (SELECT id FROM polls WHERE restaurant_id=?)", (rid,))
                    c.execute("DELETE FROM polls WHERE restaurant_id=?", (rid,))
                    c.execute("DELETE FROM restaurants WHERE id=?", (rid,)); bump("ristoranti eliminati")
                continue
            if not group_ok("Ristoranti", r, gid):
                continue
            if not r.get("name"):
                fail("Ristoranti", r, "nome obbligatorio"); continue
            try:
                lat, lng = _num(r.get("lat"), -90, 90), _num(r.get("lng"), -180, 180)
            except ValueError as e:
                fail("Ristoranti", r, str(e)); continue
            tags = ",".join(dict.fromkeys(t for t in (" ".join(x.lower().split()) for x in str(r.get("tags") or "").split(",")) if t))
            vals = dict(group_id=gid, name=str(r["name"]), tags=tags, city=r.get("city"), address=r.get("address"), lat=lat, lng=lng,
                        maps_url=r.get("maps_url"), tripadvisor=r.get("tripadvisor"), proposed_by=r.get("proposed_by"))
            for t in filter(None, tags.split(",")):
                c.execute("INSERT OR IGNORE INTO cuisine_catalog VALUES(?,?)", (gid, t))
            if not old:
                c.execute(f"""INSERT INTO restaurants({','.join(fields)},type,geo_done,created,img_done)
                              VALUES({','.join('?' * len(fields))},?,?,?,0)""",
                          (*[vals[f] for f in fields], tags.split(",")[0], 1 if lat is not None else 0, now()))
                bump("ristoranti creati"); continue
            changed = [f for f in fields if (old[f] if old[f] != "" else None) != (vals[f] if vals[f] != "" else None)]
            if changed:
                c.execute(f"UPDATE restaurants SET {','.join(f + '=?' for f in changed)},type=? WHERE id=?",
                          (*[vals[f] for f in changed], tags.split(",")[0], rid))
                if "lat" in changed or "lng" in changed:
                    c.execute("UPDATE restaurants SET approx=0,geo_done=? WHERE id=?", (1 if lat is not None else 0, rid))
                if "group_id" in changed:
                    c.execute("UPDATE votes SET group_id=? WHERE restaurant_id=?", (gid, rid))
                    c.execute("UPDATE polls SET group_id=? WHERE restaurant_id=?", (gid, rid))
                bump("ristoranti modificati")

        # ---------- Votazioni
        for r in _rows(wb, "Votazioni"):
            pid = _int(r.get("id"))
            old = c.execute(f"SELECT * FROM polls WHERE id=? AND group_id IN {_in(allowed)}", (pid,)).fetchone() if pid else None
            if pid and not old:
                fail("Votazioni", r, f"votazione {pid} non trovata"); continue
            if r["delete"]:
                if old:
                    for sql in ["DELETE FROM votes WHERE poll_id=?", "DELETE FROM poll_invites WHERE poll_id=?", "DELETE FROM polls WHERE id=?"]:
                        c.execute(sql, (pid,))
                    bump("votazioni eliminate")
                continue
            rest = c.execute(f"SELECT id,group_id FROM restaurants WHERE id=? AND group_id IN {_in(allowed)}",
                             (_int(r.get("restaurant_id")),)).fetchone()
            if not rest:
                fail("Votazioni", r, "Ristorante ID non valido"); continue
            closed = 1 if _int(r.get("closed")) else 0
            if not old:
                pid = c.execute("INSERT INTO polls(group_id,restaurant_id,created,token,closed,closes_at) VALUES(?,?,?,?,?,?)",
                                (rest["group_id"], rest["id"], now(), secrets.token_urlsafe(8), closed, now() if closed else None)).lastrowid
                bump("votazioni create")
            elif (old["restaurant_id"], old["closed"]) != (rest["id"], closed):
                c.execute("UPDATE polls SET restaurant_id=?,group_id=?,closed=?,closes_at=COALESCE(closes_at,?) WHERE id=?",
                          (rest["id"], rest["group_id"], closed, now() if closed else None, pid))
                c.execute("UPDATE votes SET restaurant_id=?,group_id=? WHERE poll_id=?", (rest["id"], rest["group_id"], pid))
                bump("votazioni modificate")
            inv = {_int(x) for x in str(r.get("invited") or "").replace(";", ",").split(",") if _int(x)}
            have = {x[0] for x in c.execute("SELECT user_id FROM poll_invites WHERE poll_id=?", (pid,))}
            if inv != have and (inv or old is None):
                c.execute("DELETE FROM poll_invites WHERE poll_id=?", (pid,))
                c.executemany("INSERT INTO poll_invites VALUES(?,?)", [(pid, u) for u in inv])
                bump("inviti aggiornati")

        # ---------- Voti
        for r in _rows(wb, "Voti"):
            vid = _int(r.get("id"))
            old = c.execute(f"SELECT * FROM votes WHERE id=? AND group_id IN {_in(allowed)}", (vid,)).fetchone() if vid else None
            if vid and not old:
                fail("Voti", r, f"voto {vid} non trovato"); continue
            if r["delete"]:
                if old:
                    c.execute("DELETE FROM votes WHERE id=?", (vid,)); bump("voti eliminati")
                continue
            poll = c.execute(f"SELECT * FROM polls WHERE id=? AND group_id IN {_in(allowed)}", (_int(r.get("poll_id")),)).fetchone()
            if not poll and not (old and old["poll_id"] is None and r.get("poll_id") is None):
                fail("Voti", r, "Votazione ID non valido"); continue
            try:
                v = {k: _num(r.get(k), 0, 10) for k in ("location", "service", "food", "qp")}
                v["price_pp"] = _num(r.get("price_pp"), 0, 10000)
            except ValueError as e:
                fail("Voti", r, str(e)); continue
            uid, guest = _int(r.get("user_id")), r.get("guest_name")
            if uid is None and not guest:
                fail("Voti", r, "serve Utente ID oppure Nome ospite"); continue
            crit = [v[k] for k in ("location", "service", "food", "qp")]
            if None in crit:
                if old and all(v[k] is None for k in ("location", "service", "food")) and old["experience"] is not None:
                    v["experience"] = old["experience"]  # voto storico senza criteri: resta il voto unico
                else:
                    fail("Voti", r, "servono tutti e 4 i voti: Location, Servizio, Cibo, Qualità/prezzo"); continue
            else:
                v["experience"] = round(sum(crit) / 4, 2)
            gid, rid, pid = (poll["group_id"], poll["restaurant_id"], poll["id"]) if poll else (old["group_id"], old["restaurant_id"], None)
            vals = (gid, rid, pid, uid, None if uid else str(guest), v["experience"], v["location"], v["service"], v["food"],
                    v["qp"], v["price_pp"], r.get("review"))
            cols = ("group_id", "restaurant_id", "poll_id", "user_id", "guest_name", "experience", "location", "service", "food",
                    "qp", "price_pp", "review")
            if not old:
                c.execute(f"INSERT INTO votes({','.join(cols)},created) VALUES({','.join('?' * len(cols))},?)", (*vals, now()))
                bump("voti creati")
            elif tuple(old[k] for k in cols) != vals:
                c.execute(f"UPDATE votes SET {','.join(k + '=?' for k in cols)},updated=? WHERE id=?", (*vals, now(), vid))
                bump("voti modificati")
    except sqlite3.Error as e:
        errors.append(f"Database: {e}")
    if errors:
        c.rollback()
    else:
        c.commit()
    return stats, errors


if __name__ == "__main__":
    import os
    os.environ.setdefault("FOODCREW_NO_GEOCODER", "1")
    import app as fc
    cmd = sys.argv[1] if len(sys.argv) > 1 else "export"
    path = sys.argv[2] if len(sys.argv) > 2 else "FoodCrew.xlsx"
    conn = sqlite3.connect(fc.DB_PATH)
    if cmd == "export":
        with open(path, "wb") as f:
            f.write(export_xlsx(conn))
        print("Esportato in", os.path.abspath(path))
    elif cmd == "import":
        with open(path, "rb") as f:
            st, er = import_xlsx(conn, f.read())
        print("\n".join(er) if er else "Importato: " + (", ".join(f"{v} {k}" for k, v in st.items()) or "nessuna modifica"))
    else:
        print(__doc__)
