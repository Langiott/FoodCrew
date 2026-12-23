import os
import tempfile
import unittest
from unittest.mock import patch


class FoodCrewTest(unittest.TestCase):
    def test_flow(self):
        with tempfile.NamedTemporaryFile(dir=".", suffix=".db", delete_on_close=False) as tmp, patch.dict(os.environ, {
            "FOODCREW_NO_GEOCODER": "1", "FOODCREW_DB": tmp.name
        }):
            import app
            with patch.object(app, "DB_PATH", os.environ["FOODCREW_DB"]):
                app.init_db()
                self.exercise(app)

    def exercise(self, app):
        with app.app.app_context():
            app.db().executescript("""
                INSERT INTO users(id,name,pw_hash) VALUES(1,'Anna','x'),(2,'Bruno','x'),(3,'Carlo','x');
                INSERT INTO groups(id,name,pw_hash) VALUES(1,'A','x'),(2,'B','x'),(3,'C','x');
                INSERT INTO memberships VALUES(1,1,'admin'),(1,2,'member'),(2,2,'member'),(3,3,'member');
            """)
        client = app.app.test_client()
        def login(uid):
            with client.session_transaction() as session:
                session["uid"] = uid
        with app.app.app_context():
            app.db().execute("UPDATE users SET pw_hash=? WHERE id=1", (app.generate_password_hash("ordinary"),))
            app.db().execute("INSERT INTO users(id,name,pw_hash) VALUES(4,'Anna.dev',?)", (app.generate_password_hash("developer"),))
            app.db().execute("INSERT INTO super_admins VALUES(4,'Anna')")
            app.db().commit()
            with self.assertRaises(app.sqlite3.IntegrityError):
                app.db().execute("DELETE FROM users WHERE id=4")
        self.assertEqual(client.post("/api/login/suggestions", json=dict(prefix="An")).json["names"], [])
        self.assertEqual(client.post("/api/login/suggestions", json=dict(prefix="ann")).json["names"], ["Anna", "Anna SuperAdmin"])
        self.assertEqual(client.post("/api/login", json=dict(name="Anna SuperAdmin",password="ordinary")).status_code, 401)
        self.assertEqual(client.post("/api/register", json=dict(name="Anna SuperAdmin",password="another")).status_code, 400)
        self.assertEqual(client.post("/api/login", json=dict(name="Anna SuperAdmin",password="developer")).json["user"]["id"], 4)
        self.assertEqual(client.post("/api/login", json=dict(name="Anna", password="wrong")).status_code, 401)
        for name, password, uid in [("Anna.dev","developer",4), ("anna","developer",4), ("Anna","ordinary",1)]:
            user = client.post("/api/login", json=dict(name=name,password=password)).json["user"]
            self.assertEqual(user["id"], uid)
            self.assertEqual(bool(user["super_admin"]), uid == 4)
        self.assertEqual(client.patch("/api/g/1/members/1", json={"group_id":None}).status_code, 409)
        self.assertEqual(client.patch("/api/g/1/members/2", json={"group_id":None}).status_code, 404)
        self.assertEqual(client.patch("/api/g/2/members/2", json={"group_id":None}).status_code, 403)
        login(4)
        self.assertEqual(client.patch("/api/g/2/members/2", json={"group_id":None}).status_code, 200)
        opts = client.get("/api/g/1/invite-options").json
        self.assertIn(2, [u["id"] for u in opts["ungrouped"]])
        self.assertEqual(client.post("/api/g/2/members", json={"name":"Bruno"}).status_code, 200)
        self.assertNotIn(2, [u["id"] for u in client.get("/api/g/1/invite-options").json["ungrouped"]])
        login(1)
        self.assertFalse(client.get("/api/me").json["user"]["super_admin"])
        self.assertEqual(client.patch("/api/g/1/members/4", json={"password":"test"}).status_code, 404)
        self.assertEqual(client.post("/api/g/1/members", json={"name":"Anna.dev"}).status_code, 403)
        self.assertEqual(client.delete("/api/g/1/members/4").status_code, 403)
        login(4)
        self.assertEqual(len(client.get("/api/me").json["groups"]), 3)
        self.assertEqual(client.get("/api/me").json["user"]["name"], "Anna SuperAdmin")
        self.assertEqual(client.get("/api/me").json["user"]["global_members"][0]["name"], "Anna SuperAdmin")
        for gid in (1, 2, 3):
            state = client.get(f"/api/g/{gid}").json
            self.assertEqual(state["role"], "admin")
            self.assertNotIn(4, [m["id"] for m in state["members"]])
        self.assertEqual(client.patch("/api/g/3", json={"description":"Test"}).status_code, 200)
        self.assertEqual(client.post("/api/groups/join", json={}).status_code, 403)
        gid = client.post("/api/groups", json=dict(name="New",password="test")).json["id"]
        self.assertEqual(client.get(f"/api/g/{gid}").json["members"], [])
        login(1)
        with patch.object(app, "http_get", side_effect=[
            ("https://www.google.it/maps/place/Da+Luigi/@41,12/data=!3d41.9!4d12.5", ""),
            ("", '{"address":{"city":"Roma"}}'),
            ("", '{"address":{"town":"Roma"}}')
        ]), patch.object(app, "nominatim", return_value=(41.9, 12.5, "Roma")):
            for url in ["Da Luigi https://maps.app.goo.gl/example", "https://maps.google.com/?q=Da+Luigi%2C+Roma"]:
                info = client.post("/api/resolve", json={"url": url}).get_json()
                self.assertEqual((info["name"], info["city"], info["lat"]), ("Da Luigi", "Roma", 41.9))
        page = '[null,null,42.99,13.86],"0x1:0x2","Borgo \\"Antico\\""'
        with patch.object(app, "http_get", side_effect=OSError("403")), patch.object(app, "google_search", return_value=page) as search:
            blocked = dict(url="https://maps.app.goo.gl/example")
            plain = client.post("/api/resolve", json=blocked)
            self.assertEqual((plain.status_code, plain.json["lat"], plain.json["url"]), (200, None, blocked["url"]))
            found = client.post("/api/resolve", json=dict(blocked, name="Borgo Antico Grottammare")).json
            self.assertEqual((found["name"], found["lat"], found["by_name"]), ('Borgo "Antico"', 42.99, True))
            search.assert_called_once_with("Borgo Antico Grottammare", None)
            search.side_effect = lambda q, near: page + "," + page.replace("42.99", "43.40") if near else ""
            choices = client.post("/api/resolve", json=dict(blocked, name="Borgo Antico", near=[43.3, 13.7])).json["choices"]
            self.assertEqual([p["lat"] for p in choices], [42.99, 43.40])
            with patch.object(app, "nominatim", return_value=(42.2, 14.0, "Borgo Antico, Abbateggio, Italia")):
                self.assertIsNone(client.post("/api/resolve", json=dict(blocked, name="Borgo Antico")).json["lat"])
                self.assertEqual(client.post("/api/resolve", json=dict(blocked, name="Borgo Antico Abbateggio")).json["lat"], 42.2)
        base = "/api/g/1"
        rest = base + "/restaurants"
        polls = base + "/polls"
        client.post(rest, json=dict(info, tags=["pizza", "sushi"]))
        client.post(rest, json=dict(info, name="Secondo", tags=["pizza","sushi"]))
        self.assertEqual(client.get(base).json["polls"], [])
        self.assertEqual(client.patch(rest + "/1", json={"tags":["Pizza","Vegano","pizza"]}).status_code, 200)
        for ids in [[], [3], [2,3]]:
            self.assertEqual(client.post(polls, json=dict(restaurant_id=1,user_ids=ids)).status_code, 400)
        client.post(polls, json=dict(restaurant_id=2,user_ids=[1]))
        with patch.object(app, "push_to") as push:
            pid = client.post(polls, json=dict(restaurant_id=1,user_ids=[2,2])).json["id"]
            self.assertEqual(set(push.call_args.args[0]), {2})
        vote = f"{polls}/{pid}/vote"
        self.assertEqual(client.post(vote, json=dict(location=7,service=7,food=7,qp=7)).status_code, 403)
        token = next(p["token"] for p in client.get(base).json["polls"] if p["id"] == pid)
        guest = app.app.test_client()
        guest_url = "/api/guest/" + token
        self.assertEqual(guest.get(guest_url).json["restaurant"]["tags"], "pizza,vegano")
        self.assertTrue(guest.post(guest_url, json=dict(guest_name="Leo", location=8,service=8,food=8,qp=8)).json["ok"])
        login(2)
        state = client.get(base).json
        self.assertEqual([p["id"] for p in state["polls"]], [pid])
        self.assertEqual([r["id"] for r in state["restaurants"]], [1])
        self.assertTrue(client.post(vote, json=dict(location=9,service=9,food=9,qp=9)).json["closed"])
        self.assertFalse(guest.get(guest_url).json["poll"]["open"])
        url = base + "/cuisines"
        self.assertEqual(client.post(url, json=dict(tag="Vegetariano")).status_code, 403)
        self.assertEqual(client.delete(url, json=dict(tag="pizza",count=2)).status_code, 403)
        login(1)
        self.assertEqual(client.delete(url, json=dict(tag="pizza",count=1)).status_code, 409)
        self.assertEqual(client.post(url, json=dict(tag=" Vegetariano ")).json["tag"], "vegetariano")
        self.assertIn("vegetariano", client.get(base).json["cuisine_catalog"])
        self.assertNotIn("vegetariano", client.get("/api/g/2").json["cuisine_catalog"])
        self.assertTrue(client.delete(url, json=dict(tag="vegetariano",count=0)).json["ok"])
        self.assertNotIn("vegetariano", client.get(base).json["cuisine_catalog"])
        self.assertTrue(client.delete(url, json=dict(tag="pizza",count=2)).json["ok"])
        state = client.get(base).json
        self.assertIn("pizza", state["hidden_cuisines"])
        self.assertNotIn("pizza", client.get("/api/g/2").json["hidden_cuisines"])
        self.assertEqual([r["tags"] for r in state["restaurants"]], ["vegano","sushi"])
        self.assertEqual(len(state["votes"]), 2)
        self.assertTrue(client.delete(url, json=dict(tag="vegano",count=1)).json["ok"])
        self.assertEqual(client.get(base).json["restaurants"][0]["tags"], "")
        client.patch(rest + "/1", json={"tags":["pizza"]})
        self.assertNotIn("pizza", client.get(base).json["hidden_cuisines"])
        with app.app.app_context():
            app.db().execute("INSERT INTO users(id,name,pw_hash) VALUES(5,'Eva','x')")
            app.db().commit()
        options = client.get(base + "/invite-options").json
        self.assertEqual(options["ungrouped"], [{"id":4, "name":"Anna SuperAdmin"}, {"id":5, "name":"Eva"}])
        self.assertEqual({group["id"] for group in options["groups"]}, {1, 2})
        with patch.object(app, "push_to") as push:
            mixed = client.post(polls, json=dict(restaurant_id=1,user_ids=[1,5])).json["id"]
            self.assertEqual(set(push.call_args.args[0]), {5})
        login(5)
        profile = client.get("/api/me").json
        self.assertEqual(profile["groups"], [])
        self.assertEqual(profile["user"]["invitations"], [dict(id=1,name="A",total=1)])
        self.assertEqual(client.get(base + "/invite-options").status_code, 403)
        self.assertEqual([p["id"] for p in client.get(base).json["polls"]], [mixed])
        path = f"{polls}/{mixed}/vote"
        self.assertFalse(client.post(path, json=dict(location=8,service=8,food=8,qp=8)).json["closed"])
        login(1)
        self.assertTrue(client.post(path, json=dict(location=7,service=7,food=7,qp=7)).json["closed"])
        login(5)
        self.assertEqual(client.get("/api/me").json["user"]["invitations"], [])
        login(1)
        endpoint = "https://example.invalid/push"
        client.post("/api/push/subscribe", json=dict(endpoint=endpoint, keys=dict(p256dh="x",auth="y")))
        with patch("pywebpush.webpush") as send, patch("py_vapid.Vapid01.from_pem"), patch.object(
                app, "vapid_keys", return_value={"private_pem":"test"}):
            self.assertTrue(client.post("/api/push/test", json=dict(endpoint=endpoint)).json["ok"])
            send.assert_called_once()
