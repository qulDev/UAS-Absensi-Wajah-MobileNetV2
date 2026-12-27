# Absensi wajah | Kelompok 2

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

Untuk instalasi dari nol di Ubuntu, ikuti [panduan VPS uas.mrizqullah.my.id](docs/DEPLOY-VPS.md). Panduan mencakup Git atau pengiriman arsip dari laptop, Docker, Nginx host, Cloudflare Origin CA, akses pratinjau publik terbatas, pengujian dan rollback. Perintah ringkas berikut hanya menjalankan layanan internal bagi akun yang sudah memiliki akses Docker.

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

### Fondasi akun aplikasi (UAS-16A)

API akun di `/api/v1` berbeda dari simulasi. UI akun tersedia di /masuk, /aktivasi, /admin dan /mahasiswa. Dashboard membaca data PostgreSQL sesuai peran dan tanggal WITA. Default `ACCOUNTS_ENABLED=0` menjaga kompatibilitas volume lama. Gunakan data sintetis dan jalankan pengujian PostgreSQL terisolasi sebelum mengaktifkan fitur.

```powershell
.\test-postgres.ps1
```

Setelah pengujian berhasil, cadangkan database lokal, lalu terapkan migrasi 004 pada volume yang sudah memiliki skema 001–003. Pada volume baru, SQL diterapkan otomatis. Jangan menghapus volume.

```powershell
docker compose --env-file .env -f compose.yaml up -d db
Get-Content -Raw backend/sql/004_accounts.sql | docker compose --env-file .env -f compose.yaml exec -T db psql -v ON_ERROR_STOP=1 -U attendance -d attendance
```

Setel `ACCOUNTS_ENABLED=1` dalam .env **lokal** setelah migrasi berhasil, kemudian:

```powershell
docker compose --env-file .env -f compose.yaml up --build -d
docker compose --env-file .env -f compose.yaml exec backend python -m app.create_admin
```

Masukkan sandi unik minimal 15 karakter melalui prompt. Jangan bagikan sandi atau tautan aktivasi. API login menerima role `admin` atau `student`, identifier (nama akun admin atau NIM), dan password. Cookie sesi Secure hanya melalui localhost atau HTTPS. Aksi POST membutuhkan header `X-UAS-Action: 1`; jangan aktifkan CORS lintas origin. Sesi berlaku 8 jam, undangan aktivasi/reset 24 jam, batas operasi hash 20 per menit untuk satu proses. Tidak ada akun bawaan. Endpoint admin membuat token hanya untuk baris mahasiswa yang sudah ada. Buka http://localhost:8080/masuk untuk masuk sebagai admin atau mahasiswa. Admin dapat membuka http://localhost:8080/admin/mahasiswa untuk mencari, menambah, mengoreksi, mengundang, mereset sandi, dan menonaktifkan akun. Koreksi NIM atau penonaktifan mencabut akses tanpa menghapus riwayat; aktivasi ulang memerlukan undangan baru. Gunakan hanya data sintetis untuk pengujian. Riwayat per hari WITA tersedia di `/admin/riwayat` (seluruh mahasiswa, paginasi 25) dan `/mahasiswa/riwayat` (milik sendiri). Riwayat menggunakan data dari tabel attendance, bukan simulasi. Saat integrasi model belum tersedia, jangan menambahkan catatan nyata untuk mengisi tampilan. UI aktivasi/reset menerima tautan dari API admin. Compose server belum mengaktifkan fitur tersebut.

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

Untuk preflight teknis ekstraktor tiga anggota FINAL setelah runtime siap, jalankan dari root:

```powershell
.\.venv\keras-dl\Scripts\python.exe -B -m backend.app.dl_features --iterations 10 --warmup 2
```

Preflight memakai pola piksel RGB sintetis, memverifikasi checksum bobot, mengukur muat/extraksi CPU dan memeriksa konsistensi tensor (1, 3, 2, 512). Tidak membaca foto/dataset, tidak menyimpan fitur, tidak mengukur akurasi atau penolakan wajah asing, dan tidak membuka endpoint. Hasil latency tidak termasuk deteksi wajah, pencocokan atau database.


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

Pilot UAS-13B menggunakan koleksi baru `machine-learning/datasets/pilot-r1/` agar pengumpulan baru terpisah dari foto lama. Pengecualian pilot deskriptif lokal foto lama disetujui pengguna pada 27 Desember 2026. Pengguna telah melaporkan Redmi Note 13 tersambung sebagai kamera Windows. Tutup aplikasi Camera/Chrome sebelum membuka skrip OpenCV. Uji indeks kamera tanpa menyimpan foto:

