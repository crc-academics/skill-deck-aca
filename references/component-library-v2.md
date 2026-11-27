# CRC Native Google Slides V2 — Component Layout Library & Multi-Agent Visual Pipeline

Dokumen ini melengkapi `SKILL.md` dan `layout-decision-matrix.md` dengan arsitektur **Two-Layer Template** dan **Multi-Agent Visual Pipeline** agar presentasi CRC tetap 100% setia pada identitas visual Academic Template CRC sekaligus dinamis, visual, dan menyenangkan dibaca siswa (setara kualitas `crc-wro-engineer.vercel.app`).

---

## 1. Arsitektur Dua Lapisan (*Two-Layer Template Architecture*)

### Layer 1 — Locked Native Shell (Wajib dari duplikat master `1FnQF3C46etGbUb-cV6eZ8hOod-HwTsdD5hH2haP-g4A`)
Jangan pernah membuat deck kosong atau menggambar ulang shell branding. Elemen berikut selalu diwarisi utuh dari salinan master:
- Background soft tint + dot pattern per keluarga tema:
  - `native-core` (Slide 1–15; clean canvas shell: **Slide 7**)
  - `blue` (Slide 16–31; clean canvas shell: **Slide 18**)
  - `green` (Slide 32–36; clean canvas shell: **Slide 33**)
  - `orange` (Slide 37–41; clean canvas shell: **Slide 38**)
  - `pink` (Slide 42–46; clean canvas shell: **Slide 43**)
  - `purple` (Slide 47–51; clean canvas shell: **Slide 48**)
- Logo Ruangguru (kiri atas), Logo Code & Robo Champs (kanan atas), dan ornamen dekoratif pojok.
- Header `Judul Slide` (`Poppins Bold`, posisi asli di atas tengah).
- Cover native (Slide 1 / Slide 2) dan Topic Divider native (Slide 53 / Slide 54).

### Layer 2 — Flexible Content Canvas (Safe Zone: `x: 36..684 pt`, `y: 78..365 pt`)
Di dalam Safe Zone (`width ≈ 648 pt`, `height ≈ 287 pt`), gunakan clean canvas shell (hapus hanya 1 kotak placeholder `"text"` tengah) untuk menyusun komponen native Google Slides yang paling cocok dengan pedagogi slide tersebut — **tanpa melanggar Safe Zone, tanpa menimpa ornamen pojok, dan tanpa mengecilkan font body di bawah `10.5 pt` (rekomendasi 12–14 pt `Poppins`)**.

**Aturan Bentuk & Warna Komponen (Wajib Konsisten dengan Master):**
- **Bentuk kartu dasar (`RECTANGLE`)**: Gunakan **`RECTANGLE`** (kotak bersih/tajam) untuk semua kartu konten, frame media, badge, strip callout, dan tabel agar konsisten dengan kotak native Academic Template CRC (Slide 6, 7, 34, 38, 39). **Hindari `ROUND_RECTANGLE`** bawaan Google Slides yang radius sudutnya terlalu besar dan tampak bentrok saat berdampingan dengan gambar, tabel, atau badge kotak.
- **Warna aksen persis dari master CRC**: Jangan memakai hex acak. Samakan warna badge, subjudul kartu, header tabel, dan tint callout dengan hex native tiap keluarga tema:
  - `native-core` & `blue`: aksen `#0B5394`, soft tint `#E3EFFB`
  - `green`: aksen `#33AB68`, soft tint `#E4F6EC`
  - `orange`: aksen `#F56635`, soft tint `#FEF0EB`
  - `pink` / `purple`: baca hex judul & pointer langsung dari readback master `copy.json`.

---

## 2. Katalog Pola Komponen Native (8 Pola Utama)

Gunakan kombinasi pola berikut agar ritme visual kelas terasa hidup. **Aturan Anti-Monoton:** maksimal **2 slide berturut-turut** boleh memakai pola layout yang sama.

