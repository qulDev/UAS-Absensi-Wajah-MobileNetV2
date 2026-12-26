import os
import secrets
import unittest
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from pathlib import Path
from unittest.mock import patch
from uuid import uuid4

import psycopg
from fastapi import FastAPI
from fastapi.testclient import TestClient
from psycopg import sql

from backend.app.demo_store import now
from backend.app.registration import make_router


CURRENT = "/api/enrollments/current"
INVITE = "/api/enrollment-invitations"
REDEEM = "/api/enrollments/redeem"
ADMIN = "/api/admin/enrollments"
CONSENT = {"accepted": True, "version": "demo-v1"}


class RegistrationTests(unittest.TestCase):
    mode = "memory"

    def client(self):
        return TestClient(self.app, base_url="https://localhost", headers={"X-Demo-Action": "1"})

    def setUp(self):
        self.app = FastAPI()
        self.app.include_router(make_router(self.mode))
        self.admin = self.client()
        self.owner = self.client()
        password = secrets.token_urlsafe()
        with patch.dict(os.environ, DEMO_ADMIN_PASSWORD=password):
            self.assertEqual(self.admin.post("/api/login", json={"password": password}).status_code, 200)
        self.student, self.token = self.invite()

    def invite(self):
        student = self.admin.post("/api/admin/students", json={}).json()["student_id"]
        response = self.admin.post(INVITE, json={"student_id": student})
        self.assertEqual(response.status_code, 200)
        return student, response.json()["link"].split("#")[1]

    def redeem(self, client, token):
        response = client.post(REDEEM, json={"token": token})
        self.assertEqual(response.status_code, 200)
        client.headers["X-Enrollment"] = response.json()["id"]
        self.assertNotIn("student_id", response.json())
        return response.json()["id"]

    def test_access(self):
        self.assertEqual(self.owner.get(ADMIN).status_code, 401)
        self.assertEqual(self.admin.get(CURRENT).status_code, 401)
        self.assertEqual(self.admin.get(ADMIN, headers={"X-Demo-Action": ""}).status_code, 403)
        self.assertEqual(self.admin.post(INVITE, json={"student_id": self.student}).status_code, 409)
        self.assertEqual(self.admin.delete("/api/login").status_code, 200)
        self.assertEqual(self.admin.get(ADMIN).status_code, 401)

    def test_atomic_redeem(self):
        def use(_):
            return self.client().post(REDEEM, json={"token": self.token}).status_code
        with ThreadPoolExecutor(max_workers=2) as pool:
            self.assertEqual(sorted(pool.map(use, range(2))), [200, 401])
        self.assertEqual(use(None), 401)

    def test_expiry(self):
        with patch("backend.app.demo_store.now", return_value=now() - timedelta(days=2)):
            student, token = self.invite()
        self.assertEqual(self.owner.post(REDEEM, json={"token": token}).status_code, 401)
        self.assertEqual(self.admin.post(INVITE, json={"student_id": student}).status_code, 200)
        self.redeem(self.owner, self.token)
        with patch("backend.app.demo_store.now", return_value=now() + timedelta(minutes=16)):
            self.assertEqual(self.owner.get(CURRENT).status_code, 401)

    def test_owner_and_cancel(self):
        first = self.redeem(self.owner, self.token)
        other = self.client()
        _, token = self.invite()
        self.redeem(other, token)
        self.assertEqual(other.delete(CURRENT, headers={"X-Enrollment": first}).status_code, 409)
        self.assertEqual(self.owner.delete(CURRENT).status_code, 200)
        self.assertEqual(self.owner.get(CURRENT).status_code, 401)
        self.assertEqual(other.get(CURRENT).json()["status"], "menunggu_persetujuan")
        self.assertEqual(self.admin.post(INVITE, json={"student_id": self.student}).status_code, 200)

    def test_revoke_invitation(self):
        row = next(r for r in self.admin.get(ADMIN).json() if r["student_id"] == self.student)
        body = {"student_id": self.student, "decision": "batalkan", "checked": False}
        self.assertEqual(self.admin.post(ADMIN + "/" + row["id"] + "/decision", json=body).status_code, 200)
        self.assertEqual(self.owner.post(REDEEM, json={"token": self.token}).status_code, 401)

    def capture(self):
        enrollment = self.redeem(self.owner, self.token)
        sample = CURRENT + "/samples"
        data = {"request_id": str(uuid4()), "result": "ok"}
        post = self.owner.post
        self.assertEqual(post(sample, json=data).status_code, 409)
        consent = CURRENT + "/consent"
        self.assertEqual(post(consent, json={**CONSENT, "accepted": False}).status_code, 409)
        self.assertEqual(post(consent, json={**CONSENT, "student_id": 1}).status_code, 422)
        self.assertEqual(post(consent, json=CONSENT).status_code, 200)
        self.assertEqual(post(CURRENT + "/verify", json={"result": "ok"}).status_code, 409)
        for failure in ("buram", "kosong", "ganda"):
            self.assertEqual(post(sample, json={**data, "result": failure}).status_code, 422)
        for i in range(20):
            data["request_id"] = str(uuid4())
            self.assertEqual(post(sample, json=data).json()["count"], i+1)
            self.assertEqual(post(sample, json=data).json()["count"], i+1)
        return ADMIN + "/" + enrollment + "/decision"

    def test_retry_limit(self):
        self.capture()
        for remaining in (2, 1, 0):
            result = self.owner.post(CURRENT + "/verify", json={"result": "gagal"}).json()
            self.assertEqual(result["remaining"], remaining)
        self.assertEqual(result["status"], "ditolak")
        self.assertEqual(result["count"], 0)

    def test_review(self):
        path = self.capture()
        data = {"student_id": self.student, "decision": "setujui", "checked": True}
        self.assertEqual(self.admin.post(path, json=data).status_code, 409)
        self.assertEqual(self.owner.post(CURRENT + "/verify", json={"result": "ok"}).json()["status"], "menunggu_admin")
        self.assertEqual(self.owner.post(path, json=data).status_code, 401)
        self.assertEqual(self.admin.post(path, json={**data, "checked": False}).status_code, 409)
        self.assertEqual(self.admin.post(path, json=data).json()["status"], "disetujui_demo")
        self.assertEqual(self.admin.post(path, json=data).status_code, 409)
        self.assertEqual(self.admin.post(path, json={**data, "decision": "cabut"}).json()["status"], "dicabut")
        self.assertEqual(self.owner.get(CURRENT).json()["status"], "dicabut")