```powershell
.\.venv\Scripts\python.exe machine-learning/capture.py --preview --camera 1
```

Jika kamera bukan Redmi atau gagal, tutup jendela dengan Esc dan coba indeks 0, 2 atau 3. Indeks bukan nama perangkat dan dapat berubah setelah perangkat terputus. Spasi pada mode pratinjau tidak menyimpan foto. Setelah indeks terkonfirmasi, gunakan indeks yang sama dalam empat sesi berikut (jika kamera Redmi adalah indeks 1):

```powershell
.\.venv\Scripts\python.exe machine-learning/capture.py p001 latih1 --collection pilot-r1 --camera 1
.\.venv\Scripts\python.exe machine-learning/capture.py p001 latih2 --collection pilot-r1 --camera 1
.\.venv\Scripts\python.exe machine-learning/capture.py p001 validasi --collection pilot-r1 --camera 1
.\.venv\Scripts\python.exe machine-learning/capture.py p001 uji --collection pilot-r1 --camera 1
```

Jalankan tiap perintah pada sesi terpisah; `latih1/latih2` adalah referensi kandidat, bukan training bobot. Ketik YA setelah menyetujui penyimpanan lokal, tekan Spasi untuk mengambil setiap sampel (20 per sesi), dan Esc untuk berhenti. Jangan pakai kode berbeda untuk orang yang sama. Untuk relawan lain yang menyetujui, gunakan kode internal baru dalam koleksi yang sama; relawan validasi dan uji harus berbeda.

```powershell
.\.venv\Scripts\python.exe machine-learning/capture.py u001 validasi --collection pilot-r1 --camera 1
.\.venv\Scripts\python.exe machine-learning/capture.py u002 uji --collection pilot-r1 --camera 1
```

Pengambilan dilakukan lokal dan manual; tidak ada kirim ke API atau Git. Setelah pengumpulan, audit jumlah foto, file rusak, duplikat lintas sesi dan jumlah wajah. Catat hanya hasil agregat di [STATUS.md](context/STATUS.md). Jangan membuka foto lama selain pengecualian pilot lokal yang disetujui atau mengubah bobot. Pilot satu peserta belum membuktikan penolakan wajah asing.

### Perbandingan detektor YuNet dan Haar (UAS-13D)

