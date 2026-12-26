# Status proyek

Diperbarui pada 26 Desember 2026 (WITA).

## Prioritas saat ini

### Review rilis pratinjau VPS

**26 Desember 2026 WITA | Codex (programmer) | UAS-11 dan UAS-10A.** Perubahan kerja dibandingkan per blob dengan main GitHub pada 4586102. Terdapat 24 file aman yang berbeda atau baru; tidak ada file basis yang hilang. Konfigurasi agen dan editor lokal dikecualikan. Pemeriksaan pola kredensial, alamat origin, data pribadi dan daftar file dilakukan. Tes backend 50 (33 lulus, 17 PostgreSQL dilewati; bukti 46 tes PostgreSQL terisolasi sebelumnya tetap berlaku), frontend 15 lulus, typecheck, build standalone mode server, Compose config -q dan git diff --check lulus. Git lokal menolak pembuatan ref. Objek commit kode dibuat melalui koneksi GitHub pada branch chore/prepare-vps-release: 379ae980 (verifikasi fitur asli), d507e8fd (pembatasan simulasi). Perubahan dokumentasi menyertai rilis. Ref branch berhasil diperbarui tanpa force push. Perbandingan pada b2692994 mengonfirmasi 3 commit di depan main, 24 file tanpa tambahan/penghapusan, dan SHA blob 24/24 cocok dengan kerja lokal. [PR #2](https://github.com/qulDev/UAS-Absensi-Wajah-MobileNetV2/pull/2) terbuka untuk review sebelum merge dan deploy. Catatan verifikasi ini diterbitkan sebagai commit dokumentasi lanjutan. Tidak ada model, foto, database, rahasia atau konfigurasi agen yang dikirim; tidak ada merge ke main atau deploy. Checkout lokal dipertahankan.

### Rencana deployment melalui GitHub

**26 Desember 2026 WITA | Codex (programmer) | UAS-10, UAS-10A, UAS-11.** [Rencana dan lembar laporan](../docs/RENCANA-DEPLOY.md) memuat persiapan Git, instalasi Ubuntu, clone SHA yang disepakati, Compose, Nginx, Cloudflare, sepuluh pengujian dan rollback. Konfigurasi Compose server lokal lulus dengan nilai dummy. Main lokal tertinggal tujuh commit dari referensi origin/main. Pembuatan branch dokumentasi ditolak karena Git tidak dapat membuat ref. Tidak ada push, akses server atau perubahan DNS pada tahap perencanaan. Berikutnya selaraskan perubahan aman di worktree baru, uji, push branch untuk review, lalu verifikasi SHA dan akses VPS.

### Persiapan pratinjau privat VPS Ubuntu

**26 Desember 2026 WITA | Pengguna (izin dan akses VPS), Codex (programmer) | UAS-10A, UAS-06, UAS-04, UAS-13B.** Pengguna mengonfirmasi 80 foto lokal miliknya dan meminta tidak digunakan. Foto tidak dibuka, dihapus, dikirim atau dievaluasi. Prioritas beralih ke pratinjau privat VPS Ubuntu 4 vCPU/8 GB, hostname `uas.mrizqullah.my.id` melalui Cloudflare. Pengguna memberikan target dan akun SSH. Probe SSH BatchMode dengan verifikasi host ketat gagal `Permission denied` saat koneksi TCP port 22 dari terminal agen. Tidak dapat memeriksa sistem atau melakukan perubahan server, DNS maupun firewall. UAS-10A terblokir sampai preflight SSH dari terminal pengguna.

Arsip pratinjau lokal `.venv/deploy/uas-preview-20261226-195300.tar.gz` dibuat dari 36 file kode/konfigurasi kerja yang telah diperiksa, termasuk file baru yang belum terlacak. SHA-256 `c9c0de36d599f2a1ca55d683d76ddb66b06e41431e3de77adf5cd3844b59ebd3`. Daftar dan isi arsip dibandingkan byte per byte dengan sumber, tidak mencakup dataset, foto, bobot, adapter eksperimen, env, kredensial, build atau database. Arsip diabaikan Git; belum ditransfer. Compose server config -q, frontend typecheck dan build standalone dengan APP_ENV=server lulus. Pemeriksaan import FastAPI dengan APP_ENV=server dan REGISTRATION_DEMO=memory memastikan hanya /api/health dan /api/ready terdaftar. Docker Engine lokal tidak dapat diakses agen sehingga belum ada build/test container. Checkout main masih di belakang origin/main, tidak ada commit/push baru. Panduan deployment diperbaiki untuk menyertakan file sumber baru yang aman saat memakai arsip kerja. Langkah berikutnya: preflight SSH, verifikasi host/OS/kapasitas/port/proyek/volume/rahasia lama, transfer arsip dengan pemeriksaan hash, pasang stack internal lalu login, TLS Full (strict), pembatasan request dan tes akses sebelum membagikan domain. Rilis ini hanya pratinjau kamera dan health/ready; integrasi biometrik tetap ditunda.

### Persiapan validasi fitur peserta

**26 Desember 2026 WITA | Codex (dukungan teknis), tim ML (PIC validasi belum dikonfirmasi) | UAS-13B, UAS-04.** Pengguna meminta melanjutkan tahap peserta dengan tiga bobot asli. [Adapter eksperimen](../backend/app/dl_features.py) memeriksa SHA-256 anggota FINAL dan runtime asli, menggunakan layer Dense 512 sebelum dropout/classifier. Keluaran N x 3 x 2 x 512 memisahkan ketiga anggota dan view asli/cermin; agregasi, referensi, crop dan ambang masih belum tervalidasi. Tidak ada perubahan bobot, training, endpoint, frontend, kamera atau database. Pengujian CPU pada satu foto train Kaggle memuat tiga model dalam 23,11 detik, menghasilkan tensor (1, 3, 2, 512) seluruhnya finite, median ekstraksi 1.035,60 ms dan p95 1.259,46 ms dari lima pengulangan setelah warmup; bukan latensi pemindaian lengkap atau kapasitas VPS. Tidak menyimpan embedding atau foto. 12 tes fitur/adapter lulus, keseluruhan backend 50 tes (33 lulus, 17 PostgreSQL dilewati). Pemeriksaan Git diff lulus; branch tugas tidak dapat dibuat karena Git menolak pembuatan ref, checkout masih main tertinggal tujuh commit. Tidak ada commit, push atau deploy.

Audit struktur dataset pribadi tanpa membuka isi foto menemukan 80 file pada satu folder peserta (20 per sesi latih1, latih2, validasi, uji), tanpa folder relawan asing. Konfirmasi persetujuan penggunaan foto dan ketersediaan paket peserta/relawan dari pengguna masih diperlukan. UAS-13B terblokir untuk evaluasi nyata; tim ML perlu melengkapi data peserta serta relawan yang berbeda pada validasi/uji, memvalidasi metode dan ambang, lalu menyerahkan hasil agregat. UAS-15C dan UAS-07 belum diaktifkan. Rencana, arsitektur, tugas dan serah terima diperbarui lokal.

### Reproduksi Keras asli lulus

**26 Desember 2026 WITA | Pengguna (uji CPU), Codex (programmer, verifikasi bukti) | UAS-13A, UAS-13B.** Pengguna menjalankan `setup-local.ps1 -VerifyKeras`. Instalasi TensorFlow 2.22.0, Keras 3.15.1, NumPy 2.5.5 dan Pillow 12.3.0 sukses. Agen memeriksa ulang versi paket dan `pip check` dalam environment lokal; tidak ada konflik dependensi. Hasil inferensi berikut berasal dari keluaran terminal pengguna, bukan pengulangan oleh agen.

| Model | Accuracy validasi | Macro F1 validasi |
|---|---:|---:|
| IMP02_FT60 | 0,9100 | 0,9068 |
| IMP02_FT60_S124 | 0,9126 | 0,9078 |
| IMP02_FT60_S125 | 0,9254 | 0,9209 |
| FINAL_ENS_SEED_TTA | 0,9383 | 0,9362 |

Uji terkunci Kaggle mencatat 347/387 benar (89,66%), macro F1 0,8902, 387/387 prediksi cocok dengan referensi, selisih confidence maksimum 0,00000277 (batas 0,0001). Audit SHA-256 dan struktur tiga arsip serta 2.562 entri lulus. Peringatan oneDNN dan informasi CPU tidak menggagalkan uji. UAS-13A selesai. Tidak ada training ulang, pengambilan data peserta, perubahan bobot atau database. UAS-13B siap untuk tim ML; perlu validasi referensi peserta dan penolakan wajah asing menggunakan bobot asli, terpisah dari uji Kaggle. UAS-15C dan UAS-07 tetap terblokir sampai paket peserta lolos penerimaan. Berikutnya tim ML menyiapkan bukti tersebut, programmer melanjutkan review UI sintetis dan jalur integrasi sesuai kontrak tervalidasi. Dokumentasi lokal diselaraskan; checkout masih main tertinggal tujuh commit, tanpa commit, push atau deploy baru.

### Dependensi TensorFlow dan pemeriksaan bobot

**26 Desember 2026 WITA | Codex (programmer) | UAS-13A.** Notebook FINAL mencatat TensorFlow 2.22.0 dan metadata ketiga arsip menyatakan Keras 3.15.1. [Manifest](../backend/requirements-keras.txt) kini menyebut NumPy secara langsung. [Setup](../setup-local.ps1) memisahkan verifikasi Keras dari setup aplikasi dan menjadikan instalasi PyTorch opsional. [Adapter](../backend/app/dl_inference.py) memeriksa nama, urutan dan SHA-256 berdasarkan tiga arsip FINAL lokal sebelum memuat model. Sidik jari belum dikonfirmasi independen oleh tim ML.

Audit asli lulus untuk tiga arsip dan 2.562 entri. Dependensi langsung frontend cocok dengan package.json, paket API dan tes sesuai manifest, pip check lulus di .venv. Dari 47 tes backend, 30 lulus dan 17 PostgreSQL dilewati. Ada peringatan deprecasi httpx. Environment terpisah Python 3.12.10 win-amd64 belum memiliki runtime. PyPI menyediakan distribusi yang sesuai, tetapi pip di terminal agen gagal melakukan resolusi DNS dan tidak ditemukan wheel lokal untuk kedua paket. Mode -VerifyKeras berhenti saat instalasi. Belum ada inferensi, training, perubahan database atau aktivasi absensi. Jalankan [verifikasi CPU](../README.md#verifikasi-model-dl-keras) dari terminal dengan akses PyPI lalu periksa validasi dan kecocokan 387 prediksi. Pembuatan branch gagal karena Git tidak dapat membuat ref. Perubahan tetap lokal tanpa commit atau push.

### Penegasan penggunaan model asli

**26 Desember 2026 WITA | Pengguna (keputusan), Codex (programmer) | UAS-13A, UAS-13B, UAS-15C, UAS-07.** Pengguna menetapkan hanya model hasil training teman yang digunakan. Konfigurasi DL R1 FINAL lokal diperiksa kembali: 31 kelas Kaggle dan tiga anggota `IMP02_FT60.keras`, `IMP02_FT60_S124.keras`, `IMP02_FT60_S125.keras`. Tetap gunakan bobot asli dan preprocessing FINAL; jangan memilih model lain atau melakukan fine-tuning/training ulang. TensorFlow dan Keras belum terpasang pada environment terpisah. Tidak ada inferensi baru, perubahan bobot, database atau pengujian peserta. UAS-13A tetap terblokir; UAS-13B perlu validasi metode peserta dengan bobot asli (ekstraksi fitur dan referensi adalah usulan, bukan kemampuan yang sudah teruji). Lanjutkan verifikasi runtime CPU dan kalibrasi penolakan; jangan aktifkan absensi nyata sebelum kriteria terpenuhi. Jika model asli tidak memenuhi kriteria, minta keputusan pengguna. Rencana, arsitektur, tugas, checklist, dan aturan proyek diperbarui lokal; tidak ada commit/push baru.

### Uji integrasi HTTP dan koneksi Nginx

**26 Desember 2026 WITA | Codex (programmer) | UAS-01, UAS-15B, UAS-06A, UAS-07C, UAS-13A.** Pengguna meminta melanjutkan pekerjaan tersisa tanpa mengulang database yang sudah lulus. [Halaman utama](../frontend/src/app/page.tsx) kini menampilkan akses ke simulasi bila mode demo diaktifkan secara eksplisit. [Komponen kamera](../frontend/src/app/camera-station.tsx) mempertahankan alur pratinjau. [Gerbang demo](../frontend/src/app/demo-mode.ts) juga menonaktifkan semua rute UI simulasi pada mode server; Compose server menetapkan APP_ENV server untuk frontend. Launcher memori mengaktifkan gerbang lokal.

- [Tes HTTP integrasi](../test-demo-local.py) lulus pada Next.js build produksi dan FastAPI memori di loopback acak: render semua halaman, login, undangan, persetujuan, sampel buram tidak menambah progres, 20 sampel normal, verifikasi, persetujuan admin, riwayat kosong, wajah asing/kosong/ganda, model gagal, tiga hasil stabil, Hadir, Sudah Absen, satu baris contoh, penghentian sesi, logout dan penolakan akses. Mode server diuji dengan flag demo sengaja aktif: tautan tidak muncul, semua halaman simulasi dan API demo mengembalikan 404. Klien tes meneruskan cookie Secure secara eksplisit hanya di loopback; bukan bukti perilaku cookie browser. Tidak ada akses kamera atau database aplikasi.
- Frontend: 15 unit test lulus, typecheck lulus, build produksi integrasi dan build normal setelah tes lulus. Konfigurasi Compose lokal/server lulus (nilai dummy sementara untuk server), pemeriksaan sintaks Python dan diff lulus. Tes backend PostgreSQL tidak diulang karena bukti pengguna 46/46 sudah tersedia.
- Browser Chrome pada stack Docker pengguna di `localhost:8080`: /api/health menampilkan status ok; tombol Periksa koneksi menampilkan API dan database terhubung (ready). Halaman utama dan login pada desktop serta viewport 390 x 844 diperiksa tanpa membuka kamera atau login/mengubah data. Stack ini masih menjalankan build sebelum perubahan navigasi. Browser tidak dapat membuka server pratinjau build baru pada port 3018 (timeout), sehingga visual CTA baru dan interaksi browser seluruh alur belum terbukti. Server sementara dihentikan.
- Audit ulang Keras DL R1 lulus tanpa memuat bobot: 3 arsip, 31 kelas dan split 1.518/389/268/387. Referensi tersimpan tetap 347/387 benar, macro F1 0,8902; bukan hasil inferensi baru. TensorFlow/Keras belum tersedia pada environment terpisah; paket model peserta masih diperlukan.
- Kendala: agen tidak dapat membuat branch tugas karena .git hanya bisa dibaca; checkout masih tertinggal tujuh commit. Docker pipe agen ditolak, tetapi aplikasi pengguna dapat diakses dan endpoint terverifikasi melalui browser. Tidak ada commit, push, perubahan database, training atau deploy. Berikutnya: rebuild frontend lokal saja dan restart Nginx bila perlu, tinjau CTA baru serta interaksi browser pada data sintetis; sinkronkan Git dengan mempertahankan perubahan. UAS-13A/B tetap menunggu runtime dan paket peserta tervalidasi. Jangan aktifkan absensi riil sebelum penerimaan tersebut.

### Uji PostgreSQL dan status sinkronisasi

**26 Desember 2026 WITA | Pengguna (pengujian lokal), Codex (pencatatan) | UAS-01, UAS-11, UAS-15A, UAS-07A/B/C.** Pengguna menjalankan `test-postgres.ps1` dari PowerShell dan melaporkan 46 tes backend lulus dalam 10,871 detik, tanpa skip atau kegagalan. Skrip menggunakan PostgreSQL 17 terisolasi, DSN sementara dan data sintetis; tidak menggunakan volume aplikasi. Peringatan deprecasi Starlette/httpx tidak menggagalkan tes. Bukti berasal dari hasil terminal yang diberikan pengguna, bukan pengulangan oleh agen. UAS-15A dan UAS-07B selesai untuk lingkup simulasi. UAS-07C tetap menunggu otorisasi produksi; verifikasi Keras asli dan model peserta juga belum selesai.

Pengguna menyatakan sinkronisasi sudah dilakukan. Pemeriksaan Git di workspace menemukan referensi `origin/main` pada merge PR #1 (`4586102`), sementara `main` lokal masih `c7d0754` dan tertinggal tujuh commit. Seluruh 45 file perubahan publikasi cocok dengan isi `origin/main` setelah normalisasi akhir baris sebelum pembaruan catatan ini. Tidak ada staging baru, commit atau push oleh agen pada sesi ini. UAS-11 selesai; sinkronisasi HEAD checkout lokal belum terverifikasi. Jangan melakukan reset hard atau membuang perubahan. Berikutnya: pastikan checkout lokal sejajar dengan remote, jalankan pemeriksaan health/ready lewat Nginx dan uji UI sintetis desktop/mobile; lanjutkan UAS-13A/B untuk model peserta. Tidak ada perubahan database produksi atau deploy.

### Publikasi branch untuk review tim

**26 Desember 2026 WITA | Codex | UAS-11.** Pengguna menyetujui publikasi langsung melalui koneksi GitHub setelah akses terminal lokal tertolak. Repository `qulDev/UAS-Absensi-Wajah-MobileNetV2` terverifikasi publik; `main` identik dengan basis lokal `c7d0754`. [Branch feat/registration-attendance](https://github.com/qulDev/UAS-Absensi-Wajah-MobileNetV2/tree/feat/registration-attendance) berhasil dibuat dan diverifikasi memiliki empat commit kode, 34 file berubah, tanpa perubahan `main`:

- `ef887e4` — pengecualian artefak dan data privat.
- `530385c` — API registrasi serta absensi sintetis lokal, skema dan tes.
- `3827f58` — UI simulasi registrasi, pemindaian dan riwayat.
- `475fb08` — adapter verifikasi Keras DL R1 dan tes sintetis.

Perubahan dokumentasi menyertai branch tersebut dalam commit `4f45a38`. Pembaruan referensi branch berhasil tanpa force push; perbandingan dengan `main` memverifikasi lima commit tersebut, 45 file (tidak ada file kurang atau tambahan), nol commit tertinggal, dan `main` tidak berubah. Catatan verifikasi ini menyusul dalam commit dokumentasi terpisah. Pemindaian teks dan pemeriksaan daftar file membatasi publikasi pada kode, konfigurasi contoh, SQL, tes sintetis dan dokumentasi agregat. Dataset, model, data biometrik, konfigurasi agen lokal dan kredensial tidak disertakan. Bukti tes mengacu pada pemeriksaan di bawah: 43 lulus dan 17 tes PostgreSQL dilewati; runtime Keras asli belum terverifikasi. Status Ditinjau, bukan rilis aplikasi atau integrasi model nyata. Checkout lokal tetap utuh pada `main` karena izin tulis `.git` belum tersedia. Tidak ada merge atau deploy. Berikutnya: review tim, sinkronisasi checkout setelah akses Git lokal pulih dan uji PostgreSQL terisolasi ketika Docker dapat diakses.

### Verifikasi sebelum publikasi perubahan lokal

**26 Desember 2026 WITA | Codex | UAS-11, UAS-01, UAS-15A, UAS-07B.** Pengguna mengizinkan commit dan push melalui terminal serta menyatakan Docker sudah menyala. Checkout berada di `main`, dengan referensi lokal `origin/main` pada `c7d0754`. Perubahan registrasi, absensi sintetis, UI, adapter Keras dan dokumentasi masih berada di direktori kerja; tidak ada staging, commit, push, merge atau deploy baru.

- Backend: 46 tes, 29 lulus dan 17 PostgreSQL dilewati. Frontend: 14 tes lulus, typecheck dan build produksi lulus. Validasi Compose lokal dan konfigurasi server dengan nilai dummy sementara lulus. `git diff --check` lulus sebelum pembaruan catatan ini. Tidak ada kamera atau data riil yang digunakan.
- Pemeriksaan publikasi: pola ignore melindungi `.env`, dataset, paket DL, bobot dan notebook privat. Pemindaian awal file perubahan tidak menemukan pola kredensial nyata; kandidat yang terdeteksi adalah kode pembangkit password acak. Konfigurasi lokal `.codex/`, `.gemini/`, `.vscode/`, indeks `.codegraph/` dan `GEMINI.md` tidak diusulkan untuk staging dalam publikasi fitur ini. Review isi diff ter-stage tetap wajib sebelum commit.
- Kendala: `git fetch` tidak dapat menulis `.git/FETCH_HEAD`, pembuatan branch `feat/registration-attendance` ditolak, dan `git ls-remote` gagal meresolusi `github.com`. Visibilitas repo belum dapat diperiksa. Docker Engine menolak akses melalui named pipe; uji PostgreSQL terisolasi dan pemeriksaan endpoint Nginx masih tertunda.
- Berikutnya: pulihkan izin tulis `.git`, akses jaringan GitHub dan akses Docker Engine dari terminal yang menjalankan tugas. Verifikasi remote terbaru, jalankan tes PostgreSQL terisolasi, stage hanya file proyek yang telah ditinjau, buat commit tematik di branch terpisah dan push untuk review tim. Jangan commit langsung ke `main` atau menyertakan data sensitif.

### Verifikasi struktural Keras dan serah terima tim ML

**26 Desember 2026 WITA | Codex (programmer) | UAS-13A, UAS-13B, UAS-08.** Pengguna meminta lanjutkan pekerjaan tanpa database dan siapkan daftar pekerjaan untuk teman. [Adapter DL](../backend/app/dl_inference.py) kini memiliki mode audit-only, pemeriksaan versi/kontrak arsip, manifest tanpa grup lintas split, lock konfigurasi uji, referensi dan confusion matrix. Jalur reproduksi memeriksa validasi model tunggal tanpa TTA dan ensemble dengan TTA sebelum uji terkunci; jalur ini belum dapat dijalankan pada TensorFlow. [Checklist serah terima](SERAH-TERIMA.md) memisahkan pekerjaan tim ML dan programmer. UAS-13B siap dimulai oleh tim ML, penerimaan model belum terpenuhi. PIC individu belum dikonfirmasi.

- Audit struktural lokal lulus: tiga arsip Keras lolos CRC, metadata 3.15.1, masukan 224 x 224 x 3 dan keluaran 31 kelas. Manifest 2.562 file unik (1.518 train, 389 val, 268 cal, 387 test), tanpa grup lintas split dan seluruh path tersedia. Urutan model sesuai lock, prediksi tersimpan dan confusion matrix konsisten. Referensi yang tersimpan adalah 347/387 benar, macro F1 0,8902. Ini bukan hasil inferensi Keras ulang atau evaluasi peserta.
- Delapan tes adapter sintetis lulus, termasuk empat tes baru untuk pemeriksaan arsip, manifest/matriks, F1 dan inferensi tunggal. Regresi backend: 46 tes, 29 lulus, 17 PostgreSQL dilewati. `git diff --check` lulus. Tidak ada dependensi produksi, training, perubahan bobot, pemuatan data pribadi dari kamera atau perubahan database.
- Environment `.venv/keras-dl` dibuat di lokasi yang diabaikan Git. Instalasi pin `tensorflow==2.22.0` dan `keras==3.15.1` tidak berhasil: pip tidak menemukan distribusi TensorFlow melalui indeks yang diuji. Mode reproduksi berhenti setelah audit dengan pesan runtime belum tersedia. Git menolak pembuatan branch test/verifikasi-runtime-keras. Belum ada commit, push atau deploy.
- Berikutnya minta paket CPU dan kandidat peserta melalui UAS-13A/B. Programmer lanjutkan review UI dan uji database terisolasi ketika akses tersedia. Integrasi model ke registrasi nyata dan absensi tetap menunggu seluruh prasyarat. Uji fisik setelah izin deploy privat.

### UI pemindaian dan riwayat tanpa Docker

**26 Desember 2026 WITA | Codex (programmer) | UAS-06A, UAS-07C, UAS-15A, UAS-07B.** Pengguna memilih menunda database dan melanjutkan pekerjaan yang dapat diuji tanpa kamera. [Pemindaian](../frontend/src/app/(demo)/attendance/page.tsx), [klien API](../frontend/src/app/(demo)/attendance/client.ts), [riwayat](../frontend/src/app/(demo)/history/page.tsx) dan navigasi admin tersedia. Sesi memakai bingkai sintetis dari server, UUID setiap pengiriman, satu operasi aktif dan pembatalan/abaikan respons terlambat saat pindai dihentikan, tab disembunyikan atau halaman ditutup. Riwayat hanya menampilkan tanggal WITA dan baris contoh dari API. Kamera dan absensi riil tidak digunakan.

- [Unit test frontend](../frontend/tests/attendance.test.ts) awal dibuat terlebih dahulu dan gagal karena modul target belum ada. Setelah implementasi, 14/14 lulus (kontrak API, pembatalan, hasil terlambat, dua aksi bersamaan, kesalahan, tanggal WITA). bun run typecheck dan bun run build lulus. Tidak ada dependensi baru atau perubahan lockfile.
- Uji HTTP lokal memberi 200 pada HTML halaman /attendance dan /history. Klien TypeScript yang sama dengan UI diuji melalui proxy Next.js dengan FastAPI mode memori: login, registrasi, persetujuan, penolakan, tiga hasil stabil, hadir, sudah_absen, riwayat satu baris, penghentian sesi lulus. Klien uji meneruskan cookie contoh hanya di loopback. Tidak ada foto, data riil atau database pengguna.
- Regresi backend 25 tes lulus, 17 PostgreSQL dilewati. Pemeriksaan browser lokal masih timeout; tampilan dan interaksi desktop/ponsel serta uji kamera fisik belum diverifikasi. Koneksi Docker dan tes database tetap ditunda atas keputusan pengguna. Git menolak pembuatan branch feat/ui-absensi-sintetis. Tidak ada commit atau deploy.
- Berikutnya review UI pada browser ketika koneksi tersedia, lalu UAS-13A/B untuk paket model dan UAS-15C setelah prasyarat. Database terisolasi UAS-15A/07B tetap tertunda; integrasi UAS-07 belum boleh mengaktifkan absensi riil.

### Pemeriksaan ulang akses Docker

**26 Desember 2026 WITA | Codex (programmer) | UAS-01, UAS-15A, UAS-07B.** Jendela Docker Desktop terdeteksi terbuka. Docker context tetap desktop-linux. Pemeriksaan info, daftar container dan test-postgres.ps1 kembali ditolak saat mengakses pipe Engine. Validasi konfigurasi Compose lokal lulus. Belum ada DSN uji, container uji atau migrasi yang dijalankan. Status tugas tetap terblokir pada akses Docker dari sesi kerja. Lanjutkan tes terisolasi saat akses tersedia; jangan gunakan volume aplikasi.

### API absensi sintetis dan transaksi WITA

**26 Desember 2026 WITA | Codex (programmer) | UAS-07A, UAS-07B, UAS-07C, UAS-15A, UAS-06A, UAS-01.** [Kontrak](PLAN.md#kontrak-api-simulasi-yang-tersedia), [router](../backend/app/attendance_demo.py), [fungsi SQL](../backend/app/attendance_store.py) dan [migrasi 003](../backend/sql/003_attendance_demo.sql) tersedia. Operator menguji dengan bingkai sintetis 64 x 64 dan sesi terikat login. Hanya mahasiswa contoh yang disetujui dapat tercatat setelah tiga hasil cocok. Riwayat WITA memakai tabel demo_attendance atau memori; tabel attendance riil tidak dipakai dari endpoint. Router dinonaktifkan pada server. UAS-06A siap menghubungkan UI.

- Lulus 25 dari 42 tes backend. 17 tes khusus PostgreSQL dilewati karena DSN uji belum tersedia. Tes memori mencakup format dan ukuran gambar, penolakan, pemetaan hilang/dicabut, stabilitas, satu bingkai aktif, ID bingkai ulang, sesi terpisah, model/database gagal, konflik dua sesi dan batas tengah malam WITA. Tes SQL terisolasi tersedia untuk registrasi, konflik serentak, dua mahasiswa, hari berikutnya dan rollback.
- Uji HTTP via peluncur FastAPI dan proxy Next.js lulus dari login, registrasi, persetujuan, penolakan bingkai, hadir contoh, sudah_absen sampai riwayat satu baris. Klien tes HTTP mengizinkan cookie Secure hanya untuk loopback dan memeriksa atribut cookie. Proses tes dihentikan.
- Validasi Compose lokal dan server lulus (konfigurasi contoh server memakai nilai nonpersisten untuk pemeriksaan). Pemeriksaan mode server mengembalikan 404 untuk scan/riwayat simulasi sementara health tetap 200. Nginx lokal membatasi body 2 MiB. Readiness lokal PostgreSQL memeriksa tabel demo tambahan.
- Pengguna telah menyalakan Docker Desktop. Pemeriksaan ulang docker info, docker ps dan [peluncur tes PostgreSQL](../test-postgres.ps1) masih gagal dengan permission denied pada pipe dockerDesktopLinuxEngine. Skrip berhenti sebelum membuat container; belum ada migrasi pada volume pengguna. Git menolak pembuatan branch feat/absensi-simulasi. Tidak ada commit, push atau deploy.
- Berikutnya pulihkan akses Docker untuk menjalankan test-postgres.ps1, periksa hasil SQL, lalu hubungkan UI UAS-06A dan tinjau desktop/mobile. Keras dan model peserta tetap menunggu UAS-13A/B.

### Uji registrasi tanpa kamera

**26 Desember 2026 WITA | Codex (programmer) | UAS-15A, UAS-15B, UAS-01, UAS-06, UAS-10A.** [Peluncur](../demo-registration.py) dijalankan dengan sandi sementara tanpa interaksi pengguna. FastAPI dan proxy Next.js mengembalikan 200 untuk health. Login, students dan register mengembalikan HTML 200 tanpa elemen video. Uji HTTP dua sesi lewat proxy dalam mode memori lulus dari login, pembuatan mahasiswa dan undangan hingga persetujuan admin dan pencabutan. Token bekas ditolak, tiga kondisi sampel ditolak tanpa progres, satu pengiriman ulang tidak menggandakan hitungan, 20 sampel diterima dan verifikasi gagal dapat diulang. Proses pengujian dihentikan.

Klien HTTP pertama tidak meneruskan cookie Secure pada HTTP sehingga mendapat 401. Uji ulang memakai klien uji dengan pengecualian cookie khusus loopback dan pemeriksaan atribut Secure, HttpOnly dan SameSite Strict. Konfigurasi aplikasi tidak diubah. Browser masih timeout. Interaksi UI dan cookie browser belum terverifikasi. Validasi Compose dan 14 tes backend lulus. Tujuh tes PostgreSQL dilewati, akses Docker Engine ditolak. Git menolak pembuatan branch dokumentasi. Tidak ada commit atau deploy.

Berikutnya ikuti [prioritas tanpa kamera lokal](PLAN.md#prioritas-tanpa-kamera-lokal). Uji perangkat fisik ditunda sampai deployment privat diizinkan. Simulasi registrasi tetap lokal.

### Registrasi lokal dengan data sintetis

**26 Desember 2026 WITA | Codex (programmer) | UAS-15A, UAS-15B.** [Panduan demo](../README.md#simulasi-registrasi-lokal), [kontrak](REGISTRASI.md#implementasi-lokal), [API](../backend/app/registration.py), [migrasi](../backend/sql/002_registration_demo.sql) dan [tes](../backend/tests/test_registration.py) tersedia. Admin membuat identitas sintetis dan undangan. Mahasiswa memberi persetujuan, mencoba 20 sampel dan verifikasi simulasi. Admin meninjau dan dapat mencabut hasil. Tidak ada kamera, inferensi, profil aktif atau penulisan absensi dalam alur ini. UAS-15C masih menunggu penerimaan model.

- Lulus 14 tes backend termasuk tujuh tes registrasi memori. Cakupan meliputi akses, sesi lintas mahasiswa, pemakaian serentak, kedaluwarsa, pembatalan, pengiriman ulang, kegagalan, tinjauan dan pencabutan. Router nonaktif pada APP_ENV server dan kesalahan validasi disamarkan. TestClient memberi peringatan deprekasi httpx.
- Typecheck, build Next.js, render awal tiga halaman dengan React dan validasi konfigurasi Compose lulus. Peluncur sementara berhasil memulai FastAPI dan Next.js dalam uji lokal.
- Tujuh tes PostgreSQL dilewati karena belum ada DSN uji dan Docker Engine tidak terjangkau. Belum ada migrasi pada volume pengguna. Akses localhost dari browser mengalami timeout sehingga uji interaksi desktop dan ponsel belum terverifikasi.
- Berikutnya jalankan tes PostgreSQL terisolasi, tinjau UI pada kedua ukuran dan periksa cookie lewat proxy lokal. Git menolak pembuatan branch feat/registrasi-wajah-lokal. Pekerjaan ada di file lokal tanpa commit, push atau deploy.

### Rancangan registrasi wajah

**26 Desember 2026 WITA | Codex | UAS-15, UAS-15A, UAS-15B, UAS-15C, UAS-13B, UAS-07.** [Rancangan](REGISTRASI.md) dan [prototipe mandiri](../docs/registrasi-wajah.html) tersedia. Uji logika Node dengan simulasi DOM lulus untuk undangan kedaluwarsa, persetujuan, 20 sampel, penolakan, verifikasi, tinjauan admin, pembatalan dan pencabutan. Chrome headless berhenti sebelum merender pada kedua ukuran sehingga tampilan belum diverifikasi. Git menolak penulisan index.lock saat membuat branch docs/rancangan-registrasi-wajah. Perubahan lokal tanpa commit.

Berikutnya bangun UAS-15A dan UAS-15B dengan data sintetis. UAS-15C menunggu validasi model dan persetujuan peserta. Belum ada perubahan endpoint, tabel, bobot atau deployment.

### Rencana aplikasi sampai rilis

**26 Desember 2026 WITA | Codex | UAS-14, UAS-01, UAS-06A, UAS-07A, UAS-07B, UAS-07C, UAS-07, UAS-08, UAS-10A.** [Rencana aplikasi](PLAN.md#rencana-aplikasi-sampai-rilis) disusun berdasarkan endpoint health dan ready, pratinjau kamera, SQL awal, Compose dan panduan VPS. Kontrak HTTP dan hak operator masih usulan. Tahap pertama mencakup kontrak scan, simulasi tanpa absensi, pengujian SQL terisolasi dan pemulihan Docker. Integrasi nyata menunggu verifikasi CPU dan paket peserta dari tim ML.

Tujuh tes backend dan validasi konfigurasi Compose lokal lulus. Docker Engine belum dapat dihubungi sehingga uji Nginx dan transaksi Compose belum dijalankan. Branch `docs/rencana-aplikasi-absensi` gagal dibuat karena akses tulis `.git/index.lock` ditolak. Revisi ini hanya mengubah dokumentasi. Tidak ada commit atau deploy.

### Integrasi model DL FINAL

**26 Desember 2026 WITA | Codex (programmer) | UAS-13A, UAS-13B, UAS-07.** Pengguna mengonfirmasi pemakaian model asli teman dari DL. Dibuat `backend/app/dl_inference.py` untuk evaluasi CPU konfigurasi FINAL dengan tiga anggota serta TTA, `backend/requirements-keras.txt` untuk runtime terpisah, dan empat tes unit. Tidak ada perubahan bobot, dataset, endpoint, manifest API utama, image atau server.

- Konfigurasi aktual terbaca dengan 31 label dan tiga checkpoint yang tersedia. Tujuh tes backend lulus, termasuk normalisasi RGB NHWC, agregasi TTA, keluaran tidak sah dan konfigurasi anggota. Tes baru memakai model simulasi, bukan bobot asli.
- TensorFlow dan Keras belum terpasang. Indeks PyPI yang diuji tidak mengembalikan distribusi TensorFlow untuk lingkungan saat ini. CLI berhenti dengan pesan runtime belum tersedia. Inferensi Keras asli belum lulus verifikasi.
- Git tidak mengizinkan pembuatan branch `feat/inferensi-keras-dl` karena `.git/index.lock` hanya dapat dibaca. Perubahan lokal tanpa commit. Pola `*.keras` ditambahkan ke pengecualian Git.
- Berikutnya siapkan [runtime Keras](../README.md#verifikasi-model-dl-keras), jalankan verifikasi prediksi asli dan lanjutkan UAS-07A secara paralel. Paket model peserta dari tim ML tetap diperlukan untuk pencatatan nyata.

### Pembagian pekerjaan integrasi

**26 Desember 2026 WITA | Codex | UAS-04, UAS-05, UAS-06, UAS-07A, UAS-07, UAS-08, UAS-10, UAS-13A, UAS-13B.** Pengguna menetapkan tim ML sebagai penanggung jawab dataset, model dan evaluasi. Programmer fokus pada FE, BE, database, integrasi inferensi dan DevOps. Gunakan konfigurasi final teman sebagai acuan. PIC individu tim ML belum dikonfirmasi. Training A/B tidak memblokir aplikasi; hasil terdahulu tetap menjadi referensi.

**Berikutnya.** Programmer mulai UAS-07A dan verifikasi runtime Keras UAS-13A tanpa mengubah bobot. UAS-13B menunggu paket peserta siap pakai dari tim ML. Model Kaggle dapat diuji tanpa pencatatan kehadiran; integrasi nyata menunggu penerimaan model peserta termasuk penolakan wajah asing. Tidak ada kode, model, dataset, server atau dependensi yang diubah dalam revisi ini. Pembuatan branch `docs/pembagian-tugas-integrasi` gagal karena `.git/index.lock` tidak dapat ditulis. Perubahan dokumentasi tetap lokal.

### Audit paket DL

**26 Desember 2026 WITA | Codex | UAS-13, UAS-13A, UAS-13B, UAS-04, UAS-05, UAS-07A, UAS-07, UAS-08.** Paket DL R1 lengkap untuk reproduksi Kaggle. [Rencana aktif](PLAN.md#penyesuaian-hasil-training-keras) mengusulkan FT60_S125 untuk percobaan kamera dan mempertahankan ensemble sebagai acuan. Belum ada model peserta yang layak mencatat absensi. API masih menyediakan health dan ready, kamera masih pratinjau lokal.

**Hasil R1.** FINAL benar 347 dari 387 foto uji (89,66%, macro F1 0,890189). Baseline IMP02_FT pada split R1 yang sama benar 317 kali (81,91%, macro F1 0,817402). Selisihnya 30 foto atau 7,75 poin persentase. Target 90% belum tercapai. Perhitungan ulang dari CSV cocok dengan confusion matrix dan metrik tersimpan. Kalibrasi dan uji tidak memiliki identitas asing. Ambang `known_only_confidence` sebesar 0,0 menerima seluruh foto termasuk 40 kesalahan. FAR belum dapat diukur.

| Konfigurasi | Benar pada validasi | Macro F1 | Median CPU, ms | P95 CPU, ms |
|---|---|---|---|---|
| FT60_S125 | 360/389 (92,54%) | 0,920949 | 24,9–27,9 | 30,0–43,3 |
| FT80_S124 | 359/389 (92,29%) | 0,921097 | 24,3–27,3 | 30,6–38,7 |
| FT60_S125 dengan cermin | 359/389 (92,29%) | 0,921899 | 43,4–49,2 | 59,0–77,3 |
| Tiga FT60 | 362/389 (93,06%) | 0,928640 | 75,4–85,9 | 86,2–114,6 |
| FINAL, tiga FT60 dengan cermin | 365/389 (93,83%) | 0,936156 | 132,2–143,8 | 152,2–224,5 |

**Metode uji CPU.** Dua pengukuran lokal di Intel Core i5-12450H, PyTorch 2.11.0+cu128, FP32 di CPU, dua thread komputasi dan satu thread inter-op. Untuk pemeriksaan sementara, konfigurasi dan bobot HDF5 dari arsip Keras dibaca tanpa menjalankan notebook. Operasi MobileNetV2 disusun ulang di memori dengan padding, BatchNorm dan aktivasi dari konfigurasi. Gunakan transformasi [R1](ARCHITECTURE.md#kompatibilitas-model-untuk-uas-12), batch 16 untuk prediksi dan rata-rata probabilitas untuk cermin dan ensemble. Kedua kali, 387/387 label prediksi FINAL sama dengan `prediksi_test.csv` dan selisih confidence maksimum di bawah 0,000004. Ini mengukur kesesuaian prediksi dengan file acuan. Jumlah prediksi benar terhadap label asli tetap 347.

Rentang di tabel menunjukkan dua hasil pengukuran per konfigurasi. Tiap pengukuran memakai 10 pemanasan dan 60 pemanggilan untuk satu foto validasi siap pakai, dengan urutan konfigurasi bergilir. Cermin dan agregasi dihitung, sedangkan pembacaan gambar, deteksi, resize, jaringan dan database dikecualikan. TensorFlow dan Keras belum terpasang di `.venv`. Waktu Keras asli, waktu pemindaian lengkap dan latensi VPS belum diketahui. Tidak ada bobot baru yang diekspor.

**Pemeriksaan artefak lokal**

- Dari 5.232 file di `machine-learning/DL/`, keempat ZIP dan 16 arsip Keras lulus CRC. Ada 12 checkpoint unik berdasarkan SHA-256. Tiga notebook B1, B2 dan FINAL terbaca, dengan 117 sel kode yang lolos pemeriksaan sintaks. Gunakan `B1_20261224_035045`, `B2_20261225_063730` dan `FINAL_20261225_124828`. Folder `B2_20261225_122024` hanya berisi satu file teks.
- Di `hasil_absensi/perbaikan_r1/`, 12 riwayat training menghasilkan 18 konfigurasi termasuk gabungan model dan cermin. Tiga anggota `ensemble/` di FINAL identik dengan bobot di `models/`. File `faces_mobilenetv2_best.keras` identik hanya dengan `IMP02_FT60.keras` seed 123. Rata-rata macro F1 validasi lintas tiga seed untuk FT60 sebesar 0,911861 dan FT80 sebesar 0,906253.
- Seluruh 2.562 gambar Faces dan 2.562 Original Images cocok berdasarkan SHA-256 dengan salinan di `datasets/`. Gunakan data dari root proyek satu kali. Tiga manifest lengkap cocok dengan `split_final_r1/daftar_file_split.csv`. Ada 31 kelas, 1.518 latih, 389 validasi, 268 kalibrasi dan 387 uji. Tidak ada grup dari 2.469 grup atau file identik yang menyeberang split.
- Perhitungan ulang dHash dengan jarak Hamming maksimal 4 cocok dengan 292 pasangan tersimpan. Sebanyak 100 pasangan berlabel sama tetap di split yang sama. Dari 192 pasangan berbeda label, 101 melintasi split termasuk 25 pasangan latih–uji. Tinjau secara manual sebelum menyimpulkan kebocoran. Pertahankan split R1 untuk reproduksi. Sebanyak 214 ID uji R1 pernah masuk latih PyTorch dan 49 masuk validasi PyTorch.
- Paket lama `machine-learning/HASIL_TRANING/` dan `machine-learning/hasil_absensi/` tidak ditemukan pada pemeriksaan ini. Catatan lama di bawah berlaku untuk tanggal audit masing-masing.

**Langkah pada saat audit DL sebelum pembagian pekerjaan integrasi.** UAS-13A memeriksa prediksi dan latensi memakai Keras asli di lingkungan terpisah. UAS-07A dapat dimulai dengan prediksi simulasi. UAS-04 masih ditunda dengan 80 foto satu peserta, masing-masing 20 per sesi dan belum ada relawan asing. UAS-05 dan UAS-13B menunggu data. Pencatatan otomatis tetap nonaktif sampai kandidat peserta lulus [validasi penolakan dan uji CPU](PLAN.md#usulan-pengujian-model-peserta).

**Pemeriksaan proyek.** Tiga tes backend, validasi konfigurasi Compose lokal, pemeriksaan tautan lokal pada dokumen konteks dan panduan agen, serta `git diff --check` lulus. Docker Engine tidak dapat dihubungi sehingga kedua endpoint lewat Nginx belum diuji ulang. Seluruh 5.232 file DL diabaikan Git dan tidak ada yang terlacak. Pembuatan branch `docs/rencana-dl-ensemble` gagal karena `.git/index.lock` tidak dapat ditulis. Perubahan dokumentasi dan `.gitignore` tetap lokal tanpa commit.

## Riwayat verifikasi

### Audit paket hasil absensi

**25 Desember 2026 WITA | Codex | UAS-12D, UAS-12A, UAS-12B.** Direktori `machine-learning/hasil_absensi/20261223_012200/` cocok dengan keluaran [notebook revisi](#verifikasi-notebook-colab). Dari 71 file, ada 22 riwayat eksperimen dan tujuh checkpoint. Bobot pemenang **IMP02_FT** belum ada. Untuk melanjutkan verifikasi, cukup tambahkan satu file dari run tersebut, yaitu `faces_mobilenetv2_best.keras` di direktori run atau `IMP02_FT.keras` di subfolder `model/`. [Rencana serah terima](PLAN.md#1-serah-terima-ft06) memisahkan revisi ini dari FT06 lama yang tidak lagi tersedia di checkout.

- **Data.** Rekonstruksi dari `datasets/Faces/` dengan seed 123 cocok dengan seluruh 2.367 entri manifest sampai urutan, label dan ID grup. Terdapat 2.323 grup tanpa irisan antarsplit. Seluruh 195 foto yang disisihkan sesuai daftar konflik. Jumlah foto adalah 1.402 latih, 360 validasi, 248 kalibrasi dan 357 uji.
- **Peringkat.** Epoch terbaik dan loss validasi cocok untuk 22 riwayat. Peringkat tersimpan memuat 21 eksperimen karena IMP02_CONT_FT dilatih belakangan. Pengurutan ulang semua eksperimen berdasarkan macro F1 validasi dan cross-entropy tetap menempatkan IMP02_FT di posisi pertama (epoch 41, accuracy 86,11%, macro F1 0,854456). Dari checkpoint yang tersedia, IMP03_FT paling tinggi (84,72%, macro F1 0,838424).
- **Bobot.** EXP01 sampai EXP05, FT04 dan IMP03_FT lulus pemeriksaan CRC dan konfigurasi dasar. Sebanyak 15 dari 22 checkpoint tidak tersedia. Pemeriksaan arsip tidak menjalankan inferensi.
- **Metrik.** Perhitungan dari `prediksi_test.csv` cocok dengan seluruh sel confusion matrix dan metrik terkait di JSON. Hasil IMP02_FT adalah 310/357 benar (86,83%), macro F1 0,866835. Ambang 0,54 menerima 343 foto, termasuk 37 salah klasifikasi. Sebanyak 14 foto ditolak. Tidak ada relawan asing saat kalibrasi atau uji. FAR dan kelayakan absensi belum terukur.
- **Git.** Folder hasil baru dikecualikan dari Git. Pembuatan branch `docs/audit-hasil-absensi` ditolak karena `.git` hanya dapat dibaca. Tidak ada perubahan pada model, notebook atau hasil eksperimen.

### Verifikasi notebook Colab

**25 Desember 2026 WITA | Codex | UAS-12A, UAS-12B, UAS-12C, UAS-08.** Notebook lokal `machine-learning/fad_Praktikum_Absensi_MobileNetV2_Clean_(1).ipynb` memuat run `hasil_absensi/20261223_012200`. Ekspor bernama sama dengan FT06 di `hasil_faces/20261222_231515`, tetapi model terpilih pada notebook adalah **IMP02_FT**. Saat notebook diperiksa, paket hasil revisi belum tersedia. [Pisahkan kedua run](PLAN.md#1-serah-terima-ft06) saat memeriksa serah terima.

- **Sumber bukti.** Pemeriksaan statis mencakup 79 sel. Seluruh 36 sel kode lulus pemeriksaan sintaks. Angka model berikut berasal dari output tersimpan, tanpa menjalankan notebook atau memuat bobot. Sel 76 mencatat keberhasilan memuat ulang ekspor dan memeriksa tiga prediksi. Sel 78 terputus saat menunggu unggahan foto opsional. `UPLOAD_PHOTO` aktif meskipun petunjuk menyebut sebaliknya.
- **Data dan masukan.** Sel 5, 10, 15, 17 dan 22 memakai TensorFlow 2.22.0, seed 123 dan [preprocessing MobileNetV2](ARCHITECTURE.md#kompatibilitas-model-untuk-uas-12). Pemeriksaan terpisah pada `datasets/Faces/` mendapatkan 2.562 foto, 292 pasangan mirip dan 195 foto tersisih karena konflik label dalam grup. Jumlah latih, validasi, kalibrasi dan uji hasil rekonstruksi cocok per kelas untuk seluruh 31 kelas. Tidak ada grup yang terpecah. Dari 357 ID uji rekonstruksi, 261 masuk latih, 59 validasi dan 37 uji FT06 lama. Konfirmasi ID persisnya masih memerlukan manifest revisi.
- **Pemilihan model.** Pada sel 61, IMP02_FT epoch 41 mencatat accuracy validasi 86,11% dan macro F1 0,854456. FT06 ulang memakai RMSprop, dropout 0,3 dan mencapai 84,44% serta 0,832199. Sel 62 melatih IMP02_CONT_FT setelah pemeringkatan. Macro F1 validasinya 0,836634, lebih rendah dari IMP02_FT. Jika pelatihan diulang, sertakan kandidat lanjutan dalam pemeringkatan sebelum kalibrasi.
- **Uji internal.** Sel 66 dan 69 melaporkan accuracy 86,83% (310/357) dan macro F1 0,866835. Dari angka agregat, ambang 0,54 menerima 343 foto, terdiri dari 306 benar dan 37 salah. Sebanyak 14 foto dikenal ditolak. Mode `known_only_confidence` tanpa relawan asing untuk kalibrasi dan uji tidak memberikan estimasi FAR. Angka ini belum mengukur absensi peserta.
- **Serah terima.** UAS-12A masih menunggu konfirmasi preprocessing, versi backend dan prediksi validasi FT06 lama. Jika tim memilih IMP02_FT, ambil paket ekspor revisi lengkap dan periksa terpisah. File notebook asli tetap utuh dan dikecualikan dari Git karena output memuat gambar wajah. Branch `docs/verifikasi-notebook-ft06` tidak dapat dibuat karena izin tulis Git ditolak.

### Rencana awal FT06

**25 Desember 2026 WITA | Codex | UAS-12, UAS-12A, UAS-12B, UAS-12C, UAS-05, UAS-07A, UAS-07, UAS-08.** [Rencana aktif](PLAN.md#penyesuaian-hasil-training-keras) memprioritaskan penyesuaian bobot FT06 untuk demo. A dan B tetap menjadi pembanding PyTorch. Mulai dari [serah terima](PLAN.md#1-serah-terima-ft06), UAS-07A dengan prediksi simulasi dan uji kamera fisik. Lanjutkan UAS-04 saat peserta bersedia. Masih ada 80 foto dari satu peserta, masing-masing 20 per sesi.

**Pemeriksaan rencana.** Arsip FT06 lolos CRC dan hash kedua salinan cocok. Konfigurasi menunjukkan Dense 512 ReLU, dropout 0,5 dan keluaran softmax 31 kelas. Konvolusi yang ditandai dapat dilatih berada di blok 13–16 dan `Conv_1`. BatchNorm dibekukan. Learning rate awal tercatat `5e-5` dalam laporan dan nilai optimizer saat disimpan sekitar `1.25e-5`. Konfirmasi jadwal dari skrip asli sebelum mereproduksi training. Pemeriksaan tautan lokal, tabel Markdown dan referensi 18 ID tugas lulus. Seluruh 5.186 file paket tetap di luar Git.

**Batas verifikasi awal.** Paket awal tidak memuat skrip preprocessing FT06. Notebook yang kemudian diperiksa berasal dari run lain. Reproduksi inferensi Keras, fine-tuning peserta, kalibrasi penolakan dan integrasi FastAPI masih direncanakan. Tidak ada perubahan runtime atau bobot. Pembuatan branch `docs/rencana-ft06` ditolak karena `.git` hanya dapat dibaca. Perubahan tersimpan di direktori kerja.

### Audit paket Keras

- **Isi paket.** Di `machine-learning/HASIL_TRANING/` terdapat 18 arsip Keras 3.15.1. Pemeriksaan CRC dan konfigurasi seluruh arsip lulus. Semuanya memakai MobileNetV2, input 224 × 224 × 3 dan 31 keluaran softmax. Urutan label kedua laporan cocok dengan konfigurasi PyTorch. `hasil_faces/20261222_231515/` berisi 15 eksperimen dan satu salinan model terpilih. Folder `20261223_005747/` tidak berisi file. Kedua arsip di `hasil_model/` memiliki isi `model.weights.h5` yang identik.
- **Pemilihan dan metrik.** Pada 15 riwayat, loss validasi yang dilaporkan cocok dengan nilai minimum masing-masing. SHA-256 `faces_mobilenetv2_best.keras` cocok dengan `model/FT06.keras`. Perhitungan ulang kedua confusion matrix uji cocok dengan laporan, yaitu 329/385 dan macro F1 0,8487 untuk FT06 serta 294/385 dan 0,7519 untuk `hasil_model`. Keras dan TensorFlow tidak terpasang di `.venv`. Paket tidak menyertakan skrip training atau notebook. Inferensi Keras belum diulang. Konfirmasi [normalisasi FT06](ARCHITECTURE.md#kompatibilitas-model-untuk-uas-12) dengan pembuatnya.
- **Sumber data.** Metadata cocok untuk 2.562 ID. Semua 2.562 JPEG `Faces` terbaca pada 160 × 160 dan cocok per SHA-256 dengan sumber di `datasets/Faces/`. Salinan `Original Images` hanya memuat 2.557 dari 2.562 ID dan satu file yang tersedia berbeda hash. Tetap gunakan `datasets/` di root. Jangan gabungkan dua salinan.
- **Pembagian.** Daftar split `hasil_faces` mencakup setiap ID sekali dengan label sesuai. Lima pasangan identik di `Faces` berada dalam split masing-masing. Ada 45 pasangan lintas split dengan jarak dHash maksimal empat, delapan di antaranya berlabel sama. Ini penanda untuk ditinjau, belum membuktikan duplikasi. Pencocokan nama file dengan manifest PyTorch menemukan 216 ID uji Keras di latih PyTorch dan 56 di validasi PyTorch. Perbandingan utama harus memakai sesi pribadi yang sama dan terpisah.

### Uji ulang PyTorch UAS-05B

Hash manifest dan bobot ImageNet cocok dengan konfigurasi. Checkpoint epoch 4 dimuat dengan `weights_only=True` dan urutan label diperiksa. Seluruh 366 gambar validasi berhasil dicrop. Uji CUDA [check_gpu.py](../machine-learning/check_gpu.py) lulus. Pada pengujian berikut, setiap gambar diproses satu kali untuk membandingkan input yang sama di CPU dan GPU tanpa training ulang.

| Perangkat dan mode | Benar / 366 | Macro F1 | Prediksi berbeda dari CPU |
|---|---|---|---|
| Core i5-12450H, FP32, batch 1 | 327 | 0,8791 | 0 |
| RTX 4050 Laptop, FP32, batch 32 | 327 | 0,8791 | 0 |
| RTX 4050 Laptop, input disimpan FP16 lalu dihitung FP32, batch 32 | 327 | 0,8791 | 0 |
| RTX 4050 Laptop, input FP32 dengan autocast BF16, batch 32 | 329 | 0,8852 | 3 |
| RTX 4050 Laptop, input disimpan FP16 dengan autocast BF16 seperti [training](../machine-learning/train_kaggle.py), batch 32 | 328 | 0,8823 | 3 |

Konfigurasi presisi saat validasi asli mereproduksi confusion matrix yang tersimpan. Pada pengukuran CPU terpisah dengan dua thread, median inferensi 28,0 ms dan p95 32,5 ms untuk 356 gambar setelah 10 gambar pemanasan. Pengukuran hanya mencakup forward pass model Kaggle, tanpa decode, deteksi, jaringan atau database. Uji kembali ambang peserta dan waktu satu pemindaian penuh di perangkat demo.

### Pemeriksaan aplikasi dan Git

**25 Desember 2026 WITA | Codex | UAS-01, UAS-11, UAS-12.** Tiga tes unit health dan ready serta validasi Compose lokal lulus. Docker Engine tidak tersedia sehingga pengujian melalui Nginx tertahan. Referensi lokal `main` dan `origin/main` sama di `c7d0754`. Visibilitas GitHub belum diperiksa. Pembuatan branch `docs/rencana-integrasi-model` ditolak karena `.git` hanya dapat dibaca. Perubahan tetap di file kerja. [Aturan pengecualian](../.gitignore) mencakup seluruh 5.186 file paket dan tidak ada file paket yang dilacak Git. Tidak ada push atau deploy.

## Riwayat serah terima

**22 Desember 2026 WITA | Codex | UAS-10**. [Panduan Ubuntu](../docs/DEPLOY-VPS.md) dan [Nginx host](../infrastructure/nginx/uas.mrizqullah.my.id.conf) siap ditinjau. Compose lokal dan server lulus validasi, password kosong ditolak, 3 tes backend lulus dan arsip demo berisi 18 berkas aplikasi tanpa data pribadi atau rahasia. Docker Desktop gagal menyala, Nginx lokal tidak tersedia dan perubahan belum dipasang di VPS. Git menolak pembuatan branch dan belum memiliki remote. Saat pemasangan, verifikasi target dan versi, jalankan nginx -t, uji 401 tanpa login, HTTPS, health, ready dan kamera fisik. Akses demo terbatas pada pratinjau dan pemeriksaan koneksi.

**22 Desember 2026 WITA | Codex | UAS-11**. Snapshot publik 48 file disiapkan pada branch `feat/uas-public-release`, commit `6988319`, di `C:\workspace\UAS-Absensi-Wajah-MobileNetV2-clean`. Email commit memakai alamat noreply GitHub. `gh auth status` gagal memverifikasi akun dan `gh repo create UAS-Absensi-Wajah-MobileNetV2 --public` gagal karena lookup DNS `api.github.com` tidak berhasil. Repositori publik belum dibuat. .env, dataset, model dan hasil eksperimen tetap dikecualikan. Langkah berikutnya adalah memulihkan akses DNS/auth GitHub CLI lalu membuat repo publik dan push branch.

**14 Desember 2026 WITA | Codex | UAS-06**. [Halaman kamera](../frontend/src/app/page.tsx) sudah diimplementasikan. Typecheck dan build lulus. Chrome dengan kamera simulasi lulus pada alur izin ditolak, coba lagi, pemutusan perangkat, hentikan dan aktifkan ulang, izin yang tiba setelah pembatalan, tab disembunyikan, halaman ditutup dan API tidak tersedia. Uji fokus keyboard lulus. Pengaturan reduced motion dan lebar 320, 390 dan 1.280 piksel diperiksa. Status Ditinjau. Verifikasi pada kamera fisik laptop dan ponsel masih diperlukan. Pembuatan branch masih tertahan oleh izin tulis Git.

**14 Desember 2026 WITA | Codex | UAS-05B**. Bobot ImageNet yang disimpan pengguna lolos verifikasi SHA-256. [Skrip training](../machine-learning/train_kaggle.py) lulus uji pembaruan bobot satu batch di RTX 4050 dan menyelesaikan enam epoch dengan batch size 32, AdamW 0,0003 dan seed 17. Checkpoint terbaik dipilih pada epoch 4 dengan accuracy validasi Kaggle 89,62 persen (328 dari 366 foto) dan loss 0,4741. Checkpoint dimuat ulang dan menghasilkan accuracy yang sama di GPU. Uji inferensi CPU, jumlah pada confusion matrix dan decode kedua grafik lulus. Checkpoint, konfigurasi dan metrik tersimpan lokal di `machine-learning/results/kaggle-training-6_ocm6r5/`. Fine-tuning dan uji akhir absensi menunggu UAS-04. UAS-06 dan UAS-07A siap dikerjakan. Pembuatan branch ditolak oleh izin tulis Git.

**14 Desember 2026 WITA | Codex | UAS-05A, UAS-05B**. [Preprocessing Kaggle](../machine-learning/prepare_kaggle.py) menghasilkan 1.478 foto latih dan 366 foto validasi dari 31 kelas (seed 17). Dari 2.562 ID, penyaringan mengeluarkan 90 foto tanpa deteksi, 481 dengan beberapa deteksi, 39 salinan dari kelompok duplikat, dan 108 foto dari kelompok dengan label berbeda. Pengelompokan memakai SHA-256 serta dHash dengan jarak Hamming maksimal empat pada gambar asli dan Faces. Hasil dHash bersifat heuristik dan label diperiksa dari metadata. Manifest lokal dikecualikan dari Git. Uji crop dan normalisasi pada sampel Kaggle serta uji CUDA lulus. Pembuatan branch ditolak karena izin tulis Git.

Jumlah per kelas berkisar 15–75 latih dan 4–19 validasi. Pemeriksaan ulang dataset mencakup seluruh 31 kelas pada kedua split, satu foto maksimal per kelompok duplikat dan satu deteksi wajah per foto terpilih. Uji split dengan seed yang sama pada data sintetis lulus. Perbandingan byte pada pengulangan penuh gagal karena manifest Windows memakai CRLF. Pemeriksaan lanjutan mengonfirmasi format JSON dengan akhir baris yang dinormalisasi.


**14 Desember 2026 WITA | Codex | UAS-05A, UAS-05B, UAS-06, UAS-07A**. [Rencana sampai demo](PLAN.md) dan [prasyarat tugas](TASKS.md) diselaraskan dengan skrip ML, manifest dan endpoint yang tersedia. Mulai UAS-05A, lalu UAS-05B. Preview kamera dan persiapan API bisa berjalan mandiri. Training belum dimulai. Pengumpulan pribadi tetap dijeda. Git menolak pembuatan branch dokumentasi karena izin tulis.

## Serah terima pengumpulan dataset pribadi

**14 Desember 2026 WITA | Codex | UAS-04**. Pengumpulan dijeda atas permintaan pengguna. Pemeriksaan folder lokal menemukan 80 foto dari satu peserta terdaftar, dengan 20 foto pada tiap sesi latih1, latih2, validasi dan uji. Belum ada foto peserta lain atau relawan asing. Pemeriksaan sebelumnya menandai lima foto untuk tinjauan kualitas karena OpenCV belum mendeteksi wajah.

UAS-06 siap dikerjakan selama jeda. Saat pengumpulan dilanjutkan, ikuti [panduan pengambilan](../README.md#melanjutkan-pengumpulan-dataset-pribadi) untuk peserta berikutnya, relawan validasi dan relawan uji. Selesaikan audit kualitas sebelum UAS-05. Pembuatan branch dokumentasi tertahan karena izin tulis Git.

## Audit Kaggle dan langkah berikutnya

**8 Desember 2026 WITA | Codex | UAS-02, UAS-04, UAS-01**. Dua eksekusi [audit](../machine-learning/audit_kaggle.py) menghasilkan angka yang sama. Metadata `Dataset.xls` berupa CSV dengan kolom id dan label. Sebanyak 2.562 ID unik cocok satu per satu dengan nama berkas di kedua folder, awalan nama dan label folder asli. Tidak ada ID hilang, ekstra atau berulang. Pencocokan ini menguji metadata, bukan kebenaran identitas secara visual.

| Folder | Berkas | Gagal decode RGB | Grup SHA-256 berulang | Salinan ekstra | Grup lintas label |
|---|---:|---:|---:|---:|---:|
| Faces | 2.562 | 0 | 5 | 5 | 0 |
| Original Images | 2.562 | 0 | 4 | 4 | 0 |

Distribusi 31 kelas sebelum deduplikasi, terurut anonim, dengan median 80 gambar per kelas.

30, 32, 49, 50, 58, 61, 68, 70, 71, 72, 74, 75, 77, 78, 79, 80, 87, 91, 92, 92, 96, 98, 101, 102, 105, 106, 108, 112, 113, 115, 120.

Tidak ada hash identik antar-folder. SHA-256 hanya mendeteksi berkas identik. Untuk UAS-05, mulai dari 2.558 berkas asli unik berdasarkan byte. Periksa juga pasangan ID dengan crop identik dan gambar hampir sama sebelum split. Verifikasi target pada foto dengan banyak wajah. Hitung ulang kelas setelah penyaringan. Pertahankan data mentah.

[Alat foto lokal](../machine-learning/capture.py) lulus simulasi simpan JPEG tanpa teks, berhenti, melanjutkan, melepas kamera, menolak kode tidak valid serta mencegah satu kode asing masuk dua split. Konfirmasi negatif keluar sebelum membuka kamera. Tiga tes backend dan validasi Compose lulus. Docker Engine menolak akses dan Git menolak penulisan branch kerja.

**8 Desember 2026 WITA | Codex | UAS-04**. Peserta pertama menyelesaikan latih1 melalui kamera fisik. Seluruh 20 JPEG 640 × 480 terbaca, tanpa duplikat SHA-256. Pemeriksaan awal Haar Cascade OpenCV mendeteksi satu wajah pada tiap gambar. Latih2, validasi dan uji peserta ini masing-masing masih kosong. Lanjutkan latih2 pada sesi berbeda, lalu validasi dan uji terpisah. Audit lintas sesi menunggu data berikutnya.

## Sudah dikerjakan

| Bagian | Hasil dan bukti |
|---|---|
| Frontend | Halaman awal Next.js dan tombol periksa koneksi. `bun run typecheck` dan build lokal lulus. Paket UI tersedia dari cache. Lockfile frontend/bun.lock sudah tersedia. |
| Backend dan database | Kerangka FastAPI menyediakan `/api/health` dan `/api/ready`. Skema SQL awal membatasi satu kehadiran per mahasiswa per hari WITA. Sintaks Python diperiksa. FastAPI dan psycopg tersedia. Ketiga tes unit lulus dengan mock koneksi. Integrasi PostgreSQL masih menunggu akses Docker Engine. |
| Infrastruktur | Compose lokal dan server tervalidasi, termasuk pemisahan port, volume dan database serta penolakan password server kosong. Uji layanan melalui Nginx tertahan karena akses Docker Engine ditolak. |
| Machine learning | Uji MobileNetV2 berbobot acak lulus di RTX 4050 Laptop GPU dan `pip check` lulus. PyTorch 2.11.0+cu128, Torchvision 0.26.0+cu128, OpenCV dan MediaPipe terpasang. Audit Kaggle selesai. Fine-tuning pribadi menunggu UAS-04. |
| Kolaborasi | Commit awal `18855eb` tersedia di main tanpa remote. Pembuatan branch dari Codex tertahan oleh izin tulis Git. |

## Kendala dan langkah awal

- **8 Desember 2026 WITA | Codex | UAS-04**. Koleksi peserta pertama mencapai 80 foto, masing-masing 20 di latih1, latih2, validasi dan uji. Semua berkas terbaca dan tanpa duplikat SHA-256 di dalam maupun lintas sesi. Pemeriksaan awal OpenCV melewatkan satu foto latih2, satu validasi dan tiga uji. Tinjau kualitasnya sebelum pembagian data difinalkan. Lanjutkan peserta terdaftar berikutnya dan dua kelompok relawan asing dengan identitas berbeda untuk validasi dan uji.

- **8 Desember 2026 WITA | Codex | UAS-04**. Peserta pertama menyelesaikan validasi. Seluruh 20 foto terbaca dan tanpa duplikat identik di dalam sesi maupun terhadap 40 foto latih. Detektor OpenCV mendeteksi satu wajah pada 19 foto validasi. Satu foto validasi dan satu foto latih2 perlu ditinjau saat audit kualitas. Sesi uji masih kosong dan diambil terpisah.

- **8 Desember 2026 WITA | Codex | UAS-04**. Peserta pertama menyelesaikan latih2. Total 40 foto latih terbaca dan tanpa duplikat identik di dalam maupun lintas sesi. Pemeriksaan awal OpenCV mendeteksi satu wajah pada 18 dari 20 foto latih2. Pemeriksaan ulang mendeteksi satu wajah pada satu dari dua foto tersisa. Satu foto perlu ditinjau saat audit kualitas. Validasi dan uji masih kosong.

- Lanjutkan UAS-04 saat peserta tersedia. Uji integrasi aplikasi menunggu akses Docker Engine. Perintah ada di [README proyek](../README.md).
- Agar konteks tersedia di checkout teman, masukkan perubahan ke branch dan bagikan melalui repositori tim ketika akses Git tersedia.

## Catatan serah terima

- **8 Desember 2026 · Codex** — Menambahkan catatan progres, daftar tugas dan aturan pemeliharaan konteks. PIC belum ditetapkan. Tim dapat mulai dengan tugas UAS-01, UAS-02, UAS-03 dan UAS-04 sesuai perangkat dan data yang tersedia.


- **8 Desember 2026 | Codex | UAS-09** — Pedoman sinkronisasi, rencana, arsitektur dan batas publikasi diperbarui. Tautan lokal di delapan dokumen dan sepuluh contoh file sensitif lolos pemeriksaan. Tiga tes unit backend lulus. UAS-01 terblokir karena akses Docker Engine dan penulisan Git ditolak. UAS-02, UAS-03, UAS-04 dan UAS-06 dapat diambil sesuai perangkat yang tersedia.

- **8 Desember 2026 | M. Rizqullah | UAS-03** — Log setup menunjukkan uji MobileNetV2 di GPU dan pemeriksaan dependensi lulus. Versi paket diverifikasi di environment proyek. Validasi Compose lokal lulus. Pemeriksaan container dari sesi ini tertahan karena akses Docker Engine ditolak. Langkah berikutnya adalah audit dataset pada UAS-02.
