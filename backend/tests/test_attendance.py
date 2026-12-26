"""Tes tanpa kamera. Gunakan PostgreSQL uji hanya jika DSN tersedia."""
import os
import secrets
import unittest
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from io import BytesIO
from threading import Barrier, Event
from unittest.mock import patch
from uuid import uuid4

import psycopg
from fastapi import FastAPI
from fastapi.testclient import TestClient
from PIL import Image

from backend.app.attendance_demo import MAX_BYTES, decode_fixture, synthetic_frame
from backend.app.attendance_store import day_bounds, local_day, record_daily
from backend.app.main import database_error, invalid_input
from backend.app.registration import make_router
from backend.tests import test_registration
from fastapi.exceptions import RequestValidationError


API = "/api/attendance"
CURRENT = "/api/enrollments/current"
BEFORE = datetime(2026, 12, 26, 15, 59, 59, tzinfo=timezone.utc)
AFTER = datetime(2026, 12, 26, 16, 0, 0, tzinfo=timezone.utc)


class AttendanceTests(unittest.TestCase):
    mode = "memory"

    def setUp(self):
        self.app = FastAPI()
        self.app.include_router(make_router(self.mode))
        self.app.add_exception_handler(psycopg.Error, database_error)
        self.app.add_exception_handler(RequestValidationError, invalid_input)
        self.admin = self.client(admin=True)
        self.student, self.enrollment = self.approve()

    def client(self, admin=False):
        client = TestClient(self.app, base_url="https://localhost", headers={"X-Demo-Action": "1"})
        self.addCleanup(client.close)
        if admin:
            password = secrets.token_urlsafe()
            with patch.dict(os.environ, DEMO_ADMIN_PASSWORD=password):
                self.assertEqual(client.post("/api/login", json={"password": password}).status_code, 200)
        return client

    def approve(self):
        student = self.admin.post("/api/admin/students", json={}).json()["student_id"]
        token = self.admin.post("/api/enrollment-invitations", json={"student_id": student}).json()["link"].split("#")[1]
        owner = self.client()
        redeemed = owner.post("/api/enrollments/redeem", json={"token": token}).json()
        enrollment = redeemed["id"]
        owner.headers["X-Enrollment"] = enrollment
        self.assertEqual(owner.post(CURRENT + "/consent", json={"accepted": True, "version": "demo-v1"}).status_code, 200)
        for _ in range(20):
            self.assertEqual(owner.post(CURRENT + "/samples", json={"request_id": str(uuid4()), "result": "ok"}).status_code, 200)
        self.assertEqual(owner.post(CURRENT + "/verify", json={"result": "ok"}).status_code, 200)
        self.decision(student, enrollment, "setujui")
        return student, enrollment

    def decision(self, student, enrollment, action):
        result = self.admin.post("/api/admin/enrollments/" + enrollment + "/decision",
                                 json={"student_id": student, "decision": action, "checked": True})
        self.assertEqual(result.status_code, 200)

    def start(self, client=None):
        client = client or self.admin
        result = client.post(API + "/sessions", json={})
        self.assertEqual(result.status_code, 200)
        return result.json()["session_id"]

    def scan(self, session, scenario="dikenali", *, client=None, frame_id=None,
             data=None, content_type="image/png", expected=200):
        client = client or self.admin
        if data is None:
            data = synthetic_frame(scenario)
        response = client.post(API + "/scan", content=data, headers={
            "Content-Type": content_type, "X-Scan-Session": session, "X-Frame-Id": frame_id or str(uuid4()),
        })
        self.assertEqual(response.status_code, expected, response.text)
        result = response.json()
        if expected == 200:
            self.assertIs(result["simulation"], True)
            if result["status"] not in ("hadir", "sudah_absen"):
                self.assertNotIn("name", result)
                self.assertNotIn("recorded_at", result)
        return result

    def history(self, day="2026-12-26"):
        response = self.admin.get(API, params={"date": day})
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()["simulation"])
        return response.json()["items"]

    def stable(self, session, client=None, scenario="dikenali"):
        for _ in range(2):
            self.assertEqual(self.scan(session, scenario, client=client)["status"], "belum_stabil")
        return self.scan(session, scenario, client=client)

    def test_rejections_reset_streak_and_history_empty(self):
        session = self.start()
        with patch("backend.app.demo_store.now", return_value=BEFORE):
            for scenario, status in [("kosong", "tanpa_wajah"), ("ganda", "banyak_wajah"),
                                     ("asing", "tidak_dikenali"), ("orang_lain", "tidak_dikenali")]:
                for _ in range(2):
                    self.assertEqual(self.scan(session)["status"], "belum_stabil")
                self.assertEqual(self.scan(session, scenario)["status"], status)
                self.assertEqual(self.history(), [])
            for _ in range(2):
                self.assertEqual(self.scan(session)["status"], "belum_stabil")
            self.scan(session, "model_gagal", expected=503)
            self.assertEqual(self.scan(session)["status"], "belum_stabil")
            self.assertEqual(self.history(), [])

    def test_missing_or_revoked_mapping(self):
        session = self.start()
        self.decision(self.student, self.enrollment, "cabut")
        with patch("backend.app.demo_store.now", return_value=BEFORE):
            self.assertEqual(self.stable(session)["status"], "tidak_dikenali")
            self.assertEqual(self.scan(self.start())["status"], "tidak_dikenali")
            self.assertEqual(self.history(), [])

    def test_validates_images_and_does_not_count_invalid(self):
        session = self.start()
        with patch("backend.app.demo_store.now", return_value=BEFORE):
            self.assertEqual(self.scan(session)["status"], "belum_stabil")
            jpeg = synthetic_frame("dikenali", "JPEG")
            self.assertEqual(self.scan(session, data=jpeg, content_type="image/jpeg")["status"], "belum_stabil")
            self.scan(session, data=jpeg, expected=415)
            self.scan(session, data=b"invalid", expected=422)
            self.scan(session, data=b"x" * (MAX_BYTES + 1), expected=413)
            self.scan(session, data=b"{}", content_type="application/json", expected=415)
            for size in ((2049, 1), (64, 64)):
                buf = BytesIO()
                Image.new("RGB", size, "red").save(buf, format="PNG")
                self.scan(session, data=buf.getvalue(), expected=422)
            # Tanpa Content-Length, batas tetap diterapkan pada stream.
            def chunks():
                for _ in range(3):
                    yield b"x" * MAX_BYTES
            self.scan(session, data=chunks(), expected=413)
            self.assertEqual(self.scan(session)["status"], "belum_stabil")
            self.assertEqual(self.history(), [])

    def test_duplicate_frame_and_wita_boundary(self):
        session = self.start()
        frame_id = str(uuid4())
        with patch("backend.app.demo_store.now", return_value=BEFORE):
            self.assertEqual(self.scan(session, frame_id=frame_id)["status"], "belum_stabil")
            self.scan(session, frame_id=frame_id, expected=409)
            self.assertEqual(self.scan(session)["status"], "belum_stabil")
            first = self.scan(session)
            self.assertEqual(first["status"], "hadir")
            again = self.stable(session)
            self.assertEqual(again["status"], "sudah_absen")
            self.assertEqual(first["recorded_at"], again["recorded_at"])
        with patch("backend.app.demo_store.now", return_value=AFTER):
            self.assertEqual(self.stable(session)["status"], "hadir")
        self.assertEqual(len(self.history()), 1)
        self.assertEqual(len(self.history("2026-12-27")), 1)

    def test_identity_change(self):
        self.approve()
        session = self.start()
        with patch("backend.app.demo_store.now", return_value=BEFORE):
            for _ in range(2):
                self.assertEqual(self.scan(session)["status"], "belum_stabil")
            self.assertEqual(self.scan(session, "orang_lain")["status"], "belum_stabil")
            self.assertEqual(self.scan(session)["status"], "belum_stabil")
            self.assertEqual(self.history(), [])
            self.assertEqual(self.stable(session, scenario="orang_lain")["status"], "hadir")
            self.assertEqual(self.stable(session)["status"], "hadir")
            self.assertEqual(len(self.history()), 2)

    def test_session_access_expiry_stop_and_fixtures(self):
        session = self.start()
        stranger = self.client()
        other_admin = self.client(admin=True)
        self.assertEqual(stranger.get(API).status_code, 401)
        self.assertEqual(stranger.get(API + "/demo-frames/dikenali").status_code, 401)
        self.scan(session, client=stranger, expected=401)
        self.scan(session, client=other_admin, expected=401)
        frame = self.admin.get(API + "/demo-frames/dikenali")
        self.assertEqual(frame.headers["content-type"], "image/png")
        self.assertEqual(frame.content, synthetic_frame("dikenali"))
        self.assertEqual(self.admin.get(API + "/demo-frames/unknown").status_code, 404)
        self.assertEqual(self.admin.delete(API + "/sessions/" + session).status_code, 200)
        self.scan(session, expected=401)
        with patch("backend.app.attendance_demo.monotonic", return_value=100):
            session = self.start()
        with patch("backend.app.attendance_demo.monotonic", return_value=401):
            self.scan(session, expected=401)
        with patch("backend.app.attendance_demo.monotonic", return_value=500):
            session = self.start()
            self.assertEqual(self.scan(session)["status"], "belum_stabil")
            self.assertEqual(self.scan(session)["status"], "belum_stabil")
        with patch("backend.app.attendance_demo.monotonic", return_value=511):
            self.assertEqual(self.scan(session)["status"], "belum_stabil")

    def test_concurrent_sessions(self):
        second_admin = self.client(admin=True)
        one, two = self.start(), self.start(second_admin)
        with patch("backend.app.demo_store.now", return_value=BEFORE):
            for session, client in ((one, self.admin), (two, second_admin)):
                for _ in range(2):
                    self.assertEqual(self.scan(session, client=client)["status"], "belum_stabil")
            with ThreadPoolExecutor(max_workers=2) as pool:
                tasks = [pool.submit(self.scan, session, client=client)
                         for session, client in ((one, self.admin), (two, second_admin))]
                self.assertEqual(sorted(task.result()["status"] for task in tasks), ["hadir", "sudah_absen"])
        self.assertEqual(len(self.history()), 1)

    def test_one_frame_in_flight(self):
        session = self.start()
        entered, release = Event(), Event()

        def delayed_decode(data, content_type):
            entered.set()
            if not release.wait(10):
                raise RuntimeError("Batas waktu tes")
            return decode_fixture(data, content_type)

        with patch("backend.app.attendance_demo.decode_fixture", side_effect=delayed_decode):
            with ThreadPoolExecutor(max_workers=1) as pool:
                first = pool.submit(self.scan, session)
                try:
                    self.assertTrue(entered.wait(10))
                    self.scan(session, expected=409)
                finally:
                    release.set()
                self.assertEqual(first.result()["status"], "belum_stabil")
        self.assertEqual(self.scan(session)["status"], "belum_stabil")

    def test_database_failure_clears_streak(self):
        session = self.start()
        with patch("backend.app.demo_store.now", return_value=BEFORE):
            for _ in range(2):
                self.assertEqual(self.scan(session)["status"], "belum_stabil")
            with patch("backend.app.demo_store." + ("MemoryStore" if self.mode == "memory" else "PostgresStore")
                       + ".record_demo", side_effect=psycopg.OperationalError("private detail")):
                response = self.scan(session, expected=503)
                self.assertNotIn("private detail", str(response))
            self.assertEqual(self.scan(session)["status"], "belum_stabil")
            self.assertEqual(self.history(), [])