Jalankan dari root proyek dengan Python utama yang memiliki OpenCV, NumPy dan Pillow. Perintah pertama mengunduh [ONNX OpenCV](https://huggingface.co/opencv/face_detection_yunet/blob/main/face_detection_yunet_2023mar.onnx) berlisensi [MIT](https://huggingface.co/opencv/face_detection_yunet/blob/main/LICENSE), memeriksa SHA-256, lalu menjalankan deteksi CPU pada gambar kosong. File yang sudah ada tidak ditimpa. Jika jaringan dibatasi, letakkan file resmi di `machine-learning/models/face_detection_yunet_2023mar.onnx` dan gunakan `preflight` sebagai pengganti `download`. Jangan commit ONNX.

~~~powershell
.\.venv\Scripts\python.exe -B -m backend.app.yunet download
.\.venv\Scripts\python.exe -B -m backend.app.yunet compare
~~~

Mode compare memerlukan konfirmasi YA atas izin peserta. Hanya isi latih2 dan validasi lama diproses lokal. Tidak menyimpan crop. Waktu median/p95 mengukur deteksi dan crop di proses lokal setelah pemanasan. Varians Laplacian dihitung setelah resize 224 dan hanya deskriptif. Jumlah deteksi tunggal tidak membuktikan wajah benar. Benchmark ini tidak mengukur waktu inferensi MobileNetV2 atau waktu absensi.

Untuk koleksi baru yang lengkap dan berizin, gunakan opsi `--detector yunet` pada fase pilot, calibrate dan test di evaluator utama setelah preflight. Tanpa opsi tersebut evaluator memakai Haar. Jangan campur referensi, kunci atau hasil kedua jalur. Jangan timpa kunci eksperimen yang sudah ada. Worker terpisah memuat ulang detektor per probe, sehingga waktu pilot ikut menghitung overhead tersebut.

### Pilot deskriptif koleksi lama

Atas izin pengguna, audit lokal terpisah memakai `python -m backend.app.legacy_participant_pilot audit` dari `.venv` dan `pilot` dari `.venv/keras-dl` jika kedua sesi referensi memiliki minimal 10 crop layak. Mode terpisah `python -m backend.app.legacy_participant_pilot pilot-single` dari `.venv/keras-dl` memakai hanya latih2 dan validasi, atas izin pengguna; bukan pengganti evaluasi dua sesi. Ketik YA hanya setelah izin peserta. Tidak membuka isi uji, tidak mengubah bobot, tidak menyimpan foto atau fitur, tidak menetapkan ambang. Koleksi lama dan baru tidak dicampur.

### Evaluasi kandidat peserta DL R1 (UAS-13B)

Program [participant_pilot.py](backend/app/participant_pilot.py) berjalan offline dan memakai tiga bobot FINAL asli melalui ekstraktor Dense 512. Mode sintetis dapat dijalankan tanpa kamera, foto, PostgreSQL atau OpenCV di runtime Keras:

```powershell
.\.venv\keras-dl\Scripts\python.exe -B -m backend.app.participant_pilot synthetic
```

Untuk evaluasi foto baru yang berizin, gunakan runtime Keras terpisah dengan detektor OpenCV lokal yang sama dengan pengambilan/persiapan proyek. Jika OpenCV tidak tersedia di runtime Keras, evaluator otomatis memakai worker dari `.venv` utama (pipe lokal di memori, tanpa menulis gambar). Cek worker dengan pola kosong:

```powershell
.\.venv\keras-dl\Scripts\python.exe -B -c "import numpy as np; from backend.app.participant_pilot import load_detector; d,v=load_detector(); print(v,d(np.zeros((100,100,3),dtype=np.uint8))[0])"
```

Opsional untuk mengurangi overhead startup worker, pasang OpenCV versi yang sama dalam runtime Keras jika paket tersedia:

```powershell
.\.venv\keras-dl\Scripts\python.exe -m pip install -r backend/requirements-keras-pilot.txt
.\.venv\keras-dl\Scripts\python.exe -m pip check
```

Evaluator utama hanya membaca koleksi baru `machine-learning/datasets/pilot-r1` yang dibuat dengan capture.py. Jangan mencampur foto lama ke pilot-r1. Setiap peserta memerlukan 20 foto per sesi latih1, latih2, validasi, uji; relawan asing 20 foto di satu split saja. Tinjau identitas, sesi terpisah, kualitas dan near-duplicate secara manual. Audit menolak duplikat byte, path symlink, folder salah serta sesi tidak lengkap. Ketik YA untuk mengonfirmasi izin penggunaan seluruh sampel baru sebelum mode audit/pilot/kalibrasi/uji membaca data.

```powershell
.\.venv\keras-dl\Scripts\python.exe -B -m backend.app.participant_pilot audit
.\.venv\keras-dl\Scripts\python.exe -B -m backend.app.participant_pilot pilot
```

Mode pilot memakai referensi dua sesi dan probe validasi; hanya melaporkan konsistensi kosinus peserta secara agregat. Jangan menggunakannya untuk klaim akurasi atau penolakan wajah asing. Kalibrasi penuh membutuhkan minimal dua peserta dan orang asing berbeda antara validasi/uji. Sebelum melihat skor validasi, sepakati empat batas penerimaan: FAR, false non-match peserta (salah tolak + salah identifikasi), salah identifikasi, serta p95 latensi per probe CPU dalam milidetik. Tetapkan variabel PowerShell `$maxFar`, `$maxFrr`, `$maxWrong`, `$maxP95` sesuai keputusan tersebut (rasio 0–1, bukan persen). Tidak ada nilai ambang atau batas produksi bawaan.

```powershell
.\.venv\keras-dl\Scripts\python.exe -B -m backend.app.participant_pilot calibrate --max-far $maxFar --max-frr $maxFrr --max-wrong $maxWrong --max-p95-ms $maxP95
```

Kalibrasi memilih ambang 1:1 dan 1:N dari validasi saja. Jika memenuhi kriteria, kunci menyimpan versi, checksum model dan kode, fingerprint koleksi, batas serta ambang di direktori privat `machine-learning/results/pilot-r1/`. Tidak ada foto, embedding atau referensi wajah yang ditulis. Jika gagal, tahan uji dan minta keputusan tim.

```powershell
.\.venv\keras-dl\Scripts\python.exe -B -m backend.app.participant_pilot test
```

Uji akhir memakai kontrak terkunci, menolak perubahan file/model/kode/runtime atau mode detektor, dan hanya boleh dimulai satu kali. Laporan agregat mencatat accuracy, macro F1, confusion matrix anonim, FAR, FRR, salah identifikasi, coverage, kegagalan deteksi/crop, p95/median latensi CPU dan peak RSS/working set proses Keras (memori worker terpisah belum terukur). FAR verifikasi 1:1 dihitung per pasangan klaim-wajah, FAR identifikasi 1:N per probe asing; pasangan dari satu relawan berkorelasi. Kegagalan deteksi termasuk penyebut percobaan, bukan dibuang. Latensi per probe mencakup decode, crop (termasuk startup worker jika dipakai), fitur dan skor; bukan latensi jaringan/VPS. Uji kestabilan antarframe nyata dan penilaian jumlah relawan masih diperlukan. Jangan membuka akses inferensi atau absensi nyata walaupun uji foto lulus sebelum semua prasyarat terpenuhi.

## Registrasi wajah HP (simulasi UAS-15D)

Fitur ini memakai akun aplikasi aktif, khusus identitas rekaan dengan NIM awalan `TEST-`. Simulasi tidak menggunakan foto atau model; tidak membuat profil wajah aktif dan tidak menulis kehadiran. Gerbang backend dan frontend mati secara default serta selalu mati pada APP_ENV=server.

1. Jalankan `./test-postgres.ps1` untuk uji skema dan transaksi pada database terisolasi.
2. Jika berhasil, cadangkan database lokal. Untuk volume yang sudah berisi migrasi 001-004, terapkan migrasi baru tanpa menghapus volume.

```powershell
docker compose --env-file .env -f compose.yaml up -d db
Get-Content -Raw backend/sql/005_mobile_enrollment_demo.sql | docker compose --env-file .env -f compose.yaml exec -T db psql -v ON_ERROR_STOP=1 -U attendance -d attendance
```

3. Setel dua nilai pada file `.env` lokal (pertahankan nilai lainnya).

```dotenv
ACCOUNTS_ENABLED=1
MOBILE_ENROLLMENT_DEMO=1
```

```powershell
docker compose --env-file .env -f compose.yaml up --build -d
```

4. Buka http://localhost:8080/masuk dengan akun admin lokal. Buat dua mahasiswa rekaan, misalnya TEST-1 dan TEST-2, melalui dashboard dan aktifkan kedua akun dengan undangan aktivasi. Jangan menggunakan NIM sebenarnya.
5. Buka **Kelola registrasi contoh** dari dashboard admin. Buat undangan wajah pada akun contoh. Masuk sebagai mahasiswa yang sesuai pada profil browser terpisah, lalu buka tautan undangan tersebut. Undangan terikat akun dan hanya bisa dipakai sekali.
6. Pilih **Gunakan undangan**, setujui latihan, ambil 20 sampel contoh sesuai lima posisi. Coba kondisi buram, kosong dan ganda, reload status, lalu verifikasi contoh. Di dashboard admin perbarui daftar, tinjau dan setujui simulasi. Status akhir disetujui_demo, bukan profil aktif.
7. Untuk menguji izin kamera fisik, buka pratinjau halaman utama secara terpisah. Pilih kamera depan/default atau belakang, tekan Aktifkan kamera, lalu matikan. Saat berganti kamera atau meninggalkan halaman, semua track dihentikan. Tidak ada unggahan. Pengujian kamera HP jarak jauh memerlukan HTTPS dan lingkungan yang secara eksplisit disiapkan untuk tes; jangan membuka router simulasi publik.

Simpan undangan hanya untuk akun contoh. Jangan mempublikasikan token, status individu atau dump tabel. Untuk mematikan fitur, ubah MOBILE_ENROLLMENT_DEMO=0 dan jalankan ulang Compose. Jangan hapus volume.

## Git dan skill

Anggota yang baru bergabung mulai dari [context/README.md](context/README.md) untuk melihat progres, memilih tugas dan mencatat serah terima.

Ikuti AGENTS.md untuk aturan branch, staging dan review. Gunakan `git status -sb` sebelum mulai. Kedua skill ada di skills/. Jika memakai checkout baru jalankan `.\install-skills.ps1` untuk menyalinnya ke .agents/skills lalu mulai sesi Codex baru.
