"""Pemindaian sintetis saja. Tidak memanggil model atau menulis attendance."""
from dataclasses import dataclass, field
from datetime import date
from io import BytesIO
from threading import Lock
from time import monotonic
from uuid import UUID, uuid4

from fastapi import Depends, Header, HTTPException, Request, Response
from PIL import Image
from starlette.concurrency import run_in_threadpool
from starlette.requests import ClientDisconnect

from .attendance_store import local_day
from .demo_store import now

MAX_BYTES = 2 * 1024 * 1024
SIZE = (64, 64)
FRAMES = {
    "dikenali": 32,
    "orang_lain": 64,
    "asing": 96,
    "kosong": 128,
    "ganda": 160,
    "model_gagal": 192,
}
MESSAGES = {
    "hadir": "Kehadiran contoh tercatat.",
    "sudah_absen": "Mahasiswa contoh sudah absen hari ini.",
    "tidak_dikenali": "Wajah contoh tidak dikenali.",
    "tanpa_wajah": "Tidak ada wajah dalam bingkai contoh.",
    "banyak_wajah": "Hanya satu wajah contoh yang diperbolehkan.",
    "belum_stabil": "Lanjutkan sampai tiga hasil contoh berurutan cocok.",
}


def synthetic_frame(scenario, format="PNG"):
    output = BytesIO()
    Image.new("RGB", SIZE, (FRAMES[scenario],) * 3).save(output, format=format)
    return output.getvalue()


def decode_fixture(data, content_type):
    expected = {"image/jpeg": "JPEG", "image/png": "PNG"}.get(content_type)
    if expected is None:
        raise HTTPException(415, "Gunakan JPEG atau PNG.")
    if len(data) > MAX_BYTES:
        raise HTTPException(413, "Ukuran gambar melebihi 2 MiB.")
    try:
        with Image.open(BytesIO(data)) as image:
            if image.format != expected:
                raise HTTPException(415, "Format isi gambar berbeda dari Content-Type.")
            if not (1 <= image.width <= 2048 and 1 <= image.height <= 2048
                    and image.width * image.height <= 2_000_000):
                raise HTTPException(422, "Dimensi gambar tidak didukung.")
            if getattr(image, "n_frames", 1) != 1:
                raise HTTPException(422, "Hanya satu gambar yang diterima.")
            image.verify()
        with Image.open(BytesIO(data)) as image:
            image.load()
            if image.size == SIZE:
                extrema = image.convert("RGB").getextrema()
                for scenario, shade in FRAMES.items():
                    if extrema == ((shade, shade),) * 3:
                        return scenario
    except HTTPException:
        raise
    except (OSError, ValueError, SyntaxError, Image.DecompressionBombError):
        raise HTTPException(422, "Gambar rusak atau tidak dapat dibaca.") from None
    raise HTTPException(422, "Gunakan hanya gambar sintetis yang disediakan API.")


async def read_frame(request):
    content_type = request.headers.get("content-type", "").split(";")[0].lower()
    if content_type not in {"image/png", "image/jpeg"}:
        raise HTTPException(415, "Gunakan JPEG atau PNG.")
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


@dataclass
class Scan:
    owner: str
    candidates: list[tuple[int, UUID]]
    expires: float
    seen: set[UUID] = field(default_factory=set)
    candidate: tuple[int, UUID] | None = None
    streak: int = 0
    last: float = 0
    processing: bool = False

    def reset(self):
        self.candidate, self.streak, self.last = None, 0, 0

    def stable(self, candidate):
        t = monotonic()
        if candidate != self.candidate or t - self.last > 10:
            self.reset()
        self.candidate = candidate
        self.streak += 1
        self.last = t
        return self.streak >= 3


def reply(status, **entry):
    return dict(simulation=True, status=status, message=MESSAGES[status], **entry)


def add_attendance_routes(router, admin, store):
    lock = Lock()
    scans = {}

    def get_session(session_id, key):
        session = scans.get(session_id)
        if not session or session.owner != key or session.expires <= monotonic():
            raise HTTPException(401, "Sesi pindai tidak berlaku.")
        return session

    def begin_frame(session_id, key):
        with lock:
            session = get_session(session_id, key)
            if session.processing:
                raise HTTPException(409, "Satu bingkai masih diproses.")
            session.processing = True
            return session

    def finish_frame(session, invalid):
        with lock:
            session.processing = False
            if invalid:
                session.reset()

    @router.post("/attendance/sessions")
    def start(key=Depends(admin)):
        candidates = [(row["student_id"], row["id"]) for row in store.students()
                      if row["status"] == "disetujui_demo"][:2]
        session_id = uuid4()
        with lock:
            for previous in list(scans):
                if scans[previous].owner == key or scans[previous].expires <= monotonic():
                    del scans[previous]
            scans[session_id] = Scan(key, candidates, monotonic() + 300)
        return dict(simulation=True, session_id=session_id, expires_in=300, candidate_count=len(candidates))

    @router.delete("/attendance/sessions/{session_id}")
    def stop(session_id: UUID, key=Depends(admin)):
        with lock:
            get_session(session_id, key)
            del scans[session_id]
        return {"simulation": True, "ok": True}

    @router.get("/attendance/demo-frames/{scenario}")
    def frame(scenario: str, _=Depends(admin)):
        if scenario not in FRAMES:
            raise HTTPException(404, "Bingkai contoh tidak tersedia.")
        return Response(synthetic_frame(scenario), media_type="image/png",
                        headers={"Cache-Control": "no-store"})

    def decide(session_id, key, frame_id, scenario):
        with lock:
            session = get_session(session_id, key)
            if frame_id in session.seen:
                raise HTTPException(409, "Bingkai contoh sudah diproses.")
            if len(session.seen) >= 240:
                session.reset()
                raise HTTPException(409, "Batas sesi tercapai. Mulai sesi baru.")
            session.seen.add(frame_id)
            if scenario in {"kosong", "ganda", "asing", "model_gagal"}:
                session.reset()
                if scenario == "model_gagal":
                    raise HTTPException(503, "Model contoh tidak tersedia.")
                return reply({"kosong": "tanpa_wajah", "ganda": "banyak_wajah",
                              "asing": "tidak_dikenali"}[scenario])
            index = 0 if scenario == "dikenali" else 1
            if len(session.candidates) <= index:
                session.reset()
                return reply("tidak_dikenali")
            candidate = session.candidates[index]
            if not session.stable(candidate):
                return reply("belum_stabil")
            session.reset()
            result = store.record_demo(*candidate)
            if result is None:
                return reply("tidak_dikenali")
            status, entry = result
            return reply(status, **entry)

    @router.post("/attendance/scan")
    async def scan(request: Request, x_scan_session: UUID = Header(), x_frame_id: UUID = Header(),
                   key=Depends(admin)):
        session = await run_in_threadpool(begin_frame, x_scan_session, key)
        invalid = False
        try:
            try:
                data, content_type = await read_frame(request)
                scenario = await run_in_threadpool(decode_fixture, data, content_type)
            except (HTTPException, ClientDisconnect):
                invalid = True
                raise
            return await run_in_threadpool(decide, x_scan_session, key, x_frame_id, scenario)
        finally:
            await run_in_threadpool(finish_frame, session, invalid)

    @router.get("/attendance")
    def history(date: date | None = None, _=Depends(admin)):
        day = date or local_day(now())
        return dict(simulation=True, date=day, items=store.history_demo(day))

