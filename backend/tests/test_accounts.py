import os
import secrets
import unittest
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timezone
from pathlib import Path
from unittest.mock import MagicMock
from uuid import uuid4

import psycopg
from psycopg import sql
from psycopg.rows import dict_row
from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend.app.accounts import COOKIE, digest, make_router, matches, password_hash, token

BASE = "/api/v1"
HEADERS = {"X-UAS-Action": "1"}


class AccountUnitTests(unittest.TestCase):
    def test_password_and_digest(self):
        pwd = secrets.token_urlsafe(24)
        encoded = password_hash(pwd)
        self.assertTrue(encoded.startswith("$argon2id$"))
        self.assertTrue(matches(encoded, pwd))
        self.assertFalse(matches(encoded, "incorrect"))
        self.assertFalse(matches("invalid", pwd))
        self.assertNotEqual(password_hash(pwd), encoded)
        self.assertEqual(len(token()), 43)
        self.assertEqual(len(digest(token())), 64)
        with self.assertRaises(ValueError):
            password_hash("short")

    def test_no_cookie_or_csrf_before_db(self):
        connection = MagicMock()
        app = FastAPI()
        app.include_router(make_router(connection))
        with TestClient(app, base_url="https://localhost") as client:
            self.assertEqual(client.get(BASE + "/auth/me").status_code, 401)
            self.assertEqual(client.get(BASE + "/dashboard").status_code, 401)
            self.assertEqual(client.get(BASE + "/admin/attendance?date=2026-12-27").status_code, 401)
            self.assertEqual(client.get(BASE + "/me/attendance?date=2026-12-27").status_code, 401)
            self.assertEqual(client.delete(BASE + "/admin/attendance/1").status_code, 403)
            self.assertEqual(client.delete(BASE + "/admin/attendance/1", headers=HEADERS).status_code, 401)
            self.assertEqual(client.delete(BASE + "/admin/students/1").status_code, 403)
            self.assertEqual(client.delete(BASE + "/admin/students/1", headers=HEADERS).status_code, 401)
            self.assertEqual(client.post(BASE + "/auth/logout").status_code, 403)
            self.assertEqual(client.post(BASE + "/auth/login", json={}).status_code, 403)
        connection.assert_not_called()

    def test_invalid_login_and_role(self):
        db = MagicMock()
        db.return_value.__enter__.return_value.execute.return_value.fetchone.return_value = None
        app = FastAPI()
        app.include_router(make_router(db))
        with TestClient(app, base_url="https://localhost", headers=HEADERS) as client:
            request = {"role": "admin", "identifier": "missing", "password": secrets.token_urlsafe(24)}
            result = client.post(BASE + "/auth/login", json=request)
            self.assertEqual(result.status_code, 401)
            self.assertNotIn("set-cookie", result.headers)
            self.assertEqual(client.post(BASE + "/auth/login", json={**request, "role": "owner"}).status_code, 422)
            self.assertEqual(client.post(BASE + "/auth/activate", json={"token": token(), "password": "short"}).status_code, 422)

    def test_session_and_role_gate(self):
        connect = MagicMock()
        row = {"id": 1, "role": "student", "student_id": 2,
               "username": None, "name": "Contoh", "nim": "TEST-2"}
        connect.return_value.__enter__.return_value.execute.return_value.fetchone.return_value = row
        app = FastAPI()
        app.include_router(make_router(connect))
        with TestClient(app, base_url="https://localhost", headers=HEADERS, cookies={COOKIE: token()}) as client:
            response = client.get(BASE + "/auth/me")
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.json()["student_id"], 2)
            self.assertNotIn("id", response.json())
            self.assertEqual(client.post(BASE + "/admin/students/1/invitations").status_code, 403)
            self.assertEqual(client.delete(BASE + "/admin/attendance/1").status_code, 403)
            self.assertEqual(client.delete(BASE + "/admin/students/2").status_code, 403)
            connect.return_value.__enter__.return_value.execute.return_value.fetchone.return_value = None
            self.assertEqual(client.get(BASE + "/auth/me").status_code, 401)

    def test_history_query_uses_session_and_valid_date(self):
        db = MagicMock()
        execute = db.return_value.__enter__.return_value.execute
        row = {"id": 1, "role": "student", "student_id": 7,
               "username": None, "name": "Synthetic", "nim": "TEST-7"}
        execute.return_value.fetchone.return_value = row
        execute.return_value.fetchall.return_value = [{"recorded_at":datetime(2026,12,26,16,tzinfo=timezone.utc)}]
        app = FastAPI()
        app.include_router(make_router(db))
        with TestClient(app,base_url="https://localhost",cookies={COOKIE:token()}) as client:
            response = client.get(BASE+"/me/attendance",params={"date":"2026-12-27","student_id":999})
            self.assertEqual(response.status_code,200)
            self.assertEqual(response.headers["cache-control"],"no-store")
            self.assertEqual(execute.call_args.args[1],(7,date(2026,12,27),date(2026,12,27)))
            self.assertEqual(set(response.json()["items"][0]),{"recorded_at"})
            for invalid in ("2026-02-30","2026-1-01","1234567890","0000-01-01"):
                self.assertEqual(client.get(BASE+"/me/attendance",params={"date":invalid}).status_code,422)
            self.assertEqual(client.get(BASE+"/admin/attendance?date=2026-12-27").status_code,403)
            execute.return_value.fetchone.return_value = {**row,"role":"admin","student_id":None}
            self.assertEqual(client.get(BASE+"/me/attendance?date=2026-12-27").status_code,403)
            execute.return_value.fetchall.return_value = [{"attendance_id":str(i+1),"recorded_at":datetime(2026,12,26,16,tzinfo=timezone.utc),"nim":"TEST-7","name":"Synthetic"} for i in range(26)]
            response = client.get(BASE+"/admin/attendance?date=2026-12-27&offset=25")
            self.assertEqual(response.status_code,200)
            self.assertEqual(execute.call_args.args[1],(date(2026,12,27),date(2026,12,27),25))
            self.assertEqual(len(response.json()["items"]),25)
            self.assertTrue(response.json()["has_more"])
            self.assertEqual(response.json()["items"][0]["attendance_id"], "1")

    def test_delete_attendance_admin_only_and_missing_row(self):
        db = MagicMock()
        execute = db.return_value.__enter__.return_value.execute
        admin = {"id": 1, "role": "admin", "student_id": None, "username": "operator", "name": None, "nim": None}
        app = FastAPI()
        app.include_router(make_router(db))
        with TestClient(app, base_url="https://localhost", headers=HEADERS, cookies={COOKIE:token()}) as client:
            execute.return_value.fetchone.side_effect = [admin, {"id": 7}, admin, None]
            path = BASE + "/admin/attendance/7"
            response = client.delete(path)
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.json(), {"ok": True})
            self.assertEqual(execute.call_args.args, ("DELETE FROM attendance WHERE id=%s RETURNING id", (7,)))
            self.assertEqual(client.delete(path).status_code, 404)

    def test_delete_student_is_scoped_and_missing_student_is_not_mutated(self):
        db = MagicMock()
        execute = db.return_value.__enter__.return_value.execute
        admin = {"id": 1, "role": "admin", "student_id": None, "username": "operator", "name": None, "nim": None}
        app = FastAPI()
        app.include_router(make_router(db))
        with TestClient(app, base_url="https://localhost", headers=HEADERS, cookies={COOKIE:token()}) as client:
            execute.return_value.fetchone.side_effect = [admin, {"id": 7, "nim": "TEST-7"}]
            path = BASE + "/admin/students/7"
            response = client.delete(path)
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.json(), {"ok": True})
            self.assertEqual(response.headers["cache-control"], "no-store")
            mutations = [call.args for call in execute.call_args_list if call.args[0].startswith("DELETE")]
            self.assertEqual(mutations, [
                ("DELETE FROM attendance WHERE student_id=%s", (7,)),
                ("DELETE FROM accounts WHERE student_id=%s AND role='student'", (7,)),
                ("DELETE FROM students WHERE id=%s", (7,)),
            ])
            execute.reset_mock()
            execute.return_value.fetchone.side_effect = [admin, None]
            self.assertEqual(client.delete(path).status_code, 404)
            self.assertFalse(any(call.args[0].startswith("DELETE") for call in execute.call_args_list))
            execute.return_value.fetchone.side_effect = [admin]
            self.assertEqual(client.delete(BASE + "/admin/students/0").status_code, 422)

    def test_hash_rate_is_bounded(self):
        db = MagicMock()
        db.return_value.__enter__.return_value.execute.return_value.fetchone.return_value = None
        app = FastAPI()
        app.include_router(make_router(db))
        body = {"role": "admin", "identifier": "missing", "password": secrets.token_urlsafe(24)}
        with TestClient(app, base_url="https://localhost", headers=HEADERS) as client:
            for _ in range(20):
                self.assertEqual(client.post(BASE + "/auth/login", json=body).status_code, 401)
            self.assertEqual(client.post(BASE + "/auth/login", json=body).status_code, 429)


