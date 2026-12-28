# Rencana aktif Kelompok 2

**27 Desember 2026 WITA | UAS-17.** Pengguna menetapkan koreksi identitas proyek dari Kelompok 17 menjadi Kelompok 2. Tidak mengubah anggota, metode atau prioritas.

Tujuan demo adalah mengenali satu pengguna terdaftar lewat kamera laptop, menolak wajah asing dan mencatat kehadiran satu kali per hari WITA. Tampilkan nama, waktu dan status kehadiran. Bukti akademik transfer learning MobileNetV2 disiapkan tim ML sesuai proposal.

## Keputusan aktif: Demo live kerja kelompok (Laptop + VPS) dengan MobileNetV2 FINAL

**28 Desember 2026 WITA | UAS-20.** Pengguna meminta aksi Hapus mahasiswa pada halaman admin. Implementasi memilih penghapusan permanen per ID dalam transaksi dengan konfirmasi yang menjelaskan akun, profil wajah dan seluruh riwayat mahasiswa terpilih turut dihapus. Nonaktifkan akun tetap tersedia bila riwayat perlu dipertahankan. Tolak relasi lain yang menghalangi penghapusan tanpa perubahan parsial; uji otorisasi, rollback, pengenalan setelah penghapusan, dan registrasi ulang NIM. Tidak mengubah model, threshold atau konfigurasi VPS.

**28 Desember 2026 WITA | UAS-19.** Admin boleh mengoreksi riwayat dengan menghapus satu catatan kehadiran setelah konfirmasi. Akses mahasiswa tetap baca saja; data mahasiswa, akun, profil wajah dan catatan hari lain dipertahankan. Jika catatan hari ini dihapus, mahasiswa dapat absen kembali sesuai aturan unik harian.

**28 Desember 2026 WITA | UAS-19.** Atas hasil uji kiosk di VPS, satu kali mulai pemindaian hanya boleh menghasilkan satu hasil akhir (`hadir` atau `sudah_absen`); hentikan kamera/sesi otomatis, pertahankan hasil di layar, dan peserta berikutnya memulai pemindaian manual. Berlaku juga pada pemindaian admin, tanpa perubahan model, threshold, atau aturan database.

**27 Desember 2026 WITA | UAS-19.** Menjelang presentasi, pengguna membatasi perbaikan kode pada dua temuan review: akun mahasiswa berstatus `disabled` harus dikecualikan dari absensi admin dan kiosk; registrasi admin harus melewati satu frame verifikasi terpisah dengan ambang yang sudah berlaku sebelum menyimpan/mengganti profil. Pertahankan kiosk tanpa login (termasuk mahasiswa tanpa akun), threshold, detector, konfigurasi deploy dan perilaku lain. Pemeriksaan fisik dan PostgreSQL terisolasi tetap diperlukan; ini bukan klaim validasi model atau liveness.

**Keputusan terbaru 27 Desember 2026 WITA:** pengguna menyetujui [rencana percepatan demo kerja kelompok](../README.md) untuk menyelesaikan sistem absensi wajah berbasis kamera secara live di laptop dan VPS (`uas.mrizqullah.my.id`), dengan tetap mempertahankan tiga bobot asli **MobileNetV2 Keras `FINAL_ENS_SEED_TTA`** (ekstraktor fitur Dense 512, tanpa training ulang).

- **Pelonggaran khusus lingkup demo kelompok:** kalibrasi penuh 200 foto 4 sesi (UAS-13B penuh) dan registrasi mandiri via undangan HP (UAS-15C/UAS-15D lanjutan) ditunda untuk lingkup demo kelompok ini; diganti dengan registrasi wajah langsung oleh admin lewat kamera browser (1 frame per request, 12 frame) dan uji sederhana penentuan ambang (`RECOGNITION_THRESHOLD`) menggunakan anggota terdaftar serta 1–2 orang luar kelompok. Keterbatasan (sampel kecil, tanpa liveness/anti-pemalsuan) dicatat jujur di laporan.
- **Arsitektur live Laptop & VPS:** backend memuat 3 bobot FINAL sekali di memori (`RECOGNITION_MODEL_DIR`, read-only di luar Git/image), `Lock` satu inferensi aktif, detektor default **Haar** (opsional YuNet lewat `RECOGNITION_DETECTOR`), 1 frame JPEG ≤ 2 MiB per request, 3 hasil cocok berurutan dalam 10 detik → `record_daily` ke tabel `attendance` (1×/hari WITA). Sesuai keputusan terbaru 27 Des 2026, halaman utama (`/`) menjadi **kiosk absensi wajah langsung tanpa login** bagi mahasiswa (`/api/v1/public/attendance/...` dengan pembatasan laju & tanpa membuka daftar peserta), sedangkan pengelolaan mahasiswa, registrasi wajah, dan riwayat tetap hanya melalui **Login Admin** (`/masuk` → `/admin/*`). Seluruh rute simulasi tetap mati pada `APP_ENV=server`.

## Keputusan aktif sebelumnya: YuNet + MobileNetV2

**Keputusan terbaru 27 Desember 2026 WITA:** pengguna memilih YuNet sebagai kandidat detektor tanpa SFace, melanjutkan proyek MobileNetV2 yang sekarang dengan tiga bobot FINAL asli hasil training teman, tanpa model pengganti atau training ulang. UAS-18 dijeda; branch GitHub `feat/yunet-sface` dibiarkan tanpa penghapusan atau pengembangan. Fokus berikutnya UAS-13D (uji detektor dan crop), lalu UAS-13B: pemulihan referensi dua sesi yang layak, peserta dan relawan asing berizin, kalibrasi dan uji terpisah; pengembangan nonbiometrik dapat berjalan tanpa aktivasi profil nyata. UAS-15C dan UAS-07 tetap terblokir sampai validasi terpenuhi. Tidak perlu membuat worktree baru.

## Rencana eksekusi sampai absensi nyata (UAS-13B / UAS-15C / UAS-07)

**27 Desember 2026 WITA — rencana aktif YuNet + MobileNetV2.** Target pilot privat end-to-end memakai tiga model MobileNetV2 Keras `FINAL_ENS_SEED_TTA` asli, bukan classifier Kaggle dan tanpa melatih ulang. Gunakan keluaran Dense 512 per anggota/view, referensi peserta, dan cosine similarity terkalibrasi. Pertahankan aplikasi, registrasi sintetis, akun, PostgreSQL dan infrastruktur yang sudah ada. Prioritaskan fitur yang berfungsi; jangan membuka absensi otomatis sebelum penerimaan terpenuhi. Tidak ada perubahan model, skema atau server pada penyusunan rencana ini.

### UAS-13D: kandidat detektor YuNet

