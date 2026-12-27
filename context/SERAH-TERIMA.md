# Daftar pekerjaan tersisa dan serah terima tim ML

**26 Desember 2026 (WITA) | Kelompok 2 | Acuan:** [rencana](PLAN.md), [daftar tugas](TASKS.md), [status](STATUS.md).

## Prioritas 1 — untuk tim ML

**Pembaruan 27 Desember 2026 WITA:** UAS-13D menguji YuNet sebagai detektor offline sebelum UAS-13B tanpa SFace atau perubahan bobot MobileNetV2. Paket peserta mengikat checksum ONNX, runtime dan konfigurasi crop; referensi dan ambang divalidasi ulang untuk crop baru.

**Keputusan 27 Desember 2026 WITA:** UAS-13B kini dikerjakan programmer bersama pengguna tanpa menunggu tim ML. Checklist berikut tetap berlaku; tim ML tetap menangani bukti training historis dan pembanding akademik.

Paket DL R1 FINAL yang diterima sudah dapat diaudit. Referensi uji Kaggle berisi 347/387 prediksi benar (89,66%) dengan macro F1 0,8902. Model berisi 31 kelas Kaggle dan ambang 0,0. Tidak tersedia sampel wajah asing pada kalibrasi dan uji tersebut. Angka ini belum membuktikan pengenalan peserta UAS atau penolakan wajah asing.

| ID | Yang perlu dikerjakan | Bukti yang diserahkan kepada programmer |
|---|---|---|
| UAS-13B | Validasi metode pengenalan peserta dengan tiga bobot asli DL R1 FINAL. Usulan ekstraksi fitur tanpa training memerlukan penetapan layer, dimensi, normalisasi, cara membuat referensi dari beberapa sampel dan agregasi antaranggota ensemble. Jangan mengganti atau melatih ulang model. Jika kriteria tidak terpenuhi, laporkan dan minta keputusan pengguna. | Versi kandidat, bobot asli, SHA-256 tiap anggota, konfigurasi dan fungsi inferensi yang bisa dipanggil tanpa notebook training. Jangan memetakan kelas Kaggle ke mahasiswa. |
| UAS-04, UAS-13B | Jika data peserta belum cukup, kumpulkan dengan persetujuan dan kode internal. Pisahkan sesi latih1, latih2, validasi dan uji sebelum augmentasi. Pisahkan orang asing validasi dan uji. Audit kualitas, duplikat, label dan jumlah. | Ringkasan agregat tiap split, protokol pengambilan, kualitas, dan catatan batas izin. Simpan foto dan identitas secara privat. |
| UAS-13B, UAS-15C | Uji proses registrasi untuk satu identitas: pembuatan referensi, verifikasi 1:1, penolakan orang berbeda, serta identifikasi 1:N terhadap kumpulan peserta aktif. Jelaskan kapan referensi lama perlu diganti. | Fungsi atau contoh penggunaan untuk membuat referensi, verifikasi dan identifikasi; tipe, dimensi, versi dan cara mengikat referensi ke model; input/output uji berizin melalui jalur privat. |
| UAS-13B | Kalibrasi penolakan wajah asing dan aturan keputusan antarframe pada validasi. Uji tanpa wajah, lebih dari satu wajah, wajah asing, hasil tidak stabil, dan hasil cocok. Bekukan model/aturan sebelum evaluasi uji. | Ambang dan arti skor, jumlah frame dan aturan kestabilan, metode deteksi/crop, accuracy, macro F1, confusion matrix, FAR, FRR, coverage, jumlah sampel dikenal/asing dan keterbatasan. Hindari klaim anti-pemalsuan tanpa pengujian khusus. |
| UAS-13A | Reproduksi Keras asli DL R1 telah lulus di laptop pengguna. Catat lingkungan uji untuk pengulangan oleh tim (Python 3.12, Windows x64, TensorFlow 2.22.0 dan Keras 3.15.1). | Daftar versi dan prosedur instalasi serta hasil uji muat bobot. Validasi tiap anggota, ensemble dan kecocokan 387 prediksi terkunci telah lulus. Jangan mengubah bobot atau split untuk menyesuaikan hasil uji. |
| UAS-13B | Uji kandidat peserta pada CPU tanpa GPU dalam lingkungan yang dapat dipakai API/server. | Waktu muat, latensi per permintaan setelah warmup (median dan p95, jumlah percobaan dan spesifikasi mesin), kebutuhan memori, versi dependensi, bentuk tensor dan contoh respons. |
| UAS-08, UAS-05 | Rapikan bukti eksperimen akademik, grafik, metode dan keterbatasan sesuai proposal. A/B PyTorch ditangani tim ML jika diperlukan untuk laporan. | Laporan agregat yang membedakan hasil Kaggle, peserta, dan orang asing. Jangan membandingkan skor dari split berbeda seolah-olah setara. A/B tidak menjadi penghalang integrasi kandidat peserta yang telah lulus. |

