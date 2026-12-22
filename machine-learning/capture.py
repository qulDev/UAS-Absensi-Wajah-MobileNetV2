"""Pengumpulan foto lokal dengan persetujuan dan pemicu manual."""
import argparse
import re
from pathlib import Path
from uuid import uuid4

import cv2

DATA = Path(__file__).resolve().parent / "datasets"
SESSIONS = {"latih1": 20, "latih2": 20, "validasi": 20, "uji": 20}
WINDOW = "Foto peserta"


def destination(root, code, session):
    if not re.fullmatch(r"[pu][0-9]{3}", code):
        raise ValueError("Gunakan kode internal p001 atau u001, tanpa nama atau NIM.")
    person = root / code
    if code.startswith("u"):
        if session not in ("validasi", "uji"):
            raise ValueError("Relawan asing hanya untuk validasi atau uji.")
        other = "uji" if session == "validasi" else "validasi"
        if (person / other).exists():
            raise ValueError("Relawan ini sudah dialokasikan ke split lain.")
    return person / session


def capture(folder, target):
    count = len(list(folder.glob("*.jpg")))
    if count >= target:
        print("Target sesi sudah tercapai.")
        return
    camera = cv2.VideoCapture(0)
    try:
        if not camera.isOpened():
            raise SystemExit("Kamera tidak tersedia. Periksa izin dan aplikasi lain.")
        while count < target:
            ok, frame = camera.read()
            if not ok:
                raise SystemExit("Kamera gagal membaca gambar.")
            preview = cv2.flip(frame, 1)
            cv2.putText(preview, f"{count}/{target}  Spasi: simpan  Esc: keluar",
                        (12, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 130), 2)
            cv2.imshow(WINDOW, preview)
            key = cv2.waitKey(30) & 255
            if key == 27 or cv2.getWindowProperty(WINDOW, cv2.WND_PROP_VISIBLE) < 1:
                break
            if key == 32:
                ok, jpg = cv2.imencode(".jpg", frame)
                if not ok:
                    raise SystemExit("Gagal menyandikan foto.")
                folder.mkdir(parents=True, exist_ok=True)
                with (folder / f"{uuid4().hex}.jpg").open("xb") as stream:
                    stream.write(jpg.tobytes())
                count += 1
        print(f"Jumlah foto sesi ini {count}/{target}.")
    finally:
        camera.release()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("kode")
    parser.add_argument("sesi", choices=SESSIONS)
    args = parser.parse_args()
    try:
        output = destination(DATA, args.kode, args.sesi)
    except ValueError as error:
        parser.error(str(error))
    consent = input("Peserta setuju fotonya disimpan lokal untuk eksperimen UAS? Ketik YA: ")
    if consent.strip() == "YA":
        capture(output, SESSIONS[args.sesi])
