# Kontrak eksekusi native

Dokumen ini menjelaskan jalur API. Jika konektor tidak tersedia, ikuti [jalur browser native](browser-native.md) dengan bukti editor dan visual yang terpisah.

## Prasyarat

Gunakan tool terautentikasi untuk Drive copy, Slides read/batchUpdate, dan render. Jangan menjalankan script lama yang mengambil token klien lain. Compiler ini tidak mempunyai akses jaringan.

Setelah copy, simpan resource Google menjadi `copy.json` berisi `presentationId`, `revisionId`, dan `slides`; ekstrak wrapper konektor lewat tool/read-to-file yang sesuai. Font yang diwarisi dari layout/master harus diketahui sebelum compile; periksa native inheritance bila field font belum terselesaikan.

## Manifest

```json
{
  "sourcePresentationId": "1FnQF3C46etGbUb-cV6eZ8hOod-HwTsdD5hH2haP-g4A",
  "copyPresentationId": "ID hasil copy yang telah diverifikasi",
  "runId": "crc-pilot-01",
  "slides": [{
    "key": "overview",
    "role": "content",
    "editorialTitle": "Kit dan sensor untuk misi",
    "reason": "Dua visual dan dua penjelasan singkat sesuai contoh 36",
    "layoutReason": "Dua visual singkat dengan keterangan yang berdampingan",
    "layoutFamily": "two-images",
    "themeFamily": "green",
    "sourceSlideId": "h7f4b085e8f158ee1_1_618",
    "contentProfile": {"bodyDensity": "short", "pointCount": 2, "imageCount": 2},
    "bodyObjectIds": ["h7f4b085e8f158ee1_1_655", "h7f4b085e8f158ee1_1_658"],
    "text": {
      "h7f4b085e8f158ee1_1_656": {"text": "Judul baru"},
      "h7f4b085e8f158ee1_1_654": {"text": "Bagian pertama"},
      "h7f4b085e8f158ee1_1_655": {"text": "Penjelasan pertama."},
      "h7f4b085e8f158ee1_1_657": {"text": "Bagian kedua"},
      "h7f4b085e8f158ee1_1_658": {"text": "Penjelasan kedua."}
    },
    "media": {
      "h7f4b085e8f158ee1_1_659": {"type": "image", "url": "URL HTTPS aset terverifikasi", "width": 1600, "height": 900},
      "h7f4b085e8f158ee1_1_660": {"type": "youtube", "youtubeId": "ID video 11 karakter", "width": 16, "height": 9}
    },
    "mediaSlots": {
      "h7f4b085e8f158ee1_1_659": {"slotRole": "left-image", "fit": "contain"},
      "h7f4b085e8f158ee1_1_660": {"slotRole": "right-image", "fit": "contain"}
    },
    "mediaReview": {
      "h7f4b085e8f158ee1_1_619": "keep",
      "h7f4b085e8f158ee1_1_620": "keep",
      "h7f4b085e8f158ee1_1_621": "keep",
      "h7f4b085e8f158ee1_1_622": "keep",
      "h7f4b085e8f158ee1_1_624": "keep",
      "h7f4b085e8f158ee1_1_625": "keep"
    }
  }]
}
```

Ini contoh struktur, bukan request siap kirim. Ganti ID salinan, URL aset, ID video, dan dimensi intrinsik. `mediaReview` harus tepat mencakup gambar/video dalam readback terbaru. `delete` membutuhkan alasan pada `mediaReasons[objectId]`.

Peran: `cover`, `divider`, `content`, `agenda`, `closing`. Compiler mencocokkan peran dengan katalog. Semua slot teks harus dipetakan. `fontSizePt` hanya untuk pengecilan lokal yang sah. `purpose: "caption"` hanya untuk mempertahankan caption/footer kecil yang sudah ada, bukan body baru.

Mixed-style slot memakai `{"segments": ["isi run pertama", "isi run kedua\n"]}` dengan tepat satu string per textRun sumber, termasuk newline. Pertahankan batas paragraf; compiler menghitung indeks UTF-16.

## Tahap lokal dan mutasi

Gunakan direktori output milik tugas dan selesaikan `CRC_SKILL` ke folder paket yang sedang dipakai:

```sh
python3 "$CRC_SKILL/scripts/native_slides.py" compile --presentation copy.json --manifest content.json --output compiled.json
```

Kirim `compiled.duplicateRequests` lewat batchUpdate dengan `writeControl.requiredRevisionId = compiled.baseRevisionId`. Gunakan revision terbaru dari response/readback saat mengirim `compiled.populateRequests` dan setiap batch berikutnya; jangan memakai revision lama atau menghapus kontrol konkurensi saat terjadi konflik. Jangan menerapkan ulang ID yang sudah ada. Setelah partial failure/timeout, baca ulang dan lanjutkan hanya operasi yang belum berhasil; jangan memulai run baru tanpa memeriksa duplikasi sebelumnya.

```sh
python3 "$CRC_SKILL/scripts/native_slides.py" verify --presentation populated.json --compiled compiled.json --output native-check.json
python3 "$CRC_SKILL/scripts/native_slides.py" finalize --presentation populated.json --compiled compiled.json --output finalize.json
```

Kirim `finalize.reorderRequests` dalam batch tersendiri dengan revision terbaru, kemudian `finalize.cleanupRequests` memakai revision setelah reorder. Cleanup hanya menghapus slide pustaka yang tercatat pada salinan setelah native verification lulus. Slide asing atau perubahan isi/geometri slide pustaka menyebabkan penolakan; jangan menghapus pekerjaan sesi lain.

```sh
python3 "$CRC_SKILL/scripts/native_slides.py" verify --final --presentation final.json --compiled compiled.json --output final-check.json
```

Exit 0: tahap lokal lulus. Exit 1: readback gagal. Exit 2: input/operasi ditolak.
Compiler juga menjalankan pemeriksaan overflow konservatif terhadap bounds efektif
(ukuran native × transform). Ini adalah preflight, bukan pengganti screenshot QA;
render tetap wajib dan tidak ada exit code yang boleh dipakai sebagai bukti tunggal
bahwa deck bebas clipping.

## Batas dukungan

Compiler mempertahankan gaya, box, gray placeholder, dan geometri sumber. Media tambahan contain di dalam slot. Grouped/rotated media, tabel native, dan gaya layout yang belum terselesaikan memerlukan operasi native spesialis serta kontrak verifikasi yang diperbarui, atau pemilihan contoh lain yang cocok. Jangan merasterisasi teks untuk melewati batas dukungan.

Readback membandingkan background/layout, jenis/geometri objek, properties dekorasi, teks, urutan gaya, minimum font, fit media, dan urutan/jumlah akhir. Ia tidak mengunduh bitmap atau merender font, sehingga visual QA tetap wajib.

## Referensi API

- [Google template merge](https://developers.google.com/workspace/slides/api/guides/merge)
- [DuplicateObject dan objectIds](https://developers.google.com/workspace/slides/api/reference/rest/v1/presentations/request#DuplicateObjectRequest)
- [InsertText dan gaya paragraf](https://developers.google.com/workspace/slides/api/reference/rest/v1/presentations/request#InsertTextRequest)
- [Autofit dan batas write](https://developers.google.com/workspace/slides/api/reference/rest/v1/presentations.pages/shapes#Autofit)
