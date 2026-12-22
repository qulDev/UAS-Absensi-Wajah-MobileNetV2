# Rencana aktif Kelompok 17

Tujuan demo adalah mengenali satu pengguna terdaftar lewat kamera laptop, menolak wajah asing dan mencatat kehadiran satu kali per hari WITA. Tampilkan nama, waktu dan status kehadiran. Bukti akademik utamanya adalah perbandingan dua eksperimen transfer learning MobileNetV2.

## Urutan kerja sampai demo

UAS-05A dan UAS-05B selesai. UAS-06 dalam tinjauan dan UAS-07A siap dikerjakan. UAS-10 menyiapkan [demo VPS privat](../docs/DEPLOY-VPS.md) untuk pratinjau kamera dan pemeriksaan koneksi. Deployment aktual terpisah dan tidak menjadi prasyarat demo lokal UAS-08. Pengumpulan foto pribadi dijeda sampai peserta tersedia. Lihat [daftar tugas](TASKS.md) untuk PIC dan [status](STATUS.md) untuk bukti terakhir.

| Waktu atau prasyarat | Pekerjaan | Hasil yang diperiksa |
|---|---|---|
| 14 Desember, pekerjaan pertama | UAS-05A, siapkan Kaggle | Daftar pembagian data lokal yang bisa dibuat ulang, jumlah per kelas dan alasan penyaringan. |
| Setelah UAS-05A | UAS-05B, latih MobileNetV2 dari bobot ImageNet di RTX 4050 | Checkpoint Kaggle yang bisa dimuat ulang, kurva accuracy dan loss serta confusion matrix validasi Kaggle. |
| Selama training atau saat GPU tertahan | UAS-06 dan UAS-07A, siapkan kamera dan API. Lanjutkan UAS-01 bila akses tersedia. | Preview lokal, penanganan kegagalan kamera, validasi gambar dan tes aturan absensi dengan data sintetis. |
| Mulai 15 Desember bila peserta tersedia | UAS-04, lanjutkan [pengumpulan foto](../README.md#melanjutkan-pengumpulan-dataset-pribadi) | Hasil audit pribadi, pembagian sesi dan kelompok relawan yang terpisah. |
| Setelah data pribadi siap | UAS-05, bandingkan kedua eksperimen | Model terpilih, ambang validasi, pemetaan label dan hasil uji inferensi CPU. |
| Setelah model dan aplikasi lokal siap | UAS-07, integrasikan kamera, API dan PostgreSQL | Satu alur absensi teruji dari browser hingga database. |
| Setelah konfigurasi dikunci | UAS-08, evaluasi akhir, demo dan laporan | Hasil uji kedua jalur, batasan eksperimen, panduan menjalankan dan skenario demo lokal. |

## Rencana frontend UAS-06

Tujuan sesi berikutnya adalah membuat satu halaman pratinjau kamera yang bisa diuji di localhost tanpa model peserta, database atau Docker. UAS-07 menangani pengiriman gambar, pengenalan dan pencatatan kehadiran setelah model siap.

| Urutan | Pekerjaan | Kriteria penerimaan |
|---|---|---|
| 1 | Susun halaman utama | Kamera awalnya mati. Judul, tombol Aktifkan kamera dan keterangan bahwa pratinjau hanya lokal terlihat jelas. Pertahankan tombol Periksa koneksi ke `/api/ready`. |
| 2 | Buka kamera atas tindakan pengguna | Minta video tanpa audio. Saat menunggu izin, tampilkan petunjuk dan tombol Batalkan. Setelah diizinkan, tampilkan video langsung, panduan posisi satu wajah dan tombol Matikan kamera. |
| 3 | Tangani gangguan | Bedakan izin ditolak, kamera tidak ditemukan, kamera sedang digunakan dan koneksi kamera putus. Beri langkah perbaikan dan tombol Coba lagi. Kegagalan API tetap memungkinkan pratinjau lokal. |
| 4 | Pastikan kamera berhenti | Hentikan seluruh track dan lepaskan video saat dimatikan, tab disembunyikan, halaman ditutup atau komponen dilepas. Jika izin datang setelah pembatalan, segera hentikan stream. Pengguna bisa mengaktifkan ulang kamera. |
| 5 | Verifikasi dan serah terima | Jalankan `bun run typecheck` dan `bun run build` dari frontend. Uji desktop dan ponsel, navigasi keyboard, reduced motion, akses ditolak, batal, coba lagi, serta buka-tutup berulang. Pastikan tidak ada gambar yang disimpan atau dikirim. Catat hasil simulasi dan kamera fisik secara terpisah. |

Usulan tata letak untuk ditinjau sebelum implementasi: pada desktop, tempatkan video besar di kiri dan petunjuk serta tombol utama di kanan. Pada layar kecil, susun video di atas kontrol. Gunakan bahasa Indonesia, indikator status berupa teks dan fokus keyboard yang terlihat. Hindari menampilkan hasil pengenalan atau riwayat kehadiran selama data aktual belum tersedia.

## Protokol eksperimen

1. **UAS-05A.** Mulai dari 2.562 ID di Original Images. Audit awal menemukan 2.558 berkas unik berdasarkan SHA-256. Cocokkan dengan Faces, kelompokkan foto hampir sama dan periksa foto dengan beberapa wajah. Sisihkan kasus ambigu dan catat alasannya. Bagi data latih dan validasi per kelas dengan seed tercatat. Pastikan satu kelompok duplikat hanya muncul pada satu sisi. Samakan deteksi, crop, RGB, resize dan normalisasi dengan inferensi. Augmentasi hanya saat training.
2. **UAS-05B.** Periksa ketersediaan bobot ImageNet dan jalankan `python machine-learning/check_gpu.py` di .venv. Uji satu batch sebelum training penuh. Catat versi paket, seed, konfigurasi, urutan label dan epoch terbaik. Pilih checkpoint dari validasi Kaggle. Simpan bobot dan daftar file lokal di luar Git. Bila GPU atau bobot belum tersedia, lanjutkan UAS-06 dan UAS-07A.
3. **UAS-04.** Tinjau lima foto yang ditandai pada peserta pertama. Target per peserta adalah dua sesi latih masing-masing 20 foto, 20 validasi dan 20 uji. Jika empat peserta dan dua relawan berbeda bersedia, targetnya 160 latih, 80 validasi terdaftar, 80 uji terdaftar serta 20 foto asing per kelompok validasi dan uji. Catat jumlah aktual, cek duplikat lintas sesi dan pisahkan relawan dari peserta terdaftar. Pertahankan kasus uji yang sah meski detektor gagal.
4. **UAS-05.** Jalur A memakai ImageNet langsung ke data pribadi dan bisa dimulai setelah UAS-04 dan UAS-03. Jalur B memakai checkpoint UAS-05B lalu data pribadi. Ganti classifier mengikuti label aktual. Gunakan split pribadi, seed, augmentasi dan anggaran fine-tuning yang sama. Bentuk referensi embedding dari data latih. Pilih ambang kemiripan untuk tiap jalur dan model demo dari validasi terdaftar dan asing. Catat kriteria pemilihan sebelum eksperimen, termasuk cara menimbang salah terima dan salah tolak. Bekukan konfigurasi sebelum evaluasi akhir.

## Kriteria selesai aplikasi dan laporan

- **Aplikasi lokal.** Periksa health dan ready lewat Nginx. Uji kamera desktop dan mobile, izin ditolak, coba lagi dan penghentian semua track. Backend memvalidasi gambar dan menentukan identitas serta waktu. Gunakan PostgreSQL terisolasi untuk menguji dua permintaan bersamaan dan pergantian hari WITA.
- **Demo.** Tunjukkan Hadir, Sudah Absen dan Tidak Dikenali. Pastikan tidak ada baris baru untuk wajah kosong, ganda, asing, prediksi tidak stabil atau model gagal. Periksa bahwa frame absensi tidak tersimpan secara default.
- **Laporan.** Uji kedua jalur pada split uji yang sama. Laporkan jumlah identitas dan foto, accuracy, macro F1, confusion matrix, FAR, FRR, kegagalan deteksi dan latensi pada perangkat yang disebutkan. Jelaskan penyebut tiap metrik dan keterbatasan jumlah relawan. Pisahkan grafik validasi Kaggle dari hasil akhir absensi. Sertakan langkah reproduksi dan periksa [batas publikasi](GITHUB.md). Deployment VPS opsional dan memerlukan persetujuan.

## Riwayat keputusan

Tambahkan baris saat kesepakatan berubah. Revisi juga bagian rencana aktif di atas. Untuk usulan yang masih dibahas, tulis opsi dan pertanyaan terbuka terpisah dari keputusan.

| Tanggal WITA | Keputusan | Alasan | Tugas terkait |
|---|---|---|---|
| 22 Desember 2026 | Publikasikan source code yang telah disaring sebagai repo GitHub `UAS-Absensi-Wajah-MobileNetV2`. | Memudahkan tim meninjau dan berbagi perubahan. | UAS-11 |
| 22 Desember 2026 | Siapkan Nginx host dan panduan Ubuntu untuk uas.mrizqullah.my.id melalui Cloudflare. | Tim dapat menyiapkan akses HTTPS untuk pratinjau tanpa membuka port Compose. | UAS-10, UAS-06, UAS-08 |
| 14 Desember 2026 | Siapkan rencana frontend dahulu. Implementasi menunggu instruksi berikutnya. | Training Kaggle selesai dan pratinjau dapat diuji selama pengumpulan pribadi dijeda. | UAS-06, UAS-07A, UAS-07 |
| 14 Desember 2026 | Dahulukan preprocessing dan training Kaggle. Pisahkan persiapan API dari integrasi model. | Pekerjaan ini dapat berjalan selama pengumpulan pribadi dijeda. Kamera dapat dikerjakan saat training. | UAS-04, UAS-05, UAS-05A, UAS-05B, UAS-06, UAS-07A, UAS-07, UAS-08 |
| 14 Desember 2026 | Jeda pengumpulan dataset pribadi dan dahulukan preview kamera. | Preview kamera bisa dikembangkan sebelum dataset pribadi lengkap. | UAS-04, UAS-05, UAS-06 |
| 8 Desember 2026 | Gunakan Original Images sebagai sumber Kaggle dan Faces untuk pemeriksaan pasangan. Saring duplikat sebelum pembagian. | Kedua folder memuat ID yang sama. Gambar asli memungkinkan crop yang konsisten dengan kamera. | UAS-02, UAS-05 |
| 8 Desember 2026 | Prioritaskan demo lokal. Ambil foto manual dalam empat sesi per peserta dengan kode internal. | Pengumpulan dapat berjalan selama akses Docker tertahan dan sesi dapat dipisahkan sebelum augmentasi. | UAS-04, UAS-05, UAS-08 |
| 8 Desember 2026 | Gunakan PyTorch dan torchvision dengan RTX 4050 lokal | Menjalankan eksperimen MobileNetV2 di laptop tim | UAS-03, UAS-05 |
| 8 Desember 2026 | Gunakan Next.js, FastAPI dan PostgreSQL melalui SQL langsung | Akses kamera dari browser dan aturan proyek tanpa ORM | UAS-01, UAS-06, UAS-07 |
| 8 Desember 2026 | Pisahkan Compose lokal dan VPS | Pisahkan data, port dan kredensial tiap lingkungan | UAS-01, UAS-08 |
| 8 Desember 2026 | Perbarui konteks langsung saat kesepakatan berubah | Semua anggota dapat melanjutkan dari rencana yang sama | UAS-09 |
