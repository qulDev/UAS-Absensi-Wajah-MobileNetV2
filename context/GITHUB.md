# Aturan berbagi di GitHub

Aturan ini berlaku untuk repositori privat maupun publik. Periksa juga isi issue, PR, tangkapan layar, log CI, artefak, release dan image Docker.

| Boleh dibagikan setelah diperiksa | Simpan di luar GitHub |
|---|---|
| Kode, tes dengan data sintetis, SQL skema, manifest dan lockfile | Dump database, ekspor absensi, NIM, daftar peserta dan rekaman kehadiran |
| Konfigurasi contoh seperti `.env.example` dan `.env.server.example` dengan nilai rahasia kosong | `.env`, `.env.server`, token, cookie, kunci privat, password, URL koneksi yang memuat kredensial |
| Tautan sumber dataset, skrip EDA, jumlah agregat dan grafik anonim | Dataset mentah atau olahan, foto, video, potongan wajah, embedding, model dan checkpoint pribadi |
| Notebook yang sudah dibersihkan, dokumentasi dan hasil uji anonim | Output notebook sensitif, log mentah, screenshot berisi wajah atau data pribadi, proposal asli berisi NIM |

## Sebelum commit dan publikasi

Simpan seluruh isi `/etc/nginx/uas/` di VPS. Jangan unggah kunci Origin CA, file htpasswd atau arsip deploy. Hanya [template Nginx host](../infrastructure/nginx/uas.mrizqullah.my.id.conf) tanpa nilai rahasia yang dibagikan untuk konfigurasi domain.

1. Periksa `git status -sb` dan stage file yang relevan satu per satu dengan `git add -- <path>`. Ikuti [aturan branch dan persetujuan](../AGENTS.md).
2. Jalankan `git diff --cached --check`, `git diff --cached --stat` dan `git diff --cached`. Tinjau isi notebook dan file biner secara terpisah. Pastikan keluaran, nama file dan metadata aman.
3. Uji pola dengan `git check-ignore -v -- <path>`. File yang sudah terlacak tetap perlu diperiksa. Saat menemukan file sensitif, keluarkan dari staging sambil mempertahankan salinan kerja. Jika kredensial telanjur dipublikasikan, cabut atau rotasi dan koordinasikan penanganan riwayat dengan tim.
4. Periksa isi PR dan artefak sekali lagi sebelum membagikan. Gunakan ringkasan agregat dan data sintetis untuk menunjukkan masalah.
