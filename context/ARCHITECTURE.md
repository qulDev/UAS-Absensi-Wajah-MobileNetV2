# Arsitektur dan teknologi

## Alur yang tersedia

Halaman utama meminta akses video saat pengguna memilih **Aktifkan kamera**. Pratinjau diputar lewat `MediaStream` di browser tanpa merekam atau mengunggah gambar. Stream dilepas saat tombol berhenti ditekan, tab disembunyikan atau halaman ditutup. Pemeriksaan `/api/ready` berjalan terpisah.

[Training Kaggle](../machine-learning/train_kaggle.py) memakai manifest lokal, bobot ImageNet dan preprocessing bersama. Checkpoint terbaik dipilih berdasarkan accuracy validasi dengan loss sebagai pemecah seri. Konfigurasi, hasil validasi dan kurva tersimpan di folder hasil lokal. Checkpoint ini menjadi bobot awal jalur B untuk fine-tuning peserta.

[Persiapan Kaggle](../machine-learning/prepare_kaggle.py) mencocokkan gambar asli dan pasangan Faces berdasarkan metadata, mengelompokkan SHA-256 serta dHash, lalu menghasilkan manifest latih dan validasi lokal. [Preprocessing](../machine-learning/preprocessing.py) menyediakan crop tunggal OpenCV dari gambar RGB, resize dengan sisi pendek 232 piksel, center crop 224 dan normalisasi ImageNet untuk digunakan oleh training dan inferensi.

[Audit Kaggle](../machine-learning/audit_kaggle.py) membaca CSV berakhiran .xls dan memeriksa kedua folder gambar. [Pengambilan foto](../machine-learning/capture.py) memakai OpenCV lokal setelah konfirmasi persetujuan. Spasi menyimpan frame mentah ke `machine-learning/datasets/<kode>/<sesi>/`. Dua sesi latih, validasi dan uji dipisahkan sejak pengambilan. Relawan asing hanya mengikuti satu split. Pemeriksaan jumlah wajah dilakukan terpisah sebelum training.

Browser membuka Next.js melalui Nginx. Tombol **Periksa koneksi** memanggil `/api/ready`. FastAPI menggunakan psycopg untuk memeriksa akses ke tabel PostgreSQL. Endpoint `/api/health` memeriksa proses API. Pengujian integrasi mengikuti [status terakhir](STATUS.md).

| Komponen | Teknologi dan fungsi | Acuan |
|---|---|---|
| Antarmuka | Next.js App Router, React, TypeScript, Tailwind CSS dan Bun. Framer Motion, Lucide, TanStack Query dan Recharts tercantum sebagai dependensi. shadcn/ui ditambahkan sesuai kebutuhan. | [Manifest UI](../frontend/package.json) |
| API | Python 3.12, FastAPI, Uvicorn, psycopg 3. Backend menentukan identitas, waktu dan izin akses. | [Endpoint](../backend/app/main.py) dan [dependensi](../backend/requirements.txt) |
| Penyimpanan | PostgreSQL 17, SQL langsung tanpa ORM. Tabel students dan attendance memakai indeks unik mahasiswa per tanggal Asia/Makassar. | [SQL awal](../backend/sql/001_init.sql) |
| Laptop | Docker Compose dan Nginx pada 127.0.0.1:8080, database attendance | [Compose lokal](../compose.yaml) |
| VPS | Target awal Ubuntu 4 vCPU/8 GB dengan Compose terpisah pada 127.0.0.1:8180, database attendance_server. Nginx container meneruskan /api/ ke FastAPI dan rute lain ke Next.js. | [Compose server](../compose.server.yaml) |
| Demo privat (konfigurasi tersedia, belum diterapkan) | Cloudflare Full (strict) ke uas.mrizqullah.my.id. Nginx host memeriksa login tim, membatasi permintaan dan ukuran unggahan 2 MiB, lalu meneruskan trafik ke port 8180 tanpa header Authorization. | [Nginx host](../infrastructure/nginx/uas.mrizqullah.my.id.conf) dan [panduan](../docs/DEPLOY-VPS.md) |

## Kompatibilitas model untuk UAS-12