@unittest.skipUnless(os.getenv("REGISTRATION_TEST_DSN"), "PostgreSQL uji terisolasi belum dikonfigurasi")
class AccountPostgresTests(unittest.TestCase):
    def setUp(self):
        dsn = os.environ["REGISTRATION_TEST_DSN"]
        schema = "test_" + uuid4().hex
        db = psycopg.connect(dsn, autocommit=True)
        self.addCleanup(db.close)
        db.execute(sql.SQL("CREATE SCHEMA {}").format(sql.Identifier(schema)))
        self.addCleanup(db.execute, sql.SQL("DROP SCHEMA {} CASCADE").format(sql.Identifier(schema)))
        db.execute(sql.SQL("SET search_path TO {}").format(sql.Identifier(schema)))
        for name in ("001_init.sql", "002_registration_demo.sql", "003_attendance_demo.sql"):
            db.execute((Path(__file__).parents[1] / "sql" / name).read_text(encoding="utf-8"))
        self.student = db.execute("INSERT INTO students(nim,name) VALUES ('TEST-1','Contoh') RETURNING id").fetchone()[0]
        migration = (Path(__file__).parents[1] / "sql" / "004_accounts.sql").read_text(encoding="utf-8-sig")
        db.execute(migration)
        db.execute(migration)
        self.db = db
        self.password = secrets.token_urlsafe(24)
        db.execute("INSERT INTO accounts(role,username,status,password_hash) VALUES ('admin','test-admin','active',%s)",
                   (password_hash(self.password),))
        app = FastAPI()
        app.include_router(make_router(lambda: psycopg.connect(dsn, options="-csearch_path=" + schema, row_factory=dict_row)))
        self.app = app
        self.admin = self.client()
        self.assertEqual(self.sign_in(self.admin, "admin", "test-admin", self.password).status_code, 200)

    def client(self):
        client = TestClient(self.app, base_url="https://localhost", headers=HEADERS)
        self.addCleanup(client.close)
        return client

    def sign_in(self, client, role, identifier, password):
        return client.post(BASE + "/auth/login", json={"role": role, "identifier": identifier, "password": password})

    def invitation(self, purpose="invitations"):
        response = self.admin.post(f"{BASE}/admin/students/{self.student}/{purpose}")
        self.assertEqual(response.status_code, 200)
        return response.json()["link"].split("#")[1]

    def test_activation_reset_logout_disabled(self):
        owner = self.client()
        old, new = self.invitation(), self.invitation()
        body = {"token": old, "password": self.password}
        self.assertEqual(owner.post(BASE + "/auth/activate", json=body).status_code, 400)
        body["token"] = new
        self.assertEqual(owner.post(BASE + "/auth/activate", json=body).status_code, 200)
        self.assertEqual(owner.post(BASE + "/auth/activate", json=body).status_code, 400)
        response = self.sign_in(owner, "student", "TEST-1", self.password)
        self.assertEqual(response.status_code, 200)
        self.assertIn("HttpOnly", response.headers["set-cookie"])
        self.assertIn("Secure", response.headers["set-cookie"])
        self.assertEqual(owner.get(BASE + "/auth/me").json()["student_id"], self.student)
        self.assertEqual(owner.post(f"{BASE}/admin/students/{self.student}/reset").status_code, 403)
        reset = self.invitation("reset")
        new_password = secrets.token_urlsafe(24)
        self.assertEqual(owner.post(BASE + "/auth/reset", json={"token": reset, "password": new_password}).status_code, 200)
        self.assertEqual(owner.get(BASE + "/auth/me").status_code, 401)
        self.assertEqual(self.sign_in(owner, "student", "TEST-1", self.password).status_code, 401)
        self.assertEqual(self.sign_in(owner, "student", "TEST-1", new_password).status_code, 200)
        old_cookie = owner.cookies.get(COOKIE)
        self.assertEqual(owner.post(BASE + "/auth/logout").status_code, 200)
        owner.cookies.set(COOKIE, old_cookie)
        self.assertEqual(owner.get(BASE + "/auth/me").status_code, 401)
        owner.cookies.clear()
        self.assertEqual(self.sign_in(owner, "student", "TEST-1", new_password).status_code, 200)
        self.db.execute("UPDATE account_sessions SET expires_at=now() WHERE account_id=(SELECT id FROM accounts WHERE student_id=%s)", (self.student,))
        self.assertEqual(owner.get(BASE + "/auth/me").status_code, 401)
        self.assertEqual(self.sign_in(owner, "student", "TEST-1", new_password).status_code, 200)
        self.db.execute("UPDATE accounts SET status='disabled' WHERE student_id=%s", (self.student,))
        self.assertEqual(owner.get(BASE + "/auth/me").status_code, 401)
        self.assertEqual(self.db.execute("SELECT count(*) FROM attendance").fetchone()[0], 0)

    def test_concurrent_activation(self):
        raw = self.invitation()
        def redeem(_):
            with TestClient(self.app, base_url="https://localhost", headers=HEADERS) as client:
                return client.post(BASE + "/auth/activate", json={"token": raw, "password": self.password}).status_code
        with ThreadPoolExecutor(max_workers=2) as executor:
            self.assertEqual(sorted(executor.map(redeem, range(2))), [200, 400])

    def test_dashboard_scope_and_wita(self):
        other = self.db.execute("INSERT INTO students(nim,name) VALUES ('TEST-2','Lain') RETURNING id").fetchone()[0]
        self.db.execute("INSERT INTO attendance(student_id,confidence) VALUES (%s,0.9)", (other,))
        self.db.execute("""INSERT INTO attendance(student_id,recorded_at,confidence)
                        VALUES (%s,now()-interval '1 day',0.9)""", (self.student,))
        owner = self.client()
        self.assertEqual(owner.post(BASE + "/auth/activate", json={"token": self.invitation(), "password": self.password}).status_code, 200)
        self.assertEqual(self.sign_in(owner, "student", "TEST-1", self.password).status_code, 200)
        admin = self.admin.get(BASE + "/dashboard").json()
        self.assertEqual((admin["students"], admin["active"], admin["pending"], admin["present"]), (2, 1, 0, 1))
        personal = owner.get(BASE + "/dashboard").json()
        self.assertEqual(personal["account"]["student_id"], self.student)
        self.assertEqual(personal["date"], admin["date"])
        self.assertIsNone(personal["recorded_at"])
        self.assertNotIn("present", personal)
        self.db.execute("INSERT INTO attendance(student_id,confidence) VALUES (%s,0.9)", (self.student,))
        self.assertIsNotNone(owner.get(BASE + "/dashboard").json()["recorded_at"])

    def test_student_management_access_search_and_correction(self):
        path = BASE + "/admin/students"
        self.assertEqual(self.client().get(path).status_code, 401)
        created = self.admin.post(path, json={"nim":" TEST-NEW ","name":" Contoh Baru "})
        self.assertEqual(created.status_code, 201)
        row = created.json()
        self.assertEqual(row["nim"], "TEST-NEW")
        self.assertEqual(self.admin.post(path,json={"nim":"TEST-NEW","name":"Duplikat"}).status_code,409)
        self.assertEqual(self.admin.post(path,json={"nim":" ","name":"Contoh"}).status_code,422)
        self.assertEqual(self.admin.get(path,params={"q":"contoh baru"}).json()["items"],[row])
        self.assertEqual(self.admin.get(path,params={"q":"%"}).json()["items"],[])
        self.assertEqual(self.admin.patch(f"{path}/{row['student_id']}",json={"nim":"TEST-1","name":"Konflik"}).status_code,409)
        self.assertEqual(self.admin.patch(f"{path}/{row['student_id']}",json={"nim":"TEST-NEW","name":"Nama Dikoreksi"}).status_code,200)
        self.assertEqual(self.admin.get(path,params={"q":"dikoreksi"}).json()["items"][0]["student_id"],row["student_id"])
        self.db.execute("INSERT INTO students(nim,name) SELECT 'PAGE-'||i,'Contoh' FROM generate_series(1,26) i")
        first=self.admin.get(path).json()
        second=self.admin.get(path,params={"offset":25}).json()
        self.assertEqual(len(first["items"]),25)
        self.assertTrue(first["has_more"])
        self.assertFalse(second["has_more"])
        self.assertFalse({x["student_id"] for x in first["items"]}&{x["student_id"] for x in second["items"]})

    def test_disable_reactivate_and_identity_change(self):
        path=f"{BASE}/admin/students/{self.student}"
        owner=self.client()
        self.assertEqual(owner.post(BASE+"/auth/activate",json={"token":self.invitation(),"password":self.password}).status_code,200)
        self.assertEqual(self.sign_in(owner,"student","TEST-1",self.password).status_code,200)
        self.assertEqual(owner.get(BASE+"/admin/students").status_code,403)
        self.assertEqual(owner.post(path+"/disable").status_code,403)
        self.db.execute("INSERT INTO attendance(student_id,confidence) VALUES (%s,0.9)",(self.student,))
        reset=self.invitation("reset")
        self.assertEqual(self.admin.post(path+"/disable",json={}).status_code,200)
        self.assertEqual(owner.get(BASE+"/auth/me").status_code,401)
        self.assertEqual(owner.post(BASE+"/auth/reset",json={"token":reset,"password":self.password}).status_code,400)
        self.assertEqual(self.sign_in(owner,"student","TEST-1",self.password).status_code,401)
        self.assertEqual(owner.post(BASE+"/auth/activate",json={"token":self.invitation(),"password":self.password}).status_code,200)
        self.assertEqual(self.sign_in(owner,"student","TEST-1",self.password).status_code,200)
        self.assertEqual(self.admin.patch(path,json={"nim":"TEST-CORRECTED","name":"Contoh"}).status_code,200)
        self.assertEqual(owner.get(BASE+"/auth/me").status_code,401)
        self.assertEqual(self.sign_in(owner,"student","TEST-CORRECTED",self.password).status_code,401)
        self.assertEqual(self.db.execute("SELECT count(*) FROM attendance WHERE student_id=%s",(self.student,)).fetchone()[0],1)

    def test_attendance_history_scope_and_midnight(self):
        other = self.db.execute("INSERT INTO students(nim,name) VALUES ('TEST-2','Other') RETURNING id").fetchone()[0]
        self.db.execute("""INSERT INTO attendance(student_id,recorded_at,confidence) VALUES
            (%s,'2026-12-26 15:59:59+00',0.9), (%s,'2026-12-26 16:00:00+00',0.9),
            (%s,'2026-12-27 15:59:59+00',0.9), (%s,'2026-12-27 16:00:00+00',0.9)""",
            (self.student,self.student,other,other))
        owner = self.client()
        self.assertEqual(owner.post(BASE+"/auth/activate",json={"token":self.invitation(),"password":self.password}).status_code,200)
        self.assertEqual(self.sign_in(owner,"student","TEST-1",self.password).status_code,200)
        other_owner = self.client()
        invite = self.admin.post(f"{BASE}/admin/students/{other}/invitations").json()["link"].split("#")[1]
        self.assertEqual(other_owner.post(BASE+"/auth/activate",json={"token":invite,"password":self.password}).status_code,200)
        self.assertEqual(self.sign_in(other_owner,"student","TEST-2",self.password).status_code,200)
        admin_path, me_path = BASE+"/admin/attendance", BASE+"/me/attendance"
        params = {"date":"2026-12-27"}
        self.assertEqual(owner.get(admin_path,params=params).status_code,403)
        self.assertEqual(self.admin.get(me_path,params=params).status_code,403)
        response = self.admin.get(admin_path,params=params)
        self.assertEqual(response.status_code,200)
        self.assertEqual(response.headers["cache-control"],"no-store")
        self.assertEqual([r["nim"] for r in response.json()["items"]],["TEST-2","TEST-1"])
        mine = owner.get(me_path,params={**params,"student_id":other,"role":"admin"})
        self.assertEqual(mine.status_code,200)
        self.assertEqual(mine.headers["cache-control"],"no-store")
        self.assertEqual(mine.json(),{"date":"2026-12-27","items":[{"recorded_at":response.json()["items"][1]["recorded_at"]}]})
        self.assertEqual(other_owner.get(me_path,params=params).json()["items"],[{"recorded_at":response.json()["items"][0]["recorded_at"]}])
        self.assertEqual(len(owner.get(me_path,params={"date":"2026-12-26"}).json()["items"]),1)
        self.assertEqual(owner.get(me_path,params={"date":"2026-12-28"}).json()["items"],[])
        self.assertEqual(self.admin.get(admin_path,params={"date":"2026-12-28"}).json()["items"][0]["nim"],"TEST-2")
        self.assertEqual(self.admin.get(admin_path,params={"date":"2026-12-29"}).json(),{"date":"2026-12-29","items":[],"has_more":False})
        for invalid in ("2026-02-30","2026-1-01","1234567890", "0000-01-01"):
            self.assertEqual(owner.get(me_path,params={"date":invalid}).status_code,422)
        self.assertEqual(self.admin.get(admin_path,params={**params,"offset":-1}).status_code,422)
        self.admin.post(f"{BASE}/admin/students/{self.student}/disable")
        self.assertEqual(owner.get(me_path,params=params).status_code,401)
        self.assertEqual(len(self.admin.get(admin_path,params=params).json()["items"]),2)

    def test_admin_attendance_pagination(self):
        self.db.execute("INSERT INTO students(nim,name) SELECT 'HISTORY-'||i,'Synthetic' FROM generate_series(1,26) i")
        self.db.execute("""INSERT INTO attendance(student_id,recorded_at,confidence)
            SELECT id,'2026-12-27 00:00:00+00',0.9 FROM students WHERE nim LIKE 'HISTORY-%'""")
        path = BASE+"/admin/attendance"
        first = self.admin.get(path,params={"date":"2026-12-27"}).json()
        second = self.admin.get(path,params={"date":"2026-12-27","offset":25}).json()
        self.assertEqual((len(first["items"]),first["has_more"]),(25,True))
        self.assertEqual((len(second["items"]),second["has_more"]),(1,False))
        self.assertFalse({r["nim"] for r in first["items"]}&{r["nim"] for r in second["items"]})

    def test_delete_one_attendance_preserves_student_and_other_days(self):
        other = self.db.execute("INSERT INTO students(nim,name) VALUES ('TEST-2','Other') RETURNING id").fetchone()[0]
        self.db.execute("""INSERT INTO attendance(student_id,recorded_at,confidence) VALUES
            (%s,'2026-12-27 00:00:00+00',0.9), (%s,'2026-12-28 00:00:00+00',0.9),
            (%s,'2026-12-27 00:00:00+00',0.9)""", (self.student,self.student,other))
        owner = self.client()
        self.assertEqual(owner.post(BASE+"/auth/activate",json={"token":self.invitation(),"password":self.password}).status_code,200)
        self.assertEqual(self.sign_in(owner,"student","TEST-1",self.password).status_code,200)
        params = {"date":"2026-12-27"}
        history = self.admin.get(BASE+"/admin/attendance",params=params).json()["items"]
        target = next(row for row in history if row["nim"] == "TEST-1")
        path = BASE + "/admin/attendance/" + target["attendance_id"]
        self.assertEqual(owner.delete(path).status_code,403)
        self.assertEqual(self.client().delete(path).status_code,401)
        self.assertEqual(self.admin.delete(path).status_code,200)
        self.assertEqual(self.admin.delete(path).status_code,404)
        self.assertEqual(owner.get(BASE+"/me/attendance",params=params).json()["items"],[])
        self.assertEqual(len(owner.get(BASE+"/me/attendance",params={"date":"2026-12-28"}).json()["items"]),1)
        self.assertEqual([r["nim"] for r in self.admin.get(BASE+"/admin/attendance",params=params).json()["items"]],["TEST-2"])
        self.assertEqual(self.db.execute("SELECT count(*) FROM students").fetchone()[0],2)
        self.db.execute("INSERT INTO attendance(student_id,recorded_at,confidence) VALUES (%s,'2026-12-27 00:00:00+00',0.9)", (self.student,))
        self.assertEqual(self.db.execute("SELECT count(*) FROM attendance").fetchone()[0],3)

    def test_delete_student_removes_related_data_only_and_allows_new_registration(self):
        self.db.execute((Path(__file__).parents[1] / "sql" / "006_face_profiles.sql").read_text(encoding="utf-8"))
        other = self.db.execute("INSERT INTO students(nim,name) VALUES ('TEST-2','Other') RETURNING id").fetchone()[0]
        owner = self.client()
        self.assertEqual(owner.post(BASE + "/auth/activate", json={"token": self.invitation(), "password": self.password}).status_code, 200)
        self.assertEqual(self.sign_in(owner, "student", "TEST-1", self.password).status_code, 200)
        reset = self.invitation("reset")
        account = self.db.execute("SELECT id FROM accounts WHERE student_id=%s", (self.student,)).fetchone()[0]
        self.db.execute("INSERT INTO attendance(student_id,confidence) VALUES (%s,0.9),(%s,0.9)", (self.student, other))
        for student_id in (self.student, other):
            self.db.execute("INSERT INTO face_profiles(student_id,embedding,sample_count,pipeline_version,consent_at) VALUES (%s,%s,1,'synthetic',now())", (student_id, bytes(12288)))
        path = f"{BASE}/admin/students/{self.student}"
        self.assertEqual(owner.delete(path).status_code, 403)
        self.assertEqual(self.client().delete(path).status_code, 401)
        response = self.admin.delete(path)
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(self.admin.delete(path).status_code, 404)
        self.assertEqual(owner.get(BASE + "/auth/me").status_code, 401)
        self.assertEqual(owner.post(BASE + "/auth/reset", json={"token": reset, "password": self.password}).status_code, 400)
        self.assertEqual(self.db.execute("SELECT id FROM students").fetchall(), [(other,)])
        self.assertEqual(self.db.execute("SELECT student_id FROM attendance").fetchall(), [(other,)])
        self.assertEqual(self.db.execute("SELECT student_id FROM face_profiles").fetchall(), [(other,)])
        self.assertEqual(self.db.execute("SELECT role FROM accounts").fetchall(), [("admin",)])
        self.assertEqual(self.db.execute("SELECT count(*) FROM account_sessions WHERE account_id=%s", (account,)).fetchone()[0], 0)
        self.assertEqual(self.db.execute("SELECT count(*) FROM account_tokens WHERE account_id=%s", (account,)).fetchone()[0], 0)
        self.assertEqual(self.admin.get(BASE + "/auth/me").status_code, 200)
        created = self.admin.post(BASE + "/admin/students", json={"nim": "TEST-1", "name": "Contoh baru"})
        self.assertEqual(created.status_code, 201)
        self.assertNotEqual(created.json()["student_id"], self.student)

    def test_delete_student_with_demo_reference_rolls_back(self):
        self.db.execute("INSERT INTO demo_students VALUES (%s,'TEST-DEMO')", (self.student,))
        self.db.execute("INSERT INTO attendance(student_id,confidence) VALUES (%s,0.9)", (self.student,))
        self.invitation()
        path = f"{BASE}/admin/students/{self.student}"
        self.assertEqual(self.admin.delete(path).status_code, 409)
        self.assertEqual(self.db.execute("SELECT count(*) FROM students").fetchone()[0], 1)
        self.assertEqual(self.db.execute("SELECT count(*) FROM attendance").fetchone()[0], 1)
        self.assertEqual(self.db.execute("SELECT count(*) FROM accounts WHERE student_id=%s", (self.student,)).fetchone()[0], 1)
        self.assertEqual(self.db.execute("SELECT count(*) FROM account_tokens").fetchone()[0], 1)

    def test_delete_unregistered_student_without_recognition_schema(self):
        self.assertEqual(self.admin.delete(f"{BASE}/admin/students/{self.student}").status_code, 200)
        self.assertEqual(self.db.execute("SELECT count(*) FROM students").fetchone()[0], 0)