Calon ekstraktor fitur [dl_features.py](../backend/app/dl_features.py) tersedia untuk diuji tim ML di environment Keras yang sudah terpasang. Masukan crop wajah terpreproses oleh `dl_inference.preprocess`, keluaran N x 3 x 2 x 512 (anggota dan view terpisah). Pilih aturan agregasi dan referensi hanya berdasarkan validasi peserta, termasuk relawan asing dan crop; jangan memilih dari uji. Audit struktur lokal menemukan 80 file foto pada satu folder dengan empat sesi, tanpa relawan asing. Pengguna kemudian mengizinkan pilot deskriptif koleksi lama satu peserta (latih2/validasi); hasil tersedia di STATUS.md. Tidak boleh dipakai untuk kalibrasi penuh, isi sesi uji lama tetap tertutup. Koleksi pilot-r1 baru tidak ditemukan saat pemeriksaan metadata terbaru, sehingga perlu konfirmasi lokasi dan peserta/relawan tambahan untuk UAS-13B. Pratinjau privat VPS telah dipasang menurut pengguna; pengujian publik lengkap belum dikonfirmasi. Fokus kembali ke pengembangan lokal tanpa inferensi peserta.

PIC validasi kini programmer bersama pengguna. Ketersediaan peserta/relawan baru dan persetujuan masih perlu dikonfirmasi; lihat [TASKS.md](TASKS.md).

Preflight CPU UAS-13C lulus: 35,29 detik verifikasi dan muat; 10 iterasi setelah 2 warmup, median 1.914,69 ms dan p95 2.316,68 ms. Dapat diulang melalui [README](../README.md). Hanya pola sintetis, bukan validasi peserta atau latensi absensi lengkap.

