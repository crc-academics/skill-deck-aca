# Pemeriksaan pengisian dan penyelesaian browser

Kegagalan yang harus dicegah: Replace all mengubah 48 halaman sekaligus; 57 halaman pustaka masih ada tetapi agen mengklaim 35 halaman selesai; judul diganti, body contoh tertinggal; hanya dua screenshot dan exit 0 dipakai sebagai bukti. Jangan menjalankan script batch lama `populate_batch1.mjs` sampai `populate_batch4.mjs` atau menganggap `verify_regular_class_deck.mjs` sebagai validator. Script tersebut tidak memenuhi kontrak ini.

Gunakan `scripts/browser_ui.mjs TARGET_ID inventory` untuk inventory **seluruh** filmstrip. Helper melintasi viewport, memeriksa kontinuitas posisi/jumlah, dan menolak capture parsial. Output berisi `presentationId`, `title`, `slideCount`, dan `slides` berurutan dengan `slideId`, `y`, serta `text`.

## Sebelum dan sesudah penggantian

Simpan inventory sebelum perubahan. Contoh perintah berikut memakai path relatif dari folder skill; ganti ID dan teks sesuai manifest.

```sh
node scripts/browser_ui.mjs TARGET_ID inventory > before.json
python3 scripts/browser_checks.py replacement --inventory before.json --slide-id TARGET_SLIDE_ID --find 'Frasa lengkap yang unik' --output replacement-check.json
```

Hanya exit 0 yang mengizinkan penggunaan Find and replace untuk frasa itu. Sebelum menekan Replace all, periksa UI: regex mati, Match case aktif, serta Ignore diacritics mati. Pastikan jumlah match native tepat satu dan berada di target. Jika frasa berulang atau tidak ditemukan, **jangan** memakai Replace all; edit objek target melalui editor native atau jalur API. Jangan mengakali pemeriksa dengan mengganti manifest agar cocok dengan teks rusak.

Setelah operasi, ambil snapshot halaman target (`browser_ui.mjs TARGET_ID snapshot`) dan cocokkan semua slotnya dengan isi yang diniatkan. Ambil inventory lagi dan periksa halaman lain:

```sh
node scripts/browser_ui.mjs TARGET_ID inventory > after.json
python3 scripts/browser_checks.py batch --before before.json --after after.json --slide-id TARGET_SLIDE_ID --output batch-check.json
```

Pemeriksa batch menolak perubahan teks/identitas/urutan pada halaman di luar target. Pemeriksa ini belum membuktikan isi target benar: perbandingan semua slot target tetap wajib. Untuk operasi isi berikutnya gunakan before terbaru. Bila batch gagal, hentikan batch lanjutan dan perbaiki perubahan yang sudah diamati; jangan melanjutkan di atas deck yang rusak. Reorder/cleanup adalah tahap terpisah setelah isi diverifikasi, bukan bagian pengisian teks.

## Bukti hasil akhir

Buat `manifest.json` **sebelum pengisian**, dengan isi sebenarnya untuk setiap object ID tujuan, bukan hanya judul atau daftar topik. `slides` berurutan sesuai hasil yang diminta:

```json
{
  "presentationId": "ID_SALINAN",
  "title": "Nama presentasi yang diinginkan",
  "slideCount": 1,
  "slides": [{
    "slideId": "ID_SLIDE_HASIL",
    "sourceSlideId": "ID_SOURCE_NATIVE",
    "role": "content",
    "editorialTitle": "Judul halaman",
    "layoutReason": "Satu panel body dengan kepadatan pendek",
    "layoutFamily": "text-content",
    "themeFamily": "native-core",
    "contentProfile": {"bodyDensity": "short", "pointCount": 1, "imageCount": 0},
    "text": {"ID_JUDUL": "Judul halaman", "ID_BODY": "Penjelasan yang benar-benar akan ditulis."},
    "bodyObjectIds": ["ID_BODY"],
    "media": {},
    "mediaSlots": {}
  }]
}
```

Semua objek berteks, termasuk caption yang dipertahankan, harus tercantum. Slot teks yang sengaja dikosongkan dipetakan ke string kosong dan objeknya harus tetap ada. `content` wajib memiliki body yang ditulis; body contoh tidak dianggap isi. Manifest tidak menambah kewajiban pengguna menulis ID atau prompt panjang: agen yang menyusunnya dari brief yang sudah jelas.

Setelah pengisian dan cleanup, ambil semua halaman sesudah reload:

```sh
python3 scripts/capture_browser_deck.py --target-id TARGET_ID --presentation-id ID_SALINAN --output-dir PATH_BUKTI
```

Capture hanya membaca, mengambil screenshot, dan menghasilkan `inventory.json` serta `readback.json`. Ia **tidak** menandai pemeriksaan layout/visual lulus. Untuk setiap halaman, bandingkan native objek/geometri, font, serta rasio media terhadap source ID yang dipilih dan simpan bukti; baru tambahkan `layoutCheckPassed: true` pada halaman readback tersebut. Bila tidak dapat diperiksa, jangan menandainya lulus.

Readback juga wajib menyimpan `boundsCheckPassed: true` setelah pemeriksaan
overflow/clipping terhadap seluruh slot teks. Field ini tidak boleh diisi hanya
karena screenshot berhasil dibuat.

Tinjau **setiap** screenshot untuk keterbacaan, clipping, overlap, logo, latar, media relevan, dan sisa placeholder. Buat `visual.json` berisi `presentationId` serta array `pages` dengan satu entri per slide: `slideId`, `passed`, `reviewer`, `screenshot` (PNG relatif terhadap visual.json), `screenshotSha256`, dan `pageSha256`. Hash halaman dihitung oleh `browser_checks.fingerprint(page)` sesudah anotasi pemeriksaan layout. Ini mengikat catatan review ke isi dan screenshot tertentu; jangan mengisi `passed: true` tanpa melihat gambar.

```sh
python3 scripts/browser_checks.py complete --manifest manifest.json --readback readback.json --visual visual.json --output completion-check.json
```

Exit 0 pada tahap `complete` berarti manifest, readback, dan bukti review konsisten. Exit 1 berarti gagal pemeriksaan; exit 2 berarti input tidak sah/tidak lengkap. Semua hasil memuat `stage` dan `passed`. Lulus `inventory`, `replacement`, atau `batch` bukan lulus penyelesaian deck. Gate tidak dapat menilai kualitas estetika dari klaim reviewer; tanggung jawab inspeksi nyata tetap pada agen. Jangan menyebut inspeksi visual otomatis atau validasi API live dari gate ini.
