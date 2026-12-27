# Registrasi wajah sebelum absensi

## Registrasi kamera oleh admin (UAS-19)

Setelah jumlah sampel terpenuhi, profil belum disimpan. Admin mengambil frame baru secara manual lewat tombol **Verifikasi wajah**. Server menolak frame yang sama persis dengan sampel, tanpa wajah, wajah ganda atau wajah yang tidak cocok dengan centroid berdasarkan threshold yang sudah berlaku. Jika gagal, coba lagi atau batalkan; profil lama tidak diganti. Verifikasi berhasil baru menyimpan profil, tanpa menulis kehadiran. Alur ini menguji konsistensi sampel, bukan identitas dari dokumen maupun liveness.

## Pendaftaran dari HP

**UAS-15D, implementasi lokal 27 Desember 2026.** Alur akun contoh tersedia di `/mahasiswa/registrasi-wajah` dan `/admin/registrasi-wajah`. Aktif hanya bila `ACCOUNTS_ENABLED=1`, `MOBILE_ENROLLMENT_DEMO=1` dan `APP_ENV` bukan server. Admin memilih akun mahasiswa aktif dengan NIM awalan TEST- (identitas rekaan). Undangan wajah terpisah dari aktivasi akun, 24 jam, sekali pakai, terikat akun; tautan memakai fragmen dan dihapus dari URL sesudah dibaca. Mahasiswa harus sudah masuk atau membuka ulang tautan asli setelah login. Status dan ID proses berasal dari server.

