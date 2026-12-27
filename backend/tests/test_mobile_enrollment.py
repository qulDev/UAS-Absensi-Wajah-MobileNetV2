import os
import secrets
import unittest
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from pathlib import Path
from unittest.mock import MagicMock, patch
from uuid import uuid4

import psycopg
from psycopg import sql
from psycopg.rows import dict_row
from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient

from backend.app.accounts import COOKIE, digest, make_router, password_hash, token
from backend.app.mobile_enrollment import Consent, Decision, Enrollment, Sample, Verify, enabled, now

BASE = "/api/v1"
ME = BASE + "/me/face-enrollment"
ADMIN = BASE + "/admin/face-enrollments"
HEADERS = {"X-UAS-Action": "1"}


class MobileEnrollmentTests(unittest.TestCase):
    def setUp(self):
        self.raw = token()
        self.row = Enrollment(1, uuid4(), "diundang", now() + timedelta(days=1), digest(self.raw))

    def consent(self, accepted=True):
        self.row.redeem(digest(self.raw))
        self.row.consent(Consent(enrollment_id=self.row.id, accepted=accepted, version="mobile-demo-v1"))

    def sample(self, result="ok", request_id=None):
        data = Sample(enrollment_id=self.row.id, request_id=request_id or uuid4(), result=result)
        self.row.sample(data)
        return data

    def fill(self):
        self.consent()
        for _ in range(20):
            self.sample()

    def test_gate_and_no_unauthorized_db_access(self):
        with patch.dict(os.environ, APP_ENV="local", ACCOUNTS_ENABLED="1", MOBILE_ENROLLMENT_DEMO="1"):
            self.assertTrue(enabled())
            with patch.dict(os.environ, APP_ENV="server"):
                self.assertFalse(enabled())
            with patch.dict(os.environ, ACCOUNTS_ENABLED="0"):
                self.assertFalse(enabled())
        db = MagicMock()
        for active in (False, True):
            app = FastAPI()
            app.include_router(make_router(db, mobile_demo=active))
            with TestClient(app, base_url="https://localhost") as client:
                self.assertEqual(client.get(ME).status_code, 401 if active else 404)
                self.assertEqual(client.post(ME+"/redeem", json={"token":self.raw}).status_code, 403 if active else 404)
        db.assert_not_called()

    def test_token_once_wrong_or_expired(self):
        with self.assertRaises(HTTPException):
            self.row.redeem(digest(token()))
        self.row.redeem(digest(self.raw))
        self.assertIsNone(self.row.token_hash)
        with self.assertRaises(HTTPException):
            self.row.redeem(digest(self.raw))
        self.row.expires_at = now() - timedelta(seconds=1)
        self.assertEqual(self.row.view()["status"], "kedaluwarsa")
        with self.assertRaises(HTTPException):
            self.row.consent(Consent(enrollment_id=self.row.id, accepted=True, version="mobile-demo-v1"))

    def test_account_roles_and_payload_gate(self):
        db=MagicMock()
        execute=db.return_value.__enter__.return_value.execute
        account={"id":1,"role":"student","student_id":2,"username":None,"name":"Contoh","nim":"OTHER-1"}
        execute.return_value.fetchone.return_value=account
        app=FastAPI()
        app.include_router(make_router(db,mobile_demo=True))
        with TestClient(app,base_url="https://localhost",headers=HEADERS,cookies={COOKIE:token()}) as client:
            self.assertEqual(client.get(ME).status_code,403)
            self.assertEqual(client.get(ADMIN).status_code,403)
            execute.return_value.fetchone.return_value={**account,"nim":"TEST-1"}
            self.assertEqual(client.post(ME+"/sample",json={"enrollment_id":str(uuid4()),"request_id":str(uuid4()),"result":"ok","image":"synthetic"}).status_code,422)
            execute.return_value.fetchone.return_value={**account,"role":"admin","nim":None,"student_id":None,"username":"demo"}
            self.assertEqual(client.get(ME).status_code,403)

    def test_consent_decline_and_cancel(self):
        self.consent(False)
        self.assertEqual(self.row.status, "dibatalkan")
        self.assertIsNone(self.row.consent_at)
        with self.assertRaises(HTTPException):
            self.sample()

    def test_manual_samples_duplicates_and_failures(self):
        with self.assertRaises(HTTPException):
            self.sample()
        self.consent()
        for result in ("buram", "kosong", "ganda"):
            with self.assertRaises(HTTPException):
                self.sample(result)
        self.assertEqual(self.row.view()["count"], 0)
        data = self.sample()
        self.row.sample(data)
        self.assertEqual(self.row.view()["count"], 1)
        for _ in range(3):
            self.sample()
        self.assertEqual(self.row.view()["pose"], "Sedikit ke kiri")
        for _ in range(16):
            self.sample()
        self.assertEqual(self.row.view()["status"], "verifikasi")
        with self.assertRaises(HTTPException):
            self.sample()

    def test_verify_idempotent_and_review(self):
        self.fill()
        fail = Verify(enrollment_id=self.row.id, request_id=uuid4(), result="gagal")
        self.row.verify(fail)
        self.row.verify(fail)
        self.assertEqual(self.row.view()["remaining"], 2)
        success = Verify(enrollment_id=self.row.id, request_id=uuid4(), result="ok")
        self.row.verify(success)
        self.row.verify(success)
        self.assertEqual(self.row.status, "menunggu_admin")
        with self.assertRaises(HTTPException):
            self.row.decide(Decision(enrollment_id=self.row.id, decision="setujui"), 1)
        self.row.decide(Decision(enrollment_id=self.row.id, decision="setujui", checked=True), 1)
        self.assertEqual(self.row.status, "disetujui_demo")
        self.assertEqual(self.row.sample_ids, [])
        self.assertEqual(self.row.view()["count"], 20)
        self.assertNotIn("token_hash", self.row.view())

    def test_three_failed_verifications_and_cancel(self):
        self.fill()
        for _ in range(3):
            self.row.verify(Verify(enrollment_id=self.row.id, request_id=uuid4(), result="gagal"))
        self.assertEqual(self.row.status, "ditolak")
        self.assertEqual(self.row.view()["remaining"], 0)
        self.assertEqual(self.row.view()["count"], 0)
        other = Enrollment(1, uuid4(), "diundang", now()+timedelta(days=1), digest(token()))
        other.cancel()
        self.assertIsNone(other.token_hash)


