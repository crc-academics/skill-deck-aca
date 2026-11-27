---
name: crc-native-google-slides
description: Buat presentasi Code and Robo Champs sebagai Google Slides editable dari duplikat template asli. Klarifikasi singkat dahulu bila brief belum jelas, lalu pilih layout native dan periksa hasil. HTML hanya bila diminta eksplisit.
---

# CRC Google Slides dari template native

Untuk pengguna ini, “bikin PPT”, “buat slide”, atau “presentasi CRC” berarti hasil default berupa **link Google Slides editable dari salinan master**. File `.pptx` hanya jika pengguna meminta file PowerPoint secara eksplisit. Permintaan HTML yang eksplisit tetap memakai workflow HTML.

Sumber desain: [Academic Template CRC](https://docs.google.com/presentation/d/1FnQF3C46etGbUb-cV6eZ8hOod-HwTsdD5hH2haP-g4A/edit). Jangan menulis ke sumber. Jangan memakai slide 62 `h384723b36876b0f6_8_467` dari skill kartu kurikulum lain sebagai template universal.

## Klarifikasi dahulu bila brief belum jelas

Pengguna boleh memulai sesingkat **“bikinin slide tentang xx”**. Baca permintaan, percakapan aktif, dan materi yang diberikan; tentukan informasi penting yang masih kurang sebelum produksi.

- Jika baru ada topik, **bertanya dahulu dan tunggu jawaban**, sebelum menyusun deck, riset luas, membuka browser otomasi, atau menyalin template. Jangan langsung menebak audiens, tujuan, dan cakupan materi.
- Tanyakan hanya detail yang belum jelas dalam satu pesan singkat, umumnya 1–3 pertanyaan: untuk siapa dan apa tujuannya; apa yang wajib dibahas atau apakah agen diminta menyusun materi; adakah batas durasi/jumlah slide. Batas jumlah slide bersifat opsional, bukan syarat agar pekerjaan bisa dimulai.
- Pakai bahasa percakapan dan tawarkan pilihan yang relevan bila membantu. Contoh untuk brief topik saja: “Ini untuk orang tua, guru, atau anak? Setelah melihat slide, mereka diharapkan paham atau melakukan apa? Materinya sudah ada atau mau aku susunkan?” Jangan memberi formulir panjang atau meminta ulang aturan desain, template, font, koordinat, dan output yang sudah tersimpan.
- Jika jawaban masih menyisakan ketidakjelasan yang mengubah isi secara berarti, tanyakan bagian itu saja. Jangan mengulang pertanyaan yang sudah terjawab. Tidak membalas bukan jawaban; jangan melanjutkan produksi berdasarkan timeout.
- Jawaban “terserah kamu”, “susunkan saja”, atau “jumlah slide bebas” merupakan delegasi untuk detail yang dimaksud. Terima, gunakan pertimbangan yang wajar, dan jangan terus mengejar angka atau preferensi tambahan.
- Setelah audiens/tujuan dan cakupan atau mandat menyusun materi cukup jelas, ringkas pemahaman dalam 1–2 kalimat lalu lanjutkan produksi. Tidak perlu persetujuan outline tambahan kecuali pengguna memintanya. Brief lengkap atau revisi spesifik dapat langsung dikerjakan tanpa sesi tanya ulang.

## Pre-population confirmation gate

Sebelum menduplikasi atau mengisi slide, kumpulkan `audience`, `goal`, daftar topik, media yang wajib ada, dan pertanyaan terbuka. Setiap topik di dalam satu slide harus fokus ke satu narasi utama. Warna kanvas mengikuti keluarga tema dari contoh yang dipilih; jika pengguna minta ganti warna, konfirmasi apakah yang dimaksud adalah tint kanvas lembut atau aksen highlight.

Tampilkan gate konfirmasi berisi:
- nama deck, audiens, goal
- daftar topik dengan layout family, theme family, dan ringkasan media
- daftar pertanyaan terbuka yang masih bisa mengubah jumlah/tata letak slide

Jangan mulai duplikasi atau populate sampai pengguna menyetujui plan tersebut. Catat persetujuan sebagai `ConfirmationGate` dengan `userApproval: true`, `topicCount`, `slideCount`, `themeSummary`, dan `mediaSummary`. Jika `openQuestions` masih berisi item yang bisa mengubah layout atau jumlah slide, tangguhkan populasi sampai itu terjawab.

## Arsitektur V2: Two-Layer Template & Multi-Agent Visual Pipeline

Untuk mencegah slide menjadi monoton (tembok teks + kotak abu-abu kosong), gunakan arsitektur **Two-Layer Template** dan **Pipeline Multi-Agent Visual** yang dirinci di [component-library-v2.md](references/component-library-v2.md):

1. **Layer 1 — Locked Native Shell**: Background soft tint per blok topik (`native-core`, `blue`, `green`, `orange`, `pink`, `purple`), logo Ruangguru & CRC, ornamen pojok, header `Judul Slide`, Cover (Slide 1/2), dan Divider (Slide 53/54) **tetap 100% native dari salinan master** dan tidak pernah digambar ulang dari deck kosong.
2. **Layer 2 — Flexible Content Canvas (Safe Zone `x: 36..684 pt, y: 78..365 pt`)**: Pada clean canvas shell (Slide 7, 18, 33, 38, 43, 48 setelah menghapus kotak placeholder `"text"`), agen menyusun komponen native dari **8 Pola Komponen** (`3-col-photo-cards`, `3-col-icon-flow`, `4-step-strip`, `2-col-media-left`, `2-col-media-right`, `2-col-comparison`, `role-card-grid`, `callout-plus-table`) dengan font `Poppins` ≥ 10,5 pt (rekomendasi 12–14 pt).
   - **Wajib Bentuk Kotak (`RECTANGLE`)**: Semua kartu konten, frame visual, badge, callout, dan tabel menggunakan **`RECTANGLE`** yang konsisten (jangan pakai `ROUND_RECTANGLE` bawaan Google Slides yang radius sudutnya besar dan bentrok dengan elemen kotak).
   - **Wajib Warna Persis Master CRC**: Aksen kartu, badge, dan soft tint callout mengikuti hex asli tiap tema dari readback master (`native-core`/`blue` `#0B5394`, `green` `#33AB68`, `orange` `#F56635`, `pink` `#E11D48`, `purple` `#9900FF`).
   - **Aturan Anti-Monoton**: Maksimal 2 slide berturut-turut memakai pola layout yang sama.
   - **Aturan Micro-Copy**: Maksimal 3–4 poin ringkas per slide; detail fasilitasi Coach masuk ke **Speaker Notes**.
3. **Pipeline Multi-Agent Visual (4 Peran)**:
   - *Content & Layout Architect*: menyusun alur ringkas, variasi pola, tema per blok, lalu konfirmasi ke pengguna.
   - *Visual Asset Agent (Paralel)*: memanen & memotong (*crop*) aset asli di workspace (misal PDF workbook), menghasilkan visual blok MakeCode asli, dan memakai `image-generator` dengan **gaya kanonikal tersimpan di [visual-style-guide.md](references/visual-style-guide.md) serta gambar referensi di `references/visual-style-refs/`** untuk ilustrasi konsep/aksi/diagram lintasan (hindari membiarkan deck penuh kotak abu-abu placeholder).
   - *Native Slides Composer*: menduplikasi shell native, menyusun komponen di Safe Zone, memasang seluruh aset visual dengan `contain`, dan menghapus slide pustaka master.
   - *Visual QA Critic*: mengekspor PDF, merender semua halaman, memeriksa seluruh slide terhadap overlap/clipping/monotoni, lalu memperbaiki dalam satu pass sebelum menyerahkan link akhir.

## Invariance hard gates

Gunakan aturan ini sebagai blokir, bukan saran:
- **Shell native tetap utuh**: Jangan mengubah/menggeser logo, ornamen pojok, background tema, atau header `Judul Slide`; pada exemplar standar (Slide 9/10/19/20/35/36/40/41), jaga bounding box aslinya. Pada clean canvas shell V2, seluruh komponen wajib berada di dalam Safe Zone (`x: 36..684 pt, y: 78..365 pt`).
- Ukuran font body minimal `10.5 pt`. Jika konten tidak muat, ringkas ke micro-copy (pindahkan detail ke Speaker Notes) atau pecah menjadi 2 slide; jangan perkecil di bawah batas.
- Semua media harus memakai `contain`. Letterbox abu-abu untuk landscape di slot kotak diperbolehkan.
- Hapus semua placeholder sebelum populate: `Judul Slide`, `Judul Teks`, `Judul Pointer`, `text`, `image`, dan sejenisnya.
- Keluarga tema dan layout harus cocok dengan indeks contoh sumber sesuai `layout-decision-matrix.md`, `template-catalog.json`, dan `component-library-v2.md`.
- Setelah populate, minta bukti visual per slide: jumlah/urutan slide, visual tiap slide, hasil invariant check, dan konfirmasi tidak ada edit di luar target.

## Sumber dan akses

1. Periksa tool untuk **Drive copy**, **Slides read**, **Slides batchUpdate**, dan preview/export. Gunakan konektor terhubung bila cukup. Skill ini tidak menambahkan koneksi atau otorisasi Google.
2. Jika perlu, lakukan discovery tool terarah satu kali. Bila konektor tidak tersedia, gunakan jalur browser native di [browser-native.md](references/browser-native.md) melalui browser Workspace yang diotorisasi. Jika kedua jalur tidak dapat bekerja, laporkan blocker dan simpan checkpoint. Jangan membuat pengganti HTML, menggambar ulang master, mengekstrak token klien lain, atau mengarang link hasil.
3. Baca master native terbaru dan render contoh yang dipilih. Gunakan [katalog 57 slide](references/template-catalog.json) untuk seleksi; koordinat snapshot sudah dibulatkan dan **bukan sumber mutasi**. Jangan membuat teks editable dari glyph SVG.
4. Salin **seluruh file master** melalui Drive atau menu native **File → Make a copy → Entire presentation**. Catat ID/URL salinan. Jalur API membaca native JSON; jalur browser membaca objek editor, sidebar format, serta render dan menyimpan bukti yang berbeda. Jangan membuat deck kosong atau merekonstruksi logo, frame, dan box memakai `createSlide`/`createShape`.

## Pilih contoh per halaman

Sebelum menyalin atau mengisi apa pun, buat empat artefak: `narrative manifest`, `layout decision matrix`, `media-slot map`, dan `theme map`. Catat peran narasi, source slide ID, judul editorial, alasan pemilihan, slot teks/media, kepadatan body, jumlah gambar, tema, serta tindakan keep/delete untuk setiap media. Gunakan ID, bukan hanya nomor: marketing 21 dan academic 42 dapat merujuk slide yang sama. Baca [matriks keputusan layout](references/layout-decision-matrix.md) untuk schema dan aturan pilih.

| Peran | Contoh master 57 slide |
|---|---|
| Cover / judul | 1 cover, 2 title/subtitle, 4 judul presentasi; periksa foto cover |
| Isi dominan teks | Pilih varian satu/dua kolom yang sesuai dari katalog |
| Satu gambar + uraian panjang | 9, 19, 24, 26, 35, 40, 45, 50 |
| Dua gambar + uraian singkat | 10, 20, 25, 27, 36, 41, 46, 51 |
| Panel judul kiri + isi kanan | 11, 12, 28–31; periksa tiap varian |
| Pembatas topik | 53/54 sebelum robot, modul, atau topik baru |
| Agenda | 56 hanya bila agenda/outline diminta |

Pada 11/30, area bawah judul kiri dapat memuat teks atau gambar pendukung. Di
katalog native saat ini, index 30 dibaca sebagai varian `split-panel` biru;
jangan menganggapnya sebagai subtopic dotted tanpa readback exemplar terbaru.
Label katalog memadukan instruksi pengguna dan inferensi struktur; 52/55/57
ditandai perlu inspeksi visual, bukan otomatis dipakai sebagai penutup.

Aturan katalog yang dikunci: slide 1 adalah cover ringkas; slide 2 dipilih bila ada title + subtitle; 53/54 adalah divider; slide 3, 52, 55, dan 57 berstatus `review-required` dan tidak dipakai otomatis; slide 56 hanya untuk agenda yang benar-benar diminta; index 30 harus mengikuti role/theme dari katalog native terbaru setelah inspeksi. Tema native: 1–15 tone dasar, 16–31 biru, 32–36 hijau, 37–41 oranye, 42–46 pink, 47–51 ungu. Bawa **latar lembut, warna teks, frame, dan ornamen** dari contoh. Jangan mengganti hanya warna judul atau mengarang hex dari ringkasan lama.

### Kontrak judul, fitting, dan media

- Label bab adalah marker kecil; judul slide harus menyatakan isi halaman dan tidak boleh sekadar mengulang header bab. `editorialTitle` wajib berisi teks nonkosong dan harus cocok tepat dengan satu objek teks judul di manifest.
- Ukur kepadatan title/body sebelum populate. Pilih varian long/short, ringkas copy, atau pecah halaman. Jangan memperbesar atau menggeser box template, menurunkan body di bawah 10,5 pt, atau membiarkan title meluber ke banner.
- Setiap gambar/video harus punya `media-slot map` ke placeholder/frame native tertentu, `slotRole`, rasio intrinsik, keputusan keep/delete, dan alasan. Gunakan contain dengan rasio asli. Tidak ada gambar bebas di ujung bawah atau di luar frame.
- Jika brief meminta gambar tetapi contoh yang dipilih tidak memiliki slot aman, pilih contoh lain atau pecah halaman. Jangan membuat shape/frame baru untuk menambal layout.
- Hapus semua placeholder/sample text (`Judul Slide`, `Judul Teks`, `Judul Pointer`, `text`, `image`, dan puisi contoh) dari manifest sebelum mutasi.
- Jalankan `choose_layout`/matriks sebelum memilih source ID. Kandidat yang dikembalikan harus berasal dari keluarga layout dan keluarga warna yang sama; jika daftar kandidat kosong, ganti struktur halaman atau pecah halaman sebelum mutasi.

## Isi objek native

- Duplikasi contoh di dalam salinan dengan pemetaan ID deterministik. Edit slot yang ada; pertahankan frame, logo, dekorasi, theme/master/layout, geometri, dan urutan lapis sumber.
- Pertahankan font family, bobot, warna, paragraf, dan ukuran template. Jika meluber, pendekkan kalimat tanpa kehilangan fakta atau pilih contoh lain; pengecilan lokal boleh sampai **10,5 pt / 14 px**. Jika tetap penuh, pecah halaman. Jangan menggeser box, memperluas tinggi judul, atau mengecilkan seluruh slide untuk memaksa isi.
- Pertahankan styled runs dan native paragraph bullets. Compiler mendukung `segments` untuk mengganti tiap textRun sambil menjaga batas paragraf; jangan meratakan mixed-style box menjadi satu gaya.
- Map setiap gambar/video sumber sebagai keep/delete dengan alasan. Logo/dekorasi yang diperlukan tetap native; foto/video contoh tidak boleh tertinggal tanpa keputusan.
- Gambar memakai rasio asli dan contain. Biarkan letterbox abu-abu; jangan potong detail robot, diagram, atau kode. Compiler mempertahankan gray placeholder dan menambahkan media yang muat di dalamnya. Slot media berotasi/di dalam group memerlukan operasi native terinspeksi khusus, bukan pengabaian transform.
- Gunakan video YouTube native jika diminta. GIF tidak dilewatkan melalui clipboard yang meratakan frame. Periksa playback sebelum menyatakan animasi bekerja.

## Eksekusi dan pemeriksaan

Untuk semua jalur, petakan **setiap halaman hasil dan seluruh slot teks, termasuk body**, ke isi yang akan ditulis sebelum mutasi. Katalog master adalah pustaka pilihan, bukan urutan deck hasil. Salinan 57 halaman, daftar judul, atau rancangan isi belum merupakan presentasi selesai. Jumlah/urutan halaman hasil mengikuti brief, setelah halaman pustaka tak terpakai dibuang.

### Invariant anti-bleed untuk browser native

Bleed sering terjadi bukan karena copy terlalu panjang, melainkan karena otomasi masuk ke objek yang salah ketika beberapa text box bertumpuk. Karena itu, setiap operasi edit browser wajib mengikuti urutan berikut:

1. Targetkan **ID objek native yang sudah dipetakan**, bukan posisi visual, nomor urut, atau klik tengah kotak. Pastikan `editor-{objectId}` ada, terlihat, dan memiliki `getBoundingClientRect()` yang valid pada slide aktif.
2. Masuk ke mode edit dari area aman di kiri-atas target (inset kecil di dalam rect, misalnya `left + min(60px, width*0.15)` dan `top + min(60px, height*0.15)`). Jangan klik pusat text box; area pusat dapat tertutup banner, placeholder, atau objek foreground lain.
3. Sebelum mengetik, lakukan hit-test pada titik klik (`elementFromPoint`) dan hentikan operasi jika target atau turunannya tidak menjadi penerima event. Jangan mengandalkan `click` yang tetap berlanjut setelah hit-test gagal.
4. Setelah mengetik, tekan Escape, baca ulang **slot target dan slot tetangga pada halaman yang sama**, lalu bandingkan inventory dengan sebelum operasi. Jika teks masuk ke slot lain, berubah di luar target, atau target tidak terbaca persis, batalkan batch, simpan bukti, dan perbaiki satu operasi itu sebelum melanjutkan.
5. Untuk judul/pointer yang berisiko memenuhi batas, cek screenshot/render halaman tersebut segera setelah readback. Pendekkan copy atau pilih varian layout yang lebih lapang; jangan menggeser box, memperbesar tinggi, atau menimpa box lain untuk menyembunyikan overflow.

Helper browser harus mengekspos kegagalan `target missing`, rect invalid, hit-test mismatch, dan readback mismatch sebagai error yang menghentikan batch. Exit 0 atau teks yang terlihat di thumbnail tidak membuktikan bahwa objek yang benar telah diedit.

Setiap spec halaman wajib memuat `editorialTitle`, `layoutReason`, `layoutFamily`, `themeFamily`, `contentProfile` (`bodyDensity`, `pointCount`, `imageCount`), `bodyObjectIds`, dan `mediaSlots`. Compiler dan pemeriksa browser menolak manifest yang tidak memenuhi kontrak ini.

Baca [kontrak eksekusi](references/execution.md) untuk jalur API berikut. Untuk jalur browser, ikuti [browser-native.md](references/browser-native.md); jangan membuat JSON API/revision palsu. `scripts/native_slides.py` adalah **compiler dan pemeriksa lokal**, bukan klien Google; ia tidak membaca kredensial atau menjalankan mutasi jaringan.

Jalur legacy yang menulis langsung ke Google Slides (`build_full_cutebot_deck.py`,
`inject_cases_media_and_code.py`, atau script batch lama lain) dilarang untuk
output CRC native. Script tersebut dipertahankan hanya sebagai artefak audit dan
harus berhenti dengan error; jangan menghidupkannya kembali untuk mempercepat produksi.

1. Buat manifest dari native JSON **salinan yang sudah dibaca ulang**. Jalankan `compile` untuk memperoleh `duplicateRequests` dan `populateRequests`; tidak ada rekonstruksi slide/frame.
2. Jalankan duplikasi, lalu pengisian melalui tool Slides yang tersedia. Gunakan `writeControl.requiredRevisionId` dari readback terbaru untuk setiap batch; gunakan revision berikutnya dari response/readback, bukan terus memakai revision awal. Setelah timeout/hasil tidak pasti, baca ulang sebelum retry. Batasi satu perbaikan terarah sebelum melaporkan blocker yang sama.
3. Baca ulang dan jalankan `verify`. Jangan lanjut bila background, geometri/dekorasi, isi, gaya, atau media tidak sesuai.
4. Setelah native check lulus, `finalize` mengeluarkan batch **reorder** dan **cleanup** terpisah. Jalankan reorder, lalu hapus hanya slide pustaka salinan yang tercatat. Baca ulang dan jalankan `verify --final`.
5. Render dan periksa **setiap halaman** terhadap contoh terpilih. Selain
   `layoutCheckPassed`, readback wajib memiliki `boundsCheckPassed` untuk
   pemeriksaan risiko overflow/clipping. Pemeriksa lokal tidak membuktikan
   kecocokan font, clipping, safe zone logo, bitmap, relevansi media, atau
   playback. Kumpulkan cacat dalam satu pass, perbaiki, lalu render ulang jika
   ada cacat/perubahan. `nativeStructurePassed` bukan visual QA.
6. Berikan URL native terverifikasi setelah readback dan pemeriksaan visual. Bila baru pengujian lokal, katakan itu; jangan mengklaim deck selesai atau pilot live lulus.

Jika satu halaman gagal pada readback, bounds, tema, slot media, placeholder, atau screenshot, status seluruh deck tetap **belum selesai**. Exit 0, daftar thumbnail, atau dua screenshot tidak cukup.

### Bukti selesai dan pengerjaan batch

- Jalur browser wajib memakai [pemeriksa browser](references/browser-checks.md). Jalankan preflight sebelum Find and replace, pemeriksaan halaman di luar target sesudah pengisian, serta pemeriksaan akhir terhadap manifest isi. **Find and replace berlaku pada seluruh deck**; berpindah slide tidak membatasi scope. Jangan memakai Replace all untuk `Judul`, `Teks`, `text`, atau frasa berulang di halaman berbeda.
- `Runtime.evaluate.exceptionDetails`, hasil `{error: ...}`, target yang tidak ditemukan, atau isi readback yang salah adalah kegagalan operasi walaupun transport/proses keluar dengan kode 0. Gunakan helper yang memeriksa exception, bukan script batch ad hoc yang mengabaikannya. Jangan menjalankan batch berikutnya bila batch saat ini belum terbukti benar.
- Sesudah satu operasi teks, baca kembali seluruh slot di halaman target dan bandingkan inventory halaman lain dengan sebelum operasi. Jika halaman di luar target berubah, hentikan, simpan bukti, dan perbaiki batch itu sebelum melanjutkan. Persetujuan “kerjakan semua per batch” berarti lanjut sampai seluruh cakupan selesai; jangan meminta ulang izin untuk batch berikutnya.
- Untuk menyatakan selesai, cocokkan **semua** judul dan body dengan manifest, jumlah/urutan hasil, pemeriksaan box/font/media, serta screenshot yang sudah benar-benar ditinjau untuk **setiap halaman** sesudah readback tersimpan. Dua screenshot tidak membuktikan deck 35 slide. Daftar teks thumbnail dan exit 0 bukan validasi isi.
- Laporan akhir menyebut jumlah halaman terverifikasi dan link hasil sesuai bukti. Jika pemeriksa gagal, status adalah belum selesai beserta kegagalannya; jangan menggantinya dengan daftar isi yang baru direncanakan, klaim “100%”, atau “Poppins/layout terjaga” tanpa pembandingan nyata. Gate menegakkan konsistensi bukti; ia tidak menggantikan inspeksi visual manusia/agen.

## Pemeliharaan

Sumber paket: `projects/crc-curriculum/skills/crc-native-google-slides/`. Plan aktif: `projects/crc-curriculum/planning/81-implementation-plan-crc-native-google-slides.md`. Aturan asli: `projects/crc-curriculum/docs/audits/2026-11-08-native-slides-template-audit.codex.md`.

Jika `marketing-deck-builder` juga aktif pada permintaan native CRC, gunakan sumber native dan aturan tetap di atas; bagian HTML/flexible-title skill lama tidak diterapkan. Jangan mengubah skill lama atau file lain hanya karena skill ini dipanggil.
