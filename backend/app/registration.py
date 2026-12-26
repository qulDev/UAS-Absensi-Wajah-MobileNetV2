"""Registrasi lokal untuk data sintetis. Tidak menerima gambar."""
import hashlib
import os
import secrets
from collections import deque
from contextlib import contextmanager
from datetime import timedelta
from threading import Lock
from time import monotonic
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, ConfigDict, Field, SecretStr, StrictBool

from .attendance_demo import add_attendance_routes
from .demo_store import MemoryStore, OPEN, PostgresStore, now

POSES = ["Hadap depan", "Sedikit ke kiri", "Sedikit ke kanan", "Sedikit ke atas", "Sedikit ke bawah"]
ADMIN = "__Host-demo-admin"
OWNER = "__Host-demo-owner"


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Login(Input):
    password: SecretStr


class Invite(Input):
    student_id: int = Field(gt=0, le=2**63-1, strict=True)


class Redeem(Input):
    token: str = Field(max_length=100)


class Consent(Input):
    accepted: StrictBool
    version: Literal["demo-v1"]


class Sample(Input):
    request_id: UUID
    result: Literal["ok", "buram", "kosong", "ganda"]


class Verify(Input):
    result: Literal["ok", "gagal"]


class Decision(Invite):
    decision: Literal["setujui", "tolak", "cabut", "batalkan"]
    checked: StrictBool


def digest(value):
    return hashlib.sha256(value.encode()).hexdigest()


def cookie(response, name, value, seconds):
    response.set_cookie(name, value, max_age=seconds, secure=True, httponly=True, samesite="strict")


def require(condition, message="Tahap pendaftaran sudah berubah. Muat ulang."):
    if not condition:
        raise HTTPException(409, message)


