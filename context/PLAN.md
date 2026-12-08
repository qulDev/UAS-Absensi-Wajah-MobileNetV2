# Rencana aktif Kelompok 17

Tujuan demo adalah mengenali satu pengguna terdaftar lewat kamera laptop, menolak wajah asing dan mencatat kehadiran satu kali per hari WITA. Tampilkan nama, waktu dan status kehadiran. Bukti akademik utamanya adalah perbandingan dua eksperimen transfer learning MobileNetV2.

## Urutan kerja

| Tahap | Tugas | Hasil yang dibutuhkan |
|---|---|---|
| Persiapan paralel | UAS-01 sampai UAS-04 dan UAS-06 | Aplikasi lokal teruji, audit Kaggle, CUDA siap, foto peserta per sesi dan preview kamera |
| Eksperimen | UAS-05 | Bandingkan ImageNet langsung ke data pribadi dengan ImageNet melalui Kaggle ke data pribadi pada split yang sama. Pilih model dan ambang pada validasi. |
| Integrasi | UAS-07 | Backend mengenali atau menolak wajah dan mencatat absensi. Hubungkan hasilnya ke UI kamera. |
| Demo dan laporan | UAS-08 | Uji alur lengkap dan laporkan accuracy, macro F1, confusion matrix, FAR, FRR serta latensi. Deployment VPS bersifat opsional dan memerlukan persetujuan. |

Lihat [daftar tugas](TASKS.md) untuk PIC dan status. Pertahankan hasil uji akhir terpisah dari pemilihan model. Jumlah kelas mengikuti label peserta yang benar-benar terdaftar.

## Riwayat keputusan

Tambahkan baris saat kesepakatan berubah. Revisi juga bagian rencana aktif di atas. Untuk usulan yang masih dibahas, tulis opsi dan pertanyaan terbuka terpisah dari keputusan.

| Tanggal WITA | Keputusan | Alasan | Tugas terkait |
|---|---|---|---|
| 8 Desember 2026 | Gunakan PyTorch dan torchvision dengan RTX 4050 lokal | Menjalankan eksperimen MobileNetV2 di laptop tim | UAS-03, UAS-05 |
| 8 Desember 2026 | Gunakan Next.js, FastAPI dan PostgreSQL melalui SQL langsung | Akses kamera dari browser dan aturan proyek tanpa ORM | UAS-01, UAS-06, UAS-07 |
| 8 Desember 2026 | Pisahkan Compose lokal dan VPS | Pisahkan data, port dan kredensial tiap lingkungan | UAS-01, UAS-08 |
| 8 Desember 2026 | Perbarui konteks langsung saat kesepakatan berubah | Semua anggota dapat melanjutkan dari rencana yang sama | UAS-09 |
