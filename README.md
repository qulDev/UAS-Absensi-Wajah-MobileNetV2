# Absensi wajah | Kelompok 17

Prototipe UAS Deep Learning Universitas Bumigora. Halaman utama menyediakan pratinjau kamera dan pemeriksaan koneksi API serta PostgreSQL. Tim ML menangani pengumpulan foto, training dan ekspor model. Programmer menggunakan artefak yang diserahkan sesuai [rencana integrasi](context/PLAN.md#penyesuaian-hasil-training-keras). Skrip training Python tetap tersedia sebagai referensi. Integrasi pengenalan peserta dan pencatatan kehadiran mengikuti UAS-07.

## Coba pratinjau kamera

Jalankan `bun run dev` di folder `frontend`, lalu buka [localhost:3000](http://localhost:3000). Pilih **Aktifkan kamera**, izinkan akses, lalu pilih **Matikan kamera** setelah selesai. Pratinjau dapat digunakan tanpa API dan database. Kamera browser membutuhkan localhost atau HTTPS.

## Simulasi registrasi lokal

Gunakan data contoh yang dibuat server. Simulasi tidak membuka kamera, mengaktifkan profil nyata atau menulis ke tabel kehadiran riil. API absensi contoh menggunakan penyimpanan terpisah.

### Tanpa Docker

Setelah dependensi API dan frontend terpasang, jalankan dari root di PowerShell.

```powershell
.\.venv\Scripts\python.exe .\demo-registration.py
```

Buat sandi sementara minimal 12 karakter saat diminta. Buka http://localhost:3017 setelah Next.js siap, lalu pilih **Buka simulasi absensi** (atau langsung /login). API memakai port 8017. Hentikan dengan Ctrl+C. Semua sesi dan data contoh hilang saat API berhenti. Mode ini tidak memerlukan PostgreSQL sehingga pemeriksaan kesiapan database pada halaman utama bisa gagal.

### Dengan PostgreSQL lokal

Atur `DEMO_ADMIN_PASSWORD` dengan nilai privat minimal 12 karakter di .env lokal. Untuk volume lama, setelah backup dan sebelum menjalankan API baru, terapkan migrasi yang belum dijalankan secara berurutan dari root di PowerShell. Jika 002 sudah diterapkan, cukup jalankan 003.

```powershell
docker compose --env-file .env -f compose.yaml up -d db
Get-Content -Raw backend/sql/002_registration_demo.sql | docker compose --env-file .env -f compose.yaml exec -T db psql -v ON_ERROR_STOP=1 -U attendance -d attendance
Get-Content -Raw backend/sql/003_attendance_demo.sql | docker compose --env-file .env -f compose.yaml exec -T db psql -v ON_ERROR_STOP=1 -U attendance -d attendance
docker compose --env-file .env -f compose.yaml up --build -d
```

Volume baru menjalankan seluruh SQL otomatis. Buka http://localhost:8080 lalu pilih **Buka simulasi absensi**. Gunakan localhost untuk cookie Secure.

### Uji alur

1. Masuk dengan sandi operator. Pilih **Tambah mahasiswa contoh**, **Buat undangan**, lalu **Buka di tab baru**. Jangan bagikan tautan atau tangkapan layar. Satu profil browser memiliki satu sesi mahasiswa.
2. Cocokkan empat karakter terakhir kode, centang persetujuan, lalu mulai simulasi. Uji kondisi izin ditolak, sampel buram, kosong atau ganda. Progres harus tetap.
3. Ambil 20 sampel sintetis secara manual, lalu pilih verifikasi. Tiga kegagalan mengakhiri sesi.
4. Di tab admin pilih **Perbarui daftar**, periksa identitas contoh, lalu setujui atau minta daftar ulang. Di tab mahasiswa pilih **Periksa status**. Coba pencabutan di tab admin.

Untuk tes API pasang `backend/requirements-test.txt` di .venv bersama dependensi backend. Jalankan `python -m unittest discover -s backend/tests`. Tes PostgreSQL hanya berjalan jika `REGISTRATION_TEST_DSN` menunjuk database uji terisolasi yang mengizinkan pembuatan skema sementara. Jangan gunakan database aplikasi atau server. Tes membuat dan menghapus skema acak sendiri. Jangan mencetak DSN.

Untuk menjalankan seluruh tes PostgreSQL lokal tanpa menyentuh volume aplikasi, gunakan `./test-postgres.ps1` dari root ketika akses Docker tersedia. Skrip membuat container PostgreSQL 17 sementara dengan port loopback acak dan data di memori container, menjalankan tes, kemudian menghentikan container tersebut.

### Pemindaian dan riwayat contoh (UAS-06A, UAS-07C)

Setelah login dan menyetujui mahasiswa contoh, buka navigasi **Pemindaian** di halaman mahasiswa atau /attendance. Pilih kondisi sintetis, mulai sesi dan kirim satu bingkai setiap kali menekan tombol. Jika mahasiswa contoh terdaftar dan tiga hasil cocok berurutan, respons server menampilkan Hadir. Ulangi untuk menguji Sudah absen. Tombol Hentikan sesi mengakhiri pemindaian. Tab tersembunyi atau halaman ditutup juga menghentikan sesi lokal dan meminta server menghapusnya; sesi yang gagal dikonfirmasi kedaluwarsa dalam lima menit sejak dibuat. Catatan yang telah diterima tetap tersedia.

Buka **Riwayat** atau /history untuk memuat catatan contoh pada tanggal WITA yang dipilih. UI menampilkan data yang diterima server, termasuk keadaan kosong, gagal dan coba lagi. Tidak ada upload foto atau akses kamera di halaman simulasi.

Unit test frontend berjalan tanpa Docker atau kamera. Dari frontend jalankan:

```powershell
bun run test
bun run typecheck
bun run build
```

### Uji HTTP integrasi tanpa database

Dari root, setelah dependensi backend tes dan frontend terpasang, jalankan:

```powershell
.\.venv\Scripts\python.exe -B test-demo-local.py
```

Skrip membangun Next.js dengan rewrite ke API memori sementara di port loopback acak. Skrip menguji render halaman, login, undangan, persetujuan, sampel sintetis, verifikasi, persetujuan admin, penolakan pemindaian, Hadir, Sudah Absen, riwayat dan penghentian sesi. Mode server juga diuji agar router simulasi serta akses UI tidak tersedia. Tidak digunakan kamera, PostgreSQL aplikasi, data pribadi, atau kredensial asli. Tes HTTP bukan pengganti uji browser fisik dan Nginx. Jalankan kembali `bun run build` dari `frontend/` sebelum memakai `bun run start` biasa, karena build tes memakai alamat API sementara.

### API absensi sintetis (UAS-07A)

Setelah mahasiswa contoh disetujui, API dapat diuji tanpa kamera melalui [kontrak simulasi](context/PLAN.md#kontrak-api-simulasi-yang-tersedia) dan dokumentasi FastAPI `/api/docs`. UI pemindaian dan riwayat contoh tersedia. Gunakan cookie admin dan header `X-Demo-Action: 1`.

1. Buat sesi dengan `POST /api/attendance/sessions` menggunakan JSON kosong.
2. Ambil bingkai sintetis dari `GET /api/attendance/demo-frames/dikenali` lalu kirim bytes PNG ke `POST /api/attendance/scan` dengan header `Content-Type: image/png`, `X-Scan-Session` berisi ID sesi, dan `X-Frame-Id` berupa UUID unik per bingkai.
3. Setelah tiga hasil contoh berturut-turut, respons pertama adalah `hadir`. Tiga hasil berikutnya untuk mahasiswa yang sama pada hari WITA yang sama menghasilkan `sudah_absen`. Respons selalu berisi `simulation: true` saat sukses. Riwayat contoh tersedia melalui `GET /api/attendance?date=YYYY-MM-DD`.
4. Uji bingkai `kosong`, `ganda`, `asing`, `orang_lain`, dan `model_gagal`. Jangan kirim foto atau mengambil kamera nyata. Hentikan sesi melalui `DELETE /api/attendance/sessions/{session_id}`.

Mode PostgreSQL menggunakan `demo_attendance`, terpisah dari `attendance`. Mode memori menghapus data saat API berhenti. SQL untuk tabel riil hanya dipanggil oleh tes skema terisolasi sampai integrasi peserta UAS-07 disetujui. Router simulasi dinonaktifkan di server.

## Pilih lingkungan

| Lingkungan | Compose | Rahasia | Akses | Database |
|---|---|---|---|---|
| Laptop | compose.yaml | .env | http://127.0.0.1:8080 | attendance |
| VPS | compose.server.yaml | .env.server | 127.0.0.1:8180 melalui proxy HTTPS host | attendance_server |

Gunakan satu file Compose sesuai target. Jangan menggabungkan kedua file dengan dua opsi -f. Tidak ada port PostgreSQL yang dipublikasikan.

## Laptop Windows

Siapkan Python 3.12, Node.js 24, Bun dan Docker Desktop dengan Linux containers. Jalankan dari root di PowerShell dengan koneksi internet. Skrip membuat .venv dan .env bila belum ada, memasang dependensi aplikasi dan menjalankan tes. Hanya opsi `-IncludeTraining` yang memasang perangkat eksperimen PyTorch dan memeriksa GPU NVIDIA. Opsi lama `-SkipTraining` tetap diterima. Untuk inferensi DL R1 gunakan [verifikasi Keras](#verifikasi-model-dl-keras).

```powershell
.\setup-local.ps1
docker compose --env-file .env -f compose.yaml up --build -d
docker compose --env-file .env -f compose.yaml ps
Invoke-RestMethod http://127.0.0.1:8080/api/health
Invoke-RestMethod http://127.0.0.1:8080/api/ready
```

Buka http://127.0.0.1:8080 dan tekan **Periksa koneksi**. Dokumentasi API lokal tersedia di /api/docs. Matikan dengan `docker compose --env-file .env -f compose.yaml down`. Untuk mengedit UI sambil memakai API Compose, gunakan `cd frontend`, lalu `bun run dev`. Apabila ingin memakai halaman simulasi lokal, set `$env:REGISTRATION_DEMO="1"` sebelum menjalankan Next.js. Buka http://localhost:3000. Untuk menjalankan API sendiri, atur API_ORIGIN=http://127.0.0.1:8000 sebelum memulai Next.js dan isi PGHOST, PGDATABASE, PGUSER, PGPASSWORD untuk PostgreSQL pengembangan.

## Server Linux

Untuk instalasi dari nol di Ubuntu, ikuti [panduan VPS uas.mrizqullah.my.id](docs/DEPLOY-VPS.md). Panduan mencakup Git atau pengiriman arsip dari laptop, Docker, Nginx host, Cloudflare Origin CA, login tim, pengujian dan rollback. Perintah ringkas berikut hanya menjalankan layanan internal bagi akun yang sudah memiliki akses Docker.

Server memerlukan Docker Engine dan Compose v2. Jalankan perintah di checkout commit yang sudah ditinjau. Buat rahasia di VPS sekali saja, tanpa menyalin .env laptop. Simpan backup database sebelum mengganti versi. Jangan menjalankan setup-local.ps1 di VPS.

```bash
umask 077
if [ ! -e .env.server ]; then
  password=$(openssl rand -hex 32) && printf 'SERVER_DB_PASSWORD=%s\n' "$password" > .env.server
  unset password
fi
docker compose --env-file .env.server -f compose.server.yaml config -q
docker compose --env-file .env.server -f compose.server.yaml up --build -d --wait
docker compose --env-file .env.server -f compose.server.yaml ps
curl -fsS http://127.0.0.1:8180/api/health
curl -fsS http://127.0.0.1:8180/api/ready
```

Nginx di container menerima trafik dari mesin VPS saja. Untuk uji privat, jalankan `ssh -L 8180:127.0.0.1:8180 user@host` di laptop dan buka http://localhost:8180. Untuk demo tim melalui domain, pasang [Nginx host](infrastructure/nginx/uas.mrizqullah.my.id.conf) sesuai panduan. Dokumentasi API dinonaktifkan di server. Akses demo belum mencakup otorisasi absensi per mahasiswa.

Untuk rollback aplikasi, gunakan checkout terpisah dari commit terakhir yang berfungsi dan file rahasia server yang sama, lalu jalankan ulang perintah Compose server setelah memeriksa kompatibilitas skema. Jangan gunakan down -v. Mengganti password di file tidak otomatis mengganti password database yang sudah ada.

## SQL dan pengujian

PostgreSQL 17 memakai SQL langsung melalui psycopg. Gunakan parameter %s untuk nilai input. SQL di backend/sql dijalankan berurutan saat volume pertama dibuat. Pada volume lama jalankan hanya migrasi yang belum diterapkan. Contoh Bash untuk migrasi server setelah backup, sesuaikan nama file.

```bash
docker compose --env-file .env.server -f compose.server.yaml exec -T db psql -v ON_ERROR_STOP=1 -U attendance_server -d attendance_server < backend/sql/001_init.sql
```

Indeks unik membatasi satu catatan per mahasiswa per tanggal WITA. Tes unit memakai mock koneksi. Endpoint health memeriksa proses dan ready memeriksa akses tabel. Keduanya harus mengembalikan status ok saat integrasi aktif.

## Model dan data

### Verifikasi model DL Keras

Gunakan bobot asli teman di `machine-learning/DL/` dan salinan gambar Kaggle yang telah ada di `datasets/Faces/`. Jangan menjalankan ulang notebook training. Dari root proyek, buat environment inferensi terpisah di bawah direktori yang telah diabaikan Git.

Jika NumPy dan Pillow telah tersedia di `.venv`, periksa kelengkapan arsip, manifest dan konsistensi referensi tanpa memasang TensorFlow:

```powershell
.\.venv\Scripts\python.exe -B -m backend.app.dl_inference --audit-only
```

Untuk reproduksi inferensi asli, jalankan perintah berikut dari root. Skrip membuat atau memakai kembali `.venv/keras-dl`, memasang dependensi, menjalankan `pip check` dan memulai evaluasi CPU hanya jika instalasi berhasil. Mode ini tidak menjalankan setup aplikasi, PyTorch, kamera atau database. Adapter memeriksa nama, urutan dan SHA-256 ketiga arsip terhadap salinan FINAL lokal yang disepakati. Bila berbeda, periksa paket bersama pembuatnya sebelum melanjutkan.

```powershell
.\setup-local.ps1 -VerifyKeras
```

Versi TensorFlow 2.22.0 dan Keras 3.15.1 mengikuti keluaran notebook dan metadata arsip. Instalasi membutuhkan distribusi yang cocok dengan Python dan platform. Verifikasi berjalan di CPU, membandingkan validasi setiap anggota tanpa TTA dan ensemble dengan TTA sebelum mengulang prediksi uji terkunci. Hasil hanya dilaporkan secara agregat. Skrip tidak memuat optimizer, melakukan training, mengubah checkpoint atau menulis database. Audit struktural dan reproduksi CPU asli telah lulus melalui terminal pengguna. Hasil uji 347/387 benar, macro F1 0,8902, prediksi 387/387 cocok dengan referensi dan selisih confidence maksimum 0,00000277. Lihat [bukti uji](context/STATUS.md#reproduksi-keras-asli-lulus). Ini hanya evaluasi Kaggle; metode pengenalan peserta masih menunggu [serah terima tim ML](context/SERAH-TERIMA.md).

### Referensi eksperimen lokal

Jalankan dari root proyek di PowerShell. Audit membaca Kaggle di `datasets/`. Pengambilan foto memakai kamera lokal dan dapat berjalan tanpa Docker.

```powershell
.\.venv\Scripts\python machine-learning/audit_kaggle.py
.\.venv\Scripts\python machine-learning/prepare_kaggle.py
.\.venv\Scripts\python machine-learning/capture.py p001 latih1
```

Preprocessing Kaggle menghasilkan manifest lokal di `machine-learning/results/kaggle_split.json`. Manifest memuat seed, urutan kelas dan file per split. Pembagian sekitar 80 persen latih dan 20 persen validasi dilakukan per kelas setelah satu foto dipilih dari tiap kelompok duplikat yang layak. Deteksi dan crop membaca gambar asli. Pasangan di Faces ikut diperiksa untuk deduplikasi. Folder hasil dikecualikan dari Git.

Gunakan satu kode internal tetap per orang. Minta persetujuan sebelum mengetik `YA`. Pastikan hanya satu wajah terlihat dan gambar tajam. Tekan **Spasi** sekali per foto dan ubah sedikit pose atau ekspresi di antara foto. **Esc** menghentikan sesi. Ulangi perintah yang sama untuk melanjutkan. Periksa hasil secara manual karena skrip menyimpan seluruh frame tanpa deteksi otomatis.

- Peserta terdaftar memakai `p001`, `p002` dan seterusnya. Ganti argumen terakhir sesuai sesi. Ambil `latih1`, `latih2`, `validasi` dan `uji` pada waktu berbeda dengan variasi jarak, latar dan pencahayaan. Target awal 20 foto per sesi. Hindari membagi satu rangkaian foto ke beberapa sesi.
- Relawan asing memakai kode berbeda, misalnya `u001 validasi` dan `u002 uji`. Gunakan orang berbeda di kedua kelompok dan di luar peserta terdaftar. Jaga pemetaan kode secara privat agar satu orang tidak mendapat beberapa kode.
- Foto tersimpan di `machine-learning/datasets/<kode>/<sesi>/`. Sebelum training, audit data pribadi terpisah, periksa duplikat antar-sesi dan pastikan tiap frame memuat tepat satu wajah. Simpan model di `machine-learning/models/`. Jangan commit data pribadi, hasil training atau keluaran sensitif.

Jalankan `.\.venv\Scripts\python machine-learning/check_gpu.py` sebelum training. Uji ini memakai bobot acak. Belum ada model terlatih yang dimuat API.

### Training perantara Kaggle

Simpan bobot ImageNet resmi sebagai `machine-learning/models/imagenet/mobilenet_v2-7ebf99e0.pth`. Setelah manifest Kaggle tersedia, jalankan dari root proyek.

```powershell
.\.venv\Scripts\python machine-learning/train_kaggle.py
```

Skrip memverifikasi bobot, menguji satu batch CUDA, lalu melatih MobileNetV2 selama enam epoch dengan batch size 32. Setiap run menyimpan konfigurasi, checkpoint terbaik berdasarkan accuracy validasi, kurva accuracy dan loss, dan confusion matrix validasi di subfolder `machine-learning/results/`. ID pada confusion matrix mengikuti urutan kelas di konfigurasi lokal.

### Melanjutkan pengumpulan dataset pribadi

Progres terakhir ada di [STATUS.md](context/STATUS.md). Lanjutkan dari peserta atau sesi yang belum lengkap. Perintah berikut dijalankan dari root proyek dengan persetujuan peserta.

```powershell
.\.venv\Scripts\python machine-learning/capture.py p002 latih1
.\.venv\Scripts\python machine-learning/capture.py p002 latih2
.\.venv\Scripts\python machine-learning/capture.py p002 validasi
.\.venv\Scripts\python machine-learning/capture.py p002 uji
```

Jalankan tiap perintah pada sesi pengambilan terpisah. Ulangi pola ini dengan `p003` dan `p004` jika kedua peserta tersebut ikut. Gunakan satu kode tetap per orang.

Siapkan dua relawan di luar peserta terdaftar, satu untuk validasi dan satu orang lain untuk uji.

```powershell
.\.venv\Scripts\python machine-learning/capture.py u001 validasi
.\.venv\Scripts\python machine-learning/capture.py u002 uji
```

Setelah pengumpulan, cek jumlah foto per split, file rusak, duplikat lintas sesi dan jumlah wajah per foto. Catat hasil agregat di [STATUS.md](context/STATUS.md). Simpan foto dan pemetaan peserta secara lokal.

## Git dan skill

Anggota yang baru bergabung mulai dari [context/README.md](context/README.md) untuk melihat progres, memilih tugas dan mencatat serah terima.

Ikuti AGENTS.md untuk aturan branch, staging dan review. Gunakan `git status -sb` sebelum mulai. Kedua skill ada di skills/. Jika memakai checkout baru jalankan `.\install-skills.ps1` untuk menyalinnya ke .agents/skills lalu mulai sesi Codex baru.
