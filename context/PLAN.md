# Rencana aktif Kelompok 17

Tujuan demo adalah mengenali satu pengguna terdaftar lewat kamera laptop, menolak wajah asing dan mencatat kehadiran satu kali per hari WITA. Tampilkan nama, waktu dan status kehadiran. Bukti akademik transfer learning MobileNetV2 disiapkan tim ML sesuai proposal.

## Rencana aplikasi sampai rilis

**Target pertama** adalah [registrasi wajah](REGISTRASI.md) sebelum absensi. [Prototipe interaktif](../docs/registrasi-wajah.html) menyimulasikan undangan, persetujuan, pengambilan manual, verifikasi dan aktivasi admin. Saat ini [halaman kamera](../frontend/src/app/page.tsx) menyediakan pratinjau dan cek koneksi. [FastAPI](../backend/app/main.py) mempertahankan health dan ready serta menyediakan [registrasi simulasi lokal](REGISTRASI.md#implementasi-lokal) bersama Next.js. Uji transaksi PostgreSQL sudah lulus dari terminal pengguna. Health dan ready lewat Nginx sudah lulus pada browser; uji visual/interaksi build terbaru masih perlu diselesaikan. [Skema awal](../backend/sql/001_init.sql) sudah menyediakan mahasiswa, kehadiran dan indeks unik harian WITA.

Prioritas UAS-10A mengikuti [rencana deployment dan bukti laporan](../docs/RENCANA-DEPLOY.md). Publikasikan perubahan aman melalui branch yang ditinjau sebelum mengambil kode di VPS. Gunakan SHA rilis yang disepakati.

### Prioritas tanpa kamera lokal

Pembaruan 26 Desember 2026 WITA: pengujian database registrasi dan transaksi PostgreSQL (UAS-15A, UAS-07B) sebelumnya ditunda, kini lulus berdasarkan 46 tes backend tanpa skip dari terminal pengguna. Lihat [bukti hasil](STATUS.md#uji-postgresql-dan-status-sinkronisasi). Dahulukan UAS-06A, termasuk UI riwayat contoh UAS-07C, dengan unit test sisi frontend menggunakan data sintetis dan API mode memori. Hak akses dan penyimpanan riil tetap terblokir.

Komputer developer tidak memiliki kamera. Uji fisik oleh pengguna dijadwalkan setelah deployment privat yang diizinkan. Kamera berasal dari perangkat yang membuka situs HTTPS. Server tetap menjalankan aplikasi dan inferensi CPU.

1. **UAS-15A/B dan UAS-01.** Pertahankan alur sintetis yang sudah lulus HTTP. Uji PostgreSQL terisolasi lulus. Health dan ready melalui Nginx lulus; halaman utama dan login diperiksa pada desktop dan ponsel 390 px. Lanjutkan uji cookie/interaksi browser build terbaru serta verifikasi penyelarasan HEAD Git lokal.
2. **UAS-07A/B dan UAS-06A.** API pemindaian, validasi gambar sintetis, penolakan, catatan contoh terpisah, UI pemindaian dan riwayat sudah tersedia. Konflik serentak dan batas tanggal WITA telah diuji melalui PostgreSQL terisolasi. Berikutnya tinjau browser dan uji HTTP integrasi tanpa menulis database aplikasi. Gunakan stream buatan untuk pengujian izin, pembatalan dan penghentian track.
3. **UAS-13A/B dan UAS-15C.** Runtime dan reproduksi Keras CPU (UAS-13A) telah lulus dari terminal pengguna. Fokus berikutnya adalah bukti validasi metode peserta dari tim ML (UAS-13B). Baru setelah prasyarat terpenuhi, integrasikan verifikasi dan pengelolaan profil dengan persetujuan. Jangan gunakan classifier Kaggle untuk identitas mahasiswa.
4. **UAS-06 dan UAS-10A.** Pengguna menyetujui deployment pratinjau privat pada VPS Ubuntu 4 vCPU/8 GB melalui domain uas.mrizqullah.my.id. Dahulukan setup server, HTTPS, kontrol akses, pemeriksaan target, backup dan rollback. Jangan gunakan 80 foto pengguna yang sebelumnya tersedia; simpan lokal dan tunda validasi peserta sampai ada data metode yang disepakati. Uji halaman utama dari perangkat berkamera, tanpa unggahan atau absensi. Simulasi registrasi lokal tidak tersedia di server. Uji registrasi nyata memerlukan implementasi UAS-15C dan persetujuan peserta. Rilis penuh tetap mengikuti syarat UAS-08 dan izin pengguna.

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

Untuk VPS, gunakan Compose server di `127.0.0.1:8180`, volume dan rahasia terpisah, runtime CPU serta paket inferensi privat hanya-baca di luar image. Nonaktifkan simulasi. Pertahankan Cloudflare Full (strict), login tim, otorisasi backend, batas unggahan dan laju. Periksa HTTPS, health, ready dan pemindaian tanpa penulisan setelah rilis. Jika gagal, hentikan pemindaian, pulihkan versi aplikasi dan model sebelumnya yang kompatibel, lalu verifikasi ulang. Jangan menghapus volume.

## Penyesuaian hasil training Keras

**Keputusan 26 Desember 2026 WITA.** Gunakan hasil training teman di `machine-learning/DL/`. Tim ML bertanggung jawab atas dataset, training, pemilihan model, evaluasi dan ekspor artefak siap pakai. Programmer bertanggung jawab atas frontend, backend, database, integrasi inferensi dan DevOps. Tidak ada training ulang atau eksperimen pembanding baru dalam lingkup programmer. PyTorch dan hasil eksperimen terdahulu tetap tersedia sebagai referensi akademik tim ML.

**Model yang dipilih pengguna.** Pakai hanya konfigurasi final dari teman di DL (`FINAL_ENS_SEED_TTA`, tiga anggota FT60 dengan TTA: `IMP02_FT60.keras`, `IMP02_FT60_S124.keras`, `IMP02_FT60_S125.keras`). Jangan mengganti model, mengubah bobot, fine-tuning atau menjalankan training ulang dalam lingkup integrasi ini. [Audit DL](STATUS.md#audit-paket-dl) memverifikasi konsistensi artefak dan prediksi Kaggle tersimpan, bukan inferensi Keras baru. Pengenalan peserta belum tervalidasi. [Adapter inferensi lokal](../backend/app/dl_inference.py) sudah tersedia untuk mode uji tanpa pencatatan; verifikasi Keras asli menunggu runtime.

### Urutan kerja sampai demo

| Tahap | Penanggung jawab | Pekerjaan dan bukti |
|---|---|---|
| Sekarang | Programmer | UAS-15A/B menyiapkan registrasi dengan simulasi. UAS-15C menunggu metode tim ML sebelum aktivasi nyata. |
| Paralel | Programmer | UAS-07A: siapkan API, prediksi simulasi, penolakan masukan, transaksi absensi dan tes WITA. Simulasi tidak mencatat kehadiran riil. |
| Paralel | Programmer | UAS-06: lanjutkan UI kamera, pengiriman frame, status pemindaian dan riwayat aktual. UAS-01: pulihkan Docker untuk pengujian lokal. |
| Paralel | Programmer + tim ML | UAS-13A: uji muat dan inferensi model Keras asli pada CPU, sesuai konfigurasi pembuat. Tim ML meninjau kualitas evaluasi dan selisih prediksi jika ada. |
| Serah terima | Tim ML | UAS-04 dan UAS-13B: siapkan paket inferensi peserta dengan penolakan wajah asing dan aturan kestabilan tervalidasi. Tim ML memvalidasi metode pengenalan tambahan dengan tiga bobot asli yang sudah dipilih. Jika tidak memenuhi kriteria, laporkan kendala dan minta keputusan pengguna sebelum mengubah lingkup. |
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

**Serah terima UAS-13B dari tim ML.** Programmer menggunakan bobot yang sudah dilatih tanpa training ulang. Model DL saat ini memiliki 31 label Kaggle dan ambang 0,0 yang menerima semua foto. Tim ML perlu menyediakan metode pengenalan peserta dengan penolakan wajah asing. Usulan metode tanpa training adalah menggunakan bobot FINAL asli sebagai ekstraktor fitur; tim ML memvalidasi layer, agregasi ensemble, referensi peserta dan ambang penolakan. Untuk membantu validasi tim ML, [adapter eksperimen](../backend/app/dl_features.py) membaca keluaran Dense 512 sebelum dropout/classifier, menjaga tiga anggota dan dua view asli/cermin terpisah. Ini kandidat teknis; normalisasi, agregasi, deteksi/crop dan ambang belum divalidasi. Folder peserta lokal baru berisi 80 file pada satu folder; konfirmasi persetujuan dan lengkapi identitas peserta lain serta relawan asing validasi/uji yang berbeda sesuai protokol. Jangan memetakan label Kaggle ke peserta. Bila metode tersebut tidak memenuhi kriteria, hentikan aktivasi nyata dan minta keputusan pengguna; model pengganti dan fine-tuning tidak diizinkan dalam lingkup saat ini.

Paket serah terima minimal yang diminta

- Model terpilih, format asli, versi/run dan hash, beserta semua anggota apabila memakai ensemble.
- Versi runtime/dependensi, fungsi inferensi atau alur pemanggilan lengkap, deteksi/crop, ukuran masukan, warna, normalisasi dan urutan label atau referensi peserta.
- Aturan penolakan wajah asing, kecocokan identitas, skor dan kestabilan yang dikalibrasi pada validasi peserta. Sertakan masukan dan keluaran referensi secara privat.
- Ringkasan evaluasi peserta (accuracy, macro F1, FAR, FRR, jumlah sampel), keterbatasan dan uji muat ulang CPU. Simpan bobot, kode peserta dan referensi secara privat.

Programmer memeriksa kompatibilitas perangkat, pemetaan kode ke database, respons API dan kondisi gagal. Jangan memetakan kelas Kaggle ke mahasiswa yang tidak berkaitan.

Gunakan [checklist pekerjaan tim ML](SERAH-TERIMA.md#prioritas-1--untuk-tim-ml) untuk pembagian tugas dan bukti penerimaan UAS-13B. Tim ML dapat mulai memvalidasi metode peserta dengan bobot asli yang telah lolos reproduksi CPU. Programmer tetap melanjutkan review integrasi UI sintetis; database tidak perlu diuji ulang tanpa perubahan terkait.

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
3. **UAS-04.** Tinjau lima foto yang ditandai pada peserta pertama. Target per peserta adalah dua sesi latih masing-masing 20 foto, 20 validasi dan 20 uji. Jika empat peserta dan dua relawan berbeda bersedia, targetnya 160 latih, 80 validasi terdaftar, 80 uji terdaftar serta 20 foto asing per kelompok validasi dan uji. Catat jumlah aktual, cek duplikat lintas sesi dan pisahkan relawan dari peserta terdaftar. Pertahankan kasus uji yang sah meski detektor gagal.
4. **UAS-05.** Bandingkan ImageNet langsung ke peserta (A) dengan ImageNet ke Kaggle PyTorch UAS-05B lalu peserta (B). Gunakan label aktual, sesi, seed, augmentasi dan anggaran fine-tuning yang sama untuk A dan B. Catat kriteria seleksi sebelum eksperimen. Gunakan validasi untuk memilih checkpoint dan ambang tiap jalur. Bekukan konfigurasi sebelum evaluasi akhir.

### Usulan pengujian model peserta

- Gunakan crop, normalisasi dan urutan label yang sama dari training hingga API. Ambil embedding sebelum classifier, normalisasi L2 dan buat satu referensi per kode dari rata-rata embedding latih yang dinormalisasi kembali. Ukur kemiripan kosinus. Jika prediksi classifier dan referensi terdekat berbeda, tolak pencatatan.
- Sebelum membuka split uji, sepakati batas salah terima wajah asing. Pilih ambang tiap jalur pada validasi yang memenuhi batas tersebut dengan salah tolak peserta serendah mungkin. Kalibrasi juga jumlah frame konsisten dan batas waktu pemindaian. Jika tidak ada konfigurasi yang memenuhi kriteria, tunda pencatatan otomatis dan tinjau data latih serta validasi.
- Uji ulang pada perangkat CPU tujuan sebelum mengunci konfigurasi. Bandingkan keputusan di dekat ambang. Laporkan jumlah kesalahan dan penyebut FAR serta FRR per percobaan, termasuk jumlah identitas asing. Pisahkan salah identifikasi peserta dari kegagalan deteksi. Satu relawan per split membatasi kesimpulan tentang wajah asing.

## Kriteria selesai aplikasi dan laporan

- **Aplikasi lokal.** Periksa health dan ready lewat Nginx. Uji simulasi kamera desktop dan mobile, izin ditolak, coba lagi dan penghentian semua track. Backend memvalidasi gambar dan menentukan identitas serta waktu. Pertahankan [indeks unik harian](../backend/sql/001_init.sql) dan gunakan `INSERT ... ON CONFLICT DO NOTHING RETURNING`. Pada PostgreSQL terisolasi, dua permintaan bersamaan untuk mahasiswa yang sama harus menghasilkan satu baris. Percobaan setelah tengah malam WITA pada hari berikutnya harus bisa tercatat kembali.
- **Demo.** Tunjukkan Hadir, Sudah Absen dan Tidak Dikenali. Pastikan tidak ada baris baru untuk wajah kosong, ganda, asing, prediksi tidak stabil atau model gagal. Periksa bahwa frame absensi tidak tersimpan secara default.
- **Laporan.** Tim ML menyediakan hasil evaluasi model peserta pada split uji pribadi yang dikunci dan hasil pembanding sesuai rancangan akademik tim. Laporkan jumlah identitas dan foto, accuracy, macro F1, confusion matrix, FAR, FRR, kegagalan deteksi dan latensi pada perangkat yang disebutkan. Jelaskan penyebut tiap metrik dan keterbatasan jumlah relawan. Pisahkan grafik validasi Kaggle dari hasil akhir absensi. Programmer menyertakan bukti pengujian aplikasi dan langkah reproduksi dan periksa [batas publikasi](GITHUB.md). Deployment VPS opsional dan memerlukan persetujuan.

## Riwayat keputusan

Tambahkan baris saat kesepakatan berubah. Revisi juga bagian rencana aktif di atas. Untuk usulan yang masih dibahas, tulis opsi dan pertanyaan terbuka terpisah dari keputusan.

| Tanggal WITA | Keputusan | Alasan | Tugas terkait |
|---|---|---|---|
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
