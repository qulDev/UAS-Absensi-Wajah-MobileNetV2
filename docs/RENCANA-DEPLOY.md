# Rencana dan lembar bukti deployment UAS Kelompok 2

**Target** — Pratinjau privat aplikasi absensi wajah MobileNetV2 di Ubuntu 4 vCPU/8 GB melalui https://uas.mrizqullah.my.id. Versi Ubuntu, kapasitas disk dan layanan aktif perlu diperiksa pada VPS. Gunakan [panduan perintah](DEPLOY-VPS.md) bersama checklist ini. Angka dan respons di kolom target adalah kriteria penerimaan. Isi hasil aktual saat pelaksanaan.

**Cakupan** — Pratinjau kamera lokal di browser, Next.js, FastAPI, PostgreSQL 17 dan dua lapisan Nginx. APP_ENV=server berlaku untuk frontend dan backend. Tidak ada simulasi lokal, inferensi, pengumpulan wajah, unggahan 80 foto, data laptop atau pencatatan kehadiran. Jangan pasang TensorFlow atau perangkat training untuk rilis ini.

Browser → Cloudflare Proxied → HTTPS Nginx Ubuntu (pratinjau publik terbatas dan pembatasan permintaan) → 127.0.0.1:8180 → Nginx Compose → Next.js atau FastAPI → PostgreSQL internal melalui FastAPI.

## 1. Pembagian kerja dan bukti

| Tahap | Pelaksana dan lokasi | Pekerjaan dan syarat lanjut | Bukti untuk laporan |
|---|---|---|---|
| A | Programmer, laptop | Bandingkan perubahan dengan origin/main, review, tes, push branch, PR, tetapkan commit rilis. | A1 ringkasan diff aman, A2 hasil tes, A3 URL PR dan SHA lengkap |
| B | Admin, konsol penyedia dan SSH | Verifikasi sidik jari SSH terhadap konsol penyedia, OS, CPU, RAM, disk, layanan dan firewall. Pertahankan sesi pertama sampai login kedua berhasil. | B1 spesifikasi, B2 port yang relevan disamarkan |
| C | Admin, Ubuntu | Pasang Git, curl, CA, OpenSSL, Nginx, apache2-utils dan Docker Engine beserta plugin Compose. Ikuti langkah 1–2 panduan. | C1 versi Git, Nginx, Docker, Compose, C2 hasil hello-world |
| D | Programmer, VPS | Clone setelah push dan review, cocokkan SHA. Periksa volume lama. Buat .env.server hanya untuk instalasi baru. | D1 SHA cocok dengan A3, D2 izin 600 dan hasil config -q |
| E | Programmer, VPS | Bangun stack dan uji halaman utama, health, ready serta penolakan rute simulasi dari loopback. | E1 status empat container, E2 respons internal |
| F | Admin, VPS dan Cloudflare | Buat Origin CA, login per anggota dan konfigurasi host. Jalankan nginx -t, reload dan uji penolakan akses tanpa login. | F1 masa berlaku sertifikat dan nginx -t, F2 respons 401 |
| G | Admin, Cloudflare | Aktifkan DNS Proxied, Full (strict), pengalihan HTTPS dan bypass cache untuk hostname ini. | G1 record disamarkan, G2 mode TLS dan aturan cache |
| H | Penguji, laptop dan HP | Uji matriks di bawah, catat kendala, koreksi dan hasil uji ulang. Tahan pembagian tautan jika ada kegagalan akses. | H1 status HTTP, H2 tampilan tanpa wajah, H3 catatan rollback |

## 2. Rilis Git tanpa kehilangan perubahan laptop

Pada pemeriksaan awal, main lokal tertinggal tujuh commit dan ada berkas baru yang belum terlacak. Periksa lagi sebelum eksekusi. Hindari pull langsung pada direktori kerja ini. Jangan reset, membersihkan folder, menimpa pekerjaan anggota lain, atau mengunggah semua isi direktori.

```powershell
git status -sb
git fetch origin
git log -1 --oneline origin/main
git diff --stat origin/main
git ls-files --others --exclude-standard
git worktree add -b chore/prepare-vps-release ../UAS-release origin/main
```

Gunakan nama branch dan direktori baru jika nama itu sudah dipakai. Pertahankan direktori asli. Di worktree baru, bandingkan dan pindahkan perubahan aman per file termasuk berkas yang belum terlacak di laptop. Periksa khusus compose.server.yaml, backend/app, backend/sql, frontend/src, lockfile dan konfigurasi Nginx. Tinjau perubahan remote sebelum menyalin. Ikuti [aturan publikasi](../context/GITHUB.md). Jangan memasukkan .env, kunci, folder agen, .venv, keluaran build, data, foto, model atau arsip.

