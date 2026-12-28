from io import BytesIO
import os
import secrets
import unittest
from pathlib import Path
from unittest.mock import MagicMock
from uuid import uuid4

from fastapi import FastAPI
from fastapi.testclient import TestClient
import numpy as np
from PIL import Image
import psycopg
from psycopg import sql
from psycopg.rows import dict_row

from backend.app.accounts import COOKIE, make_router, password_hash, token
from backend.app.participant_validation import SHAPE
from backend.app.recognition import RecognitionConfig, RecognitionEngine, pack_reference

BASE = "/api/v1"
HEADERS = {"X-UAS-Action": "1"}


def frame_bytes(color: tuple[int, int, int], fmt="JPEG") -> bytes:
    buf = BytesIO()
    Image.new("RGB", (64, 64), color).save(buf, format=fmt)
    return buf.getvalue()


def make_fake_engine(config: RecognitionConfig | None = None, fail: bool = False):
    """Detektor dan ekstraktor deterministik berbasis warna piksel pertama."""
    vectors = {
        30: np.random.default_rng(30).standard_normal(SHAPE).astype(np.float32),
        60: np.random.default_rng(60).standard_normal(SHAPE).astype(np.float32),
        90: np.random.default_rng(90).standard_normal(SHAPE).astype(np.float32),
    }

    def loader(_):
        if fail:
            raise RuntimeError("hidden-failure")

        def detect(rgb):
            code = int(rgb[0, 0, 0])
            if abs(code - 200) < 10:
                return 0, None
            if abs(code - 240) < 10:
                return 2, None
            return 1, rgb

        def extract(batch):
            # Warna R terskala ke [-1, 1] oleh preprocess: pixel = (val + 1) * 127.5
            raw_r = round(float(batch[0, 0, 0, 0] + 1.0) * 127.5)
            nearest = min(vectors, key=lambda key: abs(key - raw_r))
            return vectors[nearest][None, ...]

        return detect, extract

    cfg = config or RecognitionConfig(threshold=0.80, stable_frames=3, enroll_target=4)
    return RecognitionEngine(cfg, loader=loader)