class PostgresSchema:
    """Skema acak terisolasi, hanya untuk DSN database uji."""
    @classmethod
    def setUpClass(cls):
        schema = "test_" + uuid4().hex
        connect = psycopg.connect
        dsn = os.environ["REGISTRATION_TEST_DSN"]
        db = connect(dsn, autocommit=True)
        cls.addClassCleanup(db.close)
        db.execute(sql.SQL("CREATE SCHEMA {}").format(sql.Identifier(schema)))
        cls.addClassCleanup(db.execute, sql.SQL("DROP SCHEMA {} CASCADE").format(sql.Identifier(schema)))
        db.execute(sql.SQL("SET search_path TO {}").format(sql.Identifier(schema)))
        for name in ("001_init.sql", "002_registration_demo.sql", "003_attendance_demo.sql"):
            db.execute((Path(__file__).parents[1] / "sql" / name).read_text(encoding="utf-8"))
        cls.db = db
        def connect_test(**kw):
            return connect(dsn, options="-csearch_path=" + schema, **kw)
        cls.enterClassContext(patch("backend.app.demo_store.psycopg.connect", side_effect=connect_test))


@unittest.skipUnless(os.getenv("REGISTRATION_TEST_DSN"), "PostgreSQL uji terisolasi belum dikonfigurasi")
class PostgresTests(PostgresSchema, RegistrationTests):
    mode = "postgres"

    def tearDown(self):
        self.assertEqual(self.db.execute("SELECT count(*) FROM attendance").fetchone()[0], 0)
        self.assertEqual(self.db.execute("SELECT count(*) FROM demo_attendance").fetchone()[0], 0)