@unittest.skipUnless(os.getenv("REGISTRATION_TEST_DSN"), "PostgreSQL uji terisolasi belum dikonfigurasi")
class MobilePostgresTests(unittest.TestCase):
    def setUp(self):
        dsn = os.environ["REGISTRATION_TEST_DSN"]
        schema = "test_" + uuid4().hex
        db = psycopg.connect(dsn, autocommit=True)
        self.addCleanup(db.close)
        db.execute(sql.SQL("CREATE SCHEMA {}").format(sql.Identifier(schema)))
        self.addCleanup(db.execute, sql.SQL("DROP SCHEMA {} CASCADE").format(sql.Identifier(schema)))
        db.execute(sql.SQL("SET search_path TO {}").format(sql.Identifier(schema)))
        for file in sorted((Path(__file__).parents[1] / "sql").glob("*.sql")):
            db.execute(file.read_text(encoding="utf-8-sig"))
        db.execute((Path(__file__).parents[1] / "sql" / "005_mobile_enrollment_demo.sql").read_text(encoding="utf-8"))
        self.db = db
        self.password = secrets.token_urlsafe(24)
        encoded = password_hash(self.password)
        db.execute("INSERT INTO accounts(role,username,status,password_hash) VALUES ('admin','demo-admin','active',%s)", (encoded,))
        self.ids = []
        for nim in ("TEST-1", "TEST-2", "OTHER-1"):
            student_id = db.execute("INSERT INTO students(nim,name) VALUES (%s,'Contoh') RETURNING id",(nim,)).fetchone()[0]
            self.ids.append(db.execute("INSERT INTO accounts(role,student_id,status,password_hash) VALUES ('student',%s,'active',%s) RETURNING id",(student_id,encoded)).fetchone()[0])
        app = FastAPI()
        app.include_router(make_router(lambda: psycopg.connect(dsn, options="-csearch_path="+schema, row_factory=dict_row), mobile_demo=True))
        self.app = app
        self.admin = self.client("admin", "demo-admin")
        self.owner = self.client("student", "TEST-1")
        self.other = self.client("student", "TEST-2")
        self.non_demo = self.client("student", "OTHER-1")

    def client(self, role, identifier):
        c = TestClient(self.app, base_url="https://localhost", headers=HEADERS)
        self.addCleanup(c.close)
        self.assertEqual(c.post(BASE+"/auth/login",json={"role":role,"identifier":identifier,"password":self.password}).status_code,200)
        return c

    def invite(self, index=0):
        res = self.admin.post(f"{ADMIN}/{self.ids[index]}/invite",json={})
        self.assertEqual(res.status_code,200,res.text)
        return res.json()["link"].split("#")[1]

    def begin(self):
        raw=self.invite()
        res=self.owner.post(ME+"/redeem",json={"token":raw})
        self.assertEqual(res.status_code,200,res.text)
        return res.json()["id"]

    def test_full_flow_permissions_and_no_attendance(self):
        self.assertEqual(len(self.admin.get(ADMIN).json()["items"]),2)
        self.assertEqual(self.non_demo.get(ME).status_code,403)
        self.assertEqual(self.owner.get(ADMIN).status_code,403)
        self.assertEqual(self.admin.get(ME).status_code,403)
        self.assertEqual(self.admin.post(f"{ADMIN}/{self.ids[2]}/invite").status_code,404)
        raw=self.invite()
        self.assertEqual(self.other.post(ME+"/redeem",json={"token":raw}).status_code,400)
        self.assertEqual(self.admin.post(f"{ADMIN}/{self.ids[0]}/invite").status_code,409)
        res=self.owner.post(ME+"/redeem",json={"token":raw})
        self.assertEqual(res.status_code,200,res.text)
        eid=res.json()["id"]
        self.assertEqual(self.owner.post(ME+"/redeem",json={"token":raw}).status_code,400)
        consent={"enrollment_id":eid,"accepted":True,"version":"mobile-demo-v1"}
        self.assertEqual(self.other.post(ME+"/consent",json=consent).status_code,409)
        self.assertEqual(self.owner.post(ME+"/consent",json=consent).status_code,200)
        sample={"enrollment_id":eid,"request_id":str(uuid4()),"result":"ok"}
        self.assertEqual(self.owner.post(ME+"/sample",json={**sample,"image":"not-a-photo"}).status_code,422)
        self.assertEqual(self.owner.post(ME+"/sample",json={**sample,"result":"ganda"}).status_code,422)
        cookie=self.owner.cookies.get(COOKIE)
        def submit(_):
            with TestClient(self.app,base_url="https://localhost",headers=HEADERS,cookies={COOKIE:cookie}) as c:
                return c.post(ME+"/sample",json=sample)
        with ThreadPoolExecutor(2) as pool:
            results=list(pool.map(submit,range(2)))
        self.assertEqual([r.status_code for r in results],[200,200])
        self.assertEqual(self.owner.get(ME).json()["count"],1)
        for _ in range(19):
            self.assertEqual(self.owner.post(ME+"/sample",json={**sample,"request_id":str(uuid4())}).status_code,200)
        verify={"enrollment_id":eid,"request_id":str(uuid4()),"result":"ok"}
        self.assertEqual(self.owner.post(ME+"/verify",json=verify).json()["status"],"menunggu_admin")
        path=f"{ADMIN}/{self.ids[0]}/decision"
        decision={"enrollment_id":eid,"decision":"setujui","checked":True}
        self.assertEqual(self.other.post(path,json=decision).status_code,403)
        self.assertEqual(self.admin.post(path,json={**decision,"checked":False}).status_code,409)
        self.assertEqual(self.admin.post(path,json=decision).json()["status"],"disetujui_demo")
        self.assertEqual(self.owner.get(ME).json()["status"],"disetujui_demo")
        for table in ("attendance","demo_attendance"):
            self.assertEqual(self.db.execute(sql.SQL("SELECT count(*) FROM {}").format(sql.Identifier(table))).fetchone()[0],0)

    def test_expired_decline_and_stale_generation(self):
        raw=self.invite()
        self.db.execute("UPDATE mobile_enrollment_demo SET expires_at=now()-interval '1 second'")
        self.assertEqual(self.owner.post(ME+"/redeem",json={"token":raw}).status_code,400)
        eid=self.begin()
        consent={"enrollment_id":eid,"accepted":False,"version":"mobile-demo-v1"}
        self.assertEqual(self.owner.post(ME+"/consent",json=consent).json()["status"],"dibatalkan")
        new=self.begin()
        self.assertNotEqual(new,eid)
        self.assertEqual(self.owner.post(ME+"/consent",json=consent).status_code,409)
        self.assertEqual(self.owner.post(ME+"/cancel",json={"enrollment_id":new}).json()["status"],"dibatalkan")
