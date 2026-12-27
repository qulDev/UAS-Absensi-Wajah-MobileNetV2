# Deploy pratinjau UAS di uas.mrizqullah.my.id

Untuk rilis lewat GitHub, ikuti [rencana dan lembar bukti](RENCANA-DEPLOY.md). Gunakan langkah 3B setelah review dan verifikasi SHA.

Target panduan ini VPS Ubuntu 24.04 LTS baru dengan Bash, akses sudo dan Cloudflare Proxied. Setelah berhasil, anggota tim bisa membuka pratinjau kamera tanpa Basic Auth dan memeriksa koneksi database. Pengenalan wajah, hak akses per mahasiswa dan pencatatan absensi masih menunggu integrasi. Jangan gunakan data peserta di demo ini.

Browser → Cloudflare → Nginx Ubuntu (HTTPS dan login) → Nginx Compose (127.0.0.1:8180) → Next.js atau FastAPI → PostgreSQL internal.

Jalankan satu blok per langkah. Berhenti bila ada kesalahan. Semua perintah berjalan di VPS kecuali yang berlabel laptop. Gunakan sesi Bash yang sama. Untuk VPS yang sudah menjalankan situs lain, pertahankan konfigurasi dan firewall yang ada, cek konflik dengan `sudo nginx -T` secara privat dan cadangkan konfigurasi sebelum mengubahnya.

## 1. Periksa jaringan dan masuk ke VPS

