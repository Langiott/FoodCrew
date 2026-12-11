"""Trasforma i voti storici (senza votazione) in votazioni concluse: una per ristorante.
Uso: python storico_a_votazioni.py   (si può rilanciare: converte solo i voti non ancora collegati)"""
import os, sqlite3, secrets
from datetime import datetime, timezone

DB = os.environ.get("FOODCREW_DB", os.path.join(os.path.dirname(os.path.abspath(__file__)), "foodcrew.db"))


def convert(db_path=DB):
    c = sqlite3.connect(db_path)
    groups = c.execute("SELECT DISTINCT group_id, restaurant_id FROM votes WHERE poll_id IS NULL").fetchall()
    n = 0
    for gid, rid in groups:
        admin = c.execute("SELECT user_id FROM memberships WHERE group_id=? AND role='admin' LIMIT 1", (gid,)).fetchone()
        ts = c.execute("SELECT MIN(created) FROM votes WHERE poll_id IS NULL AND restaurant_id=?", (rid,)).fetchone()[0] \
            or datetime.now(timezone.utc).isoformat(timespec="seconds")
        pid = c.execute("INSERT INTO polls(group_id,restaurant_id,created_by,created,closes_at,token,closed) VALUES(?,?,?,?,?,?,0)",
                        (gid, rid, admin[0] if admin else None, ts, ts, secrets.token_urlsafe(8))).lastrowid
        for (uid,) in c.execute("SELECT user_id FROM memberships WHERE group_id=?", (gid,)).fetchall():  # tutti i membri invitati
            c.execute("INSERT OR IGNORE INTO poll_invites VALUES(?,?)", (pid, uid))
        c.execute("UPDATE votes SET poll_id=? WHERE poll_id IS NULL AND restaurant_id=?", (pid, rid))
        n += 1
    c.commit()
    c.close()
    return n


if __name__ == "__main__":
    print("Votazioni concluse create:", convert())
