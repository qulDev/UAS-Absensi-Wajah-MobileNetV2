"""Registrasi akun sintetis lokal; tidak terhubung ke inferensi atau absensi."""
import os
import secrets
from contextlib import contextmanager
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from typing import Literal
from uuid import UUID, uuid4

from fastapi import Depends, HTTPException, Path, Query, Response
from pydantic import BaseModel, ConfigDict, Field, SecretStr, StrictBool

OPEN = {"diundang", "menunggu_persetujuan", "mengambil_sampel", "verifikasi", "menunggu_admin"}
POSES = ("Hadap depan", "Sedikit ke kiri", "Sedikit ke kanan", "Sedikit ke atas", "Sedikit ke bawah")
COUNT = 20


def enabled():
    return (os.getenv("APP_ENV") != "server" and os.getenv("ACCOUNTS_ENABLED") == "1"
            and os.getenv("MOBILE_ENROLLMENT_DEMO") == "1")


def now():
    return datetime.now(timezone.utc)


def require(condition, message="Tahap registrasi berubah. Perbarui status."):
    if not condition:
        raise HTTPException(409, message)


class StrictBody(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Redeem(StrictBody):
    token: SecretStr = Field(min_length=43, max_length=43)


class Process(StrictBody):
    enrollment_id: UUID


class Consent(Process):
    accepted: StrictBool
    version: Literal["mobile-demo-v1"]


class Sample(Process):
    request_id: UUID
    result: Literal["ok", "buram", "kosong", "ganda"]


class Verify(Process):
    request_id: UUID
    result: Literal["ok", "gagal"]


class Decision(Process):
    decision: Literal["setujui", "tolak", "batalkan"]
    checked: StrictBool = False


@dataclass
class Enrollment:
    account_id: int
    id: UUID
    status: str
    expires_at: datetime
    token_hash: str | None
    consent_at: datetime | None = None
    sample_ids: list[UUID] = field(default_factory=list)
    verify_ids: list[UUID] = field(default_factory=list)
    decided_at: datetime | None = None
    decided_by: int | None = None

    def view(self):
        status = self.status
        if status in OPEN and self.expires_at <= now():
            status = "kedaluwarsa"
        count = COUNT if status == "disetujui_demo" else len(self.sample_ids)
        return {"simulation": True, "id": self.id, "status": status,
                "count": count, "target": COUNT, "pose": POSES[count // 4] if count < COUNT and status == "mengambil_sampel" else None,
                "remaining": 3 - len(self.verify_ids), "expires_at": self.expires_at}

    def redeem(self, hashed):
        if (self.view()["status"] != "diundang" or not self.token_hash
                or not secrets.compare_digest(self.token_hash, hashed)):
            raise HTTPException(400, "Undangan tidak berlaku.")
        self.token_hash = None
        self.status = "menunggu_persetujuan"
        self.expires_at = now() + timedelta(minutes=15)

    def consent(self, data):
        require(self.view()["status"] == "menunggu_persetujuan")
        if not data.accepted:
            self.close("dibatalkan")
            return
        self.consent_at = now()
        self.status = "mengambil_sampel"

    def sample(self, data):
        if data.request_id in self.sample_ids:
            return
        require(self.view()["status"] == "mengambil_sampel" and self.consent_at is not None)
        if data.result != "ok":
            raise HTTPException(422, "Sampel contoh tidak diterima.")
        self.sample_ids.append(data.request_id)
        if len(self.sample_ids) == COUNT:
            self.status = "verifikasi"

    def verify(self, data):
        if data.request_id in self.verify_ids:
            return
        require(self.view()["status"] == "verifikasi" and len(self.sample_ids) == COUNT)
        self.verify_ids.append(data.request_id)
        if data.result == "ok":
            self.status = "menunggu_admin"
            self.expires_at = now() + timedelta(days=1)
        elif len(self.verify_ids) == 3:
            self.close("ditolak")

    def close(self, status):
        self.status = status
        self.token_hash = None
        self.sample_ids.clear()

    def cancel(self):
        require(self.view()["status"] in OPEN)
        self.close("dibatalkan")

    def decide(self, data, admin_id):
        if data.decision == "batalkan":
            self.cancel()
        else:
            require(self.view()["status"] == "menunggu_admin")
            require(data.decision != "setujui" or data.checked, "Konfirmasi simulasi diperlukan.")
            self.close("disetujui_demo" if data.decision == "setujui" else "ditolak")
        self.decided_by, self.decided_at = admin_id, now()


def view(row):
    return row.view() if row else {"simulation": True, "id": None, "status": "baru",
                                   "count": 0, "target": COUNT, "pose": None,
                                   "remaining": 3, "expires_at": None}


def add_routes(router, connect, current, admin, guard, digest, token):
    """Gunakan sesi akun yang sama; hanya akun uji TEST-* yang memenuhi syarat."""
    def student(row=Depends(current)):
        if row["role"] != "student" or not row["nim"].startswith("TEST-"):
            raise HTTPException(403, "Gunakan akun mahasiswa contoh (NIM TEST-*).")
        return row

    def lock_account(db, account_id):
        account = db.execute("""
            SELECT a.id FROM accounts a JOIN students s ON s.id=a.student_id
            WHERE a.id=%s AND a.role='student' AND a.status='active' AND s.nim LIKE 'TEST-%%'
            FOR UPDATE OF a
        """, (account_id,)).fetchone()
        if not account:
            raise HTTPException(404, "Akun mahasiswa contoh aktif tidak ditemukan.")

    def read(db, account_id):
        row = db.execute("SELECT * FROM mobile_enrollment_demo WHERE account_id=%s", (account_id,)).fetchone()
        return Enrollment(**row) if row else None

    def save(db, row):
        db.execute("""
            UPDATE mobile_enrollment_demo SET status=%s,expires_at=%s,token_hash=%s,consent_at=%s,
              sample_ids=%s,verify_ids=%s,decided_at=%s,decided_by=%s WHERE account_id=%s AND id=%s
        """, (row.status, row.expires_at, row.token_hash, row.consent_at, row.sample_ids,
              row.verify_ids, row.decided_at, row.decided_by, row.account_id, row.id))

    @contextmanager
    def edit(account_id, enrollment_id=None):
        with connect() as db:
            lock_account(db, account_id)
            row = read(db, account_id)
            require(row is not None and (enrollment_id is None or row.id == enrollment_id))
            yield row
            save(db, row)

    @router.get("/me/face-enrollment")
    def status(response: Response, owner=Depends(student)):
        response.headers["Cache-Control"] = "no-store"
        with connect() as db:
            return view(read(db, owner["id"]))

    @router.post("/me/face-enrollment/redeem", dependencies=[Depends(guard)])
    def redeem(data: Redeem, owner=Depends(student)):
        with connect() as db:
            lock_account(db, owner["id"])
            row = read(db, owner["id"])
            if not row:
                raise HTTPException(400, "Undangan tidak berlaku.")
            row.redeem(digest(data.token.get_secret_value()))
            save(db, row)
            return view(row)

    @router.post("/me/face-enrollment/consent", dependencies=[Depends(guard)])
    def consent(data: Consent, owner=Depends(student)):
        with edit(owner["id"], data.enrollment_id) as row:
            row.consent(data)
            return view(row)

    @router.post("/me/face-enrollment/sample", dependencies=[Depends(guard)])
    def sample(data: Sample, owner=Depends(student)):
        with edit(owner["id"], data.enrollment_id) as row:
            row.sample(data)
            return view(row)

    @router.post("/me/face-enrollment/verify", dependencies=[Depends(guard)])
    def verify(data: Verify, owner=Depends(student)):
        with edit(owner["id"], data.enrollment_id) as row:
            row.verify(data)
            return view(row)

    @router.post("/me/face-enrollment/cancel", dependencies=[Depends(guard)])
    def cancel(data: Process, owner=Depends(student)):
        with edit(owner["id"], data.enrollment_id) as row:
            row.cancel()
            return view(row)

    @router.get("/admin/face-enrollments", dependencies=[Depends(admin)])
    def listing(response: Response, q: str = Query("", max_length=120), offset: int = Query(0, ge=0, le=1000000)):
        response.headers["Cache-Control"] = "no-store"
        with connect() as db:
            rows = db.execute("""
                SELECT a.id AS account_id,s.name,s.nim,e.id,e.status,e.expires_at,
                    coalesce(cardinality(e.sample_ids),0) AS count
                FROM accounts a JOIN students s ON s.id=a.student_id
                LEFT JOIN mobile_enrollment_demo e ON e.account_id=a.id
                WHERE a.role='student' AND a.status='active' AND s.nim LIKE 'TEST-%%'
                AND (strpos(lower(s.nim),lower(%s))>0 OR strpos(lower(s.name),lower(%s))>0)
                ORDER BY a.id LIMIT 26 OFFSET %s
            """, (q.strip(), q.strip(), offset)).fetchall()
        for row in rows:
            if row["id"] is None:
                row["status"] = "baru"
            elif row["status"] in OPEN and row["expires_at"] <= now():
                row["status"] = "kedaluwarsa"
            elif row["status"] == "disetujui_demo":
                row["count"] = COUNT
        return {"simulation": True, "items": rows[:25], "has_more": len(rows) > 25}

    @router.post("/admin/face-enrollments/{account_id}/invite", dependencies=[Depends(guard), Depends(admin)])
    def invite(response: Response, account_id: int = Path(gt=0, le=2**63-1)):
        response.headers["Cache-Control"] = "no-store"
        with connect() as db:
            lock_account(db, account_id)
            row = read(db, account_id)
            require(row is None or row.view()["status"] not in OPEN, "Masih ada proses yang berlaku.")
            raw = token()
            db.execute("DELETE FROM mobile_enrollment_demo WHERE account_id=%s", (account_id,))
            db.execute("""
                INSERT INTO mobile_enrollment_demo(account_id,id,status,expires_at,token_hash)
                VALUES (%s,%s,'diundang',%s,%s)
            """, (account_id, uuid4(), now() + timedelta(days=1), digest(raw)))
        return {"simulation": True, "link": "/mahasiswa/registrasi-wajah#" + raw}

    @router.post("/admin/face-enrollments/{account_id}/decision", dependencies=[Depends(guard)])
    def decide(data: Decision, account_id: int = Path(gt=0, le=2**63-1), actor=Depends(admin)):
        with edit(account_id, data.enrollment_id) as row:
            row.decide(data, actor["id"])
            return view(row)
