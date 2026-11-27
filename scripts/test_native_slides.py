#!/usr/bin/env python3
"""Offline regressions against a sanitized native CRC slide; no Google mutations."""

import copy
import json
import unittest
from pathlib import Path

import native_slides as ns

FIXTURE = Path(__file__).resolve().parent.parent / "references/fixtures/native-slide-36.json"


def chars(element):
    return [(c, copy.deepcopy(r["textRun"].get("style", {})))
            for r in ns.style_runs(element) for c in r["textRun"]["content"]]


def index_at(items, offset):
    n = 0
    for i, (c, _) in enumerate(items):
        if n == offset:
            return i
        n += ns.utf16(c)
    if n == offset:
        return len(items)
    raise AssertionError("Invalid UTF-16 boundary")


def write_chars(element, items):
    original_paragraphs = ns.paragraphs(element)
    runs = []
    pos = 0
    for c, style in items:
        if runs and runs[-1]["textRun"]["style"] == style:
            runs[-1]["textRun"]["content"] += c
            runs[-1]["endIndex"] += ns.utf16(c)
        else:
            runs.append({"startIndex": pos, "endIndex": pos + ns.utf16(c),
                         "textRun": {"content": c, "style": style}})
        pos += ns.utf16(c)
    markers = [{"paragraphMarker": copy.deepcopy(original_paragraphs[min(i, len(original_paragraphs) - 1)])}
               for i in range(max(1, sum(c == "\n" for c, _ in items)))] if original_paragraphs else []
    element["shape"]["text"]["textElements"] = markers + runs


def simulate(pres, requests):
    result = copy.deepcopy(pres)
    for request in requests:
        op, data = next(iter(request.items()))
        pages = {s["objectId"]: s for s in result["slides"]}
        elements = {e["objectId"]: e for s in result["slides"]
                    for e in ns.walk(s.get("pageElements", []))}
        if op == "duplicateObject":
            page = copy.deepcopy(pages[data["objectId"]])
            page["objectId"] = data["objectIds"][page["objectId"]]
            for e in ns.walk(page["pageElements"]):
                e["objectId"] = data["objectIds"][e["objectId"]]
            result["slides"].append(page)
        elif op in {"insertText", "deleteText", "updateTextStyle"}:
            e = elements[data["objectId"]]
            items = chars(e)
            if op == "insertText":
                at = index_at(items, data["insertionIndex"])
                style = items[min(at, len(items) - 1)][1] if items else {}
                items[at:at] = [(c, copy.deepcopy(style)) for c in data["text"]]
            elif data["textRange"]["type"] == "ALL":
                items = [("\n", items[-1][1] if items else {})]
            else:
                r = data["textRange"]
                start, end = index_at(items, r["startIndex"]), index_at(items, r["endIndex"])
                if op == "deleteText":
                    del items[start:end]
                else:
                    for i in range(start, end):
                        items[i][1].update(copy.deepcopy(data["style"]))
            write_chars(e, items)
        elif op in {"createImage", "createVideo"}:
            props = data["elementProperties"]
            e = {"objectId": data["objectId"], "size": copy.deepcopy(props["size"]),
                 "transform": copy.deepcopy(props["transform"])}
            e["image" if op == "createImage" else "video"] = {}
            pages[props["pageObjectId"]]["pageElements"].append(e)
        elif op == "deleteObject":
            result["slides"] = [s for s in result["slides"] if s["objectId"] != data["objectId"]]
            for s in result["slides"]:
                s["pageElements"] = [e for e in s["pageElements"] if e["objectId"] != data["objectId"]]
        elif op == "updateSlidesPosition":
            moved = [pages[x] for x in data["slideObjectIds"]]
            other = [s for s in result["slides"] if s["objectId"] not in data["slideObjectIds"]]
            result["slides"] = other[:data["insertionIndex"]] + moved + other[data["insertionIndex"]:]
        else:
            raise AssertionError(f"Unexpected operation {op}")
    return result