[Rencana Keras](PLAN.md#penyesuaian-hasil-training-keras) memakai DL R1 dari tim ML. Programmer bertanggung jawab atas integrasi inferensi, FE, BE, database dan deployment. Sumber bobot integrasi tetap tiga anggota asli `FINAL_ENS_SEED_TTA` dari tim ML, tanpa model pengganti, fine-tuning atau training ulang. Pengenalan peserta memerlukan metode tambahan tervalidasi yang memakai bobot asli; penggunaan sebagai ekstraktor fitur masih usulan. A dan B hanya menjadi referensi akademik. API lokal melayani simulasi registrasi, absensi dan riwayat tanpa inferensi.

| Artefak | Masukan dan pengolahan | Keluaran Kaggle |
|---|---|---|
| PyTorch `best.pth` | Gambar asli dalam RGB, satu wajah OpenCV dengan margin 15%, sisi pendek 232, center crop 224, bagi 255 dan normalisasi mean/std ImageNet. Tensor per batch NCHW. | `state_dict` torchvision, classifier linear dengan 31 logit. |
| Keras DL R1, `FINAL_20261225_124828` | Foto `Faces` sudah dipotong. Koreksi EXIF, RGB, resize bilinear Pillow 224 × 224, `float32` NHWC dan `x / 127.5 - 1` di luar model. | MobileNetV2, global average pooling, Dense 512 ReLU, dropout 0,5 dan softmax 31 kelas. Prediksi FINAL menggabungkan tiga model FT60. |
| Keras `hasil_faces` FT06 pada audit lama | NHWC 224 × 224 × 3, tanpa layer `Rescaling`. Normalisasi eksternal run lama perlu konfirmasi. | Global average pooling, Dense 512, dropout 0,5 dan 31 keluaran softmax. |
| Keras `hasil_absensi/20261223_012200` pada audit lama | EXIF, RGB, bilinear Pillow 224 × 224 dan `mobilenet_v2.preprocess_input` eksternal. | Dense 512, dropout 0,5 dan 31 keluaran softmax. Bobot IMP02_FT untuk split tersebut tidak tersedia. |
| Keras `hasil_model` pada audit lama | NHWC 224 × 224 × 3. Input bernama `image_rgb_0_255`. Layer `Rescaling` di model menghitung `x / 127.5 - 1`. | Global average pooling, Dense 256, dropout 0,35 dan 31 keluaran softmax. |

Dalam [paket DL](STATUS.md#audit-paket-dl), ikat run, manifest, urutan `class_names` dan anggota `ensemble_members` dari konfigurasi tingkat teratas. Resolusi path dimulai dari direktori FINAL. Untuk setiap anggota, rata-ratakan probabilitas asli dan cermin horizontal. Rata-ratakan hasil ketiga anggota. File `faces_mobilenetv2_best.keras` hanya berisi seed 123. Jangan memilih direktori terbaru secara otomatis atau mengambil bobot dari [run lain](STATUS.md#verifikasi-notebook-colab) berdasarkan nama file.

`torch.load` di [training PyTorch](../machine-learning/train_kaggle.py) membaca checkpoint PyTorch. Arsip `.keras` berisi konfigurasi dan bobot HDF5. Mengganti ekstensi atau menyalin urutan kelas tidak menyamakan kedua implementasi. Pertahankan dependensi training di luar [image API](../backend/Dockerfile).

## Registrasi lokal

Next.js menyediakan halaman simulasi admin di `/login` dan `/students`, serta halaman mahasiswa di `/register`. [Router simulasi](../backend/app/registration.py) memakai satu operator lokal dan sesi terpisah untuk mahasiswa. [Penyimpanan](../backend/app/demo_store.py) memakai memori dengan kunci satu proses atau [PostgreSQL](../backend/sql/002_registration_demo.sql) dengan kunci baris mahasiswa sintetis. Lihat [kontrak simulasi](REGISTRASI.md#implementasi-lokal). Mode server tidak mendaftarkan router ini. Halaman utama hanya menampilkan tautan simulasi ketika `REGISTRATION_DEMO=1` di frontend dan `APP_ENV` bukan `server`; layout simulasi memakai gerbang yang sama. Compose server menetapkan `APP_ENV=server` untuk frontend dan backend. Mode biasa tetap menyediakan pratinjau tanpa pencatatan.

## Alur yang direncanakan

[Registrasi wajah](REGISTRASI.md) mendahului absensi. FastAPI mengikat sesi undangan ke mahasiswa, mencatat persetujuan dan memeriksa sampel manual. Profil baru melewati verifikasi 1:1 dan tinjauan admin. Pencarian 1:N saat absensi hanya memakai profil aktif yang kompatibel. Jalur registrasi tidak menulis ke tabel kehadiran. Prototipe HTML berdiri sendiri dan tidak mengakses kamera atau server.

[Kontrak API simulasi](PLAN.md#kontrak-api-simulasi-yang-tersedia) memisahkan pemindaian dan riwayat. FastAPI memakai sesi operator lokal, memvalidasi JPEG/PNG dan hanya menerima pola sintetis buatan server. Tiga hasil berurutan menjadi keputusan simulasi. Penyimpanan memeriksa kembali status pendaftaran contoh, mencatat di memori atau tabel demo_attendance dan mengembalikan riwayat hari WITA. Fungsi SQL terpisah memakai indeks unik harian. API server tidak menyediakan simulasi dan tidak mencatat absensi riil. Next.js menyediakan pemindaian sintetis pada /attendance dan riwayat contoh pada /history. Klien TypeScript memeriksa respons simulation=true, mengirim hanya bingkai buatan server dan membatasi satu operasi aktif; penghentian membatalkan pengambilan/unggahan, mengabaikan respons lama dan meminta server menutup sesi. Riwayat memakai tanggal WITA dan hanya menampilkan baris dari API. Uji fisik, autentikasi produksi dan [kontrak peserta](PLAN.md#kontrak-api-yang-diusulkan) menunggu tahap berikutnya.

1. Gunakan satu representasi per ID [dataset Kaggle](https://www.kaggle.com/datasets/vasukipatel/face-recognition-dataset). Audit foto pribadi secara terpisah. Augmentasi hanya untuk data latih.
2. Programmer melalui UAS-13A memverifikasi bobot asli pada runtime Keras CPU dan mencocokkan keluaran referensi. Tim ML bertanggung jawab atas evaluasi model. [Audit CPU](STATUS.md#audit-paket-dl) di PyTorch hanya memeriksa kesesuaian prediksi. Tidak ada training ulang dalam integrasi.
3. Tim ML melalui UAS-13B menyerahkan paket pengenalan peserta dan cara inferensi tervalidasi. Programmer membuat adapter backend yang memakai model dan preprocessing sesuai paket. Antarmuka internal memberi status pengenalan, kode peserta yang dikenali dan skor terkalibrasi. Server memvalidasi hasil. Jangan mencampur embedding antarversi atau seed.
4. Versi model mengikat bobot, transformasi masukan, urutan label, referensi, ambang dan aturan kestabilan. Muat paket peserta privat di CPU dari lokasi hanya-baca di luar image. Verifikasi jumlah kelas, dimensi, versi dan pemetaan ke `students.id`. Jika verifikasi gagal, hentikan pemindaian tanpa menulis ke database. Pertahankan `/api/health` untuk proses dan `/api/ready` untuk database.
5. UAS-07A menggunakan prediksi simulasi. UAS-07 menggantinya dengan model peserta yang lolos uji. Usulan `POST /api/attendance/scan` menerima frame dan pengenal sesi dari server. Server memeriksa izin, ukuran dan format, melakukan decode, mensyaratkan satu wajah lalu menerapkan preprocessing versi model. Hanya server yang menentukan identitas, skor dan waktu.
6. Terapkan metode identitas, penolakan dan kestabilan yang diserahkan tim ML pada sesi yang sama. Hapus akumulasi prediksi ketika wajah hilang, ganda, berubah atau sesi berakhir. Gunakan hasil stabil untuk pencatatan tunggal per hari WITA. Bedakan kegagalan teknis dari Hadir, Sudah Absen dan Tidak Dikenali. Jangan menyimpan frame secara default.

Build API saat ini hanya mencakup `backend/`. Usulan menggunakan adapter inferensi Keras CPU di backend FastAPI dengan dependensi runtime dari paket tim ML. Uji dahulu di lingkungan terpisah sebelum mengunci dependensi image API. Model dimuat dari lokasi privat hanya-baca di luar image. Tidak perlu layanan ML terpisah kecuali ada kebutuhan kompatibilitas yang terbukti.

Mode `setup-local.ps1 -VerifyKeras` memakai environment CPU terpisah di `.venv/keras-dl`. Setup aplikasi standar tidak memasang PyTorch. Opsi `-IncludeTraining` hanya untuk eksperimen akademik. Pemeriksaan SHA-256 mengikat ketiga arsip ke salinan FINAL lokal sebelum audit atau pemuatan.

Adapter evaluasi lokal [dl_inference.py](../backend/app/dl_inference.py) membaca konfigurasi FINAL, memeriksa integritas arsip dan kontrak tensor, manifest, grup split serta konsistensi metrik referensi. Mode `--audit-only` tidak memuat bobot atau melakukan inferensi. Mode reproduksi CPU mensyaratkan TensorFlow 2.22.0 dan Keras 3.15.1, menormalkan gambar Faces, membandingkan validasi tiap anggota tanpa TTA dan ensemble dengan TTA sebelum menjalankan uji terkunci. Dependensi [requirements-keras.txt](../backend/requirements-keras.txt) dipasang terpisah. Reproduksi CPU pada versi runtime asli telah lulus berdasarkan [hasil uji pengguna](STATUS.md#reproduksi-keras-asli-lulus). Adapter ini belum dipanggil dari endpoint dan tidak mencatat kehadiran. [Calon ekstraktor fitur](../backend/app/dl_features.py) memakai tiga bobot FINAL terverifikasi SHA-256, model tanpa training dan keluaran Dense 512 untuk crop RGB dengan preprocessing Keras asli. Tensor N x 3 x 2 x 512 menjaga seed dan view asli/cermin terpisah. Tidak memiliki pencocokan identitas, agregasi referensi, ambang atau penyimpanan; perlu validasi tim ML sebelum integrasi. Tidak ada perubahan image API.

Detail versi mengikuti manifest dan [lockfile frontend](../frontend/bun.lock). Paket yang tercantum di manifest masih perlu diverifikasi pada setiap mesin.
