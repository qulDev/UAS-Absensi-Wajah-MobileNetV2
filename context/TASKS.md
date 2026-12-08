# Daftar tugas tim

PIC kosong berarti belum ada penanggung jawab. Ambil tugas berstatus Siap, isi PIC dan perbarui baris yang sama setiap kali status berubah. Gunakan ID baru untuk pekerjaan baru.

| Status | Kapan digunakan |
|---|---|
| Siap | Prasyarat tersedia dan pekerjaan bisa dimulai. |
| Dikerjakan | PIC telah mengambil tugas dan sedang mengerjakannya. |
| Terblokir | Ada kendala atau prasyarat yang belum terpenuhi. Catat cara melanjutkan pada baris tugas. |
| Ditinjau | Hasil dan bukti tes tersedia untuk diperiksa anggota lain. |
| Selesai | Kriteria terpenuhi dan hasil pemeriksaan dicatat di STATUS.md. |
| Dibatalkan | Tim sepakat menghentikan tugas. Pertahankan ID dan catat alasan serta ID pengganti bila ada. |

| ID | Pekerjaan | PIC | Status | Prasyarat atau kriteria selesai |
|---|---|---|---|---|
| UAS-01 | Setup aplikasi dan Git bersama | — | Terblokir | Lockfile tersedia dan 3 tes unit lulus. Sisa pekerjaan memerlukan akses Docker Engine dan izin tulis Git untuk menguji kedua endpoint lewat Nginx serta menyediakan branch awal bagi tim. |
| UAS-02 | Audit dataset Kaggle | — | Siap | Dataset tersedia di `datasets/` pada root proyek. Catat struktur, kelas, distribusi, file rusak dan duplikat. Simpan ringkasan agregat tanpa foto. |
| UAS-03 | Verifikasi training lokal | M. Rizqullah | Selesai | Uji inferensi MobileNetV2 lulus di RTX 4050 Laptop GPU melalui setup lokal. PyTorch 2.11.0+cu128 dan Torchvision 0.26.0+cu128. |
| UAS-04 | Rancang dan ambil dataset pribadi | — | Siap | Dapatkan persetujuan peserta, ambil foto di beberapa sesi dan pisahkan sesi untuk latih, validasi, dan uji. Catat jumlah per split tanpa menyimpan identitas atau foto di Git. |
| UAS-05 | Training dan evaluasi MobileNetV2 | — | Terblokir | UAS-03 selesai. Menunggu UAS-02 dan UAS-04. Bandingkan dua jalur transfer learning dengan split yang sama. Laporkan metrik dan hasil penolakan wajah asing. |
| UAS-06 | Siapkan tampilan dan akses kamera | — | Siap | Preview berjalan, penolakan izin ditangani dan kamera berhenti saat keluar. Integrasi prediksi mengikuti UAS-07. |
| UAS-07 | Integrasikan model dan pencatatan absensi | — | Terblokir | Menunggu setup API dan model teruji. Validasi kasus Hadir, Sudah Absen, Tidak Dikenali, dan deduplikasi pada tanggal WITA. |
| UAS-08 | Siapkan demo dan laporan | — | Terblokir | Menunggu alur absensi teruji. Siapkan demo lokal dan laporan eksperimen. Uji server jika target VPS tersedia dan deployment disetujui. |
| UAS-09 | Sinkronkan konteks tim dan aturan GitHub | Codex | Selesai | Dokumen saling terhubung, status sesuai bukti dan pengecualian Git diperiksa. |
