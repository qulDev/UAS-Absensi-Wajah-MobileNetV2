# UAS Deep Learning | Kelompok 2

## Tujuan dan batas proyek

Bangun sistem absensi wajah melalui kamera laptop dengan transfer learning MobileNetV2. Prioritaskan bukti eksperimen, pengenalan pengguna terdaftar, penolakan wajah asing, lalu pencatatan kehadiran. Gunakan bahasa Indonesia untuk dokumentasi dan UI. Pertahankan nama teknis yang lazim di kode.

- Acuan metode dan keluaran adalah proposal. Daftar terbaru dari pengguna menggantikan daftar lama di PDF. Empat anggota saat ini adalah Andrian Wahyu Syahputra, M. Rizqullah, Baiq Fadilatul Islamiah, dan M. Sulthan. Jangan jadikan daftar ini seed otomatis atau konstanta jumlah kelas.
- Bedakan fitur yang direncanakan, diimplementasikan, dan telah diuji. Jangan isi tampilan dengan metrik training atau data kehadiran rekaan.
- Untuk perubahan kode baca [karpathy-guidelines](skills/karpathy-guidelines/SKILL.md). Untuk desain UI baca juga [frontend-design](skills/frontend-design/SKILL.md). Periksa status Git sebelum bekerja, pertahankan perubahan pengguna, dan batasi perubahan pada tugas terkait.

## Struktur dan tanggung jawab

