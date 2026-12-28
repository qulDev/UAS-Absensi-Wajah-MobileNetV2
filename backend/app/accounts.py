"""Autentikasi aplikasi. Terpisah dari sesi registrasi sintetis."""
import hashlib
import secrets
from collections import deque
from datetime import date
from threading import Lock, BoundedSemaphore
from time import monotonic
from typing import Literal
from contextlib import contextmanager

import psycopg
from psycopg.rows import dict_row
from argon2 import PasswordHasher
from argon2.exceptions import VerificationError, InvalidHashError
from fastapi import APIRouter, Depends, HTTPException, Path, Query, Request, Response
from pydantic import BaseModel, ConfigDict, Field, SecretStr, field_validator

COOKIE = "__Host-uas-session"
SESSION_SECONDS = 8 * 3600
HASHER = PasswordHasher(time_cost=2, memory_cost=19456, parallelism=1)


def digest(value):
    return hashlib.sha256(value.encode()).hexdigest()


def token():
    return secrets.token_urlsafe(32)


def password_hash(password):
    if len(password) < 15 or len(password) > 128:
        raise ValueError("Gunakan sandi 15–128 karakter.")
    return HASHER.hash(password)


def matches(stored, password):
    if not stored:
        return False
    try:
        return HASHER.verify(stored, password)
    except (VerificationError, InvalidHashError):
        return False


def open_database():
    return psycopg.connect(connect_timeout=3, row_factory=dict_row)


def public_account(row):
    return {key: row[key] for key in ("role", "student_id", "username", "name", "nim")}


def credentials_error():
    return HTTPException(401, "Akun atau sandi tidak valid.")


class Login(BaseModel):
    model_config = ConfigDict(extra="forbid")
    role: Literal["admin", "student"]
    identifier: str = Field(min_length=1, max_length=100)
    password: SecretStr = Field(max_length=128)


class Exchange(BaseModel):
    model_config = ConfigDict(extra="forbid")
    token: SecretStr = Field(min_length=43, max_length=43)
    password: SecretStr = Field(min_length=15, max_length=128)


