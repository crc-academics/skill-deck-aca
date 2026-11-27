# CRC Native Google Slides — Canonical Visual Style Guide (Image Generation)

Dokumen ini mengunci **gaya ilustrasi resmi** yang telah disetujui pengguna agar setiap kali skill `crc-native-google-slides` men-generate gambar baru di masa depan, seluruh ilustrasi otomatis memiliki gaya, warna, kebersihan, dan proporsi yang seragam.

---

## 1. File Referensi Gaya Tersimpan (Wajib Dirujuk)

Seluruh aset referensi gaya tersimpan di `references/visual-style-refs/`:

| File Referensi | Kategori Visual | Kapan Dipakai sebagai Acuan |
|---|---|---|
| `references/visual-style-refs/crc-style-ref-safety-hands.jpg` | **Hands-On / Aksi Perakitan & Keselamatan** | Ilustrasi tangan merakit robot, memegang chassis dengan aman, zona bahaya roda/motor, atau prosedur kerja meja. |
| `references/visual-style-refs/crc-style-ref-bench-test.jpg` | **Objek Robot / Uji Meja (3D-Flat Hybrid)** | Ilustrasi robot/chassis di atas dudukan, uji bench test, komponen mekanik/sensor, atau demonstrasi arah gerak. |
| `references/visual-style-refs/crc-style-ref-topdown-lane.jpg` | **Diagram Tampak Atas (Top-Down Arena / Lintasan)** | Diagram lintasan uji, posisi garis START/FINISH, zona pengamat, denah meja uji, atau jalur navigasi robot. |

> **Aturan Otomatis:** Setiap kali memanggil `image-generator` untuk slide CRC, selalu sertakan gaya kanonikal di bawah ini **dan** rujuk file gambar di `references/visual-style-refs/` sebagai acuan gaya agar hasilnya konsisten antarsesi dan antardeck.

---

## 2. DNA Gaya Kanonikal (*CRC Flat-3D STEM Style*)

- **Gaya Visual**: *Clean, bright, modern flat-3D vector hybrid STEM textbook / EdTech illustration*. Garis bersih (*crisp edges*), shading lembut, tidak terlalu kartun anak balita dan tidak terlalu fotorealistik gelap.
- **Latar Belakang**: **Putih polos murni (`#FFFFFF`)** tanpa tekstur ramai atau latar ruangan berantakan — sehingga menyatu mulus di dalam kartu putih `RECTANGLE` pada template Academic CRC.
- **Palet Warna Resmi CRC**:
  - Biru Navy CRC: `#0B5394` / biru cerah `#2563EB`
  - Hijau Emerald CRC: `#33AB68` (untuk penanda aman / centang / garis START)
  - Oranye Coral CRC: `#F56635` (untuk panah gerak / zona perhatian / aksen dinamis)
  - Kuning Aksen: `#FACC15` (untuk balok Technic / highlight komponen)
  - Abu-abu Gelap Netral: `#1E293B` / `#334155` (untuk ban karet / rangka gelap)
- **Aturan Teks di Dalam Gambar**:
  - **Tanpa teks / huruf** (`zero text or letters inside the image`) untuk ilustrasi aksi & objek, agar tidak muncul teks AI yang rusak.
  - Pengecualian sangat terbatas hanya untuk penanda 1 kata yang jelas pada diagram top-down (misal `START`) atau diagram teknis.
- **Rasio Aspek Default**: `4:3 landscape` (cocok untuk slot `2-col-media-left`, `2-col-media-right`, `2-col-comparison`, maupun `3-col-photo-cards` dengan `contain`).

---

## 3. Template Prompt Siap Pakai (Copy & Sesuaikan `[SUBJECT]`)

### A. Ilustrasi Aksi / Hardware / Konsep (Gaya `safety-hands` & `bench-test`)
```text
Generate a clean, bright, modern flat-3D educational robotics illustration for kids/teens (ages 10-15) on a pure solid white background (#FFFFFF) with no text labels:
- Subject: [SUBJECT — deskripsikan objek robot/tangan/aksi secara spesifik dan jelas].
- Style: Match the exact visual style of Code and Robo Champs STEM illustrations (reference: references/visual-style-refs/crc-style-ref-bench-test.jpg / crc-style-ref-safety-hands.jpg) — clean modern STEM textbook / EdTech vector-3D hybrid illustration, crisp edges, friendly bright colors (CRC navy blue #0B5394, emerald green #33AB68, coral orange #F56635, yellow Technic accents, dark gray rubber tires), soft clean shading, zero text or letters inside the image, 4:3 landscape aspect ratio.
```

### B. Diagram Tampak Atas / Lintasan / Alur Arena (Gaya `topdown-lane`)
```text
Generate a clean, crisp top-down educational robotics diagram illustration on a pure solid white background (#FFFFFF):
- Subject: [SUBJECT — deskripsikan lintasan, arah panah gerak, zona start/stop, posisi robot/pengamat].
- Style: Match the exact visual style of references/visual-style-refs/crc-style-ref-topdown-lane.jpg — clean flat vector EdTech diagram, crisp geometric lines, CRC palette (light blue lane, emerald green #33AB68 start/safe markers, bold coral orange #F56635 dashed movement arrows), zero text or minimal single-word label ("START") only, 4:3 landscape aspect ratio.
```

### C. Diagram Wiring & Blok MakeCode (Jangan Pakai AI Image Gen!)
Untuk **skema port fisik (`M1`–`M4`, `J1`–`J4`)** dan **blok kode MakeCode (`nezhaV2` / `PlanetX`)**, **jangan gunakan AI image generator** karena rawan salah label port/blok. Gunakan renderer HTML/SVG 2x Retina (Playwright) atau skill `block-code-visual-assets` dengan palet warna CRC (`#0B5394`, `#33AB68`, `#F56635`) dan latar putih bersih.

---

## 4. Negative Constraints (Wajib Dihindari)
- Jangan memakai latar belakang gelap, gradasi berat, atau ruangan kelas fotorealistik yang penuh distraksi.
- Jangan menaruh paragraf/label teks panjang di dalam gambar hasil generate.
- Jangan mengubah rasio menjadi terlalu tipis/panjang kecuali slot layout memang memintanya.
- Jangan memakai AI image generator untuk memalsukan foto langkah perakitan fisik yang sudah tersedia di PDF workbook (selalu crop foto asli workbook dulu).
