# Absensi wajah | Kelompok 17

Prototipe UAS Deep Learning Universitas Bumigora. Halaman awal memeriksa API dan PostgreSQL. Kamera, pengumpulan foto, training dan pencatatan kehadiran masih dalam rencana.

## Pilih lingkungan

| Lingkungan | Compose | Rahasia | Akses | Database |
|---|---|---|---|---|
| Laptop | compose.yaml | .env | http://127.0.0.1:8080 | attendance |
| VPS | compose.server.yaml | .env.server | 127.0.0.1:8180 melalui proxy HTTPS host | attendance_server |

Gunakan satu file Compose sesuai target. Jangan menggabungkan kedua file dengan dua opsi -f. Tidak ada port PostgreSQL yang dipublikasikan.

## Laptop Windows

Siapkan Python 3.12, Node.js 24, Bun, Docker Desktop dengan Linux containers dan driver NVIDIA. Jalankan dari root di PowerShell dengan koneksi internet. Skrip membuat .venv dan .env bila belum ada, memasang dependensi, menjalankan tes, lalu memeriksa CUDA. Opsi -SkipTraining melewati instalasi ML dan uji GPU.

```powershell
.\setup-local.ps1
docker compose --env-file .env -f compose.yaml up --build -d
docker compose --env-file .env -f compose.yaml ps
Invoke-RestMethod http://127.0.0.1:8080/api/health
Invoke-RestMethod http://127.0.0.1:8080/api/ready
```

Buka http://127.0.0.1:8080 dan tekan **Periksa koneksi**. Dokumentasi API lokal tersedia di /api/docs. Matikan dengan `docker compose --env-file .env -f compose.yaml down`. Untuk mengedit UI sambil memakai API Compose, gunakan `cd frontend`, lalu `bun run dev`. Buka http://localhost:3000. Untuk menjalankan API sendiri, atur API_ORIGIN=http://127.0.0.1:8000 sebelum memulai Next.js dan isi PGHOST, PGDATABASE, PGUSER, PGPASSWORD untuk PostgreSQL pengembangan.

## Server Linux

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

Nginx di container menerima trafik dari mesin VPS saja. Untuk uji privat, jalankan `ssh -L 8180:127.0.0.1:8180 user@host` di laptop dan buka http://localhost:8180. Untuk akses publik, konfigurasikan reverse proxy HTTPS pada host ke http://127.0.0.1:8180 dengan domain, sertifikat valid dan header Host yang benar. Terapkan autentikasi dan otorisasi dahulu. Dokumentasi API dinonaktifkan di server. Konfigurasi ini belum melakukan deployment atau memasang sertifikat.

Untuk rollback aplikasi, gunakan checkout terpisah dari commit terakhir yang berfungsi dan file rahasia server yang sama, lalu jalankan ulang perintah Compose server setelah memeriksa kompatibilitas skema. Jangan gunakan down -v. Mengganti password di file tidak otomatis mengganti password database yang sudah ada.

## SQL dan pengujian

PostgreSQL 17 memakai SQL langsung melalui psycopg. Gunakan parameter %s untuk nilai input. SQL di backend/sql dijalankan berurutan saat volume pertama dibuat. Pada volume lama jalankan hanya migrasi yang belum diterapkan. Contoh Bash untuk migrasi server setelah backup, sesuaikan nama file.

```bash
docker compose --env-file .env.server -f compose.server.yaml exec -T db psql -v ON_ERROR_STOP=1 -U attendance_server -d attendance_server < backend/sql/001_init.sql
```

Indeks unik membatasi satu catatan per mahasiswa per tanggal WITA. Tes unit memakai mock koneksi. Endpoint health memeriksa proses dan ready memeriksa akses tabel. Keduanya harus mengembalikan status ok saat integrasi aktif.

## Model dan data

Jalankan `.\.venv\Scripts\python machine-learning/check_gpu.py` untuk menguji satu inferensi CUDA dengan bobot acak. Simpan dataset di machine-learning/datasets dan model di machine-learning/models. Jangan commit data pribadi, hasil training, atau notebook dengan foto dan NIM. Belum ada model terlatih yang dimuat API.

## Git dan skill

Anggota yang baru bergabung mulai dari [context/README.md](context/README.md) untuk melihat progres, memilih tugas dan mencatat serah terima.

Ikuti AGENTS.md untuk aturan branch, staging dan review. Gunakan `git status -sb` sebelum mulai. Kedua skill ada di skills/. Jika memakai checkout baru jalankan `.\install-skills.ps1` untuk menyalinnya ke .agents/skills lalu mulai sesi Codex baru.