```powershell
Set-Location ../UAS-release
git status -sb
# Contoh satu kelompok. Sesuaikan daftar dengan perubahan yang sudah ditinjau.
git add -- compose.server.yaml docs/DEPLOY-VPS.md docs/RENCANA-DEPLOY.md
git diff --cached --check
git diff --cached --stat
git diff --cached
git commit -m "chore(deploy): siapkan pratinjau privat Ubuntu"
```

Ulangi per kelompok perubahan. Tes dari worktree rilis dengan dependensi yang sesuai. Jalankan tes backend dan PostgreSQL terisolasi jika relevan, bun install --frozen-lockfile, bun test, bun run typecheck dan bun run build dari frontend. Periksa Compose server dengan password dummy sementara, tanpa mencetak konfigurasi. Pastikan kedua layanan memakai APP_ENV=server. Hentikan bila ada kegagalan atau file aman yang tertinggal.

```powershell
git status -sb
git log -1 --format=%H
git push -u origin chore/prepare-vps-release
git ls-remote origin refs/heads/chore/prepare-vps-release
```

Buka PR untuk review. Cocokkan SHA branch dengan GitHub. Jangan merge otomatis. Catat SHA yang disepakati tim untuk rilis. Jika PR kemudian digabung, gunakan SHA hasil merge yang sudah diverifikasi. Arsip lokal lama tidak menjadi sumber rilis ini.

## 3. Instalasi VPS dan pengambilan kode

Gunakan langkah 1–2 [panduan Ubuntu](DEPLOY-VPS.md) untuk akun sudo, pembaruan, Git, Nginx dan Docker. Lakukan pemeriksaan firewall lebih dahulu. Jika domain belum aktif di Cloudflare, tambahkan zona mrizqullah.my.id, periksa seluruh record yang ada termasuk email, lalu sesuaikan nameserver registrar hanya bila diperlukan dan setelah memastikan layanan lain tetap berjalan. Tunda publikasi record baru sampai origin siap.

Di akun sudo VPS, gunakan perintah berikut sebagai pengganti langkah 3 panduan. Untuk instalasi pertama gunakan clone. Untuk pembaruan gunakan fetch dan direktori rilis baru agar versi sebelumnya tetap tersedia.

```bash
(
  set -eu
  read -rp 'SHA rilis penuh dari GitHub: ' revision
  [[ "$revision" =~ ^[0-9a-f]{40}$ ]] || exit 1
  git clone https://github.com/qulDev/UAS-Absensi-Wajah-MobileNetV2.git "$HOME/uas"
  cd "$HOME/uas"
  git switch --detach "$revision"
  test "$(git rev-parse HEAD)" = "$revision"
  git log -1 --format=%H
  git status -sb
)
```

Hentikan bila SHA berbeda atau folder sudah ada. Untuk repo privat gunakan deploy key baca-saja. Jangan menaruh token di URL. Periksa versi layanan dengan git --version, nginx -v, sudo docker version dan sudo docker compose version.

Ikuti langkah 4 panduan. Bila volume atau proyek lama ada, lakukan backup dan uji pemulihan sesuai langkah 8 sebelum mengganti rilis. Untuk instalasi baru buat SERVER_DB_PASSWORD acak di VPS, simpan hanya di .env.server dengan izin 600. Pakai compose.server.yaml dan nama proyek uas-server. Jangan menyalin .env lokal. Periksa tanpa membuka nilai rahasia.

```bash
cd "$HOME/uas"
stat -c '%a %n' .env.server
sudo docker compose -p uas-server --env-file .env.server -f compose.server.yaml config -q && echo 'Konfigurasi valid'
```

Uji loopback sebelum lanjut. Jika container belum sehat, periksa log secara privat. Pastikan hanya 127.0.0.1:8180 dipublikasikan oleh Compose. Jangan membuka 3000, 8000, 8180 atau 5432 ke internet.

## 4. Nginx dan Cloudflare