def view(row):
    count = len(row.sample_ids)
    return dict(id=row.id, code="••••" + row.code[-4:], status=row.status, count=count,
                pose=POSES[count // 4] if count < 20 else None, expires_at=row.expires_at)


def parse(value):
    parts = value.split(".")
    if len(parts) != 2 or not parts[0].isascii() or not parts[0].isdigit() or len(parts[0]) > 19:
        raise HTTPException(401, "Undangan atau sesi tidak berlaku.")
    student_id = int(parts[0])
    if not 0 < student_id < 2**63:
        raise HTTPException(401, "Undangan atau sesi tidak berlaku.")
    return student_id


def make_router(mode):
    store = MemoryStore() if mode == "memory" else PostgresStore()
    sessions = {}
    limits = {"login": deque(), "other": deque()}
    lock = Lock()

    def guard(request: Request, response: Response):
        response.headers["Cache-Control"] = "no-store"
        if request.headers.get("x-demo-action") != "1" or request.headers.get("sec-fetch-site") == "cross-site":
            raise HTTPException(403, "Permintaan ditolak.")
        if (request.method == "POST" and request.url.path != "/api/attendance/scan"
                and request.headers.get("content-type", "").split(";")[0] != "application/json"):
            raise HTTPException(415, "Hanya JSON simulasi yang diterima.")
        login = request.url.path.endswith("/login")
        with lock:
            window = limits["login" if login else "other"]
            t = monotonic()
            while window and window[0] <= t - 60:
                window.popleft()
            if len(window) >= (10 if login else 240):
                raise HTTPException(429, "Terlalu banyak permintaan. Coba lagi dalam satu menit.")
            window.append(t)

    router = APIRouter(prefix="/api", dependencies=[Depends(guard)])

    def admin(request: Request):
        key = digest(request.cookies.get(ADMIN, ""))
        with lock:
            if sessions.get(key, 0) <= monotonic():
                raise HTTPException(401, "Silakan masuk sebagai admin.")
        return key

    @router.post("/login")
    def login(data: Login, response: Response):
        password = os.getenv("DEMO_ADMIN_PASSWORD", "")
        if len(password) < 12:
            raise HTTPException(503, "Sandi demo belum dikonfigurasi.")
        if not secrets.compare_digest(password.encode(), data.password.get_secret_value().encode()):
            raise HTTPException(401, "Sandi tidak sesuai.")
        value = secrets.token_urlsafe(32)
        with lock:
            for key in list(sessions):
                if sessions[key] <= monotonic():
                    del sessions[key]
            sessions[digest(value)] = monotonic() + 3600
        cookie(response, ADMIN, value, 3600)
        return {"ok": True}

    @router.delete("/login")
    def logout(response: Response, key=Depends(admin)):
        with lock:
            sessions.pop(key, None)
        cookie(response, ADMIN, "", 0)
        return {"ok": True}

    @router.get("/admin/enrollments")
    def students(_=Depends(admin)):
        return store.students()

    @router.post("/admin/students")
    def create_student(_=Depends(admin)):
        return store.create()

    @router.post("/enrollment-invitations")
    def invite(data: Invite, _=Depends(admin)):
        with store.edit(data.student_id) as row:
            require(row.summary()["status"] not in OPEN | {"disetujui_demo"},
                    "Masih ada undangan, proses, atau persetujuan yang berlaku.")
            token = f"{row.student_id}.{secrets.token_urlsafe(32)}"
            row.issue(digest(token))
            return {"link": "/register#" + token}

    @router.post("/enrollments/redeem")
    def redeem(data: Redeem, response: Response):
        with store.edit(parse(data.token)) as row:
            if row.status != "diundang" or row.expired() or not secrets.compare_digest(
                    row.token_hash, digest(data.token)):
                raise HTTPException(401, "Undangan sudah digunakan atau tidak berlaku.")
            value = f"{row.student_id}.{secrets.token_urlsafe(32)}"
            row.session_hash = digest(value)
            row.redeemed_at = now()
            row.expires_at = now() + timedelta(minutes=15)
            row.status = "menunggu_persetujuan"
            cookie(response, OWNER, value, 87300)
            return view(row)

    @contextmanager
    def owner(request):
        value = request.cookies.get(OWNER, "")
        with store.edit(parse(value)) as row:
            if row.expired() or not row.session_hash or not secrets.compare_digest(row.session_hash, digest(value)):
                raise HTTPException(401, "Sesi berakhir. Minta undangan baru kepada admin.")
            if request.method != "GET":
                require(request.headers.get("x-enrollment") == str(row.id),
                        "Sesi di browser berubah. Periksa kembali identitas.")
            yield row

    @router.get("/enrollments/current")
    def current(request: Request):
        with owner(request) as row:
            return view(row)

    @router.post("/enrollments/current/consent")
    def consent(request: Request, data: Consent):
        with owner(request) as row:
            require(row.status == "menunggu_persetujuan" and data.accepted, "Persetujuan diperlukan.")
            row.consent_at, row.consent_version = now(), data.version
            row.status = "mengambil_sampel"
            return view(row)

    @router.post("/enrollments/current/samples")
    def sample(request: Request, data: Sample):
        with owner(request) as row:
            if data.request_id in row.sample_ids:
                return view(row)
            require(row.status == "mengambil_sampel" and row.consent_at)
            if data.result != "ok":
                raise HTTPException(422, {"buram": "Tahan posisi dan coba lagi.",
                                          "kosong": "Posisikan wajah di tengah bingkai.",
                                          "ganda": "Pastikan hanya satu wajah terlihat."}[data.result])
            row.sample_ids.append(data.request_id)
            if len(row.sample_ids) == 20:
                row.status = "verifikasi"
            return view(row)

    @router.post("/enrollments/current/verify")
    def verify(request: Request, data: Verify):
        with owner(request) as row:
            require(row.status == "verifikasi")
            row.attempts += 1
            if data.result == "ok":
                row.status = "menunggu_admin"
                row.expires_at = now() + timedelta(days=1)
            elif row.attempts >= 3:
                row.status = "ditolak"
                row.sample_ids.clear()
            return {**view(row), "remaining": 3 - row.attempts}

    @router.delete("/enrollments/current")
    def cancel(request: Request, response: Response):
        with owner(request) as row:
            require(row.status in OPEN)
            row.status, row.session_hash = "dibatalkan", None
            row.sample_ids.clear()
            cookie(response, OWNER, "", 0)
            return view(row)

    @router.post("/admin/enrollments/{enrollment_id}/decision")
    def decide(enrollment_id: UUID, data: Decision, _=Depends(admin)):
        with store.edit(data.student_id) as row:
            require(row.id == enrollment_id)
            if data.decision == "batalkan":
                require(row.status == "diundang")
                row.status = "dibatalkan"
            elif data.decision == "cabut":
                require(row.status == "disetujui_demo")
                row.status = "dicabut"
            else:
                require(row.status == "menunggu_admin" and not row.expired())
                require(data.decision != "setujui" or data.checked, "Konfirmasi identitas contoh dahulu.")
                row.status = "disetujui_demo" if data.decision == "setujui" else "ditolak"
            row.decided_at, row.decided_by = now(), "operator_demo"
            row.sample_ids.clear()
            return row.summary()

    add_attendance_routes(router, admin, store)
    return router

