"""Endpoint registrasi wajah (admin) dan absensi live (admin + kiosk publik) di /api/v1."""
from collections import deque
from dataclasses import dataclass, field
from datetime import datetime, timezone
from hashlib import sha256
from threading import Lock
from time import monotonic
from uuid import UUID, uuid4

from fastapi import Depends, HTTPException, Path, Query, Request, Response
import numpy as np
from psycopg.rows import tuple_row
from pydantic import BaseModel, ConfigDict, Field, StrictBool
from starlette.concurrency import run_in_threadpool
from starlette.requests import ClientDisconnect

from .attendance_store import record_daily
from .recognition import (
    EngineUnavailableError,
    MAX_BYTES,
    RecognitionEngine,
    build_reference,
    decode_image,
    match_profile,
    pack_reference,
    unpack_reference,
)

POSES = (
    "Hadap depan",
    "Sedikit ke kiri",
    "Sedikit ke kanan",
    "Sedikit ke atas atau bawah",
)
ENROLL_TTL = 600
SCAN_TTL = 900
PUBLIC_SCAN_TTL = 300
MAX_PUBLIC_SESSIONS = 20
PUBLIC_SCAN_LIMIT_PER_MIN = 240
STREAK_GAP_SECONDS = 10.0

MESSAGES = {
    "hadir": "Kehadiran berhasil dicatat.",
    "sudah_absen": "Mahasiswa sudah absen hari ini.",
    "tidak_dikenali": "Wajah tidak dikenali.",
    "tanpa_wajah": "Tidak ada wajah terdeteksi. Posisikan wajah di tengah bingkai.",
    "banyak_wajah": "Lebih dari satu wajah terdeteksi. Pastikan hanya satu orang di bingkai.",
}


class EnrollStart(BaseModel):
    model_config = ConfigDict(extra="forbid")
    student_id: int = Field(gt=0, le=2**63 - 1, strict=True)
    consent_accepted: StrictBool


