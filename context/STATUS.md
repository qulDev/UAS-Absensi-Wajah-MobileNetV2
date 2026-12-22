# Status proyek

Diperbarui pada 22 Desember 2026 (WITA).

## Prioritas saat ini

**22 Desember 2026 WITA | Codex | UAS-10**. [Panduan Ubuntu](../docs/DEPLOY-VPS.md) dan [Nginx host](../infrastructure/nginx/uas.mrizqullah.my.id.conf) siap ditinjau. Compose lokal dan server lulus validasi, password kosong ditolak, 3 tes backend lulus dan arsip demo berisi 18 berkas aplikasi tanpa data pribadi atau rahasia. Docker Desktop gagal menyala, Nginx lokal tidak tersedia dan perubahan belum dipasang di VPS. Git menolak pembuatan branch dan belum memiliki remote. Saat pemasangan, verifikasi target dan versi, jalankan nginx -t, uji 401 tanpa login, HTTPS, health, ready dan kamera fisik. Akses demo terbatas pada pratinjau dan pemeriksaan koneksi.

**22 Desember 2026 WITA | Codex | UAS-11**. Snapshot publik 48 file disiapkan pada branch `feat/uas-public-release`, commit `6988319`, di `C:\workspace\UAS-Absensi-Wajah-MobileNetV2-clean`. Email commit memakai alamat noreply GitHub. `gh auth status` gagal memverifikasi akun dan `gh repo create UAS-Absensi-Wajah-MobileNetV2 --public` gagal karena lookup DNS `api.github.com` tidak berhasil. Repositori publik belum dibuat. .env, dataset, model dan hasil eksperimen tetap dikecualikan. Langkah berikutnya adalah memulihkan akses DNS/auth GitHub CLI lalu membuat repo publik dan push branch.

**14 Desember 2026 WITA | Codex | UAS-06**. [Halaman kamera](../frontend/src/app/page.tsx) sudah diimplementasikan. Typecheck dan build lulus. Chrome dengan kamera simulasi lulus pada alur izin ditolak, coba lagi, pemutusan perangkat, hentikan dan aktifkan ulang, izin yang tiba setelah pembatalan, tab disembunyikan, halaman ditutup dan API tidak tersedia. Uji fokus keyboard lulus. Pengaturan reduced motion dan lebar 320, 390 dan 1.280 piksel diperiksa. Status Ditinjau. Verifikasi pada kamera fisik laptop dan ponsel masih diperlukan. Pembuatan branch masih tertahan oleh izin tulis Git.

**14 Desember 2026 WITA | Codex | UAS-05B**. Bobot ImageNet yang disimpan pengguna lolos verifikasi SHA-256. [Skrip training](../machine-learning/train_kaggle.py) lulus uji pembaruan bobot satu batch di RTX 4050 dan menyelesaikan enam epoch dengan batch size 32, AdamW 0,0003 dan seed 17. Checkpoint terbaik dipilih pada epoch 4 dengan accuracy validasi Kaggle 89,62 persen (328 dari 366 foto) dan loss 0,4741. Checkpoint dimuat ulang dan menghasilkan accuracy yang sama di GPU. Uji inferensi CPU, jumlah pada confusion matrix dan decode kedua grafik lulus. Checkpoint, konfigurasi dan metrik tersimpan lokal di `machine-learning/results/kaggle-training-6_ocm6r5/`. Fine-tuning dan uji akhir absensi menunggu UAS-04. UAS-06 dan UAS-07A siap dikerjakan. Pembuatan branch ditolak oleh izin tulis Git.

**14 Desember 2026 WITA | Codex | UAS-05A, UAS-05B**. [Preprocessing Kaggle](../machine-learning/prepare_kaggle.py) menghasilkan 1.478 foto latih dan 366 foto validasi dari 31 kelas (seed 17). Dari 2.562 ID, penyaringan mengeluarkan 90 foto tanpa deteksi, 481 dengan beberapa deteksi, 39 salinan dari kelompok duplikat, dan 108 foto dari kelompok dengan label berbeda. Pengelompokan memakai SHA-256 serta dHash dengan jarak Hamming maksimal empat pada gambar asli dan Faces. Hasil dHash bersifat heuristik dan label diperiksa dari metadata. Manifest lokal dikecualikan dari Git. Uji crop dan normalisasi pada sampel Kaggle serta uji CUDA lulus. Pembuatan branch ditolak karena izin tulis Git.

