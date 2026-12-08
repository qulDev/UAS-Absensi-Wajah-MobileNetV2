# Arsitektur dan teknologi

## Alur yang tersedia

Browser membuka Next.js melalui Nginx. Tombol **Periksa koneksi** memanggil `/api/ready`. FastAPI menggunakan psycopg untuk memeriksa akses ke tabel PostgreSQL. Endpoint `/api/health` memeriksa proses API. Pengujian integrasi mengikuti [status terakhir](STATUS.md).

| Komponen | Teknologi dan fungsi | Acuan |
|---|---|---|
| Antarmuka | Next.js App Router, React, TypeScript, Tailwind CSS dan Bun. Framer Motion, Lucide, TanStack Query dan Recharts tercantum sebagai dependensi. shadcn/ui ditambahkan sesuai kebutuhan. | [Manifest UI](../frontend/package.json) |
| API | Python 3.12, FastAPI, Uvicorn, psycopg 3. Backend menentukan identitas, waktu dan izin akses. | [Endpoint](../backend/app/main.py) dan [dependensi](../backend/requirements.txt) |
| Penyimpanan | PostgreSQL 17, SQL langsung tanpa ORM. Tabel students dan attendance memakai indeks unik mahasiswa per tanggal Asia/Makassar. | [SQL awal](../backend/sql/001_init.sql) |
| Laptop | Docker Compose dan Nginx pada 127.0.0.1:8080, database attendance | [Compose lokal](../compose.yaml) |
| VPS | Compose terpisah pada 127.0.0.1:8180, database attendance_server. Akses publik memerlukan proxy HTTPS host dan kontrol akses. | [Compose server](../compose.server.yaml) |

## Alur yang direncanakan

1. Audit [dataset Kaggle](https://www.kaggle.com/datasets/vasukipatel/face-recognition-dataset) di `datasets/`. Pisahkan foto peserta di `machine-learning/datasets/` berdasarkan sesi sebelum augmentasi.
2. Gunakan NumPy, pandas, Pillow, scikit-learn, Matplotlib dan Seaborn untuk audit serta evaluasi. Gunakan OpenCV dan MediaPipe untuk pengolahan dan deteksi wajah. Training MobileNetV2 memakai PyTorch dan torchvision di RTX 4050. [Dependensi ML](../machine-learning/requirements.txt)
3. Ekspor model beserta pemetaan label, preprocessing dan ambang validasi. Uji inferensi CPU sebelum menjalankan model di VPS.
4. Browser meminta izin kamera dan mengirim frame ke API. Backend memvalidasi gambar, mendeteksi satu wajah, memeriksa identitas dan kestabilan prediksi, lalu menulis ke PostgreSQL jika valid. UI menampilkan Hadir, Sudah Absen atau Tidak Dikenali. Frame absensi tidak disimpan secara default.

Detail versi mengikuti manifest dan [lockfile frontend](../frontend/bun.lock). Paket yang tercantum di manifest masih perlu diverifikasi pada setiap mesin.
