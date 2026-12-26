"""Penyimpanan simulasi. Satu transaksi per perubahan mahasiswa."""
from contextlib import contextmanager
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from threading import Lock
from uuid import UUID, uuid4

import psycopg
from fastapi import HTTPException
from psycopg.rows import class_row
from .attendance_store import day_bounds, local_day, record_daily


def now():
    return datetime.now(timezone.utc)


@dataclass
class Enrollment:
    student_id: int
    code: str
    id: UUID | None = None
    status: str = "baru"
    expires_at: datetime | None = None
    token_hash: str | None = None
    session_hash: str | None = None
    redeemed_at: datetime | None = None
    consent_at: datetime | None = None
    consent_version: str | None = None
    sample_ids: list[UUID] = field(default_factory=list)
    attempts: int = 0
    decided_at: datetime | None = None
    decided_by: str | None = None

    def issue(self, token_hash):
        self.id = uuid4()
        self.status = "diundang"
        self.expires_at = now() + timedelta(days=1)
        self.token_hash = token_hash
        self.session_hash = self.redeemed_at = None
        self.consent_at = self.consent_version = None
        self.sample_ids.clear()
        self.attempts = 0
        self.decided_at = self.decided_by = None

    def expired(self):
        return self.expires_at and self.expires_at <= now()

    def summary(self):
        state = self.status
        if self.expired() and state in OPEN:
            state = "kedaluwarsa"
        return dict(student_id=self.student_id, code=self.code, id=self.id, status=state)


OPEN = {"diundang", "menunggu_persetujuan", "mengambil_sampel", "verifikasi", "menunggu_admin"}


class MemoryStore:
    """Mode sementara untuk satu proses lokal tanpa Docker."""

    def __init__(self):
        self.lock = Lock()
        self.rows = {}
        self.attendance = {}

    def create(self):
        with self.lock:
            student = Enrollment(len(self.rows) + 1, uuid4().hex[:8])
            self.rows[student.student_id] = student
            return student.summary()

    def students(self):
        with self.lock:
            return [row.summary() for row in reversed(self.rows.values())]

    def record_demo(self, student_id, enrollment_id):
        with self.lock:
            row = self.rows.get(student_id)
            if not row or row.id != enrollment_id or row.status != "disetujui_demo":
                return None
            instant = now()
            key = (student_id, local_day(instant))
            if key in self.attendance:
                return "sudah_absen", self.attendance[key]
            entry = dict(name="Contoh " + row.code, recorded_at=instant)
            self.attendance[key] = entry
            return "hadir", entry

    def history_demo(self, day):
        with self.lock:
            return sorted(
                (entry.copy() for (_, date), entry in self.attendance.items() if date == day),
                key=lambda entry: entry["recorded_at"], reverse=True,
            )

    @contextmanager
    def edit(self, student_id):
        with self.lock:
            if student_id not in self.rows:
                raise HTTPException(404, "Mahasiswa contoh tidak ditemukan.")
            yield self.rows[student_id]


class PostgresStore:
    def create(self):
        code = uuid4().hex[:8]
        with psycopg.connect(connect_timeout=3) as db:
            student_id = db.execute(
                "INSERT INTO students (nim, name) VALUES (%s, %s) RETURNING id",
                ("DEMO-" + code, "Contoh " + code),
            ).fetchone()[0]
            db.execute("INSERT INTO demo_students VALUES (%s, %s)", (student_id, code))
            return Enrollment(student_id, code).summary()

    def students(self):
        with psycopg.connect(connect_timeout=3, row_factory=class_row(Enrollment)) as db:
            rows = db.execute("""
                SELECT DISTINCT ON (s.student_id) s.student_id, s.code, e.id,
                       coalesce(e.status, 'baru') AS status, e.expires_at
                FROM demo_students s LEFT JOIN demo_enrollments e USING (student_id)
                ORDER BY s.student_id DESC, e.created_at DESC
            """)
            return [row.summary() for row in rows]

    def record_demo(self, student_id, enrollment_id):
        with psycopg.connect(connect_timeout=3) as db:
            student = db.execute(
                "SELECT code FROM demo_students WHERE student_id = %s FOR UPDATE",
                (student_id,),
            ).fetchone()
            if not student:
                return None
            latest = db.execute("""
                SELECT id, status FROM demo_enrollments WHERE student_id = %s
                ORDER BY created_at DESC LIMIT 1
            """, (student_id,)).fetchone()
            if latest != (enrollment_id, "disetujui_demo"):
                return None
            status, recorded_at = record_daily(db, student_id, now(), 1.0, demo=True)
            return status, dict(name="Contoh " + student[0], recorded_at=recorded_at)

    def history_demo(self, day):
        start, end = day_bounds(day)
        with psycopg.connect(connect_timeout=3) as db:
            rows = db.execute("""
                SELECT s.code, a.recorded_at
                FROM demo_attendance a JOIN demo_students s USING (student_id)
                WHERE a.recorded_at >= %s AND a.recorded_at < %s
                ORDER BY a.recorded_at DESC, a.id DESC
            """, (start, end))
            return [dict(name="Contoh " + code, recorded_at=instant) for code, instant in rows]

    @contextmanager
    def edit(self, student_id):
        with psycopg.connect(connect_timeout=3) as db:
            student = db.execute(
                "SELECT code FROM demo_students WHERE student_id = %s FOR UPDATE",
                (student_id,),
            ).fetchone()
            if not student:
                raise HTTPException(404, "Mahasiswa contoh tidak ditemukan.")
            cursor = db.cursor(row_factory=class_row(Enrollment))
            row = cursor.execute("""
                SELECT student_id, %s::text AS code, id, status, expires_at, token_hash,
                       session_hash, redeemed_at, consent_at, consent_version, sample_ids,
                       attempts, decided_at, decided_by
                FROM demo_enrollments WHERE student_id = %s
                ORDER BY created_at DESC LIMIT 1 FOR UPDATE
            """, (student[0], student_id)).fetchone() or Enrollment(student_id, student[0])
            before = row.id
            yield row
            if before != row.id:
                if before:
                    db.execute("""
                        UPDATE demo_enrollments SET status = 'kedaluwarsa', sample_ids = '{}',
                            session_hash = NULL WHERE id = %s AND status = ANY(%s)
                    """, (before, list(OPEN)))
                db.execute("""
                    INSERT INTO demo_enrollments (id, student_id, token_hash, status, expires_at, created_at)
                    VALUES (%s, %s, %s, %s, %s, clock_timestamp())
                """, (row.id, student_id, row.token_hash, row.status, row.expires_at))
            elif before:
                db.execute("""
                    UPDATE demo_enrollments SET status = %s, expires_at = %s, session_hash = %s,
                        redeemed_at = %s, consent_at = %s, consent_version = %s, sample_ids = %s,
                        attempts = %s, decided_at = %s, decided_by = %s WHERE id = %s
                """, (row.status, row.expires_at, row.session_hash, row.redeemed_at,
                      row.consent_at, row.consent_version, row.sample_ids, row.attempts,
                      row.decided_at, row.decided_by, before))

