# Arsitektur dan teknologi

## Alur yang tersedia

Halaman utama meminta akses video saat pengguna memilih **Aktifkan kamera**. Pratinjau diputar lewat `MediaStream` di browser tanpa merekam atau mengunggah gambar. Stream dilepas saat tombol berhenti ditekan, tab disembunyikan atau halaman ditutup. Pemeriksaan `/api/ready` berjalan terpisah.

[Training Kaggle](../machine-learning/train_kaggle.py) memakai manifest lokal, bobot ImageNet dan preprocessing bersama. Checkpoint terbaik dipilih berdasarkan accuracy validasi dengan loss sebagai pemecah seri. Konfigurasi, hasil validasi dan kurva tersimpan di folder hasil lokal. Checkpoint ini menjadi bobot awal jalur B untuk fine-tuning peserta.

[Persiapan Kaggle](../machine-learning/prepare_kaggle.py) mencocokkan gambar asli dan pasangan Faces berdasarkan metadata, mengelompokkan SHA-256 serta dHash, lalu menghasilkan manifest latih dan validasi lokal. [Preprocessing](../machine-learning/preprocessing.py) menyediakan crop tunggal OpenCV dari gambar RGB, resize dengan sisi pendek 232 piksel, center crop 224 dan normalisasi ImageNet untuk digunakan oleh training dan inferensi.

[Audit Kaggle](../machine-learning/audit_kaggle.py) membaca CSV berakhiran .xls dan memeriksa kedua folder gambar. [Pengambilan foto](../machine-learning/capture.py) memakai OpenCV lokal setelah konfirmasi persetujuan. Spasi menyimpan frame mentah ke `machine-learning/datasets/<kode>/<sesi>/`. Dua sesi latih, validasi dan uji dipisahkan sejak pengambilan. Relawan asing hanya mengikuti satu split. Pemeriksaan jumlah wajah dilakukan terpisah sebelum training.

Browser membuka Next.js melalui Nginx. Tombol **Periksa koneksi** memanggil `/api/ready`. FastAPI menggunakan psycopg untuk memeriksa akses ke tabel PostgreSQL. Endpoint `/api/health` memeriksa proses API. Pengujian integrasi mengikuti [status terakhir](STATUS.md).

| Komponen | Teknologi dan fungsi | Acuan |
|---|---|---|
| Antarmuka | Next.js App Router, React, TypeScript, Tailwind CSS dan Bun. Framer Motion, Lucide, TanStack Query dan Recharts tercantum sebagai dependensi. shadcn/ui ditambahkan sesuai kebutuhan. | [Manifest UI](../frontend/package.json) |
| API | Python 3.12, FastAPI, Uvicorn, psycopg 3. Backend menentukan identitas, waktu dan izin akses. | [Endpoint](../backend/app/main.py) dan [dependensi](../backend/requirements.txt) |
| Penyimpanan | PostgreSQL 17, SQL langsung tanpa ORM. Tabel students dan attendance memakai indeks unik mahasiswa per tanggal Asia/Makassar. | [SQL awal](../backend/sql/001_init.sql) |
| Laptop | Docker Compose dan Nginx pada 127.0.0.1:8080, database attendance | [Compose lokal](../compose.yaml) |
| VPS | Compose terpisah pada 127.0.0.1:8180, database attendance_server. Nginx container meneruskan /api/ ke FastAPI dan rute lain ke Next.js. | [Compose server](../compose.server.yaml) |
| Demo privat (konfigurasi tersedia, belum diterapkan) | Cloudflare Full (strict) ke uas.mrizqullah.my.id. Nginx host memeriksa login tim, membatasi permintaan dan ukuran unggahan 2 MiB, lalu meneruskan trafik ke port 8180 tanpa header Authorization. | [Nginx host](../infrastructure/nginx/uas.mrizqullah.my.id.conf) dan [panduan](../docs/DEPLOY-VPS.md) |

## Alur yang direncanakan

1. Gunakan satu representasi per ID [dataset Kaggle](https://www.kaggle.com/datasets/vasukipatel/face-recognition-dataset). Audit foto pribadi secara terpisah. Augmentasi hanya untuk data latih.
2. Gunakan NumPy, pandas, Pillow, scikit-learn, Matplotlib dan Seaborn untuk audit serta evaluasi. Gunakan OpenCV dan MediaPipe untuk pengolahan dan deteksi wajah. Training MobileNetV2 memakai PyTorch dan torchvision di RTX 4050. [Dependensi ML](../machine-learning/requirements.txt)
3. Ekspor model beserta pemetaan label, preprocessing dan ambang validasi. Uji inferensi CPU sebelum menjalankan model di VPS.
4. Browser meminta izin kamera dan mengirim frame ke API. Backend memvalidasi gambar, mendeteksi satu wajah, memeriksa identitas dan kestabilan prediksi, lalu menulis ke PostgreSQL jika valid. UI menampilkan Hadir, Sudah Absen atau Tidak Dikenali. Frame absensi tidak disimpan secara default.

Detail versi mengikuti manifest dan [lockfile frontend](../frontend/bun.lock). Paket yang tercantum di manifest masih perlu diverifikasi pada setiap mesin.