class LiveRecognitionUnitTests(unittest.TestCase):
    def test_enroll_requires_separate_matching_frame(self):
        db = MagicMock()
        execute = db.return_value.__enter__.return_value.execute
        student = {"id": 2, "name": "Contoh", "nim": "TEST-02"}
        admin_row = {"id": 1, "role": "admin", "student_id": None, "username": "adm", "name": None, "nim": None}

        def query(statement, params):
            result = MagicMock()
            result.fetchone.return_value = student if "FROM students WHERE" in statement else admin_row
            return result

        execute.side_effect = query
        app = FastAPI()
        app.include_router(make_router(db, recognition=True, engine=make_fake_engine()))
        with TestClient(app, base_url="https://localhost", headers=HEADERS, cookies={COOKIE: token()}) as client:
            start = client.post(BASE + "/admin/face-enroll/sessions", json={"student_id": 2, "consent_accepted": True})
            self.assertEqual(start.status_code, 200, start.text)
            path = BASE + "/admin/face-enroll/sessions/" + start.json()["session_id"]

            def submit(action, color):
                return client.post(path + "/" + action, content=frame_bytes(color), headers={"Content-Type": "image/jpeg"})

            def writes():
                return [call for call in execute.call_args_list if "INSERT INTO face_profiles" in call.args[0]]

            self.assertEqual(submit("verify", (30, 30, 30)).status_code, 409)
            for i in range(1, 5):
                result = submit("frame", (30, 30, 30)).json()
                self.assertEqual(result["count"], i)
                self.assertFalse(result["completed"])
            self.assertEqual(result["status"], "menunggu_verifikasi")
            self.assertEqual(submit("frame", (30, 30, 30)).status_code, 409)
            for color in [(200, 200, 200), (240, 240, 240), (90, 90, 90), (30, 30, 30)]:
                result = submit("verify", color).json()
                self.assertFalse(result["completed"])
                self.assertFalse(result["accepted"])
                self.assertEqual(result["count"], 4)
            self.assertEqual(writes(), [])
            result = submit("verify", (32, 32, 32)).json()
            self.assertTrue(result["completed"])
            self.assertEqual(result["count"], 4)
            self.assertEqual(len(writes()), 1)
            self.assertEqual(submit("verify", (32, 32, 32)).status_code, 404)

    def test_deleted_student_cannot_complete_pending_enrollment(self):
        db = MagicMock()
        execute = db.return_value.__enter__.return_value.execute
        student = {"id": 2, "name": "Contoh", "nim": "TEST-02"}
        admin_row = {"id": 1, "role": "admin", "student_id": None, "username": "adm", "name": None, "nim": None}
        deleted = False

        def query(statement, params):
            result = MagicMock()
            if "FROM students WHERE" in statement:
                result.fetchone.return_value = None if deleted else student
            else:
                result.fetchone.return_value = admin_row
            return result

        execute.side_effect = query
        app = FastAPI()
        app.include_router(make_router(db, recognition=True, engine=make_fake_engine()))
        with TestClient(app, base_url="https://localhost", headers=HEADERS, cookies={COOKIE: token()}) as client:
            start = client.post(BASE + "/admin/face-enroll/sessions", json={"student_id": 2, "consent_accepted": True})
            self.assertEqual(start.status_code, 200)
            path = BASE + "/admin/face-enroll/sessions/" + start.json()["session_id"]
            for _ in range(4):
                self.assertEqual(client.post(path + "/frame", content=frame_bytes((30, 30, 30)), headers={"Content-Type": "image/jpeg"}).status_code, 200)
            deleted = True
            for _ in range(2):
                response = client.post(path + "/verify", content=frame_bytes((32, 32, 32)), headers={"Content-Type": "image/jpeg"})
                self.assertEqual(response.status_code, 404)
            self.assertFalse(any("INSERT INTO face_profiles" in call.args[0] for call in execute.call_args_list))

    def test_disabled_after_match_cannot_record_attendance(self):
        db = MagicMock()
        connection = db.return_value.__enter__.return_value
        engine = make_fake_engine()
        _, feature = engine.extract(np.full((64, 64, 3), 30, dtype=np.uint8))
        profile = {"student_id": 2, "name": "Contoh", "nim": "TEST-02", "embedding": pack_reference(feature)}

        def query(statement, params):
            result = MagicMock()
            if "count(*)" in statement:
                self.assertIn("NOT EXISTS", statement)
                self.assertIn("status = 'disabled'", statement)
                result.fetchone.return_value = {"total": 1}
            elif "SELECT p.student_id" in statement:
                self.assertIn("NOT EXISTS", statement)
                self.assertIn("status = 'disabled'", statement)
                result.fetchall.return_value = [profile]
            elif "FOR UPDATE" in statement:
                result.fetchone.return_value = {"id": 2}
            elif "status = 'disabled'" in statement:
                result.fetchone.return_value = {"?column?": 1}
            else:
                self.fail("Unexpected query: " + statement)
            return result

        connection.execute.side_effect = query
        app = FastAPI()
        app.include_router(make_router(db, recognition=True, engine=engine))
        with TestClient(app, base_url="https://localhost", headers=HEADERS) as client:
            sid = client.post(BASE + "/public/attendance/sessions").json()["session_id"]
            for expected in ["belum_stabil", "belum_stabil", "tidak_dikenali"]:
                res = client.post(f"{BASE}/public/attendance/sessions/{sid}/scan", content=frame_bytes((30, 30, 30)), headers={"Content-Type": "image/jpeg"})
                self.assertEqual(res.status_code, 200, res.text)
                self.assertEqual(res.json()["status"], expected)
            self.assertNotIn("name", res.json())
            self.assertEqual(res.json()["streak"], 0)
        connection.cursor.assert_not_called()

    def test_auth_and_csrf_gate_before_db(self):
        db = MagicMock()
        app = FastAPI()
        app.include_router(make_router(db, recognition=True, engine=make_fake_engine()))
        with TestClient(app, base_url="https://localhost") as client:
            self.assertEqual(client.get(BASE + "/admin/recognition/status").status_code, 401)
            self.assertEqual(client.get(BASE + "/admin/face-profiles").status_code, 401)
            self.assertEqual(client.post(BASE + "/admin/attendance/sessions").status_code, 403)
            self.assertEqual(client.post(BASE + "/public/attendance/sessions").status_code, 403)
            self.assertEqual(
                client.post(BASE + "/admin/face-enroll/sessions", json={"student_id": 1, "consent_accepted": True}).status_code,
                403,
            )
        db.assert_not_called()

    def test_student_role_forbidden(self):
        db = MagicMock()
        row = {"id": 1, "role": "student", "student_id": 2, "username": None, "name": "Siswa", "nim": "22001"}
        db.return_value.__enter__.return_value.execute.return_value.fetchone.return_value = row
        app = FastAPI()
        app.include_router(make_router(db, recognition=True, engine=make_fake_engine()))
        with TestClient(app, base_url="https://localhost", headers=HEADERS, cookies={COOKIE: token()}) as client:
            self.assertEqual(client.get(BASE + "/admin/recognition/status").status_code, 403)
            self.assertEqual(client.post(BASE + "/admin/attendance/sessions").status_code, 403)

    def test_engine_failure_returns_503_without_leak(self):
        db = MagicMock()
        execute = db.return_value.__enter__.return_value.execute
        admin_row = {"id": 1, "role": "admin", "student_id": None, "username": "adm", "name": None, "nim": None}
        execute.return_value.fetchone.side_effect = [
            admin_row,
            {"total": 0},
            admin_row,
        ]
        app = FastAPI()
        app.include_router(make_router(db, recognition=True, engine=make_fake_engine(fail=True)))
        with TestClient(app, base_url="https://localhost", headers=HEADERS, cookies={COOKIE: token()}) as client:
            started = client.post(BASE + "/admin/attendance/sessions")
            self.assertEqual(started.status_code, 200)
            sid = started.json()["session_id"]
            res = client.post(
                f"{BASE}/admin/attendance/sessions/{sid}/scan",
                content=frame_bytes((30, 30, 30)),
                headers={**HEADERS, "Content-Type": "image/jpeg"},
            )
            self.assertEqual(res.status_code, 503)
            self.assertNotIn("hidden-failure", res.text)

    def test_consent_required_for_enroll(self):
        db = MagicMock()
        admin_row = {"id": 1, "role": "admin", "student_id": None, "username": "adm", "name": None, "nim": None}
        db.return_value.__enter__.return_value.execute.return_value.fetchone.return_value = admin_row
        app = FastAPI()
        app.include_router(make_router(db, recognition=True, engine=make_fake_engine()))
        with TestClient(app, base_url="https://localhost", headers=HEADERS, cookies={COOKIE: token()}) as client:
            res = client.post(
                BASE + "/admin/face-enroll/sessions",
                json={"student_id": 1, "consent_accepted": False},
            )
            self.assertEqual(res.status_code, 422)


