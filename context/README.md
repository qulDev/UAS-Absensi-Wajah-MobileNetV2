# Konteks pengerjaan Kelompok 17

Proyek UAS ini membangun absensi wajah berbasis MobileNetV2. Tim ML menangani dataset, training dan ekspor model. Programmer menangani frontend, backend, database, integrasi model dan DevOps. Aplikasi menggunakan Next.js, FastAPI, PostgreSQL dengan SQL langsung, dan Docker Compose dengan konfigurasi laptop dan server terpisah.

Tim terdiri dari Andrian Wahyu Syahputra, M. Rizqullah, Baiq Fadilatul Islamiah, dan M. Sulthan. Setiap anggota dapat mengambil tugas yang PIC-nya masih kosong.

| Dokumen | Kapan dibaca |
|---|---|
| [PLAN.md](PLAN.md) | [Rencana aplikasi sampai rilis](PLAN.md#rencana-aplikasi-sampai-rilis), [integrasi model](PLAN.md#penyesuaian-hasil-training-keras), eksperimen pembanding, urutan kerja dan riwayat keputusan |
| [REGISTRASI.md](REGISTRASI.md) | [Prototipe interaktif](../docs/registrasi-wajah.html), tahapan mahasiswa dan admin, API, privasi dan penerimaan profil |
| [ARCHITECTURE.md](ARCHITECTURE.md) | Alur data, komponen, teknologi dan tahap implementasi |
| [GITHUB.md](GITHUB.md) | Batas publikasi kode, data dan hasil eksperimen |
| [STATUS.md](STATUS.md) | Untuk melihat hasil terakhir, pemeriksaan dan kendala |
| [TASKS.md](TASKS.md) | Untuk memilih tugas, mencatat PIC dan melihat kriteria selesai |
| [SERAH-TERIMA.md](SERAH-TERIMA.md) | Checklist pekerjaan tersisa, paket dari tim ML dan kriteria penerimaan programmer |
| [README proyek](../README.md) | Untuk memasang dependensi dan menjalankan aplikasi |
| [AGENTS.md](../AGENTS.md) | Untuk mengikuti aturan teknis, Git dan serah terima |

1. Baca rencana, arsitektur, aturan GitHub dan status terkini. Pilih tugas yang prasyaratnya tersedia.
2. Isi PIC dan ubah status tugas ke **Dikerjakan**. Beri tahu anggota lain ID tugas dan bagian yang dikerjakan.
3. Kerjakan pada branch tugas ketika akses Git tersedia. Tambahkan catatan serah terima singkat ke STATUS.md dan perbarui baris tugas saat berhenti atau meminta review.

Gunakan tanggal WITA. Satu catatan serah terima cukup memuat tanggal, nama, ID tugas, perubahan atau file terkait, hasil tes, kendala dan langkah berikutnya. Gunakan repositori privat ketika tim siap berbagi pekerjaan melalui Git.

Saat rencana berubah, langsung revisi dokumen terkait sesuai [aturan sinkronisasi](../AGENTS.md). Misalnya, bila tim mengganti detektor wajah, perbarui pilihan teknologi di ARCHITECTURE.md, alasan di PLAN.md dan kriteria tugas terkait di TASKS.md. STATUS.md mencatat hasil setelah perubahan diuji.
