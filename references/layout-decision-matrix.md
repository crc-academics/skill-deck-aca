# Matriks keputusan layout CRC

Gunakan referensi ini setelah brief cukup jelas dan sebelum salinan master dimutasi. Nomor adalah indeks katalog; `sourceSlideId` native terbaru tetap menjadi sumber geometri dan gaya.

## Kontrak manifest per halaman

```json
{
  "key": "robot-kit",
  "role": "content",
  "editorialTitle": "Kit yang dipakai untuk misi",
  "layoutReason": "Dua visual singkat dengan keterangan yang berdampingan",
  "sourceSlideId": "ID_NATIVE_HASIL_READBACK",
  "layoutFamily": "two-images",
  "themeFamily": "blue",
  "contentProfile": {
    "bodyDensity": "short",
    "pointCount": 2,
    "imageCount": 2,
    "splitPanel": false,
    "imageOnRight": false
  },
  "bodyObjectIds": ["BODY_LEFT", "BODY_RIGHT"],
  "text": {"TITLE": {"text": "..."}, "BODY_LEFT": {"text": "..."}},
  "media": {"IMAGE_SLOT": {"type": "image", "url": "https://...", "width": 1600, "height": 900}},
  "mediaSlots": {"IMAGE_SLOT": {"slotRole": "left-image", "fit": "contain"}},
  "mediaReview": {"SOURCE_MEDIA_ID": "keep"}
}
```

`editorialTitle` adalah judul yang dibaca audiens. Label bab tetap berada pada marker native. `layoutReason` harus menjelaskan hubungan isi dengan layout. `bodyObjectIds` wajib menunjuk body yang benar-benar ditulis. `mediaSlots` harus memiliki tepat satu entri untuk setiap key di `media`.

## Pemilihan deterministic

| Kebutuhan halaman | Pilihan utama | Fallback |
|---|---:|---:|
| Cover singkat | 1 | 2 bila perlu subtitle |
| Cover dengan title + subtitle | 2 | 1 setelah copy dipadatkan |
| Agenda/outline yang diminta | 56 | Layout content yang dipetakan manual bila agenda 56 tidak cocok |
| Pergantian topik | 53 atau 54 | Jangan memakai slide 3 otomatis; gunakan 53/54 setelah inspeksi native |
| Teks panjang + satu gambar | 9, 19, 24, 26, 35, 40, 45, 50 | Split panel jika gambar harus di kanan |
| Teks singkat + dua gambar | 10, 20, 25, 27, 36, 41, 46, 51 | Satu-image bila salah satu visual tidak esensial |
| Dua poin tekstual | 5, 8, 15, 16, 21, 34, 39, 44, 49 | Text-content satu kolom bila salah satu poin dapat dipadatkan |
| Teks kiri + gambar/isi kanan | 11, 28, 30 | Pilih setelah inspeksi slot native |
| Subtopic dengan marker kuat | Hanya bila katalog terbaru menandainya demikian | 11/28/30 setelah inspeksi slot |

Keluarga warna dipilih bersama layout: 1–15 `native-core`, 16–31 `blue`, 32–36 `green`, 37–41 `orange`, 42–46 `pink`, 47–51 `purple`. Jangan memilih slide dari keluarga warna lain lalu hanya mengganti warna judul. Index 30 harus mengikuti role/theme yang benar-benar ada di katalog terbaru, bukan label lama.

Katalog bukan urutan deck. Slide 3, 52, 55, dan 57 berstatus `review-required`; slide 56 hanya boleh masuk jika manifest memiliki role `agenda`. Setelah memilih satu contoh dari keluarga yang sesuai, baca ulang slot native pada salinan terbaru dan simpan ID objeknya di manifest.

## Aturan media

1. Baca ulang slot native pada contoh yang dipilih; katalog tidak memberi izin memakai koordinat lama sebagai sumber mutasi.
2. Setiap media masuk ke frame yang dipetakan. Gunakan contain dan pertahankan rasio asli; letterbox boleh terlihat.
3. Jika tidak ada frame yang menghubungkan visual dengan copy, ganti keluarga layout atau pecah halaman. Jangan membuat frame baru dan jangan menaruh visual di ruang kosong paling bawah.
4. Semua media sumber yang tertinggal pada contoh harus diberi keputusan `keep` atau `delete`; `delete` wajib memiliki alasan.
5. Placeholder `image`, `Judul Teks`, `Judul Pointer`, `text`, dan puisi contoh tidak boleh muncul di authored text atau hasil akhir.

## Aturan fitting

- `bodyDensity: short` dipakai untuk satu atau dua kalimat per panel.
- `bodyDensity: long` dipakai untuk uraian yang membutuhkan keluarga one-image atau text-content berarea besar.
- Judul panjang diringkas atau dipindah ke varian dengan area title lebih tinggi; box template tidak diperbesar.
- Body naratif tetap minimal 10,5 pt. Bila tidak muat, pecah halaman.
- Mixed-style runs dan paragraph boundaries tetap mengikuti source object.

## Konfirmasi pra-pendudukan

Jangan mulai duplikasi atau populate sebelum brief diubah menjadi manifest yang dapat dikonfirmasi. Wajibkan empat input: `audience`, `goal`, daftar topik berurut, dan `requiredMedia`. Tambahkan `themeOverrides` hanya jika pengguna memintanya secara eksplisit; jika kosong, gunakan keluarga tema dari contoh yang dipilih. Catat `openQuestions` yang masih bisa mengubah jumlah slide, layout, atau media; jeda populate sampai item itu terjawab.

Format gate konfirmasi untuk pengguna:
- nama deck, audiens, goal
- setiap topik dengan layout family, theme family, dan ringkasan media
- pertanyaan terbuka yang belum siap

Simpan hasilnya sebagai `ConfirmationGate` dengan `userApproval`, `topicCount`, `slideCount`, `themeSummary`, dan `mediaSummary`. Tanpa persetujuan itu, compiler lokal menolak melanjutkan.

## Batas invariant template

Gunakan tabel ini sebagai blokir teknis, bukan pedoman opsional:
- Bounding box: posisi dan ukuran template native tetap; jangan di-resize, di-stretch, atau dibuat ulang.
- Font floor: body minimal 10,5 pt; jika tidak muat, pecah slide, jangan perkecil.
- Media fit: semua media harus `contain`; letterbox diperbolehkan untuk landscape di slot kotak.
- Placeholder ban: bersihkan `Judul Slide`, `Judul Teks`, `Judul Pointer`, `text`, `image`, dan contoh placeholder sebelum populate.
- Theme/layout cocok: indeks contoh harus sesuai tabel warna dan keluarga layout.
- Visual evidence: setelah populate, minta visual per slide dan konfirmasi invariant check lulus sebelum klaim selesai.

## Hard stop

Hentikan sebelum populate bila `sourceSlideId`, `layoutFamily`, `themeFamily`, `bodyObjectIds`, atau `mediaSlots` tidak dapat dipetakan. Hentikan juga bila inventory salinan masih berupa 57-slide library, placeholder/sample text masih ada, atau ada media yang tidak punya slot aman.