@dataclass
class EnrollSession:
    owner_id: int
    student_id: int
    name: str
    nim: str
    consent_at: datetime
    target: int
    expires: float
    samples: list[np.ndarray] = field(default_factory=list)
    sample_hashes: set[bytes] = field(default_factory=set)
    processing: bool = False

    def pose(self) -> str | None:
        if len(self.samples) >= self.target:
            return None
        index = min(len(self.samples) * len(POSES) // self.target, len(POSES) - 1)
        return POSES[index]


@dataclass
class ScanSession:
    owner_id: int | None
    expires: float
    candidate_id: int | None = None
    streak: int = 0
    last_match: float = 0.0
    processing: bool = False

    def reset(self):
        self.candidate_id = None
        self.streak = 0
        self.last_match = 0.0

    def push(self, student_id: int, required: int) -> tuple[int, bool]:
        t = monotonic()
        if self.candidate_id != student_id or t - self.last_match > STREAK_GAP_SECONDS:
            self.reset()
        self.candidate_id = student_id
        self.streak += 1
        self.last_match = t
        return self.streak, self.streak >= required


async def read_frame(request: Request) -> tuple[bytes, str]:
    content_type = request.headers.get("content-type", "").split(";")[0].strip().lower()
    if content_type not in {"image/jpeg", "image/png"}:
        raise HTTPException(415, "Gunakan gambar JPEG atau PNG.")
    length = request.headers.get("content-length")
    if length:
        try:
            size = int(length)
        except ValueError:
            raise HTTPException(422, "Ukuran permintaan tidak valid.") from None
        if size < 0:
            raise HTTPException(422, "Ukuran permintaan tidak valid.")
        if size > MAX_BYTES:
            raise HTTPException(413, "Ukuran gambar melebihi 2 MiB.")
    data = bytearray()
    async for chunk in request.stream():
        if len(data) + len(chunk) > MAX_BYTES:
            raise HTTPException(413, "Ukuran gambar melebihi 2 MiB.")
        data.extend(chunk)
    return bytes(data), content_type


def add_recognition_routes(router, connect, admin, guard, engine: RecognitionEngine | None = None):
    engine = engine or RecognitionEngine()
    engine.start_preload()
    lock = Lock()
    enroll_sessions: dict[UUID, EnrollSession] = {}
    scan_sessions: dict[UUID, ScanSession] = {}
    public_sessions: dict[UUID, ScanSession] = {}
    public_hits: deque[float] = deque()

    def config():
        return engine.config

    def _profile_count() -> int:
        cfg = config()
        with connect() as db:
            row = db.execute(
                """
                SELECT count(*) AS total FROM face_profiles p
                WHERE p.pipeline_version = %s AND NOT EXISTS (
                    SELECT 1 FROM accounts a
                    WHERE a.student_id = p.student_id AND a.status = 'disabled'
                )
                """,
                (cfg.pipeline_version,),
            ).fetchone()
        return row["total"] if row else 0

    def _check_public_rate():
        with lock:
            now_mono = monotonic()
            while public_hits and public_hits[0] <= now_mono - 60:
                public_hits.popleft()
            if len(public_hits) >= PUBLIC_SCAN_LIMIT_PER_MIN:
                raise HTTPException(429, "Terlalu banyak permintaan pemindaian. Tunggu sebentar.")
            public_hits.append(now_mono)

    def _get_enroll(session_id: UUID, owner_id: int) -> EnrollSession:
        session = enroll_sessions.get(session_id)
        if not session or session.owner_id != owner_id or session.expires <= monotonic():
            enroll_sessions.pop(session_id, None)
            raise HTTPException(404, "Sesi registrasi wajah tidak berlaku atau sudah berakhir.")
        return session

    def _get_scan(store: dict[UUID, ScanSession], session_id: UUID, owner_id: int | None) -> ScanSession:
        session = store.get(session_id)
        if not session or session.owner_id != owner_id or session.expires <= monotonic():
            store.pop(session_id, None)
            raise HTTPException(404, "Sesi pemindaian tidak berlaku atau sudah berakhir.")
        return session

    async def _run_scan(store: dict[UUID, ScanSession], session_id: UUID, owner_id: int | None, request: Request):
        def begin():
            with lock:
                session = _get_scan(store, session_id, owner_id)
                if session.processing:
                    raise HTTPException(409, "Satu frame masih diproses.")
                session.processing = True
                return session

        def finish(session: ScanSession, reset: bool):
            with lock:
                session.processing = False
                if reset:
                    session.reset()

        session = await run_in_threadpool(begin)
        reset_needed = False
        try:
            try:
                raw, content_type = await read_frame(request)
                rgb = await run_in_threadpool(decode_image, raw, content_type)
            except (HTTPException, ClientDisconnect):
                reset_needed = True
                raise
            try:
                status_code, feature = await run_in_threadpool(engine.extract, rgb)
            except EngineUnavailableError:
                reset_needed = True
                raise HTTPException(503, "Model pengenalan belum siap.") from None

            def evaluate():
                cfg = config()
                with lock:
                    current = _get_scan(store, session_id, owner_id)
                    if status_code != "ok" or feature is None:
                        current.reset()
                        return {
                            "status": status_code,
                            "message": MESSAGES.get(status_code, "Wajah tidak valid."),
                            "streak": 0,
                            "required": cfg.stable_frames,
                            "score": None,
                        }
                    with connect() as db:
                        rows = db.execute(
                            """
                            SELECT p.student_id, s.name, s.nim, p.embedding
                            FROM face_profiles p
                            JOIN students s ON s.id = p.student_id
                            WHERE p.pipeline_version = %s AND NOT EXISTS (
                                SELECT 1 FROM accounts a
                                WHERE a.student_id = p.student_id AND a.status = 'disabled'
                            )
                            ORDER BY p.student_id
                            """,
                            (cfg.pipeline_version,),
                        ).fetchall()
                        profiles = [
                            (r["student_id"], r["name"], r["nim"], unpack_reference(r["embedding"]))
                            for r in rows
                        ]
                        if not profiles:
                            current.reset()
                            return {
                                "status": "tidak_dikenali",
                                "message": "Belum ada profil wajah terdaftar yang kompatibel.",
                                "streak": 0,
                                "required": cfg.stable_frames,
                                "score": None,
                            }
                        matched, best_score = match_profile(feature, profiles, cfg.threshold)
                        rounded = round(best_score, 4) if best_score is not None else None
                        if matched is None:
                            current.reset()
                            return {
                                "status": "tidak_dikenali",
                                "message": MESSAGES["tidak_dikenali"],
                                "streak": 0,
                                "required": cfg.stable_frames,
                                "score": rounded,
                            }
                        student_id, name, nim = matched
                        streak, stable = current.push(student_id, cfg.stable_frames)
                        if not stable:
                            return {
                                "status": "belum_stabil",
                                "message": f"Wajah terdeteksi ({streak}/{cfg.stable_frames}). Tahan posisi sejenak.",
                                "streak": streak,
                                "required": cfg.stable_frames,
                                "score": rounded,
                            }
                        current.reset()
                        # Serialisasi dengan penonaktifan akun di accounts.py.
                        student = db.execute(
                            "SELECT id FROM students WHERE id = %s FOR UPDATE", (student_id,)
                        ).fetchone()
                        disabled = db.execute(
                            "SELECT 1 FROM accounts WHERE student_id = %s AND status = 'disabled'",
                            (student_id,),
                        ).fetchone()
                        if not student or disabled:
                            return {
                                "status": "tidak_dikenali",
                                "message": MESSAGES["tidak_dikenali"],
                                "streak": 0,
                                "required": cfg.stable_frames,
                                "score": None,
                            }
                        confidence = max(0.0, min(1.0, float(best_score)))
                        with db.cursor(row_factory=tuple_row) as cursor:
                            attendance_status, recorded_at = record_daily(
                                cursor, student_id, datetime.now(timezone.utc), confidence, demo=False
                            )
                        return {
                            "status": attendance_status,
                            "message": MESSAGES[attendance_status],
                            "name": name,
                            "nim": nim,
                            "recorded_at": recorded_at,
                            "streak": cfg.stable_frames,
                            "required": cfg.stable_frames,
                            "score": rounded,
                        }

            return await run_in_threadpool(evaluate)
        finally:
            await run_in_threadpool(finish, session, reset_needed)

    # --- Kiosk publik absensi wajah (tanpa login mahasiswa) ---

    @router.get("/public/attendance/status")
    def public_status(response: Response):
        response.headers["Cache-Control"] = "no-store"
        cfg = config()
        return {
            "enabled": True,
            "ready": engine.is_ready,
            "detector": cfg.detector,
            "threshold": cfg.threshold,
            "stable_frames": cfg.stable_frames,
            "enroll_target": cfg.enroll_target,
            "pipeline_version": cfg.pipeline_version,
            "enrolled_count": _profile_count(),
        }

    @router.post("/public/attendance/sessions", dependencies=[Depends(guard)])
    def start_public_scan(response: Response):
        response.headers["Cache-Control"] = "no-store"
        _check_public_rate()
        cfg = config()
        total = _profile_count()
        session_id = uuid4()
        with lock:
            now_mono = monotonic()
            for old_id in list(public_sessions):
                if public_sessions[old_id].expires <= now_mono:
                    public_sessions.pop(old_id, None)
            while len(public_sessions) >= MAX_PUBLIC_SESSIONS:
                oldest = min(public_sessions, key=lambda key: public_sessions[key].expires)
                public_sessions.pop(oldest, None)
            public_sessions[session_id] = ScanSession(owner_id=None, expires=now_mono + PUBLIC_SCAN_TTL)
        return {
            "session_id": session_id,
            "expires_in": PUBLIC_SCAN_TTL,
            "profile_count": total,
            "stable_frames": cfg.stable_frames,
            "threshold": cfg.threshold,
            "detector": cfg.detector,
            "ready": engine.is_ready,
        }

    @router.post("/public/attendance/sessions/{session_id}/scan", dependencies=[Depends(guard)])
    async def scan_public_frame(session_id: UUID, request: Request, response: Response):
        response.headers["Cache-Control"] = "no-store"
        _check_public_rate()
        return await _run_scan(public_sessions, session_id, None, request)

    @router.delete("/public/attendance/sessions/{session_id}", dependencies=[Depends(guard)])
    def stop_public_scan(session_id: UUID, response: Response):
        response.headers["Cache-Control"] = "no-store"
        with lock:
            _get_scan(public_sessions, session_id, None)
            public_sessions.pop(session_id, None)
        return {"ok": True}

    # --- Rute khusus admin (kelola profil, registrasi kamera, absensi admin) ---

    @router.get("/admin/recognition/status", dependencies=[Depends(admin)])
    def status(response: Response):
        response.headers["Cache-Control"] = "no-store"
        cfg = config()
        return {
            "enabled": True,
            "ready": engine.is_ready,
            "detector": cfg.detector,
            "threshold": cfg.threshold,
            "stable_frames": cfg.stable_frames,
            "enroll_target": cfg.enroll_target,
            "pipeline_version": cfg.pipeline_version,
            "enrolled_count": _profile_count(),
        }

    @router.get("/admin/face-profiles", dependencies=[Depends(admin)])
    def list_profiles(
        response: Response,
        q: str = Query("", max_length=120),
        offset: int = Query(0, ge=0, le=1_000_000),
    ):
        response.headers["Cache-Control"] = "no-store"
        version = config().pipeline_version
        needle = q.strip()
        with connect() as db:
            rows = db.execute(
                """
                SELECT s.id AS student_id, s.nim, s.name,
                       p.sample_count, p.updated_at, p.pipeline_version
                FROM students s
                LEFT JOIN face_profiles p ON p.student_id = s.id
                WHERE strpos(lower(s.nim), lower(%s)) > 0 OR strpos(lower(s.name), lower(%s)) > 0
                ORDER BY s.id
                LIMIT 26 OFFSET %s
                """,
                (needle, needle, offset),
            ).fetchall()
        items = [
            {
                "student_id": row["student_id"],
                "nim": row["nim"],
                "name": row["name"],
                "has_profile": row["sample_count"] is not None,
                "compatible": row["pipeline_version"] == version if row["pipeline_version"] else False,
                "sample_count": row["sample_count"] or 0,
                "updated_at": row["updated_at"],
            }
            for row in rows[:25]
        ]
        return {"items": items, "has_more": len(rows) > 25, "pipeline_version": version}

    @router.delete("/admin/face-profiles/{student_id}", dependencies=[Depends(guard), Depends(admin)])
    def delete_profile(response: Response, student_id: int = Path(gt=0, le=2**63 - 1)):
        response.headers["Cache-Control"] = "no-store"
        with connect() as db:
            deleted = db.execute(
                "DELETE FROM face_profiles WHERE student_id = %s RETURNING student_id",
                (student_id,),
            ).fetchone()
        if not deleted:
            raise HTTPException(404, "Profil wajah tidak ditemukan.")
        return {"ok": True}

    @router.post("/admin/face-enroll/sessions", dependencies=[Depends(guard)])
    def start_enroll(data: EnrollStart, response: Response, actor=Depends(admin)):
        response.headers["Cache-Control"] = "no-store"
        if not data.consent_accepted:
            raise HTTPException(422, "Persetujuan mahasiswa wajib dicentang sebelum registrasi.")
        with connect() as db:
            student = db.execute(
                "SELECT id, nim, name FROM students WHERE id = %s",
                (data.student_id,),
            ).fetchone()
        if not student:
            raise HTTPException(404, "Mahasiswa tidak ditemukan.")
        session_id = uuid4()
        cfg = config()
        session = EnrollSession(
            owner_id=actor["id"],
            student_id=student["id"],
            name=student["name"],
            nim=student["nim"],
            consent_at=datetime.now(timezone.utc),
            target=cfg.enroll_target,
            expires=monotonic() + ENROLL_TTL,
        )
        with lock:
            now_mono = monotonic()
            for old_id in list(enroll_sessions):
                old = enroll_sessions[old_id]
                if old.owner_id == actor["id"] or old.expires <= now_mono:
                    enroll_sessions.pop(old_id, None)
            enroll_sessions[session_id] = session
        return {
            "session_id": session_id,
            "student_id": session.student_id,
            "name": session.name,
            "nim": session.nim,
            "count": 0,
            "target": session.target,
            "pose": session.pose(),
            "expires_in": ENROLL_TTL,
        }

    async def _run_enroll_frame(
        session_id: UUID,
        request: Request,
        owner_id: int,
        verify: bool,
    ):
        def begin():
            with lock:
                session = _get_enroll(session_id, owner_id)
                if session.processing:
                    raise HTTPException(409, "Satu frame sedang diproses.")
                if verify and len(session.samples) < session.target:
                    raise HTTPException(409, "Lengkapi sampel sebelum verifikasi.")
                if not verify and len(session.samples) >= session.target:
                    raise HTTPException(409, "Sampel lengkap. Lanjutkan verifikasi wajah.")
                session.processing = True
                return session

        def finish(session: EnrollSession):
            with lock:
                session.processing = False

        session = await run_in_threadpool(begin)
        try:
            try:
                raw, content_type = await read_frame(request)
                rgb = await run_in_threadpool(decode_image, raw, content_type)
            except (HTTPException, ClientDisconnect):
                raise
            try:
                status_code, feature = await run_in_threadpool(engine.extract, rgb)
            except EngineUnavailableError:
                raise HTTPException(503, "Model pengenalan belum siap.") from None

            def commit_sample():
                with lock:
                    current = _get_enroll(session_id, owner_id)
                    if status_code != "ok" or feature is None:
                        return {
                            "accepted": False,
                            "completed": False,
                            "status": status_code,
                            "message": MESSAGES.get(status_code, "Wajah tidak valid."),
                            "count": len(current.samples),
                            "target": current.target,
                            "pose": current.pose(),
                        }
                    if not verify:
                        current.samples.append(feature)
                        current.sample_hashes.add(sha256(raw).digest())
                        count = len(current.samples)
                        ready = count == current.target
                        return {
                            "accepted": True,
                            "completed": False,
                            "status": "menunggu_verifikasi" if ready else "diterima",
                            "message": "Sampel lengkap. Hadap kamera dan ambil frame verifikasi baru."
                            if ready else f"Sampel {count}/{current.target} diterima.",
                            "count": count,
                            "target": current.target,
                            "pose": current.pose(),
                        }
                    count = len(current.samples)
                    if sha256(raw).digest() in current.sample_hashes:
                        return {
                            "accepted": False,
                            "completed": False,
                            "status": "verifikasi_gagal",
                            "message": "Gunakan frame baru untuk verifikasi. Ubah sedikit posisi wajah dan coba lagi.",
                            "count": count,
                            "target": current.target,
                            "pose": None,
                        }
                    reference = build_reference(current.samples)
                    matched, _ = match_profile(
                        feature, [(current.student_id, current.name, current.nim, reference)], config().threshold
                    )
                    if matched is None:
                        return {
                            "accepted": False,
                            "completed": False,
                            "status": "verifikasi_gagal",
                            "message": "Wajah verifikasi tidak cocok dengan sampel. Coba lagi atau batalkan sesi.",
                            "count": count,
                            "target": current.target,
                            "pose": None,
                        }
                    blob = pack_reference(reference)
                    version = config().pipeline_version
                    with connect() as db:
                        # Mahasiswa mungkin sudah dihapus ketika verifikasi masih berlangsung.
                        student = db.execute(
                            "SELECT id FROM students WHERE id = %s FOR KEY SHARE", (current.student_id,)
                        ).fetchone()
                        if not student:
                            current.samples.clear()
                            current.sample_hashes.clear()
                            enroll_sessions.pop(session_id, None)
                            raise HTTPException(404, "Mahasiswa tidak ditemukan.")
                        db.execute(
                            """
                            INSERT INTO face_profiles
                                (student_id, embedding, sample_count, pipeline_version, consent_at, updated_at, enrolled_by)
                            VALUES (%s, %s, %s, %s, %s, now(), %s)
                            ON CONFLICT (student_id) DO UPDATE SET
                                embedding = excluded.embedding,
                                sample_count = excluded.sample_count,
                                pipeline_version = excluded.pipeline_version,
                                consent_at = excluded.consent_at,
                                updated_at = now(),
                                enrolled_by = excluded.enrolled_by
                            """,
                            (current.student_id, blob, count, version, current.consent_at, owner_id),
                        )
                    current.samples.clear()
                    enroll_sessions.pop(session_id, None)
                    return {
                        "accepted": True,
                        "completed": True,
                        "status": "tersimpan",
                        "message": "Verifikasi berhasil. Profil wajah disimpan.",
                        "count": count,
                        "target": current.target,
                        "pose": None,
                    }

            return await run_in_threadpool(commit_sample)
        finally:
            await run_in_threadpool(finish, session)

    @router.post("/admin/face-enroll/sessions/{session_id}/frame", dependencies=[Depends(guard)])
    async def enroll_frame(session_id: UUID, request: Request, response: Response, actor=Depends(admin)):
        response.headers["Cache-Control"] = "no-store"
        return await _run_enroll_frame(session_id, request, actor["id"], verify=False)

    @router.post("/admin/face-enroll/sessions/{session_id}/verify", dependencies=[Depends(guard)])
    async def verify_enroll(session_id: UUID, request: Request, response: Response, actor=Depends(admin)):
        response.headers["Cache-Control"] = "no-store"
        return await _run_enroll_frame(session_id, request, actor["id"], verify=True)

    @router.delete("/admin/face-enroll/sessions/{session_id}", dependencies=[Depends(guard)])
    def cancel_enroll(session_id: UUID, response: Response, actor=Depends(admin)):
        response.headers["Cache-Control"] = "no-store"
        with lock:
            session = _get_enroll(session_id, actor["id"])
            session.samples.clear()
            enroll_sessions.pop(session_id, None)
        return {"ok": True}

    @router.post("/admin/attendance/sessions", dependencies=[Depends(guard)])
    def start_scan(response: Response, actor=Depends(admin)):
        response.headers["Cache-Control"] = "no-store"
        cfg = config()
        total = _profile_count()
        session_id = uuid4()
        with lock:
            now_mono = monotonic()
            for old_id in list(scan_sessions):
                old = scan_sessions[old_id]
                if old.owner_id == actor["id"] or old.expires <= now_mono:
                    scan_sessions.pop(old_id, None)
            scan_sessions[session_id] = ScanSession(owner_id=actor["id"], expires=now_mono + SCAN_TTL)
        return {
            "session_id": session_id,
            "expires_in": SCAN_TTL,
            "profile_count": total,
            "stable_frames": cfg.stable_frames,
            "threshold": cfg.threshold,
            "detector": cfg.detector,
            "ready": engine.is_ready,
        }

    @router.post("/admin/attendance/sessions/{session_id}/scan", dependencies=[Depends(guard)])
    async def scan_frame(
        session_id: UUID,
        request: Request,
        response: Response,
        actor=Depends(admin),
    ):
        response.headers["Cache-Control"] = "no-store"
        return await _run_scan(scan_sessions, session_id, actor["id"], request)

    @router.delete("/admin/attendance/sessions/{session_id}", dependencies=[Depends(guard)])
    def stop_scan(session_id: UUID, response: Response, actor=Depends(admin)):
        response.headers["Cache-Control"] = "no-store"
        with lock:
            _get_scan(scan_sessions, session_id, actor["id"])
            scan_sessions.pop(session_id, None)
        return {"ok": True}
