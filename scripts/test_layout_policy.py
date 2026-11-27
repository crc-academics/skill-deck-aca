#!/usr/bin/env python3
"""Regression checks for deterministic CRC layout and manifest policy."""

import copy
import json
import unittest
from pathlib import Path

from layout_policy import choose_layout, layout_family, theme_family, validate_manifest_contract


CATALOG = json.loads((Path(__file__).resolve().parent.parent / "references/template-catalog.json").read_text())


class LayoutPolicyTests(unittest.TestCase):
    def spec(self, index=36):
        source = next(s for s in CATALOG["slides"] if s["index"] == index)
        return {
            "key": "mission",
            "slideId": "result-1",
            "sourceSlideId": source["slideId"],
            "role": "content",
            "editorialTitle": "Kit sensor untuk misi",
            "layoutReason": "Dua visual pendek dengan keterangan yang berdampingan",
            "layoutFamily": layout_family(index, "content"),
            "themeFamily": theme_family(index),
            "contentProfile": {"bodyDensity": "short", "pointCount": 2, "imageCount": 2},
            "bodyObjectIds": ["body-left", "body-right"],
            "text": {"title": "Kit sensor untuk misi", "body-left": "Sensor kiri.", "body-right": "Sensor kanan."},
            "media": {"image-left": {"type": "image"}, "image-right": {"type": "image"}},
            "mediaSlots": {"image-left": {"slotRole": "left-image", "fit": "contain"},
                           "image-right": {"slotRole": "right-image", "fit": "contain"}},
        }

    def test_theme_ranges_follow_user_palette(self):
        self.assertEqual(theme_family(15), "native-core")
        self.assertEqual(theme_family(16), "blue")
        self.assertEqual(theme_family(31), "blue")
        self.assertEqual(theme_family(32), "green")
        self.assertEqual(theme_family(51), "purple")

    def test_slide_three_is_not_an_automatic_divider(self):
        self.assertEqual(layout_family(3, "content"), "review-required")
        self.assertEqual(choose_layout({"role": "divider"})["candidates"], [53, 54])

    def test_choose_layout_keeps_family_and_theme_aligned(self):
        result = choose_layout({"role": "content", "imageCount": 1,
                                "bodyDensity": "long", "themeFamily": "orange"})
        self.assertEqual(result, {"family": "one-image", "candidates": [40]})

    def test_contract_accepts_browser_slide_id_as_key(self):
        manifest = {"slides": [self.spec()]}
        browser_manifest = copy.deepcopy(manifest)
        browser_manifest["slides"][0].pop("key")
        validate_manifest_contract(browser_manifest, CATALOG["slides"], require_keys=False)

    def test_contract_rejects_wrong_theme_family(self):
        spec = self.spec()
        spec["themeFamily"] = "native-core"
        with self.assertRaisesRegex(ValueError, "Theme family mismatch"):
            validate_manifest_contract({"slides": [spec]}, CATALOG["slides"])

    def test_contract_rejects_media_without_slot_role(self):
        spec = self.spec()
        spec["mediaSlots"]["image-left"] = {"fit": "contain"}
        with self.assertRaisesRegex(ValueError, "slotRole"):
            validate_manifest_contract({"slides": [spec]}, CATALOG["slides"])

    def test_contract_rejects_media_without_explicit_contain(self):
        spec = self.spec()
        spec["mediaSlots"]["image-left"] = {"slotRole": "left-image"}
        with self.assertRaisesRegex(ValueError, "explicitly use contain"):
            validate_manifest_contract({"slides": [spec]}, CATALOG["slides"])

    def test_contract_rejects_wrong_media_cardinality(self):
        spec = self.spec(index=35)
        with self.assertRaisesRegex(ValueError, "one authored media"):
            validate_manifest_contract({"slides": [spec]}, CATALOG["slides"])

    def test_contract_rejects_text_media_slot_collision(self):
        spec = self.spec()
        spec["text"]["image-left"] = "Should not be here"
        with self.assertRaisesRegex(ValueError, "both text and media"):
            validate_manifest_contract({"slides": [spec]}, CATALOG["slides"])

    def test_contract_rejects_placeholder_body_when_strict(self):
        spec = self.spec()
        spec["text"]["body-left"] = "text"
        with self.assertRaisesRegex(ValueError, "Placeholder/sample"):
            validate_manifest_contract({"slides": [spec]}, CATALOG["slides"])

    def test_contract_rejects_empty_editorial_title(self):
        spec = self.spec()
        spec["editorialTitle"] = "   "
        with self.assertRaisesRegex(ValueError, "Missing editorial title"):
            validate_manifest_contract({"slides": [spec]}, CATALOG["slides"])


if __name__ == "__main__":
    unittest.main()