- `frontend/` memakai Next.js App Router, TypeScript strict, Tailwind CSS dan Bun. Gunakan Motion untuk animasi yang membantu pengguna, hormati reduced motion. Tambahkan komponen shadcn/ui sesuai kebutuhan. Gunakan URL relatif `/api/`. Sediakan status memuat, kosong, gagal, izin kamera ditolak, dan coba lagi. Hentikan semua track kamera saat halaman ditutup atau pemindaian dihentikan.
- `backend/` memakai FastAPI dan psycopg 3. Validasi input, ukuran dan format gambar. Backend menentukan identitas, waktu dan hak akses. Jangan mempercayai NIM, skor atau status kehadiran yang dikirim browser. Pertahankan `/api/health` untuk proses dan `/api/ready` untuk kesiapan database. Jangan mengembalikan detail exception ke klien.
- `machine-learning/` menangani EDA, training, evaluasi dan ekspor oleh tim ML. Python 3.12, PyTorch, torchvision dan RTX 4050 tetap menjadi referensi eksperimen lokal. Programmer bertanggung jawab atas FE, BE, database, integrasi inferensi dan DevOps. Jangan mengulang training atau mengubah bobot dalam lingkup integrasi. Pisahkan dependensi training dari image API.
- Keputusan terbaru 27 Desember 2026 WITA: lanjutkan MobileNetV2 dengan YuNet sebagai kandidat detektor (UAS-13D); tanpa SFace. Verifikasi ONNX resmi, checksum, runtime dan crop; validasi ulang referensi/ambang sebelum integrasi. Jangan ubah preprocessing training historis; UAS-18 YuNet + SFace dijeda, branch `feat/yunet-sface` tetap ada tetapi tidak digunakan atau dihapus. Sumber model pengenalan identitas tetap tiga bobot FINAL asli; YuNet hanya kandidat detektor. Jangan deploy tanpa permintaan.
- Untuk [rencana Keras](context/PLAN.md#penyesuaian-hasil-training-keras), verifikasi DL R1 dengan bobot asli di lingkungan terpisah sesuai preprocessing pembuat. Pisahkan FT06 lama dari R1. Simpan paket `machine-learning/DL/` di luar Git dan image Docker. Sumber bobot integrasi ditetapkan pengguna: hanya tiga anggota asli DL R1 `FINAL_ENS_SEED_TTA`, tanpa model pengganti, fine-tuning atau training ulang. Atas keputusan pengguna 27 Desember 2026 WITA, programmer (Codex) bersama pengguna mengambil validasi metode peserta UAS-13B dengan bobot tersebut; tim ML tetap menangani training historis dan pembanding A/B akademik bila diperlukan, bukan sebagai pengganti model integrasi. Jika kriteria penerimaan tidak terpenuhi, minta keputusan pengguna sebelum mengubah lingkup. Programmer memverifikasi dan mengintegrasikan kandidat yang telah lolos uji. Jangan gunakan classifier Kaggle untuk absensi. Model peserta harus lulus kalibrasi penolakan pada validasi dan uji inferensi CPU sebelum integrasi.
- `compose.yaml` dan `infrastructure/nginx/` menyediakan akses lokal melalui http://localhost:8080. Database hanya pada jaringan internal Compose. Sebelum membuka ke publik, siapkan HTTPS, autentikasi, otorisasi, batas unggahan, dan pembatasan permintaan.

## Database dan absensi

- Ikuti [rancangan registrasi](context/REGISTRASI.md) dan [rencana browser HP](context/PLAN.md#registrasi-lewat-hp). UAS-15D memprioritaskan browser HP, pemicu manual, pratinjau tanpa unggahan dan pengujian sintetis terpisah sebelum UAS-15C. Pisahkan pendaftaran dan pencatatan kehadiran. Gunakan undangan terikat mahasiswa, persetujuan eksplisit, pengambilan manual, verifikasi dan persetujuan admin sebelum aktivasi. Jangan mengambil biometrik nyata dalam simulasi. Lindungi token, referensi dan data persetujuan dari log, Git dan image.

- UAS-15A/B hanya menerima simulasi sintetis melalui REGISTRATION_DEMO lokal. Gunakan satu proses API. Mode memory sementara untuk uji tanpa Docker. Mode postgres memakai migrasi 002 dan 003. UAS-07A menerima hanya bingkai sintetis buatan server dan menyimpan hasil contoh di demo_attendance atau memori. Jangan aktifkan router simulasi di server atau gunakan data demo untuk inferensi. Frontend hanya menampilkan akses dan halaman simulasi jika REGISTRATION_DEMO=1 dan APP_ENV bukan server; mode server di Compose menetapkan APP_ENV=server pada frontend dan backend. Tabel attendance hanya diuji dengan data sintetis pada PostgreSQL terisolasi sampai UAS-07 siap.

- PostgreSQL dengan SQL langsung. Jangan gunakan ORM, query builder atau migrasi berbasis ORM. Gunakan placeholder %s dan parameter terpisah untuk nilai. Gunakan daftar izin untuk nama kolom dinamis.
- UAS-15D adalah simulasi berbasis akun lokal, terpisah dari UAS-15A/B, dengan `ACCOUNTS_ENABLED=1`, `MOBILE_ENROLLMENT_DEMO=1` dan APP_ENV bukan server. Hanya akun mahasiswa aktif NIM TEST-* beridentitas rekaan. Migrasi 005 menyimpan proses contoh saja. Jangan kirim foto, frame, fitur, skor atau data biometrik; keputusan disetujui_demo tidak mengaktifkan profil dan tidak menulis kehadiran. Pratinjau kamera fisik berdiri sendiri tanpa unggahan.
- Simpan perubahan skema sebagai SQL bernomor berurutan di `backend/sql/`. Pertahankan migrasi yang sudah diterapkan. Dokumentasikan cara menerapkan SQL pada volume lama. Jangan menghapus volume untuk memperbarui skema.
- Simpan waktu sebagai timestamptz. Satu mahasiswa hanya boleh absen sekali per hari kalender Asia/Makassar. Pertahankan indeks unik dan gunakan INSERT ... ON CONFLICT DO NOTHING RETURNING agar dua request bersamaan tidak membuat duplikat. Bedakan Hadir, Sudah Absen dan Tidak Dikenali.
- Jangan mencatat kehadiran saat wajah tidak ada, lebih dari satu, tidak dikenal, hasil tidak stabil, atau model gagal. Uji duplikasi bersamaan dan pergantian hari WITA.
- UAS-19: UI kiosk dan admin menghentikan kamera dan sesi pemindaian segera setelah hasil `hadir` atau `sudah_absen`; tampilkan hasil terakhir sampai pemindaian baru dimulai secara manual.
- Koreksi riwayat UAS-19 hanya untuk admin terautentikasi dengan konfirmasi UI dan header aksi: hapus satu catatan berdasarkan ID `attendance`, bukan NIM. Jangan menghapus data mahasiswa, profil wajah atau catatan lain; mahasiswa tetap baca saja.
- UAS-20: aksi terpisah Hapus mahasiswa hanya untuk admin terautentikasi dengan header aksi dan konfirmasi eksplisit penghapusan permanen. Hapus berdasarkan ID mahasiswa dalam satu transaksi, termasuk riwayat, akun/sesi/token dan profil wajah miliknya; pertahankan semua data mahasiswa lain. Nonaktifkan akun tetap merupakan alternatif tanpa penghapusan riwayat. Batalkan seluruh transaksi jika relasi lain (misalnya data simulasi) menghalangi penghapusan.
- Hotfix UAS-19 (27 Desember 2026): pemindaian admin dan kiosk mengecualikan akun mahasiswa berstatus `disabled` dan memeriksa kembali status di bawah lock mahasiswa sebelum mencatat kehadiran; mahasiswa tanpa akun tetap dapat memakai kiosk. Registrasi kamera admin menyimpan atau mengganti profil hanya setelah verifikasi 1:1 frame tambahan secara manual terhadap referensi sampel, menggunakan threshold yang sudah berlaku. Jangan anggap verifikasi ini sebagai liveness atau validasi kalibrasi. Pertahankan konfigurasi model dan deployment.

## Protokol eksperimen

- Pengambilan lokal melalui `machine-learning/capture.py` memerlukan persetujuan dan pemicu manual. Gunakan satu kode internal per orang. Pisahkan sesi latih1, latih2, validasi dan uji sejak pengambilan. Relawan asing hanya masuk satu split validasi atau uji. Pilot baru memakai `--collection pilot-r1` dan `--camera` sesuai indeks perangkat yang diuji; pratinjau `--preview` tidak menyimpan foto. Foto lama hanya diizinkan atas keputusan pengguna 27 Desember 2026 untuk pilot deskriptif lokal satu peserta pada folder yang ditetapkan, terpisah dari pilot-r1. Jangan buka isi sesi uji, kalibrasi atau aktifkan profil dengan pengecualian ini. Lihat README untuk prosedur.
- Evaluator UAS-13B `backend.app.participant_pilot` hanya untuk offline, koleksi pilot-r1 baru dan izin eksplisit sebelum membaca foto. Mode synthetic tidak membaca dataset peserta. Kalibrasi mensyaratkan minimal dua peserta, identitas asing validasi/uji berbeda dan batas penerimaan disepakati sebelum validasi. Evaluator terpisah `backend.app.legacy_participant_pilot` hanya audit/pilot deskriptif foto lama dengan izin eksplisit dan isi uji tidak dibaca. Mode `pilot-single` disetujui pengguna hanya untuk latih2 dan validasi, tidak memenuhi protokol penuh. Kunci privat mengikat kode, model, runtime, dataset dan ambang; uji akhir sekali saja. Jangan gunakan classifier Kaggle atau output sintetis sebagai bukti identitas, jangan simpan fitur/referensi atau membuka endpoint absensi. Uji antarframe nyata tetap wajib.

- Dataset publik Kaggle sudah diekstrak di `datasets/` pada root proyek. Isinya `datasets/Faces/`, `datasets/Original Images/`, dan `datasets/Dataset.xls`. Gunakan path relatif dari root proyek. Biarkan data mentah di lokasi itu dan cek struktur label sebelum training. Simpan data wajah peserta secara terpisah di `machine-learning/datasets/`. Kedua lokasi data dikecualikan dari Git.

1. Audit data Kaggle dan data pribadi secara terpisah. Catat label, distribusi, file rusak dan duplikat. Gunakan ID internal untuk jalur data. Pisahkan sesi foto pribadi sebelum augmentasi. Terapkan augmentasi hanya ke data latih.
2. Untuk eksperimen akademik tim ML, bandingkan ImageNet ke data pribadi dengan ImageNet ke Kaggle lalu ke data pribadi menggunakan split pribadi yang sama. Ganti classifier sesuai label terdaftar. Catat seed, versi paket, konfigurasi, urutan label dan checkpoint. Samakan deteksi, crop, RGB, resize dan normalisasi antara training dan inferensi.
3. Pilih model dan ambang penolakan pada validasi. Pisahkan identitas asing untuk validasi dan uji. Jangan menggunakan skor softmax tertinggi saja sebagai bukti identitas. Laporkan hasil uji akhir, termasuk ukuran sampel, accuracy, macro F1, confusion matrix, FAR, FRR dan latensi perangkat. Jangan menyatakan tahan pemalsuan tanpa evaluasi.
4. Gunakan foto peserta yang menyetujui pengambilan data. Jangan simpan frame absensi secara default. Jangan masukkan foto, embedding, NIM, bobot pribadi, dump database, kredensial atau keluaran notebook berisi data pribadi ke Git, log atau image Docker.

## Lingkungan lokal dan server

- Ikuti [panduan VPS](docs/DEPLOY-VPS.md) untuk demo privat uas.mrizqullah.my.id. Pertahankan Cloudflare Full (strict) dan pembatasan permintaan. Atas keputusan pengguna, pratinjau publik tanpa Basic Auth hanya membuka halaman utama, aset statis dan health/ready; blokir rute lainnya di Nginx host sampai otorisasi aplikasi diuji. Login akun aplikasi tetap wajib untuk data privat. Simpan key Origin CA dan file htpasswd di luar checkout. Akses demo tidak menggantikan otorisasi pengguna di backend.

- Lokal memakai compose.yaml, .env dan 127.0.0.1:8080. Server memakai compose.server.yaml, .env.server dan 127.0.0.1:8180 di belakang reverse proxy HTTPS milik host. Jalankan perintah lengkap di README. Jangan salin .env, database, dataset atau volume laptop ke server.
- Pisahkan password, nama proyek Compose, volume, dan jaringan. Server hanya menjalankan aplikasi dan inferensi CPU. Jangan menjalankan training, dev server, hot reload, atau mount kode sumber di server.
- Sebelum deploy, cek target host dan commit, konfigurasi tanpa menampilkan rahasia, backup database, serta rencana rollback. Setelah deploy periksa health, ready dan HTTPS. Jangan deploy atau mengubah data server tanpa permintaan pengguna.

## Konteks dan serah terima tim

Folder [context/](context/README.md) menjadi acuan bersama bagi anggota dan agen. **Begitu pengguna atau tim menyepakati perubahan, langsung ubah bagian yang terdampak dalam sesi yang sama**, termasuk saat percakapan hanya mengubah rencana. Jangan menunggu akhir proyek atau PR.

| Jika yang berubah | Perbarui langsung |
|---|---|
| Tujuan, prioritas, ruang lingkup atau keputusan | [PLAN.md](context/PLAN.md) dan dependensi tugas terkait |
| Alur data, komponen, teknologi atau lingkungan | [ARCHITECTURE.md](context/ARCHITECTURE.md), aturan teknis di sini dan README jika cara menjalankan berubah |
| PIC, status, kendala atau kriteria selesai | [TASKS.md](context/TASKS.md) pada baris ID yang sama |
| Hasil implementasi, pengujian atau serah terima | [STATUS.md](context/STATUS.md) dengan bukti dan langkah berikutnya |
| Batas publikasi atau jenis data baru | [GITHUB.md](context/GITHUB.md), aturan di sini dan pola .gitignore yang relevan |

1. Sebelum bekerja baca [indeks](context/README.md), rencana, arsitektur, status, daftar tugas dan aturan GitHub. Cocokkan dengan kode, manifest dan Git. Perbaiki informasi usang berdasarkan bukti. Tandai usulan yang belum disepakati sebagai usulan.
2. Untuk perubahan rencana, revisi rencana aktif dan catat tanggal WITA, keputusan, alasan dan ID terdampak di riwayat PLAN.md. Pertahankan ID lama saat tugas dibatalkan atau diganti. Tinjau kembali tugas yang bergantung padanya.
3. Saat mengambil tugas, isi PIC dan ubah status ke Dikerjakan. Koordinasikan bagian yang sudah memiliki PIC. Ikuti definisi status di TASKS.md. Catat penyebab dan cara membuka blokir. Tandai Selesai hanya setelah kriteria terpenuhi.
4. Sebelum berhenti, tulis tanggal WITA, PIC, ID, hasil, pemeriksaan, kendala dan langkah berikutnya di STATUS.md. Simpan ringkasan terkini di atas riwayat. Pertahankan catatan anggota lain. Sertakan perubahan konteks bersama pekerjaan terkait dalam branch dan PR.
5. Gunakan path relatif dan tautan yang dapat diperiksa. Saat menyelesaikan konflik, cocokkan perubahan tiap ID dengan hasil pengujian. Jangan menyalin isi chat, log mentah atau rahasia ke dokumen bersama.

## Batas publikasi GitHub

- Berlaku untuk repositori privat dan publik, termasuk riwayat Git, issue, PR, komentar, screenshot, log CI, artefak, release dan image Docker.
- Dilarang mengunggah dataset mentah atau olahan, foto, frame, video, embedding, model pribadi, NIM, daftar hadir, dump, kredensial, file .env berisi nilai asli, dan notebook dengan keluaran sensitif.
- Sertakan kode, SQL skema, konfigurasi contoh kosong, lockfile dan laporan agregat yang telah diperiksa. Ikuti [pemeriksaan GitHub](context/GITHUB.md) sebelum publikasi. Izin push, merge dan deploy mengikuti instruksi pengguna.

## Aturan Git

1. Awali pekerjaan dengan git status -sb, git branch --show-current dan git remote -v. Periksa diff yang sudah ada. Jangan mengambil alih perubahan orang lain. Jika akses Git gagal, laporkan status sebenarnya dan pertahankan file kerja.
2. Gunakan satu branch per tugas dari main yang mutakhir. Format nama feat/..., fix/..., docs/..., test/... atau chore/... dengan deskripsi kebab-case. Jangan commit langsung ke main. Untuk repositori kosong buat branch kerja sebelum commit pertama.
3. Stage file spesifik dengan git add -- <path>. Jangan gunakan git add . atau git add -A. Periksa git diff --cached --check, git diff --cached --stat dan isi diff. Pastikan tidak ada data pribadi, arsip, rahasia, environment, hasil build atau model.
4. Buat commit kecil bertema tunggal dengan Conventional Commits, misalnya feat(api): catat kehadiran harian. Jalankan pemeriksaan sesuai perubahan dan laporkan tes yang terblokir. Verifikasi hash dengan git log -1 dan cek status setelah commit.
5. Integrasikan melalui pull request setelah review dan pengujian. Jangan push, merge, mengubah remote atau menerbitkan tag tanpa instruksi pengguna. Jangan force-push, menulis ulang riwayat bersama, menghapus branch, menjalankan reset --hard, clean -fd atau membuang perubahan pengguna.

## Verifikasi sebelum menyerahkan perubahan

- Frontend dari frontend/ menjalankan `bun run typecheck` dan `bun run build`. Periksa tampilan desktop dan mobile bila UI berubah. Sertakan bun.lock saat berhasil dibuat oleh Bun.
- Backend dari root menjalankan `python -m unittest discover -s backend/tests` dalam .venv. Untuk perubahan database, uji SQL pada PostgreSQL terisolasi. Jangan memakai data produksi.
- ML menjalankan `python machine-learning/check_gpu.py` sebelum training. Uji ini hanya memeriksa inferensi CUDA dengan bobot acak.
- Infrastruktur menjalankan `docker compose config -q` dan bila engine tersedia uji kedua endpoint lewat Nginx. Jangan tampilkan konfigurasi yang memuat kata sandi.
- Perbarui README dan manifest bila cara menjalankan atau dependensi berubah. Laporkan pemeriksaan yang lulus, yang gagal, dan yang belum bisa dilakukan beserta penyebabnya.

<!-- CODEGRAPH_START -->
## CodeGraph

In repositories indexed by CodeGraph (a `.codegraph/` directory exists at the repo root), reach for it BEFORE grep/find or reading files when you need to understand or locate code:

- **MCP tool** (when available): `codegraph_explore` answers most code questions in one call — the relevant symbols' verbatim source plus the call paths between them, including dynamic-dispatch hops grep can't follow. Name a file or symbol in the query to read its current line-numbered source. If it's listed but deferred, load it by name via tool search.
- **Shell** (always works): `codegraph explore "<symbol names or question>"` prints the same output.

If there is no `.codegraph/` directory, skip CodeGraph entirely — indexing is the user's decision.
<!-- CODEGRAPH_END -->
