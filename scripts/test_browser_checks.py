#!/usr/bin/env python3
"""Regression checks for deck-wide text corruption and unsupported completion claims."""

import base64
import copy
import hashlib
import tempfile
import unittest
from pathlib import Path

from browser_checks import batch_changes, complete, fingerprint, inventory_check, replacement_preflight


class BrowserChecksTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name)
        png = base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+aD1sAAAAASUVORK5CYII=")
        (self.base / "page.png").write_bytes(png)
        self.manifest = {"presentationId": "copy", "title": "Authored", "slideCount": 1,
                         "slides": [{"slideId": "s1", "sourceSlideId": "h5f7d4888eceb8a93_2_321",
                                      "role": "content", "editorialTitle": "Mission",
                                      "layoutReason": "Satu body pendek pada contoh teks native",
                                      "layoutFamily": "text-content", "themeFamily": "native-core",
                                      "contentProfile": {"bodyDensity": "short", "pointCount": 1, "imageCount": 0},
                                      "text": {"title": "Mission", "body": "Test the robot."},
                                      "bodyObjectIds": ["body"], "media": {}, "mediaSlots": {}}]}
        self.readback = {"presentationId": "copy", "title": "Authored", "persistedAfterReload": True, "slideCount": 1,
                         "slides": [{"slideId": "s1", "text": {"title": "Mission", "body": "Test the robot."}, "objectIds": ["title", "body"], "layoutCheckPassed": True, "boundsCheckPassed": True}]}
        self.visual = {"presentationId": "copy", "pages": [{"slideId": "s1", "passed": True, "reviewer": "test fixture", "pageSha256": fingerprint(self.readback["slides"][0]), "screenshot": "page.png", "screenshotSha256": hashlib.sha256(png).hexdigest()}]}
        self.inventory = {"presentationId": "copy", "slideCount": 2, "slides": [{"slideId": "s1", "text": "Judul Slide"}, {"slideId": "s2", "text": "Another title"}]}

    def errors(self):
        return complete(self.manifest, self.readback, self.visual, self.base)

    def test_unique_literal_on_target_is_allowed(self):
        self.assertEqual(replacement_preflight(self.inventory, "s1", "Judul Slide"), [])

    def test_library_count_cannot_pass_expected_final_count(self):
        self.assertEqual(inventory_check(self.inventory, 2), [])
        self.assertTrue(inventory_check(self.inventory, 1))

    def test_repeated_placeholder_across_slides_is_rejected(self):
        self.inventory["slides"][1]["text"] = "Judul Slide"
        self.assertTrue(replacement_preflight(self.inventory, "s1", "Judul Slide"))

    def test_substring_collision_is_rejected(self):
        self.inventory["slides"][1]["text"] = "Judul Pointer"
        self.assertTrue(replacement_preflight(self.inventory, "s1", "Judul"))

    def test_unique_match_on_wrong_page_is_rejected(self):
        self.assertTrue(replacement_preflight(self.inventory, "s2", "Judul Slide"))

    def test_partial_inventory_cannot_authorize_replace(self):
        self.inventory["slideCount"] = 57
        with self.assertRaises(ValueError):
            replacement_preflight(self.inventory, "s1", "Judul Slide")

    def test_multiline_search_is_rejected(self):
        with self.assertRaises(ValueError):
            replacement_preflight(self.inventory, "s1", "Judul\nSlide")

    def test_targeted_batch_is_allowed(self):
        after = copy.deepcopy(self.inventory)
        after["slides"][0]["text"] = "Mission"
        self.assertEqual(batch_changes(self.inventory, after, ["s1"]), [])

    def test_untargeted_global_change_stops_batch(self):
        after = copy.deepcopy(self.inventory)
        after["slides"][1]["text"] = "Corrupted"
        self.assertTrue(batch_changes(self.inventory, after, ["s1"]))

    def test_changed_order_stops_population(self):
        after = copy.deepcopy(self.inventory)
        after["slides"].reverse()
        self.assertTrue(batch_changes(self.inventory, after, ["s1"]))

    def test_complete_fixture_passes(self):
        self.assertEqual(self.errors(), [])

    def test_headings_without_authored_body_fail(self):
        self.readback["slides"][0]["text"]["body"] = "Sebuah Mentari yang paras eloknya tersohor"
        self.assertTrue(any("Text mismatch" in e for e in self.errors()))

    def test_extra_library_slide_fails(self):
        self.readback["slides"].append({"slideId": "library"})
        self.readback["slideCount"] = 2
        self.assertTrue(any("count/order" in e for e in self.errors()))

    def test_thumbnail_only_evidence_fails(self):
        self.readback["slides"][0] = {"slideId": "s1", "text": {"title": "Mission"}}
        self.assertTrue(any("Native object inventory" in e for e in self.errors()))

    def test_missing_visual_page_fails(self):
        self.visual["pages"] = []
        self.assertTrue(self.errors())

    def test_stale_visual_review_fails(self):
        self.readback["slides"][0]["layoutCheckPassed"] = False
        self.assertTrue(any("stale" in e for e in self.errors()))

    def test_missing_bounds_review_fails(self):
        self.readback["slides"][0].pop("boundsCheckPassed")
        self.assertTrue(any("bounds/overflow" in e for e in self.errors()))

    def test_changed_screenshot_fails(self):
        (self.base / "page.png").write_bytes(b"not a PNG")
        self.assertTrue(any("Screenshot invalid" in e for e in self.errors()))

    def test_unmapped_leftover_text_fails(self):
        self.readback["slides"][0]["text"]["extra"] = "text"
        self.readback["slides"][0]["objectIds"].append("extra")
        self.assertTrue(any("Unmapped" in e for e in self.errors()))

    def test_fake_placeholder_body_manifest_fails(self):
        self.manifest["slides"][0]["text"]["body"] = "text"
        self.readback["slides"][0]["text"]["body"] = "text"
        self.assertTrue(any("Missing authored body" in e for e in self.errors()))

    def test_reload_evidence_required(self):
        self.readback["persistedAfterReload"] = False
        self.assertTrue(any("reload" in e for e in self.errors()))

    def test_body_mapping_required(self):
        self.manifest["slides"][0]["bodyObjectIds"] = []
        self.assertTrue(any("mapped body" in e for e in self.errors()))

    def test_editorial_title_must_be_mapped_once(self):
        self.manifest["slides"][0]["text"]["title"] = "Different heading"
        self.readback["slides"][0]["text"]["title"] = "Different heading"
        self.assertTrue(any("Editorial title" in e for e in self.errors()))

    def test_duplicate_editorial_title_objects_fail(self):
        self.manifest["slides"][0]["text"]["title-copy"] = "Mission"
        self.readback["slides"][0]["text"]["title-copy"] = "Mission"
        self.readback["slides"][0]["objectIds"].append("title-copy")
        self.assertTrue(any("Editorial title" in e for e in self.errors()))


if __name__ == "__main__":
    unittest.main()