- Di Cloudflare DNS cek record A `uas` menuju IPv4 VPS dengan awan oranye. Jika ada AAAA, pastikan IPv6 menuju VPS yang sama. Pastikan sertifikat edge aktif untuk hostname ini.
- Pada firewall penyedia VPS izinkan port SSH aktual dari IP admin. Izinkan TCP 80 dan 443 hanya dari [rentang IPv4 dan IPv6 Cloudflare](https://www.cloudflare.com/ips/). Tolak trafik masuk lainnya pada VPS baru. Jangan buka 8180, 3000, 8000 atau 5432. Jika UFW aktif, selaraskan aturannya. Uji sesi SSH kedua sebelum menutup yang pertama.
- Siapkan aturan **Bypass cache** untuk hostname `uas.mrizqullah.my.id`, terutama bila ada aturan cache global. Jangan gunakan Flexible. Pengaturan Full (strict) diterapkan setelah sertifikat origin siap di langkah 6. Periksa dampak pada subdomain lain sebelum mengubah pengaturan seluruh zona.

Di PowerShell laptop ganti alamat contoh dengan IP VPS langsung dan pakai akun sudo milikmu.

```powershell
$Vps = 'ubuntu@203.0.113.10'
ssh $Vps
```

Jika penyedia hanya memberikan root, masuk dengan `ssh root@IP_VPS`, jalankan `adduser ubuntu` dan `usermod -aG sudo ubuntu`. Bila root menggunakan kunci SSH, salin kunci **publik** yang diizinkan dengan `install -d -m 700 -o ubuntu -g ubuntu /home/ubuntu/.ssh` lalu `install -m 600 -o ubuntu -g ubuntu /root/.ssh/authorized_keys /home/ubuntu/.ssh/authorized_keys` untuk akun baru. Uji login ubuntu dan `sudo -v` di sesi kedua.

```bash
hostnamectl
cat /etc/os-release
df -h /
free -h
sudo ss -ltnp
sudo apt update && sudo apt upgrade -y
sudo apt install -y git curl ca-certificates openssl nginx apache2-utils python3 nano
git --version
sudo systemctl enable --now nginx
```

Jika sistem meminta reboot, lakukan saat aman lalu masuk ulang. Pada VPS baru, pastikan port 80, 443 dan 8180 tidak dipakai layanan lain sebelum instalasi.

## 2. Pasang Docker Engine dan plugin Compose

Gunakan [repositori resmi Docker Ubuntu](https://docs.docker.com/engine/install/ubuntu/). Jika Docker sudah ada, cek versi dan konflik paket terlebih dahulu. Jangan menghapus instalasi atau volume yang dipakai proyek lain.

```bash
sudo install -m 0755 -d /etc/apt/keyrings
sudo curl -fsSL https://download.docker.com/linux/ubuntu/gpg -o /etc/apt/keyrings/docker.asc
sudo chmod a+r /etc/apt/keyrings/docker.asc
sudo tee /etc/apt/sources.list.d/docker.sources >/dev/null <<EOF
Types: deb
URIs: https://download.docker.com/linux/ubuntu
Suites: $(. /etc/os-release && echo "${UBUNTU_CODENAME:-$VERSION_CODENAME}")
Components: stable
Architectures: $(dpkg --print-architecture)
Signed-By: /etc/apt/keyrings/docker.asc
EOF
sudo apt update
sudo apt install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
sudo systemctl enable --now docker
sudo docker run --rm hello-world
sudo docker compose version
```

## 3. Ambil kode dengan salah satu cara

**A. Arsip kode lokal**, gunakan cara ini bila perubahan yang ingin dirilis belum tersedia pada commit yang ditinjau. Dari root proyek di terminal PowerShell kedua, isi `$Vps` lagi. Periksa perubahan dan daftar berkas. Perintah ini mengambil isi kerja saat ini, termasuk perubahan frontend yang belum di-commit. Periksa bahwa hanya kode aplikasi, SQL skema, manifest dan konfigurasi yang ikut. Jangan mengirim seluruh direktori.

```powershell
$Vps = 'ubuntu@203.0.113.10'
git status -sb
git log -1 --oneline
$files = git ls-files --cached --others --exclude-standard -- backend/app backend/sql backend/Dockerfile backend/.dockerignore backend/requirements.txt backend/requirements-inference.txt frontend/src frontend/Dockerfile frontend/.dockerignore frontend/bun.lock frontend/package.json frontend/next.config.mjs frontend/postcss.config.mjs frontend/tsconfig.json compose.server.yaml infrastructure/nginx/server.conf
$files += 'infrastructure/nginx/uas.mrizqullah.my.id.conf'
$files = $files | Sort-Object -Unique
$files
$archive = Join-Path $env:TEMP 'uas-demo.tar.gz'
tar.exe -czf $archive -- $files
if ($LASTEXITCODE -ne 0) { throw 'Arsip gagal dibuat' }
tar.exe -tzf $archive
Get-FileHash $archive
```

Setelah meninjau daftar, jalankan `scp $archive "$($Vps):uas-demo.tar.gz"`. Di VPS cocokkan hash dengan laptop sebelum ekstraksi ke direktori baru.

```bash
sha256sum "$HOME/uas-demo.tar.gz"
```

```bash
mkdir "$HOME/uas" && tar -xzf "$HOME/uas-demo.tar.gz" -C "$HOME/uas"
```

**B. Jika sudah ada remote**, pakai alternatif ini setelah konfigurasi dan versi UI yang diinginkan tersedia di commit yang ditinjau. Untuk repo privat, daftarkan public key VPS sebagai deploy key read-only dan verifikasi sidik jari host Git. Jangan masukkan token dalam URL.

```bash
read -rp 'URL Git SSH atau HTTPS: ' repo
read -rp 'Hash commit yang ditinjau: ' revision
git clone "$repo" "$HOME/uas" && git -C "$HOME/uas" switch --detach "$revision"
git -C "$HOME/uas" log -1 --oneline
```

## 4. Jalankan aplikasi internal

```bash
cd "$HOME/uas"
test -f infrastructure/nginx/uas.mrizqullah.my.id.conf && test -f compose.server.yaml
sudo docker compose ls
sudo docker volume ls --filter name=uas-server
```

Jika `uas-server` atau volumenya sudah ada, gunakan rahasia lama dan lakukan backup langkah 8 dahulu. Untuk instalasi baru buat password di VPS satu kali. Jangan menyalin `.env` laptop. Fungsi `uas` berlaku di sesi ini, definisikan ulang setelah login kembali.

```bash
cd "$HOME/uas"
if [ ! -e .env.server ]; then
  (umask 077; password=$(openssl rand -hex 32) && printf 'SERVER_DB_PASSWORD=%s\n' "$password" > .env.server)
fi
chmod 600 .env.server
uas() { sudo docker compose --env-file .env.server -f compose.server.yaml "$@"; }
uas config -q && uas up --build -d --wait --wait-timeout 180
uas ps
curl -fsS http://127.0.0.1:8180/ -o /dev/null
curl -fsS http://127.0.0.1:8180/api/health
curl -fsS http://127.0.0.1:8180/api/ready
```

Kedua endpoint harus menghasilkan `{"status":"ok"}`. Health memeriksa proses API. Ready juga membaca skema PostgreSQL. Aplikasi belum memerlukan Python ML, GPU atau Bun di host.

## 5. Buat sertifikat Cloudflare Origin CA

Gunakan [Origin CA](https://developers.cloudflare.com/ssl/origin-configuration/origin-ca/) dengan private key tetap di VPS. Pada instalasi pertama jalankan blok ini. Jika file sudah ada, periksa sertifikat lama sebelum melakukan rotasi.

```bash
sudo install -d -o root -g www-data -m 0750 /etc/nginx/uas
sudo sh -ec '
  cd /etc/nginx/uas
  umask 077
  test ! -e origin.key && test ! -e origin.pem || exit 1
  openssl req -new -newkey rsa:2048 -nodes -keyout origin.key -out origin.csr \
    -subj "/CN=uas.mrizqullah.my.id" -addext "subjectAltName=DNS:uas.mrizqullah.my.id"
  cat origin.csr
'
```

Di Cloudflare pilih domain **mrizqullah.my.id → SSL/TLS → Origin Server → Create Certificate**. Pilih **Use my private key and CSR**, tempel seluruh CSR dari output termasuk baris BEGIN dan END. Batasi hostname ke `uas.mrizqullah.my.id`. Pilih masa berlaku dan catat tanggal perpanjangan. Salin **Origin Certificate** format PEM ke editor berikut, simpan dengan Ctrl+O, Enter, lalu Ctrl+X. Jangan menyalin isi `origin.key`.

```bash
sudo nano /etc/nginx/uas/origin.pem
sudo chmod 600 /etc/nginx/uas/origin.key
sudo openssl x509 -in /etc/nginx/uas/origin.pem -noout -dates -checkhost uas.mrizqullah.my.id
```

Pastikan hostname cocok dan tanggal berlaku benar. Browser biasa tidak memercayai Origin CA secara langsung. Pertahankan proxy Cloudflare aktif.

## 6. Pasang Nginx host

Pratinjau publik menggunakan `auth_basic off` dan hanya melayani GET/HEAD untuk halaman utama, aset statis Next.js, favicon dan health/ready. Rute lain ditolak. Jangan membuka endpoint akun, registrasi atau absensi sebelum otorisasi aplikasi diuji. Simpan file htpasswd lama secara privat untuk pemulihan bila diperlukan.

Nginx hanya memercayai header IP pengunjung dari [jaringan Cloudflare](https://developers.cloudflare.com/fundamentals/concepts/cloudflare-ip-addresses/). Blok ini memvalidasi kedua daftar sebelum menulis konfigurasi. Ulangi bila daftar berubah, sesuaikan firewall dan uji ulang Nginx.

```bash
sudo python3 - <<'PY'
from ipaddress import ip_network
from pathlib import Path
from urllib.request import urlopen

lines = []
for version in (4, 6):
    with urlopen(f"https://www.cloudflare.com/ips-v{version}", timeout=15) as response:
        nets = [ip_network(value) for value in response.read().decode().split()]
    if not nets or any(n.version != version or n.prefixlen == 0 for n in nets):
        raise ValueError("Daftar jaringan Cloudflare tidak valid")
    lines.extend(f"set_real_ip_from {n};\n" for n in nets)
Path("/etc/nginx/uas/cloudflare-realip.conf").write_text("".join(lines))
PY
```

Pasang [konfigurasi host](../infrastructure/nginx/uas.mrizqullah.my.id.conf) satu kali. Pastikan tidak ada site lama dengan nama sama. Jangan mengganti `server.conf` di container. Jika IPv6 dimatikan di kernel, hapus kedua baris `listen [::]` pada salinan host.

```bash
cd "$HOME/uas"
site=uas.mrizqullah.my.id.conf
sudo install -m 644 "infrastructure/nginx/$site" "/etc/nginx/sites-available/$site"
sudo ln -s "/etc/nginx/sites-available/$site" "/etc/nginx/sites-enabled/$site"
sudo nginx -t && sudo systemctl reload nginx
```

Di Cloudflare atur **SSL/TLS → Overview → Full (strict)** untuk hostname ini, gunakan Configuration Rule khusus hostname jika situs lain memerlukan mode berbeda. Pastikan pengalihan HTTP ke HTTPS aktif di edge untuk hostname ini atau gunakan redirect 308 dari Nginx. Jangan kirim kredensial lewat HTTP.

## 7. Uji sebelum membagikan tautan

Di VPS yang telah terpasang, cadangkan konfigurasi saat ini dan terapkan template terbaru. Dari PowerShell laptop salin template ke home akun VPS; contoh untuk root pada IP yang diketahui.

```powershell
scp .\infrastructure\nginx\uas.mrizqullah.my.id.conf root@172.104.33.232:~/uas-preview-nginx.conf
ssh root@172.104.33.232
```

Di VPS pastikan file site aktif sesuai konfigurasi sebelumnya. Jika berbeda, hentikan dan sesuaikan target.

```bash
(
  set -eu
  site=/etc/nginx/sites-available/uas.mrizqullah.my.id.conf
  test -f "$site"
  test "$(readlink -f /etc/nginx/sites-enabled/uas.mrizqullah.my.id.conf)" = "$site"
  backup="/etc/nginx/uas/host-$(date -u +%Y%m%dT%H%M%SZ).conf.bak"
  sudo cp -a "$site" "$backup"
  sudo install -m 644 "$HOME/uas-preview-nginx.conf" "$site"
  if sudo nginx -t && sudo systemctl reload nginx; then
    echo "Konfigurasi dimuat. Cadangan: $backup"
  else
    sudo cp -a "$backup" "$site"
    sudo nginx -t && sudo systemctl reload nginx
    exit 1
  fi
)
```

Dari laptop (tanpa kredensial, tanpa -k):

```powershell
$url = 'https://uas.mrizqullah.my.id'
curl.exe -I http://uas.mrizqullah.my.id/
curl.exe -I "$url/"
curl.exe -fsS "$url/api/health"
curl.exe -fsS "$url/api/ready"
curl.exe -o NUL -sS -w "%{http_code}" "$url/admin/mahasiswa"
curl.exe -o NUL -sS -w "%{http_code}" "$url/api/v1/admin/students"
curl.exe -X POST -o NUL -sS -w "%{http_code}" "$url/api/ready"
```

Syarat: HTTP dialihkan ke HTTPS, halaman utama 200 tanpa tantangan Basic Auth, health/ready berisi status ok, rute privat 404 dan permintaan POST 405. Buka halaman utama melalui jendela privat dan uji pratinjau serta penghentian kamera. Jika gagal, tahan pembagian tautan dan pulihkan konfigurasi dari cadangan.

## 8. Pembaruan, backup dan pemulihan

Catat hash commit atau SHA-256 arsip yang berhasil. Simpan salinan rilis lama dan rahasia server secara terpisah dengan akses terbatas. Sebelum upgrade, dari direktori aktif dengan fungsi `uas` langkah 4 jalankan berikut.

```bash
(
  set -eu
  umask 077
  mkdir -p "$HOME/backup-uas"
  dump="$HOME/backup-uas/attendance-$(date -u +%Y%m%dT%H%M%SZ).dump"
  uas exec -T db pg_dump -U attendance_server -d attendance_server -Fc > "$dump"
  uas exec -T db pg_restore -l < "$dump" >/dev/null
  echo "Daftar isi backup terbaca di $dump"
)
```

- Uji pemulihan di database terisolasi sebelum migrasi. Simpan dump terenkripsi di lokasi privat. Jangan unggah ke Git. Pemeriksaan daftar isi saja belum menguji pemulihan.
- Siapkan rilis di direktori baru seperti `$HOME/uas-v2` sesuai langkah 3. Dari direktori baru gunakan `uas() { sudo docker compose -p uas-server --env-file "$HOME/uas/.env.server" -f compose.server.yaml "$@"; }`. Pertahankan direktori lama dan nama proyek agar volume tetap sama. Jalankan `uas config -q`. Terapkan hanya SQL baru yang ditinjau pada volume lama mengikuti [petunjuk SQL](../README.md#sql-dan-pengujian). Mengubah password di file saja tidak merotasi password database lama.
- Jalankan `uas up --build -d --wait --wait-timeout 180 && uas restart nginx` agar proxy internal memuat ulang alamat container. Jika konfigurasi host berubah, cadangkan salinan lama di luar `sites-enabled`, pasang file baru tanpa mengulang symlink dan jalankan `sudo nginx -t && sudo systemctl reload nginx`. Ulangi langkah 7.
- Jika gagal dan skema kompatibel, kembali ke direktori rilis sebelumnya memakai rahasia dan proyek yang sama. Jalankan ulang perintah up dan restart di atas, pulihkan konfigurasi host lama bila berubah dan ulangi pengujian. Jika skema tidak kompatibel, hentikan penulisan dan pulihkan backup ke database terpisah untuk verifikasi sebelum beralih. Jangan jalankan `down -v`.
- Untuk menutup pratinjau jalankan `uas stop`. Simpan file htpasswd lama untuk rollback. Catat masa berlaku Origin CA dan perbarui sebelum kedaluwarsa.

## Diagnosis cepat

| Gejala | Pemeriksaan |
|---|---|
| 521 atau 522 | Cek IP DNS, firewall Cloudflare, `sudo systemctl status nginx` dan listener 443. |
| 525 atau 526 | Cek `sudo nginx -t`, pasangan key dan sertifikat, masa berlaku dan hostname. Pertahankan Full (strict). |
| Redirect berulang | Periksa mode SSL dan aturan pengalihan Cloudflare. |
| Prompt Basic Auth masih muncul | Periksa site aktif, `sudo nginx -t`, reload dan uji jendela privat. |
| 502 atau 503 | Ulangi langkah 4 bagian curl. Cek `uas ps` dan `uas logs --tail 40 backend nginx db` secara privat. |
| Kamera tidak tersedia | Pastikan browser membuka HTTPS, izin kamera aktif dan kamera tidak sedang dipakai aplikasi lain. |

## 9. Mengaktifkan absensi wajah live MobileNetV2 di VPS (Demo kelompok)

Pastikan langkah 1–8 sudah berjalan dan backup database sudah dibuat.

### A. Salin 3 bobot asli FINAL ke VPS (di luar Git & Docker image)

Di VPS buat direktori model beserta subfolder `ensemble/` (sesuai `konfigurasi_terbaik.json`) dengan izin baca untuk container (UID 10001):

```bash
sudo install -d -m 0755 /opt/uas-models /opt/uas-models/ensemble
```

Dari PowerShell laptop, salin `konfigurasi_terbaik.json` dan ketiga file `.keras` asli dari subfolder `ensemble\` (jangan unggah ke Git):

```powershell
$final = '.\machine-learning\DL\hasil_absensi\perbaikan_r1\batches\FINAL_20261225_124828'
scp "$final\konfigurasi_terbaik.json" "${Vps}:/tmp/"
scp "$final\ensemble\IMP02_FT60.keras" "$final\ensemble\IMP02_FT60_S124.keras" "$final\ensemble\IMP02_FT60_S125.keras" "${Vps}:/tmp/"
```

Di VPS pindahkan ke `/opt/uas-models` dan `/opt/uas-models/ensemble`, lalu atur izin baca:

```bash
sudo mv /tmp/konfigurasi_terbaik.json /opt/uas-models/
sudo mv /tmp/IMP02_FT60*.keras /opt/uas-models/ensemble/
sudo chmod 0644 /opt/uas-models/konfigurasi_terbaik.json /opt/uas-models/ensemble/IMP02_FT60*.keras
ls -lh /opt/uas-models /opt/uas-models/ensemble
```

### B. Terapkan migrasi SQL pada volume lama (tanpa menghapus volume)

Setelah backup database (langkah 8), terapkan migrasi yang belum dijalankan:

```bash
cd "$HOME/uas"
uas() { sudo docker compose --env-file .env.server -f compose.server.yaml "$@"; }
uas exec -T db psql -v ON_ERROR_STOP=1 -U attendance_server -d attendance_server < backend/sql/004_accounts.sql
uas exec -T db psql -v ON_ERROR_STOP=1 -U attendance_server -d attendance_server < backend/sql/006_face_profiles.sql
```

### C. Aktifkan fitur di `.env.server` lalu build & jalankan

Tambahkan konfigurasi berikut ke `.env.server` (pertahankan `SERVER_DB_PASSWORD` lama):

```dotenv
INSTALL_ML=1
ACCOUNTS_ENABLED=1
RECOGNITION_ENABLED=1
RECOGNITION_THRESHOLD=0.80
RECOGNITION_DETECTOR=haar
RECOGNITION_PRELOAD=1
MODEL_HOST_DIR=/opt/uas-models
```

Build image backend ML (TensorFlow 2.22 CPU + OpenCV headless, 1 worker) dan jalankan ulang:

```bash
uas config -q
uas up --build -d --wait --wait-timeout 240
uas restart nginx
curl -fsS http://127.0.0.1:8180/api/health
curl -fsS http://127.0.0.1:8180/api/ready
```

Buat akun admin awal bila belum ada:

```bash
uas exec backend python -m app.create_admin
```

Perbarui konfigurasi Nginx host memakai `infrastructure/nginx/uas.mrizqullah.my.id.conf` terbaru (langkah 7) agar rute `/masuk`, `/admin`, `/mahasiswa` dan `/api/v1/` terbuka, sedangkan rute simulasi demo tetap 404.

### D. Urutan uji demo di `https://uas.mrizqullah.my.id`

1. Pastikan rute simulasi mati (`404`): `/login` harus **404**.
2. Buka `/masuk` (atau tombol **Login Admin** di halaman utama) → login sebagai admin.
3. Buka **Mahasiswa** (`/admin/mahasiswa`) → tambahkan data anggota kelompok → klik **Daftarkan wajah** (`/admin/registrasi-kamera`) untuk mengambil 12 sampel wajah tiap anggota, lalu tekan **Verifikasi wajah** untuk mengambil frame baru. Profil hanya disimpan setelah verifikasi berhasil.
4. Buka halaman utama **`https://uas.mrizqullah.my.id/`** (tanpa perlu login!) → klik **Mulai absen wajah** → uji anggota terdaftar (**Hadir** lalu **Sudah Absen**) dan 1–2 orang luar kelompok (**Tidak Dikenali**).
5. Jika orang luar masih lolos atau anggota sering ditolak, sesuaikan `RECOGNITION_THRESHOLD` di `.env.server` (mis. `0.82` atau `0.78`) lalu jalankan `uas up -d backend`.
6. Di dashboard admin, buka **Riwayat** (`/admin/riwayat`) untuk melihat rekap WITA, skor Cosine, dan mengunduh CSV.
