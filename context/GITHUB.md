# Aturan berbagi di GitHub

Aturan ini berlaku untuk repositori privat maupun publik. Periksa juga isi issue, PR, tangkapan layar, log CI, artefak, release dan image Docker.

| Boleh dibagikan setelah diperiksa | Simpan di luar GitHub |
|---|---|
| Kode, tes dengan data sintetis, SQL skema, manifest dan lockfile | Dump database, ekspor absensi, NIM, daftar peserta dan rekaman kehadiran |
| Konfigurasi contoh seperti `.env.example` dan `.env.server.example` dengan nilai rahasia kosong | `.env`, `.env.server`, token, cookie, kunci privat, password, URL koneksi yang memuat kredensial |
| Tautan sumber dataset, skrip EDA, jumlah agregat dan grafik anonim | Dataset mentah atau olahan, foto, video, potongan wajah, embedding, model dan checkpoint pribadi |
| Notebook yang sudah dibersihkan, dokumentasi dan hasil uji anonim | Output notebook sensitif, log mentah, screenshot berisi wajah atau data pribadi, proposal asli berisi NIM |

[Aturan Git](../.gitignore) mengecualikan `machine-learning/DL/`, `machine-learning/HASIL_TRANING/` dan `machine-learning/hasil_absensi/`. Simpan seluruh paket, termasuk salinan dataset, arsip ZIP, notebook dengan keluaran, bobot, manifest, prediksi per foto dan grafik wajah di luar Git dan konteks build Docker. Bagikan hanya ringkasan agregat yang telah diperiksa, seperti [audit DL](STATUS.md#audit-paket-dl).

Notebook Colab lokal `fad_Praktikum_Absensi_MobileNetV2_Clean_(1).ipynb` masih memuat gambar wajah di output. File asli dikecualikan dari Git. Bila diperlukan untuk berbagi, buat salinan terpisah, hapus output dan tinjau ulang sumber, metadata serta lampiran.

Untuk simulasi absensi, bagikan hanya kode, skema dan hasil uji agregat. Jangan unggah riwayat individu atau dump demo_attendance. Untuk [registrasi](REGISTRASI.md), jangan unggah tautan undangan, token, sesi, data persetujuan atau keputusan individual, referensi wajah maupun kunci enkripsi. Gunakan identitas sintetis dalam prototipe dan tes.

Untuk UAS-15D, jangan unggah isi tabel mobile_enrollment_demo, tautan undangan atau tangkapan layar yang memuat token. Migrasi 005, kode dan hasil tes agregat dapat dibagikan setelah diperiksa.

Evaluator UAS-13B menyimpan kunci evaluasi dan laporan agregat lokal di machine-learning/results/pilot-r1/ (diabaikan Git). Jangan unggah kunci, fingerprint koleksi, kode peserta, foto, skor per foto atau referensi. Hanya ringkasan agregat yang ditinjau boleh dipindah ke laporan tim.

## Sebelum commit dan publikasi

Simpan seluruh isi `/etc/nginx/uas/` di VPS. Jangan unggah kunci Origin CA, file htpasswd atau arsip deploy. Hanya [template Nginx host](../infrastructure/nginx/uas.mrizqullah.my.id.conf) tanpa nilai rahasia yang dibagikan untuk konfigurasi domain.

1. Periksa `git status -sb` dan stage file yang relevan satu per satu dengan `git add -- <path>`. Ikuti [aturan branch dan persetujuan](../AGENTS.md).
2. Jalankan `git diff --cached --check`, `git diff --cached --stat` dan `git diff --cached`. Tinjau isi notebook dan file biner secara terpisah. Pastikan keluaran, nama file dan metadata aman.
3. Uji pola dengan `git check-ignore -v -- <path>`. File yang sudah terlacak tetap perlu diperiksa. Saat menemukan file sensitif, keluarkan dari staging sambil mempertahankan salinan kerja. Jika kredensial telanjur dipublikasikan, cabut atau rotasi dan koordinasikan penanganan riwayat dengan tim.
4. Periksa isi PR dan artefak sekali lagi sebelum membagikan. Gunakan ringkasan agregat dan data sintetis untuk menunjukkan masalah.