class NativeSlideTests(unittest.TestCase):
    def setUp(self):
        self.page = json.loads(FIXTURE.read_text())
        self.pres = {"presentationId": "offline-copy-fixture", "revisionId": "offline-revision",
                     "slides": [self.page]}
        text = {e["objectId"]: {"text": "Penjelasan baru 🚀"}
                for e in ns.walk(self.page["pageElements"])
                if ns.plain(e).strip() and ns.plain(e).strip() != "image"}
        media = {e["objectId"]: {"type": "image", "url": "https://example.invalid/test.png",
                                  "width": 1600, "height": 900}
                 for e in self.page["pageElements"] if ns.plain(e).strip() == "image"}
        review = {e["objectId"]: "keep" for e in self.page["pageElements"] if "image" in e}
        self.manifest = {"sourcePresentationId": ns.MASTER, "copyPresentationId": self.pres["presentationId"],
                         "runId": "offline-test", "confirmationGate": {"userApproval": True, "topicCount": 1},
                         "slides": [{"key": "content", "role": "content",
                         "reason": "Native two-image exemplar", "editorialTitle": "Kit dan sensor untuk misi",
                         "layoutReason": "Dua visual pendek dengan dua keterangan yang seimbang",
                         "layoutFamily": "two-images", "themeFamily": "green",
                         "contentProfile": {"bodyDensity": "short", "pointCount": 2,
                                             "imageCount": len(media)},
                         "sourceSlideId": self.page["objectId"], "text": text, "bodyObjectIds": [
                             oid for oid in text if oid in {"h7f4b085e8f158ee1_1_655",
                                                            "h7f4b085e8f158ee1_1_658"}],
                         "media": media, "mediaSlots": {oid: {"slotRole": "image", "fit": "contain"} for oid in media},
                         "mediaReview": review}]}

    def compiled(self):
        return ns.compile_deck(self.pres, self.manifest)

    def populated(self):
        c = self.compiled()
        return c, simulate(self.pres, c["duplicateRequests"] + c["populateRequests"])

    def body(self, populated):
        return next(e for e in populated["slides"][-1]["pageElements"] if ns.plain(e).strip())

    def test_preserves_native_objects_and_emoji_text(self):
        c, p = self.populated()
        self.assertEqual(ns.verify(p, c), [])
        self.assertTrue(all("duplicateObject" in r for r in c["duplicateRequests"]))
        self.assertFalse(any("createSlide" in r or "createShape" in r for r in c["populateRequests"]))
        self.assertTrue(all(ns.plain(e).strip() == "Penjelasan baru 🚀"
                            for e in p["slides"][-1]["pageElements"] if ns.plain(e).strip()))

    def test_rejects_historical_8_2_point_regression(self):
        next(iter(self.manifest["slides"][0]["text"].values()))["fontSizePt"] = 8.2
        with self.assertRaisesRegex(ValueError, "Font below"):
            self.compiled()

    def test_rejects_estimated_text_overflow(self):
        body_id = "h7f4b085e8f158ee1_1_655"
        self.manifest["slides"][0]["text"][body_id] = {"text": " ".join(["Panjang"] * 180)}
        with self.assertRaisesRegex(ValueError, "Estimated text overflow"):
            self.compiled()

    def test_rejects_content_template_used_as_cover(self):
        self.manifest["slides"][0]["role"] = "cover"
        with self.assertRaisesRegex(ValueError, "role does not match"):
            self.compiled()

    def test_requires_every_source_media_decision(self):
        self.manifest["slides"][0]["mediaReview"].popitem()
        with self.assertRaisesRegex(ValueError, "Review every"):
            self.compiled()

    def test_requires_every_text_slot(self):
        self.manifest["slides"][0]["text"].popitem()
        with self.assertRaisesRegex(ValueError, "Unmapped source text"):
            self.compiled()

    def test_master_is_never_a_mutation_target(self):
        self.pres["presentationId"] = ns.MASTER
        with self.assertRaisesRegex(ValueError, "never the master"):
            self.compiled()

    def test_detects_geometry_drift(self):
        c, p = self.populated()
        self.body(p)["transform"]["translateY"] += 12000
        self.assertTrue(any("geometry" in e for e in ns.verify(p, c)))

    def test_detects_missing_logo(self):
        c, p = self.populated()
        p["slides"][-1]["pageElements"].pop(0)
        self.assertTrue(any("objects" in e for e in ns.verify(p, c)))

    def test_detects_changed_background(self):
        c, p = self.populated()
        p["slides"][-1]["pageProperties"] = {}
        self.assertTrue(any("background" in e for e in ns.verify(p, c)))

    def test_detects_style_collapse(self):
        c, p = self.populated()
        for run in ns.style_runs(self.body(p)):
            run["textRun"]["style"]["fontFamily"] = "Arial"
        self.assertTrue(any("style" in e for e in ns.verify(p, c)))

    def test_detects_paragraph_style_drift(self):
        c, p = self.populated()
        e = self.body(p)
        marker = next(r for r in e["shape"]["text"]["textElements"] if "paragraphMarker" in r)
        marker["paragraphMarker"]["style"]["lineSpacing"] = 99
        self.assertTrue(any("paragraph hierarchy" in error for error in ns.verify(p, c)))

    def test_detects_leftover_text(self):
        c, p = self.populated()
        ns.style_runs(self.body(p))[0]["textRun"]["content"] += "Judul Slide"
        self.assertTrue(any("Text mismatch" in e for e in ns.verify(p, c)))

    def test_detects_effective_autofit_font_below_floor(self):
        c, p = self.populated()
        self.body(p)["shape"]["shapeProperties"]["autofit"] = {"fontScale": 0.2}
        self.assertTrue(any("font below" in e for e in ns.verify(p, c)))

    def test_media_preserves_intrinsic_ratio(self):
        c, p = self.populated()
        for item in c["checks"][0]["addedMedia"].values():
            size = item["size"]
            self.assertAlmostEqual(size["width"]["magnitude"] / size["height"]["magnitude"], 16 / 9)
        added = next(iter(c["checks"][0]["addedMedia"]))
        e = next(e for e in p["slides"][-1]["pageElements"] if e["objectId"] == added)
        e["size"]["height"]["magnitude"] *= 2
        self.assertTrue(any("Media distorted" in e for e in ns.verify(p, c)))

    def test_accepts_equivalent_google_emu_readback(self):
        c, p = self.populated()
        for oid in c["checks"][0]["addedMedia"]:
            e = next(x for x in p["slides"][-1]["pageElements"] if x["objectId"] == oid)
            for d in e["size"].values():
                d["magnitude"] *= 12700
                d["unit"] = "EMU"
            for k in ("translateX", "translateY"):
                e["transform"][k] *= 12700
            e["transform"].update(unit="EMU", shearX=0, shearY=0)
        self.assertEqual(ns.verify(p, c), [])

    def test_rejects_duplicate_retry(self):
        _, p = self.populated()
        with self.assertRaisesRegex(ValueError, "Run already exists"):
            ns.compile_deck(p, self.manifest)

    def test_cleanup_is_blocked_on_failed_readback(self):
        c, p = self.populated()
        self.body(p)["size"]["height"]["magnitude"] += 100000
        with self.assertRaisesRegex(ValueError, "verification failed"):
            ns.finalize(p, c)

    def test_rejects_concurrent_slides_before_cleanup(self):
        c, p = self.populated()
        p["slides"].append({"objectId": "concurrent-other-session", "pageElements": []})
        with self.assertRaisesRegex(ValueError, "concurrent slides"):
            ns.finalize(p, c)

    def test_preserves_concurrently_edited_library_slide(self):
        c, p = self.populated()
        e = next(e for e in p["slides"][0]["pageElements"] if ns.plain(e).strip())
        ns.style_runs(e)[0]["textRun"]["content"] = "User editing in parallel\n"
        with self.assertRaisesRegex(ValueError, "changed concurrently"):
            ns.finalize(p, c)

    def test_finalize_keeps_only_verified_outputs(self):
        c, p = self.populated()
        f = ns.finalize(p, c)
        final = simulate(p, f["reorderRequests"] + f["cleanupRequests"])
        self.assertEqual(ns.verify(final, c, final=True), [])
        self.assertEqual(len(final["slides"]), 1)

    def test_mixed_style_segments_preserve_hierarchy(self):
        target = next(e for e in self.page["pageElements"] if ns.plain(e).strip() == "Judul Teks")
        source = ns.styles(target)[0]
        bold, regular = dict(source, bold=True), dict(source, bold=False)
        write_chars(target, [(c, bold) for c in "Judul "] + [(c, regular) for c in "isi\n"])
        self.manifest["slides"][0]["text"][target["objectId"]] = {"segments": ["Baru 🚀 ", "uraian\n"]}
        c, p = self.populated()
        self.assertEqual(ns.verify(p, c), [])
        new_id = next(r["duplicateObject"]["objectIds"][target["objectId"]] for r in c["duplicateRequests"])
        actual = next(e for e in p["slides"][-1]["pageElements"] if e["objectId"] == new_id)
        self.assertEqual(ns.plain(actual), "Baru 🚀 uraian\n")
        self.assertEqual([s["bold"] for s in ns.styles(actual)], [True, False])

    def test_plain_text_cannot_flatten_mixed_styles(self):
        target = next(e for e in self.page["pageElements"] if ns.plain(e).strip() == "Judul Teks")
        s = ns.styles(target)[0]
        write_chars(target, [("A", dict(s, bold=True)), ("B", dict(s, bold=False)), ("\n", s)])
        with self.assertRaisesRegex(ValueError, "Mixed-style"):
            self.compiled()


if __name__ == "__main__":
    unittest.main(verbosity=2)