| # | Nama Pola | Kapan Dipakai | Struktur di Safe Zone |
|---|---|---|---|
| 1 | **`3-col-photo-cards`** | Mengenalkan 3 bagian/robot/opsi visual sejajar | 3 kartu putih (`w=204`, gap `18 pt`), foto/ilustrasi atas (`contain`), judul bold + 2–3 baris micro-copy |
| 2 | **`3-col-icon-flow`** | Alur 3 tahap (`Input → Process → Output`), checklist kesiapan, atau 3 kartu troubleshooting | 3 kolom dengan badge nomor/ikon lingkaran berwarna tema, judul singkat, 2–3 baris teks, + strip kesimpulan di bawah |
| 3 | **`4-step-strip`** | Peta 4 langkah misi atau 4 checkpoint perakitan | 4 kartu vertikal sejajar (`w=150`, gap `16 pt`), nomor besar `01`–`04` dengan header aksen tema + 2 baris ringkas |
| 4 | **`2-col-media-left`** | Langkah perakitan / demo dengan 1 visual utama di kiri | Kiri: frame visual (`w=300`, `contain`); Kanan: subjudul + 3–4 poin ringkas (atau kartu poin) |
| 5 | **`2-col-media-right`** | Langkah coding MakeCode, diagram lintasan, atau skema kabel | Kiri: 3–4 langkah bernomor ringkas; Kanan: screenshot MakeCode HD / diagram skematik (`contain`) |
| 6 | **`2-col-comparison`** | Bandingkan Sebelum vs Sesudah, Pertahankan vs Kembalikan, atau 2 foto langkah | 2 kartu sejajar (`w=312`, gap `24 pt`) dengan header badge kontras + visual + keterangan singkat |
| 7 | **`role-card-grid`** | Peran tim, aturan keselamatan, atau kartu aktivitas kelas | Grid kartu 2×2 atau 3×2 dengan aksen warna tema + callout aturan penting di bawah |
| 8 | **`callout-plus-table`** | Pencatatan data uji coba, log baseline, atau rubrik | Kiri: panduan singkat dalam kartu; Kanan: tabel native Google Slides dengan header warna tema |

---

## 3. Aturan Micro-Copy & Speaker Notes

- **Maksimal 3–4 poin ringkas** per slide (headline + 1–2 baris pendek per poin). Hindari tembok teks panjang di kanvas.
- **Detail fasilitasi Coach** (skrip pertanyaan, durasi menit, catatan koreksi workbook, fallback recovery) selalu dimasukkan ke **Speaker Notes** tiap slide.
- Semua istilah teknis tetap dalam bahasa Inggris alami (`chassis`, `baseline`, `drift`, `MakeCode`, `nezha2`, `controller`, `axle`, `spacer`, `first drive`).

---

## 4. Pipeline Multi-Agent Visual (4 Peran)

Jangan pernah membiarkan deck penuh kotak abu-abu `PLACEHOLDER VISUAL` jika aset bisa dipanen atau dibuat secara otomatis. Jalankan 4 peran berikut (boleh paralel via subagent/script):

1. **Content & Layout Architect**
   - Mengubah brief/lesson plan menjadi outline slide ringkas + pemetaan tema per blok topik + pemilihan pola dari Component Library (mematuhi aturan anti-monoton).
   - Menjalankan **Pre-Population Confirmation Gate** ke pengguna sebelum produksi.
2. **Visual Asset Agent (Paralel)**
   - **Harvester**: mengekstrak & memotong (*crop*) aset nyata yang sudah ada di workspace (halaman PDF workbook, foto kit fisik, aset brand CRC).
   - **Code Visualizer**: menghasilkan tangkapan layar blok MakeCode (`nezhaV2` / `PlanetX`) yang tajam dan sesuai port asli (misal `M1`/`M4`).
   - **Image / Diagram Generator**: memakai `image-generator` dengan mengikuti panduan gaya dan file referensi tersimpan di **`references/visual-style-guide.md`** dan **`references/visual-style-refs/`** (*CRC Flat-3D STEM Style*, latar putih murni `#FFFFFF`, tanpa teks rusak, palet `#0B5394` / `#33AB68` / `#F56635` / `#FACC15`, rasio 4:3) untuk ilustrasi aksi, objek robot, atau diagram lintasan.
   - **Guardrail Fakta Fisik**: jika sebuah slide membutuhkan foto kit fisik spesifik yang belum difoto (misal foto hasil rakitan siswa sendiri), tampilkan slot kartu visual yang rapi atau ilustrasi skematik bertanda jelas `(Ilustrasi / Contoh)` — jangan memalsukan foto produk nyata.
3. **Native Slides Composer**
   - Menyalin master template, menduplikasi shell per tema, membangun komponen native di dalam Safe Zone (`gslides mutate batch`), menyisipkan seluruh aset visual dengan `contain`, mengatur urutan, dan membersihkan 57 slide pustaka.
4. **Visual QA Critic**
   - Mengekspor PDF → merender seluruh halaman ke PNG/contact sheet → memeriksa visual tiap halaman: zero overlap, zero clipping, font body ≥ 10,5 pt, variasi layout terjaga, dan tidak ada placeholder mentah tersisa.
   - Bila ditemukan cacat, kumpulkan dalam satu pass, perbaiki, lalu render ulang sebelum menyerahkan link akhir.
