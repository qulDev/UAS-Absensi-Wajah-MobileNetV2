# Daftar tugas tim

PIC kosong berarti belum ada penanggung jawab. Ambil tugas berstatus Siap, isi PIC dan perbarui baris yang sama setiap kali status berubah. Gunakan ID baru untuk pekerjaan baru.

| Status | Kapan digunakan |
|---|---|
| Siap | Prasyarat tersedia dan pekerjaan bisa dimulai. |
| Dikerjakan | PIC telah mengambil tugas dan sedang mengerjakannya. |
| Terblokir | Ada kendala atau prasyarat yang belum terpenuhi. Catat cara melanjutkan pada baris tugas. |
| Ditunda | Pengerjaan dijeda karena prioritas. Catat langkah untuk melanjutkannya. |
| Ditinjau | Hasil dan bukti tes tersedia untuk diperiksa anggota lain. |
| Selesai | Kriteria terpenuhi dan hasil pemeriksaan dicatat di STATUS.md. |
| Dibatalkan | Tim sepakat menghentikan tugas. Pertahankan ID dan catat alasan serta ID pengganti bila ada. |

| ID | Pekerjaan | PIC | Status | Prasyarat atau kriteria selesai |
|---|---|---|---|---|
| UAS-11 | Publikasikan repo UAS di GitHub | Codex | Terblokir | Snapshot 48 file siap di branch `feat/uas-public-release`. CLI tidak bisa menghubungi `api.github.com` karena DNS gagal. Pulihkan koneksi dan autentikasi GitHub CLI, buat `UAS-Absensi-Wajah-MobileNetV2` sebagai publik, push branch dan verifikasi visibilitas. Lihat [status](STATUS.md). |
| UAS-10 | Siapkan Nginx dan panduan VPS Ubuntu | Codex | Ditinjau | [Panduan](../docs/DEPLOY-VPS.md) dan konfigurasi domain tersedia. Validasi Compose lulus. Periksa nginx -t, login, HTTPS dan endpoint saat pemasangan di VPS. Lihat [status](STATUS.md). |
| UAS-01 | Setup aplikasi dan Git bersama | — | Terblokir | Lockfile tersedia dan 3 tes unit lulus. Sisa pekerjaan memerlukan akses Docker Engine dan izin tulis Git untuk menguji kedua endpoint lewat Nginx serta menyediakan branch awal bagi tim. |
| UAS-02 | Audit dataset Kaggle | Codex | Selesai | [Audit dua kali](STATUS.md) atas 2.562 ID dan 31 kelas. Semua berkas terbaca. Ada 4 salinan ekstra di gambar asli dan 5 di Faces. |
| UAS-03 | Verifikasi training lokal | M. Rizqullah | Selesai | Uji inferensi MobileNetV2 lulus di RTX 4050 Laptop GPU melalui setup lokal. PyTorch 2.11.0+cu128 dan Torchvision 0.26.0+cu128. |
| UAS-04 | Rancang dan ambil dataset pribadi | Codex | Ditunda | Peserta pertama sudah mengumpulkan 80 foto. Saat dilanjutkan, ambil foto peserta lain dan relawan asing dengan persetujuan, lalu audit kualitas, duplikat dan jumlah tiap split. Lihat [panduan melanjutkan](../README.md#melanjutkan-pengumpulan-dataset-pribadi) dan [progres](STATUS.md). |
| UAS-05 | Bandingkan dua jalur MobileNetV2 | - | Terblokir | Jalur A menunggu UAS-04. Jalur B juga memerlukan UAS-05B. Validasi kedua jalur pada split sama, pilih ambang dan model, ekspor dan uji CPU. Uji akhir di UAS-08. |
| UAS-05A | Preprocessing dan pembagian Kaggle | Codex | Selesai | Manifest lokal memuat 1.478 latih dan 366 validasi dari 31 kelas. Seed, penyaringan dan hasil pemeriksaan tercatat di [STATUS.md](STATUS.md). |
| UAS-05B | Training perantara Kaggle | Codex | Selesai | Enam epoch selesai. Checkpoint epoch 4 mencapai 328/366 pada validasi Kaggle. Muat ulang GPU dan uji inferensi CPU lulus. Lihat [hasil](STATUS.md). |
| UAS-06 | Siapkan tampilan dan akses kamera | Codex | Ditinjau | [Implementasi dan uji Chrome simulasi](STATUS.md) tersedia. Verifikasi kamera fisik di laptop dan ponsel saat review. Integrasi prediksi mengikuti UAS-07. |
| UAS-07A | Siapkan API dan aturan absensi | - | Siap | Validasi format dan ukuran gambar, tangani kegagalan tanpa mencatat absensi, uji dengan prediksi simulasi. Uji SQL pada PostgreSQL terisolasi saat tersedia. |
| UAS-07 | Integrasikan model dan pencatatan absensi | - | Terblokir | Menunggu layanan lokal UAS-01, UAS-05, UAS-06 dan UAS-07A. Uji seluruh status, penolakan, request bersamaan dan pergantian hari WITA. |
| UAS-08 | Evaluasi akhir, demo dan laporan | - | Terblokir | Setelah UAS-05 dan UAS-07, evaluasi kedua jalur pada data uji terkunci. Sertakan metrik, keterbatasan, panduan reproduksi dan bukti demo sesuai [rencana](PLAN.md). |
| UAS-09 | Sinkronkan konteks tim dan aturan GitHub | Codex | Selesai | Dokumen saling terhubung, status sesuai bukti dan pengecualian Git diperiksa. |