1. Ikuti langkah 5–6 panduan. Buat private key dan CSR di VPS. Kirim hanya CSR ke Cloudflare Origin Server, batasi sertifikat ke uas.mrizqullah.my.id. Pasang sertifikat, aturan pratinjau publik, daftar IP Cloudflare dan konfigurasi Nginx host. Jangan merekam layar saat memasukkan rahasia.
2. Jalankan sudo nginx -t sebelum reload. Uji origin melalui loopback sesuai langkah 7. Pastikan akses tanpa autentikasi mendapat 401 dan origin hanya menerima trafik web dari rentang Cloudflare. Batasi SSH ke IP admin yang sah.
3. Di DNS, buat atau periksa A bernama uas menuju IPv4 VPS dari panel penyedia dengan Proxied aktif dan TTL Auto. Periksa AAAA dan konflik CNAME. Aktifkan Full (strict) untuk hostname ini setelah origin siap. Hindari perubahan seluruh zona bila berdampak pada situs lain. Cek sertifikat edge aktif, redirect HTTPS dan bypass cache.
4. Jalankan langkah 7 panduan dari laptop. Masukkan sandi secara interaktif. Jangan gunakan opsi -k untuk domain publik. Periksa hasil dari ponsel juga.

## 5. Matriks pengujian untuk diisi

| ID | Pengujian | Target | Hasil aktual, waktu WITA dan bukti |
|---|---|---|---|
| T01 | SHA GitHub dan VPS | Identik | Belum diuji |
| T02 | Compose dan layanan | Konfigurasi valid, empat layanan aktif, database dan backend sehat | Belum diuji di VPS |
| T03 | Loopback /, /api/health, /api/ready | HTTP 200, kedua API mengembalikan {"status":"ok"} | Belum diuji |
| T04 | HTTP domain | Redirect ke HTTPS yang sama | Belum diuji |
| T05 | HTTPS tanpa login pada / dan /api/ready | Keduanya 401 | Belum diuji |
| T06 | HTTPS dengan login pada / dan kedua API | 200, sertifikat valid, API ok | Belum diuji |
| T07 | /login, /register, /attendance, /history, /students dan /api/docs setelah login host | 404 pada mode server | Belum diuji |
| T08 | Izin kamera ditolak dan coba lagi | Pesan jelas, dapat mencoba kembali | Belum diuji |
| T09 | Kamera aktif lalu berhenti atau tab ditutup | Indikator padam, tidak ada unggahan frame | Belum diuji |
| T10 | Backup dan rollback | Backup dapat dipulihkan pada DB terisolasi, versi lama siap bila ada | Belum diuji |

Jika instalasi pertama gagal, tahan publikasi dan hentikan stack dengan uas stop dari sesi langkah 4. Pertahankan volume. Untuk pembaruan, ikuti langkah 8 panduan dan kembali ke versi aplikasi sebelumnya jika skema kompatibel. Jangan jalankan down -v.

## 6. Kerangka laporan UAS

1. **Pendahuluan** — tujuan, ruang lingkup pratinjau dan batas pengenalan wajah.
2. **Lingkungan** — tabel spesifikasi aktual, versi perangkat lunak, diagram alur dan SHA rilis.
3. **Implementasi** — tulis tahap A–G dalam urutan pelaksanaan. Pada tiap tahap jelaskan tujuan, perintah utama, hasil dan nomor gambar.
4. **Pengujian** — isi T01–T10. Bedakan pengujian lokal, VPS dan akses domain dari luar.
5. **Kendala dan pemulihan** — catat gejala, penyebab yang terkonfirmasi, tindakan, hasil uji ulang dan rollback.
6. **Kesimpulan** — sebutkan fitur yang benar-benar lulus dan pekerjaan tersisa. Nilai Kaggle tidak membuktikan absensi peserta.
7. **Lampiran** — simpan bukti yang sudah disamarkan. Jangan lampirkan IP origin, sandi, private key, token, cookie, isi .env, data mahasiswa, wajah atau dump database.

Contoh keterangan gambar yang bisa diisi setelah pengujian: “Gambar E2. Pengujian endpoint kesiapan database melalui Nginx internal pada [tanggal dan jam WITA], menghasilkan [hasil aktual].”

## Referensi

- [Instalasi Docker di Ubuntu](https://docs.docker.com/engine/install/ubuntu/) dan [publikasi port](https://docs.docker.com/engine/network/port-publishing/)
- [Cloudflare DNS Proxied](https://developers.cloudflare.com/dns/proxy-status/), [Origin CA](https://developers.cloudflare.com/ssl/origin-configuration/origin-ca/) dan [Full (strict)](https://developers.cloudflare.com/ssl/origin-configuration/ssl-modes/full-strict/)
