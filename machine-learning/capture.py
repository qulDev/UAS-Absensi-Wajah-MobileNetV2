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


def collection_root(root, name):
    if name is None:
        return root
    if not re.fullmatch(r"pilot-[a-z0-9][a-z0-9-]{0,31}", name):
        raise ValueError("Gunakan nama koleksi pilot, misalnya pilot-r1.")
    folder = root / name
    if folder.resolve().parent != root.resolve() or folder.is_symlink():
        raise ValueError("Koleksi harus berada di direktori dataset lokal.")
    return folder


def capture(folder, target, camera_index=0):
    preview_only = folder is None
    count = 0 if preview_only else len(list(folder.glob("*.jpg")))
    if not preview_only and count >= target:
        print("Target sesi sudah tercapai.")
        return
    camera = cv2.VideoCapture(camera_index)
    try:
        if not camera.isOpened():
            raise SystemExit(f"Kamera indeks {camera_index} tidak tersedia. Periksa izin, tutup aplikasi kamera lain, atau coba indeks berbeda.")
        while preview_only or count < target:
            ok, frame = camera.read()
            if not ok:
                raise SystemExit("Kamera gagal membaca gambar.")
            preview = cv2.flip(frame, 1)
            label = "Pratinjau saja - Esc: keluar" if preview_only else f"{count}/{target}  Spasi: simpan  Esc: keluar"
            cv2.putText(preview, label,
                        (12, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 130), 2)
            cv2.imshow(WINDOW, preview)
            key = cv2.waitKey(30) & 255
            if key == 27 or cv2.getWindowProperty(WINDOW, cv2.WND_PROP_VISIBLE) < 1:
                break
            if key == 32 and not preview_only:
                ok, jpg = cv2.imencode(".jpg", frame)
                if not ok:
                    raise SystemExit("Gagal menyandikan foto.")
                folder.mkdir(parents=True, exist_ok=True)
                with (folder / f"{uuid4().hex}.jpg").open("xb") as stream:
                    stream.write(jpg.tobytes())
                count += 1
        if not preview_only:
            print(f"Jumlah foto sesi ini {count}/{target}.")
    finally:
        camera.release()
        cv2.destroyAllWindows()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("kode", nargs="?")
    parser.add_argument("sesi", nargs="?", choices=SESSIONS)
    parser.add_argument("--camera", type=int, default=0, help="Indeks webcam OpenCV (default 0).")
    parser.add_argument("--collection", help="Koleksi baru di datasets, misalnya pilot-r1.")
    parser.add_argument("--preview", action="store_true", help="Pratinjau kamera tanpa menyimpan foto.")
    args = parser.parse_args()
    if args.camera < 0:
        parser.error("Indeks kamera tidak boleh negatif.")
    if args.preview:
        if args.kode is not None or args.sesi is not None or args.collection is not None:
            parser.error("Mode pratinjau hanya memerlukan --preview dan --camera.")
        capture(None, None, args.camera)
        return
    if args.kode is None or args.sesi is None:
        parser.error("Kode dan sesi diperlukan untuk pengambilan foto.")
    try:
        output = destination(collection_root(DATA, args.collection), args.kode, args.sesi)
    except ValueError as error:
        parser.error(str(error))
    consent = input("Peserta setuju fotonya disimpan lokal untuk eksperimen UAS? Ketik YA: ")
    if consent.strip() == "YA":
        capture(output, SESSIONS[args.sesi], args.camera)


if __name__ == "__main__":
    main()