- `GET /api/v1/me/face-enrollment` membaca status pemilik. POST pada akhiran `/redeem`, `/consent`, `/sample`, `/verify`, `/cancel` mengubah proses; semua mutasi memerlukan header X-UAS-Action. Selain redeem, kirim enrollment_id dari server. Persetujuan versi mobile-demo-v1, 20 sampel manual sintetis, lima posisi dan maksimal tiga verifikasi contoh. Sampel dan verifikasi memakai UUID permintaan yang sama untuk pengiriman ulang. Progres berasal dari PostgreSQL. Undangan digunakan pada akun pemilik, sesi 15 menit, tinjauan 24 jam.
- `GET /api/v1/admin/face-enrollments` membaca akun contoh aktif dan statusnya dengan pencarian dan paginasi. POST `/api/v1/admin/face-enrollments/{account_id}/invite` membuat undangan, POST pada akhiran `/decision` memeriksa ID proses dan konfirmasi tinjauan. Status disetujui_demo tidak mengaktifkan profil wajah. Pembatalan dan penolakan tidak menulis kehadiran.
- [005_mobile_enrollment_demo.sql](../backend/sql/005_mobile_enrollment_demo.sql) menyimpan satu proses contoh per akun, digest token, status, persetujuan simulasi dan UUID aksi saja. Aksi perubahan mengunci baris akun sebelum membaca/menulis proses. Tidak ada gambar, skor, embedding atau profil yang dipakai untuk inferensi. Tidak ada penulisan ke attendance atau demo_attendance. Terapkan migrasi pada volume lokal lama sesuai [README](../README.md#registrasi-wajah-hp-simulasi-uas-15d).
- Kamera tiruan tidak memakai getUserMedia. Pratinjau fisik terpisah di halaman utama dengan pilihan kamera depan/default dan belakang, tombol buka/tutup, penghentian track ketika diganti atau tab ditutup/disembunyikan. Pengujian dengan HP melalui HTTPS diperlukan sebelum fitur nyata.

Ikuti [tahapan mobile](PLAN.md#registrasi-lewat-hp). Alur baru memakai akun mahasiswa dan undangan wajah terikat pemilik. Usulan rute aplikasi memakai awalan /api/v1 dan sesi akun. Pertahankan pemisahan dari /register dan seluruh API simulasi lokal.

1. Admin memastikan identitas mahasiswa sebelum membagikan tautan privat. Mahasiswa masuk di HP. Jangan simpan token dalam log atau parameter query.
2. Jelaskan tujuan, data yang dikirim ke server, masa simpan, cara membatalkan dan mencabut izin. Minta persetujuan terpisah sebelum menyalakan kamera. Tawarkan jalur manual kepada admin bila registrasi gagal atau ditolak.
3. Setelah izin, pilih kamera depan secara bawaan dan sediakan pilihan kamera belakang. Tampilkan pratinjau lokal, panduan posisi dan tombol ambil. Hanya kirim satu sampel per tindakan manual saat mode nyata telah diizinkan. Jangan menyimpan foto mentah secara permanen. Jangan merekam video.
4. Jika koneksi putus, baca ulang progres dari server. Kirim ulang tindakan yang sama dengan ID permintaan yang sama. Saat tab disembunyikan, kamera diganti, sesi dibatalkan atau halaman ditutup, hentikan semua track. Minta tindakan pengguna untuk membuka kamera kembali.
5. Sampel verifikasi terpisah memeriksa konsistensi pemilik referensi. Admin memeriksa kesesuaian identitas melalui prosedur tim sebelum aktivasi. Sampel tambahan saja tidak membuktikan kepemilikan akun atau keaslian wajah.


**Rancangan 26 Desember 2026 WITA · UAS-15.** [Coba prototipe interaktif](../docs/registrasi-wajah.html) di browser. Semua tombol menyimulasikan alur secara lokal. Prototipe tidak meminta kamera, identitas atau akses jaringan. Pergantian peran di dalam demo hanya untuk meninjau desain. Implementasi aplikasi untuk simulasi dijelaskan di bawah. Tabel biometrik dan aktivasi nyata tetap usulan.

## Implementasi lokal

Lihat [cara menjalankan](../README.md#simulasi-registrasi-lokal), [router](../backend/app/registration.py), [UI](../frontend/src/app/(demo)/register/page.tsx) dan [tes](../backend/tests/test_registration.py). Rute berikut berawalan `/api/`. Hanya gunakan data sintetis. Backend tidak menerima gambar untuk pemrosesan. Simulasi hanya mengirim pilihan kondisi dan ID permintaan.

- Semua permintaan memerlukan header `X-Demo-Action: 1`. POST menggunakan JSON. Cookie Secure, HttpOnly dan SameSite Strict terpisah untuk admin dan pemilik. Satu proses melayani sesi admin satu jam dan membatasi 10 permintaan login serta 240 permintaan lain per menit untuk seluruh demo.
- `POST /login` menerima sandi operator demo. `DELETE /login` menutup sesi. `POST /admin/students` membuat kode acak. `GET /admin/enrollments` hanya menampilkan mahasiswa contoh.
- `POST /enrollment-invitations` menerima student_id dan mengembalikan link berfragmen sekali saja. `POST /enrollments/redeem` menerima token dari fragmen. Undangan berlaku 24 jam. Sesi pengambilan berlaku 15 menit. Browser membersihkan fragmen dan menyimpan sesi dalam cookie.
- `GET /enrollments/current` memberi ID, kode tersamarkan, status, jumlah, pose dan waktu berakhir. Perubahan sesi memerlukan header X-Enrollment dengan ID yang cocok. POST pada akhiran `/consent` menerima accepted dan version demo-v1, `/samples` menerima request_id UUID dan result ok/buram/kosong/ganda, `/verify` menerima result ok/gagal. DELETE pada current membatalkan sesi. Tiga kegagalan verifikasi menutup proses.
- `POST /admin/enrollments/{id}/decision` menerima student_id, decision dan checked. Admin bisa membatalkan undangan, menyetujui atau menolak tinjauan dalam 24 jam, dan mencabut keputusan. Status disetujui_demo tidak pernah menjadi profil aktif.
- [Migrasi 002](../backend/sql/002_registration_demo.sql) membatasi akses ke daftar demo_students yang terhubung dengan students. demo_enrollments menggabungkan undangan, sesi, ID permintaan dan keputusan. Token dan cookie disimpan sebagai hash. Tidak ada foto, embedding atau penulisan ke attendance. Jika mahasiswa contoh disetujui, API absensi sintetis dapat menguji aturan kehadiran pada penyimpanan terpisah. Pendaftaran tetap tidak menulis kehadiran. Riwayat sintetis PostgreSQL bertahan sampai dibersihkan. Mode memory kehilangan semua data saat proses berhenti.

Bagian berikut merinci rancangan untuk tahap nyata. Jumlah sampel dan batas waktu simulasi masih perlu validasi tim sebelum digunakan untuk biometrik.

## Alur mahasiswa dan admin

| Layar | Tindakan | Keputusan server yang diusulkan |
|---|---|---|
| Admin · `/students` | Operator masuk melalui `/login`, memeriksa nama dan NIM pada daftar resmi, lalu membuat undangan pribadi. | Ikat undangan ke satu `students.id`. Tolak undangan paralel untuk tujuan sama. Jangan mengisi mahasiswa otomatis dari daftar kelompok. |
| Mahasiswa · `/register` | Buka tautan privat, cocokkan identitas tersamarkan. Jika keliru, hentikan dan hubungi admin. | Tukarkan token sekali pakai dengan sesi terbatas. Nama atau NIM ketikan browser tidak dapat mengganti pemilik undangan. |
| Persetujuan | Baca tujuan, data, durasi simpan, cara mencabut dan kontak admin. Centang persetujuan lalu tekan **Aktifkan kamera**. | Catat versi persetujuan dan waktu. Tanpa persetujuan, jangan buka kamera atau terima sampel. Sediakan jalur bantuan manual. |
| Pengambilan | Tekan **Ambil sampel** saat siap. Tampilkan pose, jumlah diterima dan satu saran per kegagalan. | Validasi satu wajah, kualitas dan konsistensi identitas sesuai metode tim ML. Hanya sampel sah yang menambah progres. Buang frame mentah setelah diproses. |
| Verifikasi | Ambil satu sampel baru. Jika gagal, ulangi sesuai batas percobaan atau batalkan. | Bandingkan dengan referensi sementara tanpa memasukkan sampel verifikasi ke referensi. Hasil cocok hanya memindahkan ke antrean admin. |
| Admin · tinjauan | Cocokkan orang yang mendaftar dengan identitas resmi secara langsung atau lewat panggilan terpisah. | Persetujuan membutuhkan operator berwenang dan bukti bahwa orang yang diperiksa sama dengan pendaftar. Jika meragukan, minta daftar ulang dengan pengambilan disaksikan admin. |
| Profil aktif | Tampilkan **Siap untuk absensi** dan tombol ke `/attendance`. | Hanya profil aktif dengan versi model cocok yang boleh digunakan UAS-07. Aktivasi tidak menulis kehadiran. |

### Usulan pengambilan

Mulai dengan empat sampel per posisi untuk lima posisi berurutan, yaitu depan, sedikit kiri, sedikit kanan, sedikit ke atas dan sedikit ke bawah. Target 20 sampel dan satu verifikasi tambahan adalah usulan desain. Programmer bersama pengguna menentukan jumlah, variasi, ambang dan batas percobaan berdasarkan validasi. Hitungan tombol tidak membuktikan pose atau keaslian wajah. Jangan mengklaim tahan pemalsuan. Data registrasi tidak otomatis menjadi dataset training, validasi atau uji.

Pada HP letakkan bingkai di atas panduan dan tombol. Pada desktop gunakan dua kolom. Berikan petunjuk teks selain warna, status yang terbaca pembaca layar dan gerakan minimal. Saat izin ditolak atau kamera terputus, tawarkan **Coba lagi** dan **Batalkan**. Saat tab disembunyikan, sesi berakhir atau halaman ditutup, hentikan track dan abaikan respons terlambat. Batasi satu unggahan aktif. Jika jaringan putus, baca kembali progres dari server sebelum mengulang.

## Kontrak teknis usulan

Semua rute di bawah memakai awalan `/api/`. Gunakan HTTPS untuk akses jarak jauh, otorisasi FastAPI per peran dan objek, cookie sesi Secure dan HttpOnly, perlindungan CSRF serta pembatasan laju. Login Nginx tetap berlaku pada demo privat. Jangan mencatat token, gambar, NIM, embedding atau payload permintaan di log.

| Metode dan rute | Akses dan hasil |
|---|---|
| `POST enrollment-invitations` | Admin mengirim pengenal internal mahasiswa. Kembalikan tautan sekali saja. Gunakan token acak dalam fragmen URL, hapus fragmen sesudah dibaca dan kirim token di body saat pertukaran. |
| `POST enrollments/redeem` | Konsumsi token secara atomik. Kembalikan sesi terbatas dan identitas tersamarkan. Token bekas, dicabut atau kedaluwarsa tidak dapat membuka sesi. |
| `GET enrollments/current` | Sesi pemilik mendapat status, progres, pose berikutnya dan waktu kedaluwarsa. |
| `POST enrollments/current/consent` | Simpan persetujuan eksplisit untuk versi pemberitahuan yang berlaku. |
| `POST enrollments/current/samples` | Terima satu JPEG/PNG per aksi beserta ID permintaan. Periksa ukuran, format, dimensi dan decode. Kembalikan jumlah diterima, instruksi berikutnya dan alasan jika ditolak. Jangan mengirim embedding ke browser. |
| `POST enrollments/current/verify` | Wajib pengambilan lengkap dan sampel baru. Jika lolos, ubah status menjadi `menunggu_admin`. |
| `DELETE enrollments/current` | Batalkan sesi dan hapus referensi sementara. |
| `GET admin/enrollments` dan `POST admin/enrollments/{id}/decision` | Admin meninjau antrean terbatas dan memilih setujui atau tolak. Periksa status dan versi dalam transaksi. |
| `DELETE admin/students/{id}/face-profile` | Setelah verifikasi permintaan pencabutan, nonaktifkan profil, hapus referensi dan batalkan sesi terkait. |

Status utama bergerak dari `diundang` ke `menunggu_persetujuan`, `mengambil_sampel`, `verifikasi`, `menunggu_admin` dan `aktif`. Tolak lompatan tahap (409). Sesi yang dibatalkan, kedaluwarsa atau ditolak memerlukan undangan baru. Kegagalan model (503) tidak menambah progres atau mengaktifkan profil. Gunakan 401/403 untuk masalah akses, 413/415/422 untuk unggahan tidak sah dan 429 untuk pembatasan laju.

## Penyimpanan dan privasi

Pertahankan [001_init.sql](../backend/sql/001_init.sql). Usulkan migrasi bernomor berikutnya melalui SQL langsung dan psycopg 3. Dokumentasikan penerapan pada volume lama sebelum implementasi. Gunakan `timestamptz` dan parameter SQL terpisah.

| Tabel usulan | Data dan aturan |
|---|---|
| `enrollment_invitations` | Mahasiswa, hash token unik, pembuat, tujuan awal atau penggantian, waktu terbit, habis, terpakai dan dicabut. |
| `face_enrollments` | Pemilik, status, versi dan waktu persetujuan, kedaluwarsa, versi model, progres, keputusan dan operator. Satu proses terbuka per mahasiswa. |
| `enrollment_samples` | ID proses, ID permintaan unik per proses, posisi, indeks dan fitur sementara terenkripsi. Batasi duplikasi dan hapus fitur per sampel setelah agregasi. |
| `face_profiles` | Mahasiswa, referensi terenkripsi, versi model, preprocessing dan aturan penolakan, waktu aktivasi serta pencabutan. Indeks unik parsial untuk satu profil aktif per mahasiswa. |

Simpan kunci terpisah dari database dan repositori. Referensi menunggu persetujuan tetap nonaktif. Kunci baris mahasiswa saat menyetujui agar permintaan bersamaan tidak menggandakan profil. Pada registrasi ulang biasa, ganti profil lama secara atomik setelah persetujuan. Jika pemilik mencabut izin, hentikan penggunaan segera. Pencabutan tidak membuat atau mengubah riwayat absensi.

**Usulan masa berlaku untuk ditinjau tim** adalah undangan 24 jam, sesi pengambilan 15 menit dan antrean tinjauan 24 jam. Hapus data sementara saat batal, ditolak atau kedaluwarsa, termasuk lewat tugas pembersihan untuk browser yang ditutup mendadak. Hapus referensi aktif saat izin dicabut atau masa demo berakhir. Tetapkan tanggal akhir demo, jadwal kedaluwarsa backup dan prosedur penghapusan setelah pemulihan sebelum memakai data nyata.

## Syarat penggunaan model

Paket DL FINAL yang dipilih masih berupa classifier 31 kelas Kaggle. Programmer tidak melatih ulang dan tidak mengubah bobot. Programmer bersama pengguna perlu memvalidasi ekstraksi embedding, metode agregasi lintas sampel dan anggota ensemble, pencocokan satu lawan satu saat verifikasi, pencarian satu lawan banyak saat absensi, serta penolakan wajah asing. Jangan menggabungkan vektor antaranggota tanpa metode yang tervalidasi. Nilai ambang 0,0 dari laporan Kaggle tidak digunakan untuk aktivasi.

UAS-13A memeriksa kompatibilitas runtime CPU. UAS-13B menyerahkan metode tervalidasi, ambang dan hasil FAR/FRR. Jika tidak tersedia, batasi aplikasi ke simulasi dengan data sintetis. Jangan mengambil atau menyimpan biometrik sungguhan dalam simulasi.

## Urutan implementasi dan penerimaan

1. **UAS-15A** — Kontrak API, autentikasi operator, undangan dan skema sementara. Uji akses lintas mahasiswa, token dipakai bersamaan, kedaluwarsa dan penggunaan ulang.
2. **UAS-15B** — UI mahasiswa dan admin dengan simulasi lokal. Uji penolakan izin, pembatalan, pengiriman ulang, sampel buram, wajah kosong/ganda, progres dan verifikasi gagal. Pastikan kamera berhenti dan simulasi tidak membuat profil aktif sungguhan.
3. **UAS-15C** — Setelah UAS-15A/B dan UAS-13A/B, uji CPU dengan peserta yang setuju. Uji pergantian orang, pemetaan salah, versi tidak cocok, tinjauan ganda, penghapusan dan pendaftaran ulang. Pastikan tidak ada profil aktif tanpa seluruh pemeriksaan dan jumlah kehadiran tidak berubah.
4. **UAS-07** — Gunakan hanya profil aktif dan kompatibel untuk pemindaian absensi. Uji kembali penolakan serta satu catatan per mahasiswa per hari WITA pada PostgreSQL terisolasi.