@unittest.skipUnless(os.getenv("REGISTRATION_TEST_DSN"), "PostgreSQL uji terisolasi belum dikonfigurasi")
class PostgresAttendanceTests(test_registration.PostgresSchema, AttendanceTests):
    mode = "postgres"

    def tearDown(self):
        self.assertEqual(self.db.execute("SELECT count(*) FROM attendance").fetchone()[0], 0)
        # Skema ini khusus untuk kelas tes. Bersihkan data buatan tiap pengujian.
        self.db.execute("TRUNCATE demo_attendance, demo_enrollments, demo_students, students, attendance")


class DayTests(unittest.TestCase):
    def test_boundaries(self):
        self.assertNotEqual(local_day(BEFORE), local_day(AFTER))
        start, end = day_bounds(local_day(BEFORE))
        self.assertEqual(end.astimezone(timezone.utc), AFTER)
        self.assertLess(BEFORE, end)
        self.assertEqual(local_day(start), local_day(BEFORE))
        with self.assertRaises(ValueError):
            local_day(datetime(2026, 12, 26))


@unittest.skipUnless(os.getenv("REGISTRATION_TEST_DSN"), "PostgreSQL uji terisolasi belum dikonfigurasi")
class DailySqlTests(test_registration.PostgresSchema, unittest.TestCase):
    def test_real_schema_conflict_boundary_and_rollback(self):
        def create():
            return self.db.execute("INSERT INTO students (nim,name) VALUES (%s,%s) RETURNING id",
                                   (uuid4().hex, "Contoh SQL")).fetchone()[0]
        first, second = create(), create()
        barrier = Barrier(2, timeout=10)

        def record(_):
            with psycopg.connect() as db:
                barrier.wait()
                return record_daily(db, first, BEFORE, 0.8)
        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(record, range(2)))
        self.assertEqual(sorted(status for status, _ in results), ["hadir", "sudah_absen"])
        self.assertEqual(results[0][1].astimezone(timezone.utc), BEFORE)
        self.assertEqual(results[0][1], results[1][1])
        with psycopg.connect() as db:
            self.assertEqual(record_daily(db, first, AFTER, 0.8)[0], "hadir")
            self.assertEqual(record_daily(db, second, BEFORE, 0.8)[0], "hadir")
        with self.assertRaises(RuntimeError):
            with psycopg.connect() as db:
                record_daily(db, second, AFTER, 0.8)
                raise RuntimeError("Simulasi rollback")
        self.assertEqual(self.db.execute("SELECT count(*) FROM attendance").fetchone()[0], 3)
        with psycopg.connect() as db:
            self.assertEqual(record_daily(db, second, AFTER, 0.8)[0], "hadir")
        self.assertEqual(self.db.execute("SELECT count(*) FROM attendance").fetchone()[0], 4)