@unittest.skipUnless(os.getenv("REGISTRATION_TEST_DSN"), "PostgreSQL uji terisolasi belum dikonfigurasi")
class LiveRecognitionPostgresTests(unittest.TestCase):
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
        # Idempotensi migrasi 006.
        db.execute((Path(__file__).parents[1] / "sql" / "006_face_profiles.sql").read_text(encoding="utf-8"))
        self.db = db
        self.password = secrets.token_urlsafe(24)
        db.execute(
            "INSERT INTO accounts(role,username,status,password_hash) VALUES ('admin','live-admin','active',%s)",
            (password_hash(self.password),),
        )
        self.student_a = db.execute(
            "INSERT INTO students(nim,name) VALUES ('220101','Mahasiswa A') RETURNING id"
        ).fetchone()[0]
        self.student_b = db.execute(
            "INSERT INTO students(nim,name) VALUES ('220102','Mahasiswa B') RETURNING id"
        ).fetchone()[0]
        app = FastAPI()
        app.include_router(
            make_router(
                lambda: psycopg.connect(dsn, options="-csearch_path=" + schema, row_factory=dict_row),
                recognition=True,
                engine=make_fake_engine(),
            )
        )
        self.client = TestClient(app, base_url="https://localhost", headers=HEADERS)
        self.addCleanup(self.client.close)
        login = self.client.post(
            BASE + "/auth/login",
            json={"role": "admin", "identifier": "live-admin", "password": self.password},
        )
        self.assertEqual(login.status_code, 200)

    def _enroll(self, student_id: int, color: tuple[int, int, int]):
        start = self.client.post(
            BASE + "/admin/face-enroll/sessions",
            json={"student_id": student_id, "consent_accepted": True},
        )
        self.assertEqual(start.status_code, 200, start.text)
        sid = start.json()["session_id"]
        # Frame tanpa wajah ditolak tanpa menambah progres.
        blank = self.client.post(
            f"{BASE}/admin/face-enroll/sessions/{sid}/frame",
            content=frame_bytes((200, 200, 200)),
            headers={**HEADERS, "Content-Type": "image/jpeg"},
        )
        self.assertEqual(blank.status_code, 200)
        self.assertFalse(blank.json()["accepted"])
        self.assertEqual(blank.json()["count"], 0)
        for i in range(1, 5):
            res = self.client.post(
                f"{BASE}/admin/face-enroll/sessions/{sid}/frame",
                content=frame_bytes(color),
                headers={**HEADERS, "Content-Type": "image/jpeg"},
            )
            self.assertEqual(res.status_code, 200, res.text)
            body = res.json()
            self.assertTrue(body["accepted"])
            self.assertEqual(body["count"], i)
            self.assertFalse(body["completed"])
        self.assertEqual(body["status"], "menunggu_verifikasi")
        self.assertIsNone(self.db.execute("SELECT 1 FROM face_profiles WHERE student_id = %s", (student_id,)).fetchone())
        wrong = self.client.post(
            f"{BASE}/admin/face-enroll/sessions/{sid}/verify",
            content=frame_bytes((90, 90, 90)), headers={"Content-Type": "image/jpeg"},
        )
        self.assertEqual(wrong.status_code, 200, wrong.text)
        self.assertFalse(wrong.json()["completed"])
        self.assertIsNone(self.db.execute("SELECT 1 FROM face_profiles WHERE student_id = %s", (student_id,)).fetchone())
        verified = self.client.post(
            f"{BASE}/admin/face-enroll/sessions/{sid}/verify",
            content=frame_bytes(tuple(c + 2 for c in color)), headers={"Content-Type": "image/jpeg"},
        )
        self.assertEqual(verified.status_code, 200, verified.text)
        self.assertTrue(verified.json()["completed"])
        self.assertEqual(verified.json()["count"], 4)

    def test_disabled_account_excluded_from_admin_and_public_scans(self):
        self._enroll(self.student_a, (30, 30, 30))
        self._enroll(self.student_b, (60, 60, 60))
        self.db.execute("INSERT INTO accounts(role,student_id,status,password_hash) VALUES ('student',%s,'active',%s)", (self.student_a, password_hash(self.password)))
        for client, scope in [(self.client, "admin"), (self.client, "public")]:
            started = client.post(f"{BASE}/{scope}/attendance/sessions")
            self.assertEqual(started.status_code, 200, started.text)
            sid = started.json()["session_id"]
            path = f"{BASE}/{scope}/attendance/sessions/{sid}/scan"
            self.assertEqual(started.json()["profile_count"], 2 if scope == "admin" else 1)
            if scope == "admin":
                first = client.post(path, content=frame_bytes((30, 30, 30)), headers={"Content-Type": "image/jpeg"})
                self.assertEqual(first.json()["status"], "belum_stabil")
                disabled = client.post(f"{BASE}/admin/students/{self.student_a}/disable")
                self.assertEqual(disabled.status_code, 200, disabled.text)
            for _ in range(3):
                res = client.post(path, content=frame_bytes((30, 30, 30)), headers={"Content-Type": "image/jpeg"})
                self.assertEqual(res.status_code, 200, res.text)
                self.assertEqual(res.json()["status"], "tidak_dikenali")
                self.assertNotIn("name", res.json())
            self.assertEqual(self.db.execute("SELECT count(*) FROM attendance").fetchone()[0], 0)
        self.assertEqual(self.db.execute("SELECT count(*) FROM face_profiles").fetchone()[0], 2)

    def test_deleted_student_is_not_recognized_after_deletion(self):
        self._enroll(self.student_a, (30, 30, 30))
        self._enroll(self.student_b, (60, 60, 60))
        paths = []
        for scope in ("admin", "public"):
            started = self.client.post(f"{BASE}/{scope}/attendance/sessions")
            self.assertEqual(started.status_code, 200)
            path = f"{BASE}/{scope}/attendance/sessions/{started.json()['session_id']}/scan"
            paths.append(path)
            for _ in range(2):
                res = self.client.post(path, content=frame_bytes((30, 30, 30)), headers={"Content-Type": "image/jpeg"})
                self.assertEqual(res.json()["status"], "belum_stabil")
        self.assertEqual(self.client.delete(f"{BASE}/admin/students/{self.student_a}").status_code, 200)
        for path in paths:
            res = self.client.post(path, content=frame_bytes((30, 30, 30)), headers={"Content-Type": "image/jpeg"})
            self.assertEqual(res.status_code, 200)
            self.assertEqual(res.json()["status"], "tidak_dikenali")
        self.assertEqual(self.db.execute("SELECT student_id FROM face_profiles").fetchall(), [(self.student_b,)])
        self.assertEqual(self.db.execute("SELECT count(*) FROM attendance").fetchone()[0], 0)

    def test_end_to_end_enroll_scan_reject_and_history(self):
        self._enroll(self.student_a, (30, 30, 30))
        self._enroll(self.student_b, (60, 60, 60))
        # Registrasi tidak menulis kehadiran.
        self.assertEqual(self.db.execute("SELECT count(*) FROM attendance").fetchone()[0], 0)
        profiles = self.client.get(BASE + "/admin/face-profiles").json()
        self.assertEqual(sum(1 for item in profiles["items"] if item["has_profile"] and item["compatible"]), 2)

        session = self.client.post(BASE + "/admin/attendance/sessions").json()
        sid = session["session_id"]
        self.assertEqual(session["profile_count"], 2)

        def scan(color):
            res = self.client.post(
                f"{BASE}/admin/attendance/sessions/{sid}/scan",
                content=frame_bytes(color),
                headers={**HEADERS, "Content-Type": "image/jpeg"},
            )
            self.assertEqual(res.status_code, 200, res.text)
            return res.json()

        # Penolakan: kosong, ganda, asing tidak menulis attendance.
        self.assertEqual(scan((200, 200, 200))["status"], "tanpa_wajah")
        self.assertEqual(scan((240, 240, 240))["status"], "banyak_wajah")
        foreign = scan((90, 90, 90))
        self.assertEqual(foreign["status"], "tidak_dikenali")
        self.assertNotIn("name", foreign)
        self.assertEqual(self.db.execute("SELECT count(*) FROM attendance").fetchone()[0], 0)

        # Pergantian orang di tengah streak mereset kestabilan.
        self.assertEqual(scan((30, 30, 30))["status"], "belum_stabil")
        self.assertEqual(scan((60, 60, 60))["streak"], 1)

        # 3 frame stabil untuk Mahasiswa A -> hadir, 3 frame berikutnya -> sudah_absen.
        self.assertEqual([scan((30, 30, 30))["status"] for _ in range(3)], ["belum_stabil", "belum_stabil", "hadir"])
        second = [scan((30, 30, 30)) for _ in range(3)]
        self.assertEqual([r["status"] for r in second], ["belum_stabil", "belum_stabil", "sudah_absen"])
        self.assertEqual(second[-1]["nim"], "220101")
        self.assertEqual(self.db.execute("SELECT count(*) FROM attendance").fetchone()[0], 1)

        # Hapus profil wajah tidak menghapus riwayat kehadiran.
        self.assertEqual(self.client.delete(f"{BASE}/admin/face-profiles/{self.student_a}").status_code, 200)
        self.assertEqual(self.db.execute("SELECT count(*) FROM attendance").fetchone()[0], 1)
        self.assertEqual(self.client.delete(f"{BASE}/admin/attendance/sessions/{sid}").status_code, 200)

    def test_public_kiosk_scan_without_login_cookie(self):
        self._enroll(self.student_b, (60, 60, 60))
        with TestClient(self.client.app, base_url="https://localhost", headers=HEADERS) as kiosk:
            # Tidak punya cookie sesi admin: tetap ditolak pada endpoint admin.
            self.assertEqual(kiosk.get(BASE + "/admin/face-profiles").status_code, 401)
            status = kiosk.get(BASE + "/public/attendance/status")
            self.assertEqual(status.status_code, 200)
            self.assertEqual(status.json()["enrolled_count"], 1)

            started = kiosk.post(BASE + "/public/attendance/sessions")
            self.assertEqual(started.status_code, 200, started.text)
            sid = started.json()["session_id"]

            def scan(color):
                res = kiosk.post(
                    f"{BASE}/public/attendance/sessions/{sid}/scan",
                    content=frame_bytes(color),
                    headers={**HEADERS, "Content-Type": "image/jpeg"},
                )
                self.assertEqual(res.status_code, 200, res.text)
                return res.json()

            # Orang asing ditolak tanpa identitas & tanpa menulis attendance.
            foreign = scan((90, 90, 90))
            self.assertEqual(foreign["status"], "tidak_dikenali")
            self.assertNotIn("name", foreign)
            self.assertEqual(self.db.execute("SELECT count(*) FROM attendance").fetchone()[0], 0)

            # Mahasiswa B langsung absen 3 frame stabil tanpa login -> hadir -> sudah_absen.
            first = [scan((60, 60, 60)) for _ in range(3)]
            self.assertEqual([r["status"] for r in first], ["belum_stabil", "belum_stabil", "hadir"])
            self.assertEqual(first[-1]["nim"], "220102")
            again = [scan((60, 60, 60)) for _ in range(3)]
            self.assertEqual(again[-1]["status"], "sudah_absen")
            self.assertEqual(self.db.execute("SELECT count(*) FROM attendance").fetchone()[0], 1)
            self.assertEqual(kiosk.delete(f"{BASE}/public/attendance/sessions/{sid}").status_code, 200)