class StudentInput(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    nim: str = Field(min_length=1, max_length=100)
    name: str = Field(min_length=1, max_length=120)

    @field_validator("nim", "name")
    @classmethod
    def printable(cls, value):
        if not value.isprintable():
            raise ValueError("Masukan tidak valid.")
        return value


def make_router(connect=open_database, mobile_demo=False, recognition=False, engine=None):
    router = APIRouter(prefix="/api/v1")
    attempts = deque()
    lock = Lock()
    slots = BoundedSemaphore(2)
    dummy = HASHER.hash(token())

    @contextmanager
    def limited():
        # Satu proses API; batasi total operasi hash, termasuk akun tak dikenal.
        with lock:
            now = monotonic()
            while attempts and attempts[0] <= now - 60:
                attempts.popleft()
            if len(attempts) >= 20:
                raise HTTPException(429, "Terlalu banyak percobaan. Coba lagi nanti.")
            attempts.append(now)
        if not slots.acquire(blocking=False):
            raise HTTPException(429, "Coba lagi nanti.")
        try:
            yield
        finally:
            slots.release()

    def guard(request: Request):
        # Header non-safelisted mewajibkan preflight lintas origin. Jangan aktifkan CORS.
        if request.headers.get("X-UAS-Action") != "1":
            raise HTTPException(403, "Permintaan tidak diizinkan.")

    def current(request: Request):
        raw = request.cookies.get(COOKIE, "")
        if len(raw) != 43:
            raise HTTPException(401, "Silakan masuk.")
        with connect() as db:
            row = db.execute("""
                SELECT a.id, a.role, a.student_id, a.username, s.name, s.nim
                FROM account_sessions t JOIN accounts a ON a.id=t.account_id
                LEFT JOIN students s ON s.id=a.student_id
                WHERE t.token_hash=%s AND t.expires_at>now() AND a.status='active'
            """, (digest(raw),)).fetchone()
        if not row:
            raise HTTPException(401, "Sesi berakhir. Silakan masuk.")
        return row

    def admin(row=Depends(current)):
        if row["role"] != "admin":
            raise HTTPException(403, "Akses admin diperlukan.")
        return row

    @router.post("/auth/login", dependencies=[Depends(guard)])
    def login(data: Login, request: Request, response: Response):
        identifier = data.identifier.strip()
        if data.role == "admin":
            identifier = identifier.lower()
        with limited(), connect() as db:
            row = db.execute("""
                SELECT a.id, a.role, a.student_id, a.username, a.password_hash, a.status, s.name, s.nim
                FROM accounts a LEFT JOIN students s ON s.id=a.student_id
                WHERE a.role=%s AND ((a.role='admin' AND a.username=%s) OR
                                     (a.role='student' AND s.nim=%s))
                FOR UPDATE OF a
            """, (data.role, identifier, identifier)).fetchone()
            valid = matches(row["password_hash"] if row and row["password_hash"] else dummy,
                            data.password.get_secret_value())
            if not row or row["status"] != "active" or not valid:
                raise credentials_error()
            raw = token()
            db.execute("DELETE FROM account_sessions WHERE expires_at<=now() OR token_hash=%s",
                       (digest(request.cookies.get(COOKIE, "")),))
            db.execute("INSERT INTO account_sessions(token_hash,account_id,expires_at) VALUES (%s,%s,now()+interval '8 hours')",
                       (digest(raw), row["id"]))
        response.set_cookie(COOKIE, raw, max_age=SESSION_SECONDS, secure=True, httponly=True,
                            samesite="strict", path="/")
        response.headers["Cache-Control"] = "no-store"
        return public_account(row)

    @router.get("/auth/me")
    def me(response: Response, row=Depends(current)):
        response.headers["Cache-Control"] = "no-store"
        return public_account(row)

    @router.get("/dashboard")
    def dashboard(response: Response, row=Depends(current)):
        response.headers["Cache-Control"] = "no-store"
        with connect() as db:
            day = db.execute("SELECT (now() AT TIME ZONE 'Asia/Makassar')::date AS day").fetchone()["day"]
            if row["role"] == "admin":
                counts = db.execute("""
                    SELECT count(*) AS students,
                        count(*) FILTER (WHERE a.status='active') AS active,
                        count(*) FILTER (WHERE a.status='pending') AS pending
                    FROM students s LEFT JOIN accounts a ON a.student_id=s.id
                """).fetchone()
                present = db.execute("""
                    SELECT count(*) AS total FROM attendance
                    WHERE recorded_at >= (%s::date::timestamp AT TIME ZONE 'Asia/Makassar')
                      AND recorded_at < ((%s::date+1)::timestamp AT TIME ZONE 'Asia/Makassar')
                """, (day, day)).fetchone()["total"]
                return {"account": public_account(row), "date": day, **counts, "present": present}
            record = db.execute("""
                SELECT recorded_at FROM attendance WHERE student_id=%s
                  AND recorded_at >= (%s::date::timestamp AT TIME ZONE 'Asia/Makassar')
                  AND recorded_at < ((%s::date+1)::timestamp AT TIME ZONE 'Asia/Makassar')
            """, (row["student_id"], day, day)).fetchone()
        return {"account": public_account(row), "date": day,
                "recorded_at": record["recorded_at"] if record else None}

    def attendance_day(day: str = Query(alias="date", pattern=r"^\d{4}-\d{2}-\d{2}$")):
        try:
            return date.fromisoformat(day)
        except ValueError:
            raise HTTPException(422, "Tanggal tidak valid.") from None

    @router.get("/admin/attendance", dependencies=[Depends(admin)])
    def admin_attendance(response: Response, day=Depends(attendance_day),
                         offset: int = Query(0, ge=0, le=1000000)):
        response.headers["Cache-Control"] = "no-store"
        with connect() as db:
            rows = db.execute("""
                SELECT a.id::text AS attendance_id, s.name, s.nim, a.recorded_at, a.confidence FROM attendance a
                JOIN students s ON s.id=a.student_id
                WHERE a.recorded_at >= (%s::date::timestamp AT TIME ZONE 'Asia/Makassar')
                  AND a.recorded_at < ((%s::date+1)::timestamp AT TIME ZONE 'Asia/Makassar')
                ORDER BY a.recorded_at DESC, a.id DESC LIMIT 26 OFFSET %s
            """, (day, day, offset)).fetchall()
        return {"date": day, "items": rows[:25], "has_more": len(rows) > 25}

    @router.delete("/admin/attendance/{attendance_id}", dependencies=[Depends(guard), Depends(admin)])
    def delete_attendance(response: Response, attendance_id: int = Path(gt=0, le=2**63-1)):
        response.headers["Cache-Control"] = "no-store"
        with connect() as db:
            deleted = db.execute("DELETE FROM attendance WHERE id=%s RETURNING id", (attendance_id,)).fetchone()
        if not deleted:
            raise HTTPException(404, "Catatan kehadiran tidak ditemukan.")
        return {"ok": True}

    @router.get("/me/attendance")
    def personal_attendance(response: Response, row=Depends(current), day=Depends(attendance_day)):
        if row["role"] != "student":
            raise HTTPException(403, "Akses mahasiswa diperlukan.")
        response.headers["Cache-Control"] = "no-store"
        with connect() as db:
            records = db.execute("""
                SELECT recorded_at FROM attendance WHERE student_id=%s
                  AND recorded_at >= (%s::date::timestamp AT TIME ZONE 'Asia/Makassar')
                  AND recorded_at < ((%s::date+1)::timestamp AT TIME ZONE 'Asia/Makassar')
            """, (row["student_id"], day, day)).fetchall()
        return {"date": day, "items": records}

    @router.post("/auth/logout", dependencies=[Depends(guard)])
    def logout(request: Request, response: Response):
        raw = request.cookies.get(COOKIE, "")
        if len(raw) == 43:
            with connect() as db:
                db.execute("DELETE FROM account_sessions WHERE token_hash=%s", (digest(raw),))
        response.delete_cookie(COOKIE, path="/", secure=True, httponly=True, samesite="strict")
        return {"ok": True}

    @router.get("/admin/students", dependencies=[Depends(admin)])
    def list_students(response: Response, q: str = Query("", max_length=120),
                      offset: int = Query(0, ge=0, le=1000000)):
        response.headers["Cache-Control"] = "no-store"
        with connect() as db:
            rows = db.execute("""
                SELECT s.id AS student_id,s.nim,s.name,coalesce(a.status,'unregistered') AS status
                FROM students s LEFT JOIN accounts a ON a.student_id=s.id
                WHERE strpos(lower(s.nim),lower(%s))>0 OR strpos(lower(s.name),lower(%s))>0
                ORDER BY s.id LIMIT 26 OFFSET %s
            """, (q.strip(), q.strip(), offset)).fetchall()
        return {"items": rows[:25], "has_more": len(rows)>25}

    @router.post("/admin/students", status_code=201, dependencies=[Depends(guard), Depends(admin)])
    def create_student(data: StudentInput):
        with connect() as db:
            row = db.execute("""
                INSERT INTO students(nim,name) VALUES (%s,%s)
                ON CONFLICT(nim) DO NOTHING RETURNING id AS student_id,nim,name
            """, (data.nim,data.name)).fetchone()
            if not row:
                raise HTTPException(409, "NIM sudah digunakan.")
        return {**row,"status":"unregistered"}

    def lock_student(db, student_id):
        row = db.execute("SELECT id,nim FROM students WHERE id=%s FOR UPDATE", (student_id,)).fetchone()
        if not row:
            raise HTTPException(404, "Mahasiswa tidak ditemukan.")
        return row

    def revoke(db, account_id):
        db.execute("DELETE FROM account_sessions WHERE account_id=%s", (account_id,))
        db.execute("DELETE FROM account_tokens WHERE account_id=%s", (account_id,))

    @router.delete("/admin/students/{student_id}", dependencies=[Depends(guard), Depends(admin)])
    def delete_student(response: Response, student_id: int = Path(gt=0, le=2**63-1)):
        response.headers["Cache-Control"] = "no-store"
        try:
            with connect() as db:
                lock_student(db, student_id)
                db.execute("DELETE FROM attendance WHERE student_id=%s", (student_id,))
                # FK cascade mencabut sesi/token akun dan menghapus face_profiles milik mahasiswa.
                db.execute("DELETE FROM accounts WHERE student_id=%s AND role='student'", (student_id,))
                db.execute("DELETE FROM students WHERE id=%s", (student_id,))
        except psycopg.errors.ForeignKeyViolation:
            raise HTTPException(409, "Mahasiswa masih terkait data lain. Penghapusan dibatalkan.") from None
        return {"ok": True}

    @router.patch("/admin/students/{student_id}", dependencies=[Depends(guard), Depends(admin)])
    def edit_student(data: StudentInput, student_id: int = Path(gt=0, le=2**63-1)):
        try:
            with connect() as db:
                old = lock_student(db, student_id)
                account = db.execute("SELECT id,status FROM accounts WHERE student_id=%s FOR UPDATE", (student_id,)).fetchone()
                if old["nim"] != data.nim and account:
                    revoke(db,account["id"])
                    db.execute("UPDATE accounts SET status='disabled',password_hash=NULL WHERE id=%s", (account["id"],))
                db.execute("UPDATE students SET nim=%s,name=%s WHERE id=%s", (data.nim,data.name,student_id))
        except psycopg.errors.UniqueViolation:
            raise HTTPException(409, "NIM sudah digunakan.") from None
        return {"ok":True}

    @router.post("/admin/students/{student_id}/disable", dependencies=[Depends(guard), Depends(admin)])
    def disable_student(student_id: int = Path(gt=0, le=2**63-1)):
        with connect() as db:
            lock_student(db,student_id)
            account = db.execute("SELECT id,status FROM accounts WHERE student_id=%s FOR UPDATE", (student_id,)).fetchone()
            if not account:
                raise HTTPException(409, "Akun belum dibuat.")
            revoke(db,account["id"])
            db.execute("UPDATE accounts SET status='disabled',password_hash=NULL WHERE id=%s", (account["id"],))
        return {"ok":True}

    def issue(student_id, purpose):
        with connect() as db:
            lock_student(db,student_id)
            if purpose == "activate":
                db.execute("INSERT INTO accounts(role,student_id) VALUES ('student',%s) ON CONFLICT(student_id) DO NOTHING",
                           (student_id,))
            row = db.execute("SELECT id,status FROM accounts WHERE student_id=%s FOR UPDATE", (student_id,)).fetchone()
            if purpose == "activate" and row and row["status"] == "disabled":
                revoke(db,row["id"])
                db.execute("UPDATE accounts SET status='pending',password_hash=NULL WHERE id=%s", (row["id"],))
                row["status"] = "pending"
            expected = "pending" if purpose == "activate" else "active"
            if not row or row["status"] != expected:
                raise HTTPException(409, "Status akun tidak sesuai.")
            raw = token()
            db.execute("""
                INSERT INTO account_tokens(token_hash,account_id,purpose,expires_at)
                VALUES (%s,%s,%s,now()+interval '24 hours')
                ON CONFLICT(account_id,purpose) DO UPDATE SET token_hash=excluded.token_hash,expires_at=excluded.expires_at
            """, (digest(raw), row["id"], purpose))
        path = "/aktivasi" if purpose == "activate" else "/aktivasi?purpose=reset"
        return {"link": path + "#" + raw, "purpose": purpose, "expires_in": 86400}

    @router.post("/admin/students/{student_id}/invitations", dependencies=[Depends(guard), Depends(admin)])
    def invite(response: Response, student_id: int = Path(gt=0, le=2**63-1)):
        response.headers["Cache-Control"] = "no-store"
        return issue(student_id, "activate")

    @router.post("/admin/students/{student_id}/reset", dependencies=[Depends(guard), Depends(admin)])
    def reset_request(response: Response, student_id: int = Path(gt=0, le=2**63-1)):
        response.headers["Cache-Control"] = "no-store"
        return issue(student_id, "reset")

    def exchange(data, purpose):
        with limited():
            encoded = password_hash(data.password.get_secret_value())
            hashed = digest(data.token.get_secret_value())
            with connect() as db:
                reference = db.execute("SELECT account_id FROM account_tokens WHERE token_hash=%s AND purpose=%s",
                                       (hashed, purpose)).fetchone()
                if not reference:
                    raise HTTPException(400, "Tautan tidak berlaku.")
                row = db.execute("SELECT id,status FROM accounts WHERE id=%s FOR UPDATE",
                                 (reference["account_id"],)).fetchone()
                expected = "pending" if purpose == "activate" else "active"
                if not row or row["status"] != expected:
                    raise HTTPException(400, "Tautan tidak berlaku.")
                taken = db.execute("""
                    DELETE FROM account_tokens WHERE token_hash=%s AND account_id=%s
                    AND purpose=%s AND expires_at>now() RETURNING account_id
                """, (hashed, row["id"], purpose)).fetchone()
                if not taken:
                    raise HTTPException(400, "Tautan tidak berlaku.")
                db.execute("UPDATE accounts SET password_hash=%s,status='active' WHERE id=%s", (encoded, row["id"]))
                db.execute("DELETE FROM account_sessions WHERE account_id=%s", (row["id"],))
                db.execute("DELETE FROM account_tokens WHERE account_id=%s", (row["id"],))
        return {"ok": True}

    @router.post("/auth/activate", dependencies=[Depends(guard)])
    def activate(data: Exchange):
        return exchange(data, "activate")

    @router.post("/auth/reset", dependencies=[Depends(guard)])
    def reset(data: Exchange):
        return exchange(data, "reset")

    if mobile_demo:
        from .mobile_enrollment import add_routes
        add_routes(router, connect, current, admin, guard, digest, token)
    if recognition:
        from .live_recognition import add_recognition_routes
        add_recognition_routes(router, connect, admin, guard, engine=engine)
    return router
