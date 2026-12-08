# Status proyek

Diperbarui pada 8 Desember 2026 (WITA). Hasil pengujian di bawah berasal dari setup terakhir di laptop pengembangan.

## Sudah dikerjakan

| Bagian | Hasil dan bukti |
|---|---|
| Frontend | Halaman awal Next.js dan tombol periksa koneksi. `bun run typecheck` dan build lokal lulus. Paket UI tersedia dari cache. Lockfile frontend/bun.lock sudah tersedia. |
| Backend dan database | Kerangka FastAPI menyediakan `/api/health` dan `/api/ready`. Skema SQL awal membatasi satu kehadiran per mahasiswa per hari WITA. Sintaks Python diperiksa. FastAPI dan psycopg tersedia. Ketiga tes unit lulus dengan mock koneksi. Integrasi PostgreSQL masih menunggu akses Docker Engine. |
| Infrastruktur | Compose lokal dan server tervalidasi, termasuk pemisahan port, volume dan database serta penolakan password server kosong. Uji layanan melalui Nginx tertahan karena akses Docker Engine ditolak. |
| Machine learning | Setup lokal dilaporkan berhasil. Uji inferensi MobileNetV2 dengan bobot acak lulus di RTX 4050 Laptop GPU dan `pip check` lulus. PyTorch 2.11.0+cu128, Torchvision 0.26.0+cu128, OpenCV dan MediaPipe terpasang. Audit dan training belum dimulai. |
| Kolaborasi | Kedua skill lokal terverifikasi. Aturan proyek dan instruksi setup tersedia. Git berada di `main` tanpa commit dan remote saat catatan ini dibuat. Pembuatan branch dan staging dari Codex tertahan oleh izin tulis `.git`. |

## Kendala dan langkah awal

- Lanjutkan UAS-02 dengan audit Kaggle sebelum preprocessing dan training. UAS-04 dapat berjalan paralel. Uji integrasi aplikasi tetap menunggu akses Docker Engine. Perintah ada di [README proyek](../README.md).
- Dataset Kaggle sudah diekstrak di `datasets/` pada root proyek. Isi folder dan nama file sudah diperiksa. Audit label, distribusi, file rusak dan duplikat masih tercatat sebagai UAS-02 di [TASKS.md](TASKS.md).
- Agar konteks tersedia di checkout teman, masukkan perubahan ke branch dan bagikan melalui repositori tim ketika akses Git tersedia.

## Catatan serah terima

- **8 Desember 2026 · Codex** — Menambahkan catatan progres, daftar tugas dan aturan pemeliharaan konteks. PIC belum ditetapkan. Tim dapat mulai dengan tugas UAS-01, UAS-02, UAS-03 dan UAS-04 sesuai perangkat dan data yang tersedia.


- **8 Desember 2026 | Codex | UAS-09** — Pedoman sinkronisasi, rencana, arsitektur dan batas publikasi diperbarui. Tautan lokal di delapan dokumen dan sepuluh contoh file sensitif lolos pemeriksaan. Tiga tes unit backend lulus. UAS-01 terblokir karena akses Docker Engine dan penulisan Git ditolak. UAS-02, UAS-03, UAS-04 dan UAS-06 dapat diambil sesuai perangkat yang tersedia.

- **8 Desember 2026 | M. Rizqullah | UAS-03** — Log setup menunjukkan uji MobileNetV2 di GPU dan pemeriksaan dependensi lulus. Versi paket diverifikasi di environment proyek. Validasi Compose lokal lulus. Pemeriksaan container dari sesi ini tertahan karena akses Docker Engine ditolak. Langkah berikutnya adalah audit dataset pada UAS-02.