**Urutan kerja 27 Desember 2026 WITA.** Pilihan aktif adalah YuNet untuk deteksi dan tiga MobileNetV2 FINAL asli untuk pengenalan. Pengguna mengizinkan perbandingan lokal pada latih2 dan validasi lama saja tanpa penyimpanan crop atau unggahan. Tidak ada izin tambahan untuk kalibrasi atau uji dengan data lama. [Cara menjalankan](../README.md#perbandingan-detektor-yunet-dan-haar-uas-13d).

- [x] Muat ONNX terverifikasi dan jalankan preflight CPU. Tes unit sintetis memakai detektor tiruan dan tidak menggantikan preflight.
- [ ] Bandingkan Haar dan YuNet pada foto pengembangan yang sama, setelah pemanasan. Benchmark awal selesai: latih2 n=21 (YuNet 19, Haar 18 deteksi tunggal), validasi n=20 (YuNet 14, Haar 19). Median deteksi/crop YuNet 8,22/9,65 ms vs Haar 26,72/32,90 ms. Konfigurasi 0,9 belum dibekukan karena kegagalan deteksi validasi lebih banyak. Tinjau kualitas dan konfigurasi pada pengembangan baru sebelum validasi pengenalan. Tinjau kegagalan, wajah terpotong dan deteksi palsu. Pisahkan waktu deteksi, startup worker, tiga model, pencocokan dan total waktu per pemindaian. Jangan simpulkan percepatan dari deteksi saja.
- [ ] Jika overhead dominan, uji proses inferensi persisten dengan model dimuat sekali dan satu permintaan aktif. Uji respons terlambat, timeout, pemulihan proses dan kesetaraan skor. Bandingkan p50/p95 pada perangkat sama.
- [ ] Tetapkan crop berdasarkan bukti pengembangan. Jika YuNet tidak memenuhi kebutuhan, laporkan hasil dan minta keputusan sebelum mengganti metode. Lanjutkan tabel tahap 1-5 di bawah. Sambil menunggu data peserta, tuntaskan pengujian sintetis registrasi dan halaman riwayat.


1. Verifikasi sumber [OpenCV resmi](https://huggingface.co/opencv/face_detection_yunet), lisensi, checksum ONNX dan kompatibilitas OpenCV CPU. Simpan artefak di `machine-learning/models/` (diabaikan Git). Preflight sintetis tanpa foto peserta.
2. Siapkan adapter crop offline dengan kontrak jumlah wajah dan crop RGB atau None. Tolak wajah kosong/ganda, crop tidak sah dan model gagal. Pertahankan detektor lama sebagai pembanding dan preprocessing training historis. Kandidat awal memakai bounding box dengan margin yang diuji, bukan alignment SFace; preprocessing Keras asli RGB, resize bilinear 224 x 224, x / 127.5 - 1 tetap.
3. Dengan izin eksplisit, bandingkan detektor lama dan YuNet pada data pengembangan, bukan split uji. Laporkan jumlah deteksi tunggal/kosong/ganda, kualitas crop dan latensi CPU. Foto lama hanya untuk pilot deskriptif dalam cakupan izin; minta izin sebelum audit YuNet baru. Tidak menjamin foto buram menjadi layak.
4. Ikat checksum ONNX, runtime, konfigurasi confidence/NMS/ukuran input, crop/margin dan kode ke versi pipeline serta kunci UAS-13B. Buat referensi baru dan kalibrasi ulang ambang identitas, uji kestabilan antarframe. Jangan campur referensi/ambang dari detektor lama. Bila gagal, minta keputusan pengguna.
5. Usulan realtime: pratinjau video terpisah dari inferensi, maksimal satu probe aktif per sesi, interval mengikuti latensi nyata. Hentikan akumulasi jika wajah hilang/berubah/ganda; tolak frame usang. Kecepatan pengenalan belum terbukti; tidak langsung mengaktifkan absensi.

### Jalur kritis dan pekerjaan paralel

| Tahap / ID | Pekerjaan dan PIC | Bukti selesai | Estimasi kerja (usulan) |
|---|---|---|---|
| 0. UAS-13D | Programmer menyiapkan dan menguji YuNet offline dengan detektor lama sebagai pembanding. | Artefak resmi terverifikasi, tes adapter dan perbandingan pengembangan berizin; kandidat crop berversi siap UAS-13B. | Bergantung akses model dan data |
| 1. UAS-04 / UAS-13B | Pengguna mengoordinasikan persetujuan peserta; programmer memeriksa lokasi koleksi, kamera melalui preview, struktur dan kualitas data. Kumpulkan minimal dua peserta terdaftar serta dua relawan asing berbeda. | Empat sesi peserta terpisah, dua split asing terpisah, jumlah/duplikat/near-duplicate ditinjau; referensi dua sesi masing-masing minimal 10 crop sah. | 1-2 hari, bergantung ketersediaan peserta dan kamera |
| 2. UAS-13B | Programmer menjalankan audit, pilot dan kalibrasi offline dengan bobot asli. Sepakati batas penerimaan sebelum melihat skor validasi; kunci ambang 1:1 dan 1:N, preprocessing, model, runtime dan aturan stabilitas yang dipilih dari validasi. | Validasi memenuhi batas; evaluasi uji terkunci sekali, tidak memilih ulang dari uji. Laporan agregat dan uji antarframe fisik tersedia; model tetap asli. | 1 hari setelah data siap, lebih lama jika perlu perbaikan |
| Paralel: UAS-01 / UAS-15D / UAS-07C | Programmer menguji kembali transaksi migrasi 005 pada PostgreSQL terisolasi, akun admin/mahasiswa, frontend desktop/HP, kamera preview serta pembatalan. Lanjutkan perbaikan nonbiometrik yang diperlukan tanpa foto atau profil nyata. | `test-postgres.ps1`, tes Bun, typecheck, build dan uji browser; simulasi mati di server, nol catatan hadir nyata. Pulihkan akses Git/Docker; jangan langsung commit ke main. | 0,5-1 hari kerja awal; bisa berjalan saat tahap 1-2 |
| 3. UAS-15C | Programmer menghubungkan ekstraktor terverifikasi ke alur registrasi HP yang sudah ada. Validasi unggahan, sesi, persetujuan, satu wajah, deduplikasi aksi, referensi terenkripsi berversi, verifikasi sampel baru serta keputusan admin. | Akun aktif menerima profil hanya setelah verifikasi dan persetujuan; uji gagal, ganda, pembatalan, pencabutan, kedaluwarsa, akses lintas akun, model gagal dan penghapusan. Tidak menulis attendance. | 1-2 hari setelah UAS-13B dan prasyarat registrasi lulus |
| 4. UAS-07 | Programmer menghubungkan pemindaian kamera dengan pencocokan 1:N profil aktif, menggunakan aturan penolakan dan kestabilan yang tervalidasi. Uji inferensi tanpa penulisan baru, lalu uji transaksi pada PostgreSQL terisolasi. | Hadir, Sudah Absen, Tidak Dikenali; hanya identitas sah dan stabil menghasilkan satu kehadiran per hari WITA. Uji dua request serentak, pergantian hari, kosong, ganda, asing, sesi berakhir, model gagal; tidak menyimpan frame. | 1 hari setelah UAS-15C lulus |
| 5. UAS-10A / UAS-08 | Programmer dan pengguna meninjau diff/tes, dokumentasi hasil aktual, PR dan rilis privat hanya atas izin; tim ML melengkapi bukti akademik. Cek CPU VPS, HTTPS, autentikasi, akses admin/mahasiswa, pembatasan, backup/migrasi/rollback dan health/ready. | Demo HP/laptop privat dan tes kapasitas lulus, mode simulasi mati, akses hanya bagi peserta berizin. Laporan/PPT menjelaskan metode sebenarnya dan membedakan hasil Kaggle dari hasil peserta. | 1 hari setelah tahap 4 lulus dan akses/izin tersedia |

**Prioritas terbaru 27 Desember 2026 WITA: percepat persiapan demo.** Pengguna menyatakan estimasi 5-7 hari tidak memungkinkan; tanggal/jam pengumpulan belum dikonfirmasi. Target kerja awal adalah satu sesi pengembangan beberapa jam untuk memastikan demo lokal sintetis end-to-end, mengumpulkan bukti benchmark YuNet vs Haar yang sudah selesai, dan merapikan bukti minimum laporan. Secara paralel koordinasikan relawan dan koleksi yang belum tersedia. Tunda penambahan dashboard, fitur kosmetik, optimasi lanjutan yang tidak penting dan dokumentasi panjang. Jika seluruh data dan batas penerimaan tersedia, lanjutkan jalur validasi -> registrasi nyata -> absensi -> rilis privat; waktu selesai tahap nyata bergantung hasil uji dan akses. Tidak menjanjikan penyelesaian nyata dalam satu hari. Jadwal detail menunggu tenggat pengguna. Jangan menjanjikan rilis otomatis apabila uji gagal. Jika hanya satu peserta tersedia, kerjakan jalur aplikasi sintetis dahulu; keluaran eksperimen satu peserta tidak mengizinkan aktivasi. Jangan menambah fitur di luar jalur kritis sebelum pilot lulus.

### Data minimum pilot dan pemulihan lokasi

- Kondisi workspace saat penyusunan rencana: `machine-learning/datasets/p001` ada (metadata keberadaan saja), tetapi `machine-learning/datasets/pilot-r1` tidak ditemukan. Catatan 40 JPG sesi baru adalah bukti historis, bukan jumlah yang tersedia saat ini. Cari lokasi koleksi yang pernah dibuat melalui konfirmasi pengguna; jangan memindahkan, menghapus, mencampur atau mengulang pengambilan tanpa kebutuhan. Foto lama hanya untuk pilot deskriptif yang sudah diizinkan; isi sesi uji lama tetap tertutup. Jangan gunakan foto AI atau dataset nonpeserta sebagai pengganti data uji.
- Target minimum: 2 peserta × (20 latih1 + 20 latih2 + 20 validasi + 20 uji) = 160 foto, tambah 20 foto relawan asing validasi dan 20 foto relawan asing uji (identitas berbeda) = 200 foto dari 4 orang berizin. Ini minimum eksperimen fungsional, bukan bukti tingkat kesalahan populasi. Tidak otomatis menjadikan anggota kelompok sebagai peserta atau mengisi database. Jika foto baru lama ditemukan, hitung dan periksa sesuai protokol, tidak perlu mengambil ulang sampel yang sah.
- Gunakan kamera HP yang lebih tajam bila memungkinkan melalui perangkat yang diuji. Periksa preview sebelum menyimpan, bersihkan lensa, pencahayaan dari depan, satu wajah, variasi wajar; jangan menambah frame buram dengan batch capture. Pisahkan sesi pada waktu/kondisi berbeda. `latih1/latih2` membentuk referensi, tidak melatih bobot. Tinjau kegagalan kualitas sebelum membekukan split dan jangan membuang kegagalan deteksi validasi/uji hanya untuk menaikkan akurasi. Gunakan prosedur [capture dan evaluator](../README.md#evaluasi-kandidat-peserta-dl-r1-uas-13b). Isi uji lama tidak dibaca; untuk koleksi baru audit integritas dan duplikat dilakukan sebelum uji, tanpa inferensi uji sebelum kunci validasi tersedia.

### Usulan kriteria penerimaan awal (wajib disepakati sebelum kalibrasi)

- Untuk pilot fungsional terbatas, usulkan FAR teramati 0 dan salah identifikasi teramati 0, false non-match peserta maksimum 20 persen, p95 CPU lokal maksimum 2.500 ms/probe (termasuk crop, fitur dan skor). Nilai tersebut **belum disepakati dan bukan ambang cosine similarity**; jangan jalankan kalibrasi sampai tim menyetujuinya. Jangan memakai skor pilot lama 0,879272 sebagai ambang. Hasil nol kesalahan pada sampel kecil bukan FAR populasi nol; laporkan pembilang/penyebut dan jumlah identitas, kebutuhan tambahan data sebelum penggunaan lebih luas, serta keterbatasan liveness. Uji kapasitas detektor/CPU VPS dan latensi end-to-end terpisah.
- Pilih ambang verifikasi 1:1 dan identifikasi 1:N pada validasi, jaga penolakan wajah ganda/kosong serta hasil seri. Validasi aturan antarframe nyata (jumlah frame, waktu, reset saat wajah berubah/hilang, timeout) sebelum mengunci aturan keputusan; bila evaluator belum mencakup uji temporal, tambahkan bukti terpisah yang dikunci sebelum uji temporal. Laporkan accuracy, macro F1, confusion matrix, FAR/FRR, salah identifikasi, coverage, kegagalan deteksi, median/p95 dan memori. Skor bukan probabilitas atau persentase confidence tanpa kalibrasi.
- Jika tidak ada aturan yang memenuhi batas, tahan aktivasi dan minta keputusan pengguna. Jangan mengurangi kriteria atau mengganti model untuk sekadar terlihat berhasil; perbaiki data dan jalankan eksperimen baru dengan split uji baru bila sudah digunakan. Registrasi nyata, absensi dan deployment tetap terblokir sampai prasyarat lulus.

### Urutan aksi segera

1. Programmer: mulai preflight sintetis UAS-13D dan konfirmasi jalur koleksi baru, akses Git/Docker dan kesiapan lingkungan; jalankan pengujian sintetis terbaru tanpa mengakses foto lama atau memodifikasi data aplikasi. Pengguna: koordinasikan satu peserta tambahan dan dua relawan asing berbeda yang bersedia, serta kamera alternatif bila perlu.
2. Pengguna dan programmer sepakati batas penerimaan; lanjutkan pengumpulan yang kurang pada koleksi lokal yang terverifikasi. Jangan mengulang preflight/training historis yang sudah lulus kecuali versi atau lingkungan berubah.
3. Setelah data siap, evaluator audit → pilot → kalibrasi → uji terkunci, kemudian lanjutkan langkah 3-5 dengan hasil nyata.

## Pemisahan jalur YuNet + SFace (UAS-18; riwayat, dijeda)

**Keputusan 27 Desember 2026 WITA:** jeda seluruh perubahan jalur MobileNetV2 yang sedang berjalan tanpa membuang pekerjaan lokal. Buat branch terpisah `feat/yunet-sface` dari main GitHub sebagai kandidat aplikasi. Pertahankan hasil MobileNetV2 sebagai eksperimen akademik; laporkan metode aktual secara jujur dan konfirmasi perubahan proposal kepada dosen. Jangan lanjutkan implementasi sampai workspace terpisah tersedia. Tahap 1: audit baseline branch, verifikasi lisensi dan model ONNX resmi, preflight CPU tanpa data pribadi. Tahap 2: evaluasi peserta berizin dan wajah asing, kalibrasi dan uji terkunci; tahap 3: integrasi pendaftaran, otorisasi dan absensi setelah penerimaan; tahap 4: uji sistem dan rilis dengan izin. Jangan anggap data lokal, Git working tree atau perubahan belum commit ikut ke branch baru.

Keputusan pemisahan di atas merupakan riwayat yang telah digantikan oleh opsi A. Rencana MobileNetV2 di bawah kembali aktif; dependensi UAS-15C/UAS-07 mengikuti UAS-13D melalui UAS-13B.

## Rencana aplikasi sampai rilis

**Prasyarat absensi** adalah [registrasi wajah](REGISTRASI.md) sebelum absensi. [Prototipe interaktif](../docs/registrasi-wajah.html) menyimulasikan undangan, persetujuan, pengambilan manual, verifikasi dan aktivasi admin. Saat ini [halaman kamera](../frontend/src/app/page.tsx) menyediakan pratinjau dan cek koneksi. [FastAPI](../backend/app/main.py) mempertahankan health dan ready serta menyediakan [registrasi simulasi lokal](REGISTRASI.md#implementasi-lokal) bersama Next.js. Uji transaksi PostgreSQL sudah lulus dari terminal pengguna. Health dan ready lewat Nginx sudah lulus pada browser; uji visual/interaksi build terbaru masih perlu diselesaikan. [Skema awal](../backend/sql/001_init.sql) sudah menyediakan mahasiswa, kehadiran dan indeks unik harian WITA.

## Registrasi lewat HP

**Keputusan 27 Desember 2026 WITA.** Prioritaskan pendaftaran mandiri di browser HP. Setelah rilis privat yang diizinkan, mahasiswa membuka domain HTTPS dari HP sendiri tanpa menyambungkan HP ke laptop. Setiap akun mendapat referensi wajah tersendiri. Pertahankan tiga bobot asli DL R1 FINAL tanpa training ulang. Akun, dashboard, pengelolaan mahasiswa dan riwayat sudah tersedia lokal. Registrasi nyata belum aktif.

**Demo pertama (UAS-15D).** Admin mengundang mahasiswa sintetis. Mahasiswa masuk, menyetujui simulasi dan mengikuti panduan sampai tinjauan admin. Uji semua layar dengan kamera tiruan. Uji izin dan pratinjau fisik dalam halaman terpisah tanpa unggahan atau penyimpanan. Target awal Redmi Note 13, Chrome Android, lebar 390 px dan desktop. Lihat [rancangan lengkap](REGISTRASI.md) dan [tugas](TASKS.md).

Implementasi UAS-15D dipisahkan sebagai fitur lokal opt-in `MOBILE_ENROLLMENT_DEMO=1` bersama sesi akun. Migrasi 005 hanya untuk proses contoh; akun aktif dengan NIM TEST-* digunakan untuk menghindari tercampurnya simulasi dan peserta nyata. Tahap 1 dan 2 tetap memerlukan uji integrasi PostgreSQL dan browser sebelum dinyatakan selesai.

| Tahap dan PIC | Hasil yang dituju | Bukti sebelum lanjut |
|---|---|---|
| 1. Codex, UAS-15D | Gunakan sesi akun. Usulan halaman `/mahasiswa/registrasi-wajah` dan `/admin/registrasi-wajah`. Pisahkan undangan akun dan undangan wajah sekali pakai. | Dua akun sintetis. Hanya pemilik bisa melanjutkan. Undangan bekas atau kedaluwarsa ditolak. Tolak persetujuan dan batal tidak mengaktifkan profil. |
| 2. Codex dan pengguna, UAS-15D | Panduan posisi, pilihan kamera depan/belakang, progres, ulang sampel, verifikasi tambahan dan tinjauan admin. | Uji izin ditolak, kamera sibuk, rotasi, tab disembunyikan, jaringan putus dan kirim ulang. Matikan semua track saat keluar. Server menghitung satu sampel per ID permintaan. Nol catatan hadir. |
| 3. Paralel, pengguna dan Codex, UAS-04/13B | Pilot lokal berizin; koleksi baru pilot-r1 tetap terpisah dari pengecualian audit/pilot deskriptif koleksi lama. Uji referensi dari dua sesi, validasi dan uji terpisah. Bandingkan cosine similarity sebagai kandidat. | Sepakati batas penerimaan FAR/FRR dan latensi sebelum evaluasi. Pilih agregasi, ambang dan stabilitas pada validasi. Bekukan aturan sebelum uji. Laporkan salah identifikasi, kegagalan deteksi, ukuran sampel, FAR/FRR, macro F1, matriks kebingungan, latensi dan memori CPU. |
| 4. Codex dan pengguna, UAS-15C | Setelah tahap 1-3 lulus, integrasikan pemrosesan satu wajah per aksi, referensi terenkripsi, verifikasi 1:1 dengan sampel baru dan persetujuan admin. | Uji aktivasi serentak, penggantian, kedaluwarsa, pencabutan, penghapusan, kegagalan model dan versi berbeda di lingkungan terisolasi. Profil tetap nonaktif sampai seluruh pemeriksaan lulus. |
| 5. Codex dan pengguna, UAS-07 | Uji pemindaian 1:N terhadap profil aktif. Mulai tanpa penulisan lalu uji transaksi di PostgreSQL terisolasi. | Wajah asing, ganda, kosong atau berubah tidak dicatat. Uji duplikasi bersamaan serta pergantian hari WITA. |
| 6. Pengguna dan Codex, UAS-10A | Rilis privat setelah izin terpisah. Verifikasi branch, SHA, backup, migrasi, rollback, HTTPS, akses tim, otorisasi aplikasi, batas unggahan dan laju, serta kapasitas VPS. | Uji health/ready, simulasi mati, isolasi akun, pratinjau dan pembatalan dari HP lewat HTTPS. Buka registrasi hanya bagi peserta berizin setelah pengujian dan jadwal penghapusan siap. |

**Batas pilot.** Satu peserta cukup untuk menguji konsistensi lintas sesi. Diperlukan peserta tambahan untuk identifikasi 1:N serta relawan asing berbeda pada validasi dan uji untuk mengukur penerimaan keliru. Pada 27 Desember 2026 pengguna mengizinkan 80 foto lama untuk pilot deskriptif lokal satu peserta saja; sesi uji tetap tertutup. Karena latih1 gagal deteksi, pengguna menyetujui eksplorasi satu sesi latih2 dan validasi tanpa mengubah protokol penerimaan. Tidak menggantikan validasi penuh. Usulan 20 sampel pendaftaran dan satu verifikasi baru masih perlu divalidasi. Empat sesi eksperimen terpisah dari pendaftaran rutin. Jika hasil kurang, hentikan aktivasi dan minta keputusan pengguna sebelum mengubah lingkup.

## Rincian tahapan aplikasi

### Akun dan dashboard

**Target demo pertama (UAS-16A/B/C).** Admin masuk, menambah mahasiswa sintetis dan memberikan undangan aktivasi. Mahasiswa membuka undangan di browser terpisah, membuat sandi, masuk dan melihat profilnya sendiri. Setelah admin menonaktifkan akun, permintaan berikutnya dari sesi lama ditolak. Demo ini bisa selesai tanpa kamera, model atau perubahan VPS.

**Usulan desain.** Dua peran awal adalah admin dan mahasiswa. Admin merangkap operator pemindaian. Mahasiswa menggunakan NIM dan sandi, admin menggunakan nama akun dan sandi. Akun dibuat melalui undangan. Login dengan pilihan peran dan undangan akun telah diimplementasikan; pembagian operator pemindaian masih usulan. Tidak ada pendaftaran publik atau akun bawaan anggota kelompok.

| Area | Admin | Mahasiswa |
|---|---|---|
| Beranda | Jumlah mahasiswa aktif, antrean tinjauan dan jumlah hadir hari ini sesuai WITA | Status akun, langkah registrasi berikutnya dan status kehadiran sendiri hari ini |
| Mahasiswa | Cari, tambah, koreksi, undang, reset akses dan nonaktifkan | Baca data diri dan laporkan kesalahan ke admin |
| Profil wajah setelah UAS-13B | Undang, tinjau, setujui, tolak dan proses pencabutan | Beri atau tolak persetujuan, daftar, batalkan, lihat status dan minta pencabutan sendiri |
| Pemindaian dan riwayat | Buka atau tutup sesi pindai dan filter riwayat per tanggal | Baca riwayat sendiri per tanggal |

**Navigasi.** Halaman `/masuk`, `/aktivasi`, `/admin` dan `/mahasiswa` sudah diimplementasikan dengan gerbang ACCOUNTS_ENABLED. Halaman `/admin/mahasiswa` sudah diimplementasikan pada UAS-16C dengan pencarian, koreksi, undangan, reset, nonaktifkan, dan paginasi 25 baris. Review visual masih diperlukan. Halaman `/admin/riwayat` dan `/mahasiswa/riwayat` tersedia pada UAS-07C untuk riwayat per tanggal WITA; pengujian PostgreSQL terbaru masih menunggu akses Docker. Tambahkan halaman tinjauan, registrasi, pemindaian dan riwayat sesuai tahapnya. Pertahankan rute demo lokal terpisah. Setelah masuk, arahkan pengguna menurut peran dari API. Tampilkan tombol keluar di setiap area privat. Jika sesi habis, bersihkan data tampilan dan kembali ke halaman masuk. Tampilkan status memuat, kosong, gagal dan coba lagi. Sembunyikan aksi yang belum tersedia. Tampilkan nol hanya setelah API mengonfirmasi hasil kosong.

#### Urutan implementasi dan bukti penerimaan

| Urutan | Hasil yang dikerjakan | Cara membuktikan selesai |
|---|---|---|
| 0 · UAS-01 | Bandingkan checkout dengan main terbaru, pertahankan perubahan lokal dan buat branch tugas dari basis yang ditinjau. Periksa konfigurasi Compose lokal. | Tinjau selisih terhadap basis, pastikan file privat diabaikan dan tes awal tetap lulus. Jangan menimpa checkout yang masih berisi perubahan. |
| 1 · UAS-16A | Buat migrasi akun, sesi dan token aktivasi. Pasang admin awal melalui perintah lokal dengan input sandi tersembunyi. Implementasikan pemeriksaan peran dan kepemilikan di FastAPI. | Uji instalasi baru dan volume uji lama. Uji login benar/salah, sesi habis, logout, reset, akun nonaktif, token bekas dan dua aktivasi serentak. Hanya satu aktivasi berhasil. |
| 2 · UAS-16B | Implementasikan login, tampilan aktivasi dan dashboard untuk dua peran. Gunakan respons API akun dan ringkasan yang tersedia. | Uji dua browser terpisah, akses URL langsung, navigasi keyboard, layar desktop dan 390 px, koneksi putus dan pemulihan setelah login ulang. |
| 3 · UAS-16C | Buat daftar mahasiswa, pencarian, formulir, undangan dan pengelolaan akses. Konfirmasi tindakan penonaktifan. | Uji alur demo pertama, NIM ganda, pengiriman ulang undangan dan pembatalan akses. Perubahan nama mempertahankan relasi riwayat. |
| 4 · UAS-07C | Tambahkan riwayat admin dan pribadi melalui SQL langsung setelah akses per peran tersedia. | Gunakan dua mahasiswa sintetis. Pastikan masing-masing hanya menerima datanya sendiri, admin melihat keduanya dan batas hari WITA benar. Uji hari kosong dan kegagalan API. |
| Paralel · UAS-13B | Programmer dan pengguna mengambil validasi metode peserta dengan tiga bobot asli FINAL sesuai [checklist](SERAH-TERIMA.md). | Bukti validasi dan uji terpisah untuk peserta dan orang asing, referensi, verifikasi 1:1, identifikasi 1:N, FAR, FRR, aturan stabil dan latensi CPU. Pengecualian koleksi lama hanya untuk pilot deskriptif; jangan melatih ulang model. |
| Paralel - UAS-13C | Preflight teknis CPU tiga bobot asli FINAL dengan input sintetis. | Verifikasi SHA-256, runtime, tensor finite dan konsistensi ekstraksi berulang; catat waktu muat dan latensi. Tidak menggantikan UAS-13B. |
| 5 · UAS-15C | Setelah penerimaan ML dan akun siap, hubungkan [registrasi](REGISTRASI.md) dengan undangan terikat akun, persetujuan, pengambilan manual, verifikasi dan tinjauan admin. | Uji penolakan izin, pembatalan, pencabutan, penggantian profil, model gagal dan versi tidak cocok. Registrasi menghasilkan nol catatan hadir. |
| 6 · UAS-07 | Gabungkan kamera, profil aktif dan backend. Uji keputusan tanpa menulis dahulu, lalu aktifkan transaksi di PostgreSQL terisolasi. | Wajah kosong, asing, ganda, hasil berubah atau model gagal menghasilkan nol baris. Hasil stabil menghasilkan Hadir sekali, berikutnya Sudah Absen. Uji dua permintaan serentak dan tengah malam WITA. |
| 7 · UAS-08, UAS-10A | Uji alur lengkap, catat hasil agregat dan keterbatasan. Setelah izin rilis, ikuti [rencana VPS](../docs/RENCANA-DEPLOY.md). | Tinjau SHA, cadangan dan pemulihan, HTTPS, login, health/ready, batas request dan kamera fisik. Pastikan rute simulasi mati di server. |

#### Kontrak teknis usulan

Pertahankan migrasi 001–003. Periksa nomor terakhir sebelum membuat SQL baru. Usulan `004_accounts.sql` menambah akun dengan peran, status, hash sandi dan relasi unik ke `students.id` untuk mahasiswa. Admin tidak memiliki relasi mahasiswa. Gunakan NIM dari `students` agar tidak ada dua sumber identitas. Pisahkan sesi dari token sekali pakai untuk aktivasi dan pemulihan. Simpan hanya digest token, tujuan, pemilik, kedaluwarsa dan status pemakaian atau pencabutan. Gunakan timestamptz. Uji penerapan tanpa menghapus volume dan dokumentasikan langkah untuk database lama.

| Rute usulan relatif ke `/api/v1` | Ketentuan backend |
|---|---|
| `POST /auth/login`, `GET /auth/me`, `POST /auth/logout` | Kredensial diverifikasi server. Kembalikan informasi minimum sesuai peran. Cabut sesi saat keluar. |
| `POST /auth/activate`, `POST /auth/reset` | Tukarkan token sesuai tujuan secara atomik. Token baru membatalkan token lama dengan tujuan sama. Reset mencabut semua sesi akun. |
| `GET /dashboard`, `GET /me/attendance?date=YYYY-MM-DD` | Tentukan lingkup dari sesi. Abaikan klaim peran dan jangan terima ID mahasiswa untuk riwayat pribadi. |
| `GET/POST /admin/students`, `PATCH /admin/students/{id}` | Admin saja. Validasi input, batasi hasil per halaman, tangani konflik NIM dan cabut sesi saat akun dinonaktifkan. |
| `POST /admin/students/{id}/invitations`, `POST /admin/students/{id}/reset` | Admin memeriksa pemilik dahulu. Tampilkan tautan satu kali untuk dibagikan secara privat. Pisahkan undangan akun dan undangan biometrik. |
| `GET /admin/attendance?date=YYYY-MM-DD` | Hanya admin. Filter rentang sejak tengah malam WITA sampai sebelum tengah malam berikutnya. |

Gunakan pustaka hash sandi Argon2id, sesi acak sisi server dan cookie Secure, HttpOnly, SameSite. Pisahkan cookie aplikasi dari simulasi. Lindungi aksi perubahan dari CSRF, batasi percobaan login dan gunakan pesan gagal generik. Periksa status akun, peran dan objek pada setiap permintaan privat. Uji 401 tanpa sesi, 403 untuk peran terlarang, 409 saat konflik dan 429 saat batas terlampaui. Jangan mengirim sandi, token, NIM, data persetujuan atau biometrik ke log. Gunakan identitas sintetis untuk tes. Pertahankan login Nginx selama pratinjau privat.

**Pemeriksaan setiap perubahan.** Jalankan tes backend di .venv, tes PostgreSQL terisolasi jika SQL berubah, serta Bun test, typecheck dan build untuk frontend. Uji alur simulasi yang ada dan pastikan mode server tetap menolaknya. Catat hasil aktual, bagian yang dilewati dan langkah lanjutan di [status](STATUS.md). Tinjau diff dan terbitkan melalui PR setelah izin.

### Acuan simulasi dan hasil sebelum UAS-16

Pembaruan 26 Desember 2026 WITA: pengujian database registrasi dan transaksi PostgreSQL (UAS-15A, UAS-07B) sebelumnya ditunda, kini lulus berdasarkan 46 tes backend tanpa skip dari terminal pengguna. Lihat [bukti hasil](STATUS.md#uji-postgresql-dan-status-sinkronisasi). Dahulukan UAS-06A, termasuk UI riwayat contoh UAS-07C, dengan unit test sisi frontend menggunakan data sintetis dan API mode memori. Hak akses dan penyimpanan riil tetap terblokir.

Komputer developer tidak memiliki kamera. Uji fisik oleh pengguna dijadwalkan setelah deployment privat yang diizinkan. Kamera berasal dari perangkat yang membuka situs HTTPS. Server tetap menjalankan aplikasi dan inferensi CPU.

1. **UAS-15A/B dan UAS-01.** Pertahankan alur sintetis yang sudah lulus HTTP. Uji PostgreSQL terisolasi lulus. Health dan ready melalui Nginx lulus; halaman utama dan login diperiksa pada desktop dan ponsel 390 px. Lanjutkan uji cookie/interaksi browser build terbaru serta verifikasi penyelarasan HEAD Git lokal.
2. **UAS-07A/B dan UAS-06A.** API pemindaian, validasi gambar sintetis, penolakan, catatan contoh terpisah, UI pemindaian dan riwayat sudah tersedia. Konflik serentak dan batas tanggal WITA telah diuji melalui PostgreSQL terisolasi. Berikutnya tinjau browser dan uji HTTP integrasi tanpa menulis database aplikasi. Gunakan stream buatan untuk pengujian izin, pembatalan dan penghentian track.
3. **UAS-13A/B dan UAS-15C.** Runtime dan reproduksi Keras CPU (UAS-13A) telah lulus dari terminal pengguna. Fokus berikutnya adalah bukti validasi metode peserta oleh programmer bersama pengguna (UAS-13B). Baru setelah prasyarat terpenuhi, integrasikan verifikasi dan pengelolaan profil dengan persetujuan. Jangan gunakan classifier Kaggle untuk identitas mahasiswa.
4. **UAS-06 dan UAS-10A.** Pengguna menyetujui deployment pratinjau privat pada VPS Ubuntu 4 vCPU/8 GB melalui domain uas.mrizqullah.my.id. Pemasangan awal Nginx dilaporkan berhasil; pengguna menunda verifikasi VPS lanjutan dan kembali ke pengembangan lokal. Lanjutkan HTTPS, kontrol akses, pemeriksaan target, backup dan rollback sebelum pembaruan rilis berikutnya. Jangan gunakan 80 foto pengguna yang sebelumnya tersedia; simpan lokal dan tunda validasi peserta sampai ada data metode yang disepakati. Uji halaman utama dari perangkat berkamera, tanpa unggahan atau absensi. Simulasi registrasi lokal tidak tersedia di server. Uji registrasi nyata memerlukan implementasi UAS-15C dan persetujuan peserta. Rilis penuh tetap mengikuti syarat UAS-08 dan izin pengguna.

Berikut usulan implementasi programmer. Tim ML tetap menangani training dan validasi model peserta. Semua tahap sampai uji aplikasi dengan simulasi dapat dikerjakan tanpa menunggu paket peserta.

| Urutan | Tugas dan dependensi | Hasil yang harus dapat diuji |
|---|---|---|
| 1a | UAS-15A dan UAS-15B · Registrasi | Mulai kontrak undangan, persetujuan, hak operator dan UI simulasi. Uji bahwa pendaftaran tidak mencatat kehadiran. |
| 1b | UAS-15C · Aktivasi setelah UAS-13A/B dan UAS-15A/B | Uji paket peserta pada CPU, verifikasi pemilik, persetujuan admin, registrasi ulang dan pencabutan. Simulasi absensi dapat berjalan paralel. |
| 1c | UAS-07A · Backend absensi, paralel dengan simulasi registrasi | Tetapkan format permintaan dan respons. Pisahkan keputusan pengenalan dari transaksi SQL. Gunakan pengganti model hanya di pengujian dan simulasi lokal. Semua skenario penolakan menghasilkan nol baris. |
| 2a | UAS-07B · Database, paralel dengan API | Uji SQL langsung dengan psycopg 3 pada PostgreSQL terisolasi. Dua permintaan serentak menghasilkan satu baris. Pada hari WITA berikutnya mahasiswa yang sama bisa absen lagi. |
| 2b | UAS-06A · Frontend, setelah kontrak UAS-07A tersedia | Hubungkan bingkai sintetis API dengan UI pemindaian. Tampilkan memuat, hasil, pesan gagal dan coba lagi; kamera fisik tetap terpisah. Verifikasi desktop dan ponsel dengan stream sintetis, penghentian track, typecheck dan build. Uji fisik setelah deploy privat. |
| 2c | UAS-01, UAS-10 · DevOps lokal, mulai sekarang | Pulihkan akses Docker dan Git. Uji Compose lokal lewat Nginx pada `127.0.0.1:8080`. Periksa health dan ready, termasuk saat database tidak tersedia. |
| 3 | UAS-07C · Akses dan riwayat, setelah kontrak dan skema tersedia | Backend memeriksa hak operator untuk pemindaian dan akses riwayat. Tampilkan hanya data sah untuk tanggal WITA yang dipilih. Uji tanpa izin, kosong, gangguan koneksi dan pemuatan ulang setelah absen. |
| 4 | UAS-07 · Integrasi peserta setelah UAS-15C, UAS-13A dan UAS-13B serta tahap 1–3 | Verifikasi paket privat pada CPU. Jalankan kamera tanpa penulisan, lalu aktifkan transaksi di database uji. Uji ulang dengan model gagal, pemetaan hilang, wajah asing, wajah ganda dan hasil berubah. |
| 5 | UAS-08 · Demo lokal | Rekam bukti pengujian agregat tanpa foto atau NIM. Laporkan latensi dari pengambilan frame sampai hasil di UI secara terpisah dari latensi inferensi. |
| 6 | UAS-10A · Rilis privat opsional setelah demo dan izin deploy | Ikuti [panduan VPS](../docs/DEPLOY-VPS.md). Periksa target, commit, backup, migrasi, rollback dan akses HTTPS. |

### Kontrak API simulasi yang tersedia

UAS-07A memakai [router sintetis](../backend/app/attendance_demo.py) dengan autentikasi operator UAS-15A. Hanya aktif pada mode REGISTRATION_DEMO lokal. Permintaan tidak memuat identitas, confidence atau waktu pencatatan. Operator memilih kondisi contoh melalui bingkai sintetis buatan server. Jangan mengirim foto asli. Kontrak model peserta masih mengikuti bagian usulan di bawah.

| Metode dan rute (awalan /api/) | Fungsi |
|---|---|
| POST attendance/sessions | Buat satu sesi per login operator, berlaku 300 detik. Server mengambil maksimal dua mahasiswa contoh disetujui sebagai kandidat. Respons session_id dan candidate_count. |
| GET attendance/demo-frames/{scenario} | PNG sintetis 64 x 64. Kondisi dikenali, orang_lain, asing, kosong, ganda, model_gagal. Tidak ada gambar wajah. |
| POST attendance/scan | Body JPEG atau PNG, maksimum 2 MiB dan 2 juta piksel (sisi maksimal 2048). Header X-Scan-Session dan X-Frame-Id UUID. Periksa isi, decode, satu gambar dan pola sintetis. Tolak gambar lain. |
| DELETE attendance/sessions/{session_id} | Hentikan sesi milik operator. |
| GET attendance?date=YYYY-MM-DD | Riwayat data contoh sesuai hari WITA, default hari ini. |

Semua rute memerlukan cookie admin dan X-Demo-Action. Satu bingkai diproses per sesi. ID bingkai tidak boleh dipakai ulang. Tiga hasil sama berurutan dengan jeda maksimal 10 detik menghasilkan satu keputusan simulasi. Hapus kestabilan saat hasil berubah, wajah kosong/ganda/asing, gambar tidak sah, model atau transaksi gagal. Periksa ulang versi pendaftaran contoh saat akan menulis. Pemetaan hilang atau dicabut menghasilkan tidak_dikenali. Respons sukses memuat simulation=true, status dan message. Hanya hadir/sudah_absen mengembalikan nama contoh serta recorded_at dari server. Model gagal menghasilkan 503, sesi tidak berlaku 401, konflik 409, ukuran 413, tipe tidak didukung 415, decode/fixture tidak sah 422.

Simpan hasil simulasi di memori atau [demo_attendance](../backend/sql/003_attendance_demo.sql) dengan indeks unik WITA, terpisah dari attendance. [Fungsi SQL](../backend/app/attendance_store.py) memakai INSERT ... ON CONFLICT DO NOTHING RETURNING dan membaca waktu asli saat duplikat. Confidence 1 di tabel contoh hanya nilai pengujian tetap dan tidak ditampilkan sebagai skor model. Uji SQL untuk tabel attendance riil hanya memakai database terisolasi. Mode server tidak mendaftarkan router simulasi.

### Kontrak API yang diusulkan

- `POST /api/attendance/scan` menerima satu gambar JPEG atau PNG per permintaan dan sesi yang dikelola server. Mulai pengiriman hanya setelah pengguna menekan **Mulai pindai**. Batasi ukuran request sesuai Nginx, periksa isi berkas, dimensi dan hasil decode. Abaikan klaim identitas, waktu, skor dan status dari klien. Jangan simpan frame atau menulis payload ke log.
- Respons sukses memuat `status` dan `message`. Untuk `hadir` atau `sudah_absen`, sertakan nama dan waktu pencatatan dari server. Untuk `tidak_dikenali`, `tanpa_wajah`, `banyak_wajah` dan `belum_stabil`, jangan kirim identitas atau menulis baris. Hapus riwayat prediksi sesi saat wajah hilang, berganti, ganda atau sesi kedaluwarsa. Simulasi harus ditandai jelas dan tidak boleh melaporkan absensi riil.
- API menolak permintaan tidak sah atau tanpa izin. Bedakan ukuran berlebih (413), format tak didukung (415), gambar rusak (422), pembatasan laju (429) serta model atau database tidak tersedia (503). Jangan kirim detail exception. Klien membatasi satu permintaan aktif, mengabaikan respons sesi lama dan menghentikan kamera saat selesai, dibatalkan atau halaman ditutup.
- `GET /api/attendance?date=YYYY-MM-DD` mengembalikan riwayat sesuai hak pengguna. Gunakan rentang dari tengah malam WITA sampai sebelum tengah malam berikutnya. Daftar kosong tetap sukses. Usulan awal memakai akses operator terbatas. Tentukan mekanisme autentikasi aplikasi sebelum membuka endpoint data pribadi.

### Database dan rilis

Pertahankan `001_init.sql`. Cocokkan kode peserta privat ke `students.id` di server tanpa menanam nama anggota. Jika perlu tabel pemetaan atau perubahan skema, buat SQL bernomor berikutnya dan dokumentasikan penerapan pada volume lama. Pastikan arti skor cocok dengan `confidence` 0–1 sebelum disimpan. Jangan mengubah skala skor secara sembarang. Gunakan `INSERT ... ON CONFLICT DO NOTHING RETURNING` dan baca waktu baris yang sudah ada jika terjadi konflik. Uji batas pukul 23.59.59 dan 00.00.00 WITA, mahasiswa berbeda dan kegagalan transaksi.

Untuk VPS, gunakan Compose server di `127.0.0.1:8180`, volume dan rahasia terpisah, runtime CPU serta paket inferensi privat hanya-baca di luar image. Nonaktifkan simulasi. Pertahankan Cloudflare Full (strict), otorisasi backend, batas unggahan dan laju. Pratinjau publik tanpa Basic Auth dibatasi ke halaman utama, aset statis dan health/ready. Perlu review rute serta login aplikasi sebelum membuka akses privat. Periksa HTTPS, health, ready dan pemindaian tanpa penulisan setelah rilis. Jika gagal, hentikan pemindaian, pulihkan versi aplikasi dan model sebelumnya yang kompatibel, lalu verifikasi ulang. Jangan menghapus volume.

## Penyesuaian hasil training Keras

**Keputusan 26 Desember 2026 WITA.** Gunakan hasil training teman di `machine-learning/DL/`. Tim ML bertanggung jawab atas dataset, training, pemilihan model, evaluasi dan ekspor artefak siap pakai. Programmer bertanggung jawab atas frontend, backend, database, integrasi inferensi dan DevOps. Tidak ada training ulang atau eksperimen pembanding baru dalam lingkup programmer. PyTorch dan hasil eksperimen terdahulu tetap tersedia sebagai referensi akademik tim ML.

**Model yang dipilih pengguna.** Pakai hanya konfigurasi final dari teman di DL (`FINAL_ENS_SEED_TTA`, tiga anggota FT60 dengan TTA: `IMP02_FT60.keras`, `IMP02_FT60_S124.keras`, `IMP02_FT60_S125.keras`). Jangan mengganti model, mengubah bobot, fine-tuning atau menjalankan training ulang dalam lingkup integrasi ini. [Audit DL](STATUS.md#audit-paket-dl) memverifikasi konsistensi artefak dan prediksi Kaggle tersimpan, bukan inferensi Keras baru. Pengenalan peserta belum tervalidasi. [Adapter inferensi lokal](../backend/app/dl_inference.py) sudah tersedia untuk mode uji tanpa pencatatan; reproduksi Keras CPU sudah lulus untuk Kaggle sesuai [bukti hasil](STATUS.md#reproduksi-keras-asli-lulus).

### Urutan kerja sampai demo

| Tahap | Penanggung jawab | Pekerjaan dan bukti |
|---|---|---|
| Sekarang | Programmer | UAS-15A/B menyiapkan registrasi dengan simulasi. UAS-15C menunggu metode tim ML sebelum aktivasi nyata. |
| Paralel | Programmer | UAS-07A: siapkan API, prediksi simulasi, penolakan masukan, transaksi absensi dan tes WITA. Simulasi tidak mencatat kehadiran riil. |
| Paralel | Programmer | UAS-06: lanjutkan UI kamera, pengiriman frame, status pemindaian dan riwayat aktual. UAS-01: pulihkan Docker untuk pengujian lokal. |
| Paralel | Programmer + tim ML | UAS-13A: uji muat dan inferensi model Keras asli pada CPU, sesuai konfigurasi pembuat. Tim ML meninjau kualitas evaluasi dan selisih prediksi jika ada. |
| Validasi peserta | Pengguna + programmer | UAS-04 dan UAS-13B: data berizin dan paket inferensi peserta dengan penolakan wajah asing dan aturan kestabilan tervalidasi. Programmer memvalidasi metode pengenalan tambahan dengan tiga bobot asli yang sudah dipilih. Jika tidak memenuhi kriteria, laporkan kendala dan minta keputusan pengguna sebelum mengubah lingkup. |
| Integrasi | Programmer | UAS-07: gunakan paket peserta yang lulus penerimaan. Uji tanpa pencatatan dahulu, kemudian uji penolakan dan transaksi di PostgreSQL terisolasi. |
| Evaluasi dan DevOps | Tim ML + programmer | UAS-08: tim ML menyediakan bukti uji model, programmer menyediakan bukti uji aplikasi. UAS-10: siapkan rilis CPU lokal dan, jika disetujui, VPS dengan HTTPS, backup dan rollback. |

### 1. Serah terima FT06

**Riwayat UAS-12A sampai UAS-12D.** Paket FT06 `hasil_faces/20261222_231515` dan revisi `hasil_absensi/20261223_012200` tidak tersedia di checkout saat audit DL. Keduanya tidak menghalangi pekerjaan UAS-13. Jika dilanjutkan, pulihkan bobot, konfigurasi, manifest dan referensi validasi dari run yang sama. Acuan FT06 adalah 329/385 pada uji. [Revisi pertama](STATUS.md#audit-paket-hasil-absensi) mencatat 310/357 untuk IMP02_FT. File `IMP02_FT.keras` dalam DL memakai split R1 yang berbeda.

### 2. Reproduksi paket DL

1. Gunakan `machine-learning/DL/hasil_absensi/perbaikan_r1/` sebagai direktori R1. Acuan final adalah `batches/FINAL_20261225_124828/` dan notebook `absensi_mobilenetv2_FINAL (1).ipynb`. Ambil label dari `class_names` dan tiga path relatif dari `ensemble_members` tingkat teratas di `konfigurasi_terbaik.json`. Jangan mengikuti path absolut Colab atau menjalankan ulang sel training.
2. Buat lingkungan Keras terpisah dari `.venv` PyTorch dan image API. Cocokkan TensorFlow 2.22.0 dan Keras 3.15.1 yang tercatat. Muat model untuk inferensi tanpa optimizer. Cocokkan manifest `evaluasi/daftar_file_split.csv` terhadap `datasets/Faces/`. Gunakan [preprocessing R1](ARCHITECTURE.md#kompatibilitas-model-untuk-uas-12) tanpa augmentasi acak.
3. Periksa validasi masing-masing model tunggal tanpa TTA, lalu ensemble ketiga anggota FT60 dengan seed 123, 124 dan 125. Pada ensemble, untuk setiap model, rata-ratakan probabilitas foto asli dan cermin horizontal, lalu rata-ratakan ketiga hasil dengan bobot sama. `faces_mobilenetv2_best.keras` hanya salinan seed 123.
4. Tim ML memeriksa pasangan dHash yang ditandai tanpa mengubah split asli. Gunakan `test_sudah_dievaluasi.json` untuk mengenali konfigurasi terkunci. Untuk reproduksi saja, cocokkan 387 prediksi, confidence dan confusion matrix dengan artefak FINAL. Selidiki ketidakcocokan melalui validasi. Jangan memilih model atau ambang dari data uji.

**Progres UAS-13A.** Selesai berdasarkan [hasil uji pengguna](STATUS.md#reproduksi-keras-asli-lulus). Instalasi TensorFlow 2.22.0/Keras 3.15.1 dan uji CPU tiga bobot asli berhasil. Validasi ensemble accuracy 0,9383 dan macro F1 0,9362; uji terkunci 347/387 benar dan 387/387 prediksi cocok dengan referensi. Selisih confidence maksimum 0,00000277. Uji ini belum membuktikan pengenalan peserta atau penolakan wajah asing. Database sebelumnya sudah lulus.

### 3. Adaptasi model untuk peserta

**Validasi UAS-13B oleh programmer bersama pengguna.** Programmer menggunakan bobot yang sudah dilatih tanpa training ulang. Model DL saat ini memiliki 31 label Kaggle dan ambang 0,0 yang menerima semua foto. Programmer bersama pengguna perlu memvalidasi metode pengenalan peserta dengan penolakan wajah asing. Usulan metode tanpa training adalah menggunakan bobot FINAL asli sebagai ekstraktor fitur; programmer memvalidasi layer, agregasi ensemble, referensi peserta dan ambang penolakan. Untuk membantu validasi, [adapter eksperimen](../backend/app/dl_features.py) membaca keluaran Dense 512 sebelum dropout/classifier, menjaga tiga anggota dan dua view asli/cermin terpisah. Ini kandidat teknis; normalisasi, agregasi, deteksi/crop dan ambang belum divalidasi. Keputusan terbaru pengguna mengizinkan koleksi lama hanya untuk pilot lokal deskriptif; bukan kalibrasi penuh. Siapkan data baru dengan persetujuan peserta dan relawan asing validasi/uji yang berbeda sesuai protokol. Jangan memetakan label Kaggle ke peserta. Bila metode tersebut tidak memenuhi kriteria, hentikan aktivasi nyata dan minta keputusan pengguna; model pengganti dan fine-tuning tidak diizinkan dalam lingkup saat ini.

Implementasi kandidat UAS-13B: [participant_validation.py](../backend/app/participant_validation.py) menormalkan fitur L2 per seed/view, membuat centroid tiap sesi latih1/latih2 lalu menggabungkan kedua sesi sama bobot per seed/view. Skor adalah rata-rata enam kosinus, bukan probabilitas classifier Kaggle. Skor seri dalam toleransi 1e-6 ditolak pada identifikasi 1:N. [participant_pilot.py](../backend/app/participant_pilot.py) menyediakan audit koleksi baru, pilot, kalibrasi ambang terpisah 1:1/1:N dan uji akhir dengan kunci versi/hash. Ambang dipilih pada validasi hanya setelah batas penerimaan disepakati. Tidak ada batas penerimaan nyata bawaan. Evaluasi foto memerlukan minimal dua peserta, orang asing berbeda antara validasi/uji dan dua sesi referensi. Aturan kestabilan sintetis tersedia; kalibrasi antarframe fisik tetap belum selesai. Perintah di [README](../README.md#evaluasi-kandidat-peserta-dl-r1-uas-13b).

Paket serah terima minimal yang diminta

- Model terpilih, format asli, versi/run dan hash, beserta semua anggota apabila memakai ensemble.
- Versi runtime/dependensi, fungsi inferensi atau alur pemanggilan lengkap, deteksi/crop, ukuran masukan, warna, normalisasi dan urutan label atau referensi peserta.
- Aturan penolakan wajah asing, kecocokan identitas, skor dan kestabilan yang dikalibrasi pada validasi peserta. Sertakan masukan dan keluaran referensi secara privat.
- Ringkasan evaluasi peserta (accuracy, macro F1, FAR, FRR, jumlah sampel), keterbatasan dan uji muat ulang CPU. Simpan bobot, kode peserta dan referensi secara privat.

Programmer memeriksa kompatibilitas perangkat, pemetaan kode ke database, respons API dan kondisi gagal. Jangan memetakan kelas Kaggle ke mahasiswa yang tidak berkaitan.

Gunakan [checklist pekerjaan tim ML](SERAH-TERIMA.md#prioritas-1--untuk-tim-ml) untuk pembagian tugas dan bukti penerimaan UAS-13B. Programmer bersama pengguna menyiapkan validasi metode peserta dengan bobot asli yang telah lolos reproduksi CPU. Pengambilan data baru menunggu persetujuan dan ketersediaan relawan. Programmer tetap melanjutkan review integrasi UI sintetis; database tidak perlu diuji ulang tanpa perubahan terkait.

### 4. Integrasi aplikasi

Usulan `POST /api/attendance/scan` menerima frame kamera dalam sesi yang dikelola server. Pertahankan `/api/health` dan `/api/ready`. Verifikasi hak akses dan pemetaan kode ke mahasiswa. Bila belum ada kandidat yang memenuhi kriteria, lanjutkan dengan simulasi tanpa pencatatan otomatis. Lihat [alur backend](ARCHITECTURE.md#alur-yang-direncanakan) dan [kriteria demo](#kriteria-selesai-aplikasi-dan-laporan). Programmer menyiapkan antarmuka hasil pengenalan dan menguji FE, aturan absensi serta database dengan simulasi selama menunggu serah terima.

### 5. Pembandingan dan laporan

Tim ML mengelola eksperimen pembanding sesuai proposal bila diperlukan. A dan B dapat dipakai untuk mengukur pengaruh tahap Kaggle dalam PyTorch. Tim ML melaporkan kandidat Keras secara terpisah pada sesi peserta yang sama karena preprocessing dan classifier berbeda. Dari 387 gambar uji R1, sebanyak 214 ID pernah dipakai untuk latih PyTorch dan 49 untuk validasi PyTorch. Jangan memeringkat jalur berdasarkan skor Kaggle antarsplit. Hasil 347/387 dan 317/387 dapat dibandingkan dalam R1. Programmer tidak mengulang A/B. Penyelesaian eksperimen pembanding tidak memblokir integrasi model peserta yang diserahkan.

## Pemeriksaan frontend UAS-06

[Pratinjau kamera](../frontend/src/app/page.tsx) sudah tersedia dan lulus simulasi Chrome. Gunakan daftar berikut untuk memeriksa kamera fisik laptop dan ponsel. UAS-07 menangani pengiriman gambar, pengenalan dan pencatatan kehadiran setelah model siap.

| Urutan | Pekerjaan | Kriteria penerimaan |
|---|---|---|
| 1 | Susun halaman utama | Kamera awalnya mati. Judul, tombol Aktifkan kamera dan keterangan bahwa pratinjau hanya lokal terlihat jelas. Pertahankan tombol Periksa koneksi ke `/api/ready`. |
| 2 | Buka kamera atas tindakan pengguna | Minta video tanpa audio. Saat menunggu izin, tampilkan petunjuk dan tombol Batalkan. Setelah diizinkan, tampilkan video langsung, panduan posisi satu wajah dan tombol Matikan kamera. |
| 3 | Tangani gangguan | Bedakan izin ditolak, kamera tidak ditemukan, kamera sedang digunakan dan koneksi kamera putus. Beri langkah perbaikan dan tombol Coba lagi. Kegagalan API tetap memungkinkan pratinjau lokal. |
| 4 | Pastikan kamera berhenti | Hentikan seluruh track dan lepaskan video saat dimatikan, tab disembunyikan, halaman ditutup atau komponen dilepas. Jika izin datang setelah pembatalan, segera hentikan stream. Pengguna bisa mengaktifkan ulang kamera. |
| 5 | Verifikasi dan serah terima | Jalankan `bun run typecheck` dan `bun run build` dari frontend. Uji desktop dan ponsel, navigasi keyboard, reduced motion, akses ditolak, batal, coba lagi, serta buka-tutup berulang. Pastikan tidak ada gambar yang disimpan atau dikirim. Catat hasil simulasi dan kamera fisik secara terpisah. |

Periksa keterbacaan panduan dan tombol kamera pada desktop dan ponsel. Tampilkan hasil pengenalan dan riwayat kehadiran hanya setelah data aktual tersedia.

## Protokol eksperimen

Protokol berikut merupakan referensi tim ML. Dataset, training dan eksperimen tambahan berada di luar lingkup programmer.

1. **UAS-05A.** Mulai dari 2.562 ID di Original Images. Audit awal menemukan 2.558 berkas unik berdasarkan SHA-256. Cocokkan dengan Faces, kelompokkan foto hampir sama dan periksa foto dengan beberapa wajah. Sisihkan kasus ambigu dan catat alasannya. Bagi data latih dan validasi per kelas dengan seed tercatat. Pastikan satu kelompok duplikat hanya muncul pada satu sisi. Samakan deteksi, crop, RGB, resize dan normalisasi dengan inferensi. Augmentasi hanya saat training.
2. **UAS-05B.** Periksa ketersediaan bobot ImageNet dan jalankan `python machine-learning/check_gpu.py` di .venv. Uji satu batch sebelum training penuh. Catat versi paket, seed, konfigurasi, urutan label dan epoch terbaik. Pilih checkpoint dari validasi Kaggle. Simpan bobot dan daftar file lokal di luar Git. Bila GPU atau bobot belum tersedia, lanjutkan UAS-06 dan UAS-07A.
3. **UAS-04.** Foto lama boleh diaudit/pilot deskriptif lokal secara terpisah karena kamera baru buram. Saat ini pengguna mengonfirmasi hanya dirinya yang tersedia; pilot satu peserta disetujui untuk pengambilan baru secara manual dan terpisah dalam koleksi pilot-r1, tanpa mengubah kriteria penerimaan UAS-13B. Target per peserta adalah dua sesi latih masing-masing 20 foto, 20 validasi dan 20 uji. Jika empat peserta dan dua relawan berbeda bersedia, targetnya 160 latih, 80 validasi terdaftar, 80 uji terdaftar serta 20 foto asing per kelompok validasi dan uji. Catat jumlah aktual, cek duplikat lintas sesi dan pisahkan relawan dari peserta terdaftar. Pertahankan kasus uji yang sah meski detektor gagal.
4. **UAS-05.** Bandingkan ImageNet langsung ke peserta (A) dengan ImageNet ke Kaggle PyTorch UAS-05B lalu peserta (B). Gunakan label aktual, sesi, seed, augmentasi dan anggaran fine-tuning yang sama untuk A dan B. Catat kriteria seleksi sebelum eksperimen. Gunakan validasi untuk memilih checkpoint dan ambang tiap jalur. Bekukan konfigurasi sebelum evaluasi akhir.

### Usulan pengujian model peserta

- Untuk jalur A/B akademik gunakan preprocessing dan label yang sesuai dengan training. Untuk kandidat DL R1 FINAL, gunakan deteksi/crop lokal yang perlu divalidasi, preprocessing Keras asli, Dense 512 sebelum classifier, normalisasi dan centroid terpisah per seed/view. Ukur rata-rata kosinus terhadap referensi peserta; jangan memakai prediksi classifier Kaggle sebagai identitas atau sebagai syarat kecocokan. Belum boleh mencatat kehadiran sebelum validasi.
- Sebelum membuka split uji, sepakati batas salah terima wajah asing. Pilih ambang tiap jalur pada validasi yang memenuhi batas tersebut dengan salah tolak peserta serendah mungkin. Kalibrasi juga jumlah frame konsisten dan batas waktu pemindaian. Jika tidak ada konfigurasi yang memenuhi kriteria, tunda pencatatan otomatis dan tinjau data latih serta validasi.
- Uji ulang pada perangkat CPU tujuan sebelum mengunci konfigurasi. Bandingkan keputusan di dekat ambang. Laporkan jumlah kesalahan dan penyebut FAR serta FRR per percobaan, termasuk jumlah identitas asing. Pisahkan salah identifikasi peserta dari kegagalan deteksi. Satu relawan per split membatasi kesimpulan tentang wajah asing.

## Kriteria selesai aplikasi dan laporan

- **Aplikasi lokal.** Periksa health dan ready lewat Nginx. Uji simulasi kamera desktop dan mobile, izin ditolak, coba lagi dan penghentian semua track. Backend memvalidasi gambar dan menentukan identitas serta waktu. Pertahankan [indeks unik harian](../backend/sql/001_init.sql) dan gunakan `INSERT ... ON CONFLICT DO NOTHING RETURNING`. Pada PostgreSQL terisolasi, dua permintaan bersamaan untuk mahasiswa yang sama harus menghasilkan satu baris. Percobaan setelah tengah malam WITA pada hari berikutnya harus bisa tercatat kembali.
- **Demo.** Tunjukkan Hadir, Sudah Absen dan Tidak Dikenali. Pastikan tidak ada baris baru untuk wajah kosong, ganda, asing, prediksi tidak stabil atau model gagal. Periksa bahwa frame absensi tidak tersimpan secara default.
- **Laporan.** Tim ML menyediakan hasil evaluasi model peserta pada split uji pribadi yang dikunci dan hasil pembanding sesuai rancangan akademik tim. Laporkan jumlah identitas dan foto, accuracy, macro F1, confusion matrix, FAR, FRR, kegagalan deteksi dan latensi pada perangkat yang disebutkan. Jelaskan penyebut tiap metrik dan keterbatasan jumlah relawan. Pisahkan grafik validasi Kaggle dari hasil akhir absensi. Programmer menyertakan bukti pengujian aplikasi dan langkah reproduksi dan periksa [batas publikasi](GITHUB.md). Deployment VPS opsional dan memerlukan persetujuan.

## Riwayat keputusan

- 28 Desember 2026 WITA: UAS-20, tambahkan penghapusan mahasiswa oleh admin dengan peringatan permanen, transaksi atomik dan perlindungan data mahasiswa lain.

- 28 Desember 2026 WITA: UAS-19, tambahkan penghapusan satu catatan absensi oleh admin pada riwayat, tanpa mengubah skema atau menghapus data mahasiswa/profil wajah.

- 28 Desember 2026 WITA: UAS-19, hentikan pemindaian otomatis setelah `hadir` atau `sudah_absen` pada kiosk dan admin agar hasil tidak tertimpa oleh pemindaian ulang. Peserta berikutnya memulai sesi baru secara manual.

- 27 Desember 2026 WITA: UAS-19, pengguna membatasi hotfix menjelang presentasi pada penolakan akun nonaktif dan verifikasi tambahan sebelum penyimpanan profil. Pengaturan model, batas ambang, kiosk serta deployment tidak diubah.

Tambahkan baris saat kesepakatan berubah. Revisi juga bagian rencana aktif di atas. Untuk usulan yang masih dibahas, tulis opsi dan pertanyaan terbuka terpisah dari keputusan.

| Tanggal WITA | Keputusan | Alasan | Tugas terkait |
|---|---|---|---|
| 27 Desember 2026 | Setujui jalur cepat demo kerja kelompok live (Laptop + VPS) memakai 3 bobot MobileNetV2 FINAL, registrasi & absensi kamera di balik login admin, uji sederhana penentuan ambang. | Lingkup adalah demo kerja kelompok; protokol 200 foto dan undangan HP terlalu berat untuk tenggat. Keterbatasan dicatat jujur di laporan. | UAS-19, UAS-07, UAS-15C, UAS-10A |
| 27 Desember 2026 | Prioritaskan demo lokal sintetis dan benchmark sebagai jalur cepat. | Estimasi 5-7 hari tidak memungkinkan; pertahankan batas penerimaan untuk absensi nyata, tunda fitur pelengkap. | UAS-13D, UAS-13B, UAS-15D, UAS-07 |
| 27 Desember 2026 | Mulai implementasi adapter dan pembandingan offline. | Pengguna mengizinkan latih2 dan validasi lama secara lokal tanpa menyimpan crop. Uji akhir tetap tertutup. | UAS-13D, UAS-13B |
| 27 Desember 2026 | Kombinasikan YuNet untuk deteksi dan tiga MobileNetV2 FINAL asli untuk identitas. | Pertahankan metode UAS dan atasi kendala deteksi tanpa training ulang; validasi crop baru wajib. SFace tetap dijeda. | UAS-13D, UAS-13B, UAS-04, UAS-15C, UAS-07, UAS-18 |
| 27 Desember 2026 | Susun jalur kritis MobileNetV2 sampai registrasi HP dan absensi nyata. | Pengguna meminta plan; target pilot minimal empat orang berizin, pengujian sintetis paralel, batas penerimaan masih usulan. Lokasi pilot-r1 belum ditemukan. | UAS-04, UAS-13B, UAS-15D, UAS-15C, UAS-07, UAS-10A, UAS-08 |
| 27 Desember 2026 | Kembali ke MobileNetV2 (opsi A); tunda UAS-18. | Pengguna ingin melanjutkan proyek sekarang tanpa worktree atau model pengganti; pertahankan hasil eksperimen dan kriteria penerimaan. | UAS-13B, UAS-15C, UAS-07, UAS-18 |
| 27 Desember 2026 | Jeda jalur MobileNetV2 dan siapkan branch terpisah feat/yunet-sface. | Percepat pengembangan kandidat aplikasi tanpa menghapus pekerjaan lokal; metode aktual wajib dilaporkan. | UAS-18, UAS-13B, UAS-15C, UAS-07 |
| 27 Desember 2026 | Izinkan pilot eksploratif satu sesi latih2 dan validasi koleksi lama. | Latih1 tidak memenuhi syarat; tanpa kalibrasi, isi uji atau perubahan bobot. | UAS-04, UAS-13B |
| 27 Desember 2026 | Izinkan koleksi lama satu peserta untuk pilot deskriptif lokal saja. | Kamera baru buram; tidak mencampur koleksi, tidak membuka isi uji atau mengubah kriteria penerimaan. | UAS-04, UAS-13B |
| 27 Desember 2026 | Lanjutkan persiapan validasi UAS-13B dengan evaluator offline. | Pengguna meminta tahap berikutnya; bobot FINAL tetap, evaluasi foto baru dan kriteria penerimaan masih menunggu. | UAS-13B, UAS-04 |
| 27 Desember 2026 | Mulai registrasi melalui HP dalam simulasi berbasis akun. | Prioritaskan fitur aplikasi; akun TEST-* dan proses sintetis terpisah sampai metode peserta tervalidasi. | UAS-15D, UAS-15C |
| 27 Desember 2026 | Buka pratinjau tanpa prompt Basic Auth Nginx. | Permudah akses teman. Batasi rute publik dan metode baca; otorisasi akun aplikasi tetap untuk fitur privat. | UAS-10A, UAS-15D |
| 27 Desember 2026 | Prioritaskan registrasi mandiri dari browser HP dengan tiga bobot FINAL tetap. | Peserta dapat mendaftar lewat tautan privat tanpa memasang Python atau melakukan training ulang. Pilot lokal tetap untuk evaluasi. | UAS-15D, UAS-04, UAS-13B, UAS-15C, UAS-07, UAS-10A |
| 27 Desember 2026 | Mulai pilot satu peserta dengan kamera Android yang ditautkan ke Windows dan koleksi baru pilot-r1. | Pengguna bersedia mengambil sampel baru; foto lama tidak digunakan. Relawan asing belum tersedia; kriteria penerimaan tetap. | UAS-04, UAS-13B |
| 27 Desember 2026 | Alihkan validasi pengenalan peserta UAS-13B kepada programmer bersama pengguna agar tidak menunggu tim ML. | Tetap gunakan tiga bobot asli FINAL tanpa training ulang, data baru berizin, dan uji terkunci. Training historis/pembanding akademik tetap tanggung jawab ML. | UAS-04, UAS-13B, UAS-15C, UAS-07 |
| 27 Desember 2026 | Susun rencana pengembangan lokal mulai dari akun dan dashboard. | Alur admin dan mahasiswa dapat diuji sambil tim ML memvalidasi pengenalan peserta. Desain rinci masih usulan. | UAS-16, UAS-16A/B/C, UAS-07C, UAS-13B, UAS-15C, UAS-07 |
| 26 Desember 2026 | Kembali ke pengembangan lokal; tunda pemeliharaan dan verifikasi deployment lanjutan. | Pengguna memilih melanjutkan fitur setelah pemasangan pratinjau privat. Bukti pengujian publik belum lengkap. | UAS-10A, UAS-15B, UAS-06A, UAS-13B, UAS-07C |
| 26 Desember 2026 | Dahulukan push dan review sebelum clone di VPS. Siapkan bukti setiap tahap. | Pengguna membutuhkan laporan deployment Ubuntu melalui GitHub dan Cloudflare. | UAS-10, UAS-10A, UAS-11 |
| 26 Desember 2026 | Prioritaskan setup VPS Ubuntu 4 vCPU/8 GB untuk pratinjau privat; jangan gunakan foto pengguna sebelumnya. | Pengguna membeli VPS dan menyetujui deploy awal tanpa inferensi atau absensi nyata. | UAS-04, UAS-13B, UAS-06, UAS-10A |
| 26 Desember 2026 | Tegaskan hanya model FINAL asli hasil training teman yang boleh digunakan untuk integrasi. | Pengguna menolak model lain; metode pengenalan peserta harus tervalidasi tanpa mengganti atau melatih ulang bobot. | UAS-13A, UAS-13B, UAS-15C, UAS-07 |
| 26 Desember 2026 | Lanjutkan pengujian integrasi aplikasi tanpa mengulang tes database yang sudah lulus. | Browser membuktikan health/ready, HTTP sintetis menguji build produksi; gerbang UI lokal diperketat tanpa aktivasi model riil. | UAS-01, UAS-15B, UAS-06A, UAS-07C |
| 26 Desember 2026 | Lanjutkan verifikasi model tanpa kamera/database dan susun checklist serah terima tim. | Audit struktural lulus, instalasi runtime asli terblokir; paket peserta dapat disiapkan paralel oleh tim ML. | UAS-13A, UAS-13B, UAS-15C, UAS-07, UAS-08 |
| 26 Desember 2026 | Tunda verifikasi database dan dahulukan UI pemindaian/riwayat sintetis dengan unit test. | Pengguna memilih melanjutkan pekerjaan yang tidak membutuhkan Docker atau kamera fisik. | UAS-06A, UAS-07C, UAS-15A, UAS-07B |
| 26 Desember 2026 | Implementasikan API absensi sintetis dan riwayat, pisahkan catatan contoh dari attendance. | Uji penolakan dan transaksi dapat dilakukan tanpa data biometrik atau kamera. PostgreSQL terisolasi masih perlu diverifikasi. | UAS-07A, UAS-07B, UAS-07C, UAS-06A, UAS-15A |
| 26 Desember 2026 | Dahulukan pengujian tanpa kamera. Pengguna menguji perangkat fisik setelah deploy privat. | Komputer lokal tidak memiliki kamera. Belum ada izin deploy. | UAS-01, UAS-15A/B, UAS-06, UAS-06A, UAS-07A/B, UAS-10A |
| 26 Desember 2026 | Mulai implementasi registrasi lokal dengan mahasiswa sintetis. | Tim developer dapat menguji alur undangan sampai tinjauan sambil menunggu metode pengenalan peserta. Aktivasi nyata dan absensi tetap terpisah. | UAS-15A, UAS-15B, UAS-15C, UAS-13B, UAS-07 |
| 26 Desember 2026 | Prioritaskan rancangan registrasi wajah sebelum absensi. | Pendaftaran perlu mengikat peserta ke referensi yang disetujui. Jumlah sampel, kontrak dan durasi masih usulan. | UAS-15, UAS-15A, UAS-15B, UAS-15C, UAS-13B, UAS-07, UAS-07C |
| 26 Desember 2026 | Dahulukan alur aplikasi lokal dengan simulasi, lalu penerimaan model peserta dan rilis privat opsional. | FE, BE, database dan DevOps dapat maju selama menunggu tim ML. Kontrak HTTP dan akses operator masih usulan. | UAS-14, UAS-01, UAS-06A, UAS-07A, UAS-07B, UAS-07C, UAS-07, UAS-08, UAS-10A, UAS-13A, UAS-13B |
| 26 Desember 2026 | Konfirmasi penggunaan konfigurasi DL FINAL asli dari teman. | Pengguna memilih memakai model yang sudah dilatih. Integrasi inferensi dilakukan tanpa perubahan bobot. | UAS-13A, UAS-13B, UAS-07 |
| 26 Desember 2026 | Pakai hasil training teman; tim ML menangani model peserta, programmer fokus FE, BE, integrasi dan DevOps. | Pembagian tugas ditetapkan pengguna. Eksperimen ulang tidak menjadi prasyarat integrasi; penerimaan model peserta tetap diperlukan. | UAS-04, UAS-05, UAS-06, UAS-07A, UAS-07, UAS-08, UAS-10, UAS-13A, UAS-13B |
| 26 Desember 2026 | Prioritaskan verifikasi DL R1, pertahankan A/B dan pisahkan jalur FT06 lama. FT60_S125 masih usulan untuk kamera. | Paket R1 lengkap dan prediksi dapat diulang di CPU. Belum ada pengujian wajah asing atau verifikasi runtime Keras asli. | UAS-13, UAS-13A, UAS-13B, UAS-12A–D, UAS-04, UAS-05, UAS-07A, UAS-07, UAS-08 |
| 25 Desember 2026 | Catat kelengkapan paket revisi secara terpisah dari reproduksi inferensi. | Manifest dan prediksi cocok dengan laporan, tetapi checkpoint IMP02_FT belum tersedia dan paket lama sudah tidak ada di checkout. | UAS-12D, UAS-12A, UAS-12B, UAS-12C |
| 25 Desember 2026 | Pisahkan referensi FT06 lokal dan IMP02_FT dari notebook saat verifikasi. | Nama file ekspor sama, sedangkan bobot yang dipilih, pembagian dan format konfigurasi berbeda. Penggantian kandidat masih berupa usulan. | UAS-12A, UAS-12B, UAS-12C, UAS-08 |
| 25 Desember 2026 | Prioritaskan penyesuaian bobot FT06 untuk demo dan pertahankan A serta B sebagai pembanding PyTorch. | Tim ingin memakai hasil training yang diserahkan. Verifikasi masukan dan ganti keluaran Kaggle sebelum menguji absensi. | UAS-12, UAS-12A, UAS-12B, UAS-12C, UAS-04, UAS-05, UAS-06, UAS-07A, UAS-07, UAS-08 |
| 25 Desember 2026 | Audit paket Keras dan susun rencana penyesuaian. Pertahankan keputusan PyTorch yang berlaku selama usulan ditinjau. | Model masih memakai kelas Kaggle, preprocessing berbeda dan ID antarsplit bertumpang tindih. | UAS-12, UAS-04, UAS-05, UAS-05B, UAS-06, UAS-07A, UAS-07, UAS-08 |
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