Evaluator kandidat offline UAS-13B tersedia di [participant_pilot.py](../backend/app/participant_pilot.py), termasuk audit, pilot satu peserta, kalibrasi validasi serta uji dengan kunci yang tidak boleh ditimpa. Referensi dan skor diproses di memori; laporan agregat dan kunci privat saja. Pemilihan metode dan ambang nyata tetap memerlukan data baru, kriteria disepakati sebelum validasi dan bukti antarframe fisik. Lihat [README](../README.md#evaluasi-kandidat-peserta-dl-r1-uas-13b).

## Paket yang dibutuhkan programmer

- [ ] Model terpilih, seluruh anggota jika ensemble, checksum dan konfigurasi versi yang cocok.
- [ ] Instruksi lingkungan CPU dan dependensi runtime, tanpa training.
- [ ] Kontrak inferensi: input RGB, deteksi satu wajah, crop, resize, normalisasi, output, kode hasil dan arti skor.
- [ ] Cara membuat, memverifikasi, memakai dan mengganti referensi peserta yang kompatibel dengan versi model.
- [ ] Ambang validasi wajah asing, aturan keputusan stabil, pemetaan kode peserta dan laporan uji terkunci.
- [ ] Contoh uji privat dan ringkasan hasil CPU agar programmer dapat mereproduksi keluaran.

Model, foto, referensi/embedding, manifest per foto, prediksi individual dan data persetujuan hanya dibagikan melalui jalur privat yang disepakati tim. Repo hanya menerima kode, konfigurasi contoh, tes sintetis dan metrik agregat yang sudah diperiksa [sesuai aturan](GITHUB.md).

## Prioritas 2 — untuk programmer

| ID | Pekerjaan tersisa | Kriteria penerimaan |
|---|---|---|
| UAS-01 | Pulihkan akses Git dan Docker Engine ketika tersedia. | Health dan ready lewat Nginx telah lulus di browser; sinkronisasi HEAD dan akses tulis Git masih perlu dituntaskan. Tidak menghapus volume. |
| UAS-15A, UAS-07B | Verifikasi database sudah lulus melalui terminal pengguna; tidak perlu diulang kecuali skema atau aturan transaksi berubah. | 46 tes backend lulus tanpa skip, termasuk 17 tes PostgreSQL terisolasi. Pertahankan migrasi 002/003 dan data volume lokal. |
| UAS-15B, UAS-06, UAS-06A | Review UI login, register, persetujuan, scan dan riwayat. | Uji desktop/HP, akses kamera ditolak, coba lagi, penghentian track dan interaksi. Kamera fisik diuji pengguna setelah deploy privat yang diizinkan. |
| UAS-13A | Selesai: adapter Keras asli berhasil dijalankan pengguna. | Validasi tunggal dan ensemble cocok dengan referensi; 387/387 label prediksi ulang cocok, confidence maksimum berbeda tidak lebih dari 0,0001 dan confusion matrix identik. Hasil uji pengguna memenuhi kriteria; selisih confidence maksimum 0,00000277. |
| UAS-15C | Integrasikan metode registrasi nyata dari paket peserta yang lolos penerimaan. | Undangan terikat mahasiswa, persetujuan, pengambilan manual, verifikasi dan persetujuan admin, pencabutan/penghapusan. Registrasi tidak mencatat hadir. |
| UAS-07, UAS-07C | Hubungkan inferensi peserta dan akses produksi ke API. | Backend menentukan identitas dan waktu. Wajah asing, tidak stabil atau model gagal tidak tercatat. Satu mahasiswa satu hari WITA. Riwayat hanya sesuai hak akses. |
| UAS-08 | Integrasikan dan uji seluruh aplikasi, siapkan demo/laporan, review dengan tim. | Bukti FE/BE, pengujian integrasi dan hasil nyata setelah izin. Status dan keterbatasan sesuai data sebenarnya. |
| UAS-10A, UAS-11 | Rilis privat dan publikasi kode hanya setelah izin pengguna dan review. | Target dan commit diperiksa, backup/rollback, HTTPS, kontrol akses, health/ready, pembatasan permintaan, tidak ada data pribadi di Git atau image. Router simulasi tidak aktif di server. |

## Yang sudah tersedia

- Alur registrasi dan absensi contoh dengan data sintetis, mode memory, navigasi admin dan riwayat WITA. Belum ada pengenalan atau absensi nyata.
- Migrasi 002/003 dan pengujian SQL tersedia. Eksekusi PostgreSQL terisolasi lulus di terminal pengguna, meski akses pipe Docker agen masih ditolak.
- Uji backend terakhir dari terminal pengguna: 46 lulus tanpa skip, termasuk 17 tes PostgreSQL serta delapan tes adapter DL.
- Uji frontend terakhir: 15 lulus, typecheck dan build lulus; tes HTTP integrasi build produksi dan mode server lulus. Halaman utama/login build Docker sebelumnya diperiksa desktop dan 390 px. Visual dan interaksi build terbaru masih perlu diperiksa.
- Audit lokal Keras: tiga arsip ZIP asli lolos CRC dan kontrak bentuk, 2.562 entri unik manifest, tidak ada grup lintas split, metrik tersimpan dan confusion matrix konsisten. Inferensi TensorFlow asli telah lulus di CPU; 387/387 prediksi ulang cocok (347 benar), macro F1 0,8902. Tidak ada training atau perubahan bobot.

**Urutan berikutnya:** programmer dan pengguna menyiapkan UAS-13B dengan bobot asli yang telah lulus UAS-13A. UAS-16A lulus 58 tes PostgreSQL dari pengguna. UAS-16B/C dan UAS-07C telah diimplementasikan; review UI dan pengujian PostgreSQL riwayat terbaru masih diperlukan. Preflight teknis UAS-13C tidak menggantikan validasi peserta. Integrasi registrasi/absensi nyata menunggu paket peserta dan penerimaan teknis tersebut. Rilis ke server membutuhkan izin terpisah.