Jumlah per kelas berkisar 15–75 latih dan 4–19 validasi. Pemeriksaan ulang dataset mencakup seluruh 31 kelas pada kedua split, satu foto maksimal per kelompok duplikat dan satu deteksi wajah per foto terpilih. Uji split dengan seed yang sama pada data sintetis lulus. Perbandingan byte pada pengulangan penuh gagal karena manifest Windows memakai CRLF. Pemeriksaan lanjutan mengonfirmasi format JSON dengan akhir baris yang dinormalisasi.


**14 Desember 2026 WITA | Codex | UAS-05A, UAS-05B, UAS-06, UAS-07A**. [Rencana sampai demo](PLAN.md) dan [prasyarat tugas](TASKS.md) diselaraskan dengan skrip ML, manifest dan endpoint yang tersedia. Mulai UAS-05A, lalu UAS-05B. Preview kamera dan persiapan API bisa berjalan mandiri. Training belum dimulai. Pengumpulan pribadi tetap dijeda. Git menolak pembuatan branch dokumentasi karena izin tulis.

## Serah terima pengumpulan dataset pribadi

**14 Desember 2026 WITA | Codex | UAS-04**. Pengumpulan dijeda atas permintaan pengguna. Pemeriksaan folder lokal menemukan 80 foto dari satu peserta terdaftar, dengan 20 foto pada tiap sesi latih1, latih2, validasi dan uji. Belum ada foto peserta lain atau relawan asing. Pemeriksaan sebelumnya menandai lima foto untuk tinjauan kualitas karena OpenCV belum mendeteksi wajah.

UAS-06 siap dikerjakan selama jeda. Saat pengumpulan dilanjutkan, ikuti [panduan pengambilan](../README.md#melanjutkan-pengumpulan-dataset-pribadi) untuk peserta berikutnya, relawan validasi dan relawan uji. Selesaikan audit kualitas sebelum UAS-05. Pembuatan branch dokumentasi tertahan karena izin tulis Git.

## Audit Kaggle dan langkah berikutnya

**8 Desember 2026 WITA | Codex | UAS-02, UAS-04, UAS-01**. Dua eksekusi [audit](../machine-learning/audit_kaggle.py) menghasilkan angka yang sama. Metadata `Dataset.xls` berupa CSV dengan kolom id dan label. Sebanyak 2.562 ID unik cocok satu per satu dengan nama berkas di kedua folder, awalan nama dan label folder asli. Tidak ada ID hilang, ekstra atau berulang. Pencocokan ini menguji metadata, bukan kebenaran identitas secara visual.

| Folder | Berkas | Gagal decode RGB | Grup SHA-256 berulang | Salinan ekstra | Grup lintas label |
|---|---:|---:|---:|---:|---:|
| Faces | 2.562 | 0 | 5 | 5 | 0 |
| Original Images | 2.562 | 0 | 4 | 4 | 0 |

Distribusi 31 kelas sebelum deduplikasi, terurut anonim, dengan median 80 gambar per kelas.

30, 32, 49, 50, 58, 61, 68, 70, 71, 72, 74, 75, 77, 78, 79, 80, 87, 91, 92, 92, 96, 98, 101, 102, 105, 106, 108, 112, 113, 115, 120.

Tidak ada hash identik antar-folder. SHA-256 hanya mendeteksi berkas identik. Untuk UAS-05, mulai dari 2.558 berkas asli unik berdasarkan byte. Periksa juga pasangan ID dengan crop identik dan gambar hampir sama sebelum split. Verifikasi target pada foto dengan banyak wajah. Hitung ulang kelas setelah penyaringan. Pertahankan data mentah.

[Alat foto lokal](../machine-learning/capture.py) lulus simulasi simpan JPEG tanpa teks, berhenti, melanjutkan, melepas kamera, menolak kode tidak valid serta mencegah satu kode asing masuk dua split. Konfirmasi negatif keluar sebelum membuka kamera. Tiga tes backend dan validasi Compose lulus. Docker Engine menolak akses dan Git menolak penulisan branch kerja.

**8 Desember 2026 WITA | Codex | UAS-04**. Peserta pertama menyelesaikan latih1 melalui kamera fisik. Seluruh 20 JPEG 640 × 480 terbaca, tanpa duplikat SHA-256. Pemeriksaan awal Haar Cascade OpenCV mendeteksi satu wajah pada tiap gambar. Latih2, validasi dan uji peserta ini masing-masing masih kosong. Lanjutkan latih2 pada sesi berbeda, lalu validasi dan uji terpisah. Audit lintas sesi menunggu data berikutnya.

## Sudah dikerjakan

| Bagian | Hasil dan bukti |
|---|---|
| Frontend | Halaman awal Next.js dan tombol periksa koneksi. `bun run typecheck` dan build lokal lulus. Paket UI tersedia dari cache. Lockfile frontend/bun.lock sudah tersedia. |
| Backend dan database | Kerangka FastAPI menyediakan `/api/health` dan `/api/ready`. Skema SQL awal membatasi satu kehadiran per mahasiswa per hari WITA. Sintaks Python diperiksa. FastAPI dan psycopg tersedia. Ketiga tes unit lulus dengan mock koneksi. Integrasi PostgreSQL masih menunggu akses Docker Engine. |
| Infrastruktur | Compose lokal dan server tervalidasi, termasuk pemisahan port, volume dan database serta penolakan password server kosong. Uji layanan melalui Nginx tertahan karena akses Docker Engine ditolak. |
| Machine learning | Uji MobileNetV2 berbobot acak lulus di RTX 4050 Laptop GPU dan `pip check` lulus. PyTorch 2.11.0+cu128, Torchvision 0.26.0+cu128, OpenCV dan MediaPipe terpasang. Audit Kaggle selesai. Fine-tuning pribadi menunggu UAS-04. |
| Kolaborasi | Commit awal `18855eb` tersedia di main tanpa remote. Pembuatan branch dari Codex tertahan oleh izin tulis Git. |

## Kendala dan langkah awal

- **8 Desember 2026 WITA | Codex | UAS-04**. Koleksi peserta pertama mencapai 80 foto, masing-masing 20 di latih1, latih2, validasi dan uji. Semua berkas terbaca dan tanpa duplikat SHA-256 di dalam maupun lintas sesi. Pemeriksaan awal OpenCV melewatkan satu foto latih2, satu validasi dan tiga uji. Tinjau kualitasnya sebelum pembagian data difinalkan. Lanjutkan peserta terdaftar berikutnya dan dua kelompok relawan asing dengan identitas berbeda untuk validasi dan uji.

- **8 Desember 2026 WITA | Codex | UAS-04**. Peserta pertama menyelesaikan validasi. Seluruh 20 foto terbaca dan tanpa duplikat identik di dalam sesi maupun terhadap 40 foto latih. Detektor OpenCV mendeteksi satu wajah pada 19 foto validasi. Satu foto validasi dan satu foto latih2 perlu ditinjau saat audit kualitas. Sesi uji masih kosong dan diambil terpisah.

- **8 Desember 2026 WITA | Codex | UAS-04**. Peserta pertama menyelesaikan latih2. Total 40 foto latih terbaca dan tanpa duplikat identik di dalam maupun lintas sesi. Pemeriksaan awal OpenCV mendeteksi satu wajah pada 18 dari 20 foto latih2. Pemeriksaan ulang mendeteksi satu wajah pada satu dari dua foto tersisa. Satu foto perlu ditinjau saat audit kualitas. Validasi dan uji masih kosong.

- Lanjutkan UAS-04 saat peserta tersedia. Uji integrasi aplikasi menunggu akses Docker Engine. Perintah ada di [README proyek](../README.md).
- Agar konteks tersedia di checkout teman, masukkan perubahan ke branch dan bagikan melalui repositori tim ketika akses Git tersedia.

## Catatan serah terima

- **8 Desember 2026 · Codex** — Menambahkan catatan progres, daftar tugas dan aturan pemeliharaan konteks. PIC belum ditetapkan. Tim dapat mulai dengan tugas UAS-01, UAS-02, UAS-03 dan UAS-04 sesuai perangkat dan data yang tersedia.


- **8 Desember 2026 | Codex | UAS-09** — Pedoman sinkronisasi, rencana, arsitektur dan batas publikasi diperbarui. Tautan lokal di delapan dokumen dan sepuluh contoh file sensitif lolos pemeriksaan. Tiga tes unit backend lulus. UAS-01 terblokir karena akses Docker Engine dan penulisan Git ditolak. UAS-02, UAS-03, UAS-04 dan UAS-06 dapat diambil sesuai perangkat yang tersedia.

- **8 Desember 2026 | M. Rizqullah | UAS-03** — Log setup menunjukkan uji MobileNetV2 di GPU dan pemeriksaan dependensi lulus. Versi paket diverifikasi di environment proyek. Validasi Compose lokal lulus. Pemeriksaan container dari sesi ini tertahan karena akses Docker Engine ditolak. Langkah berikutnya adalah audit dataset pada UAS-02.
