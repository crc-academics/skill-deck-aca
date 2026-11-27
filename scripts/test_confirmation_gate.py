import unittest

from confirmation_gate import (
    ConfirmationGateError,
    build_topic_manifest,
    record_approval,
    render_confirmation_message,
    validate_gate,
)


VALID_BRIEF = {
    "deckName": "Test Deck",
    "audience": "Guru",
    "goal": "Paham alur materi",
    "topics": [
        {
            "title": "Robot A",
            "layoutFamily": "one-image",
            "themeFamily": "blue",
            "mediaSummary": "1 image",
        },
        {
            "title": "",
            "layoutFamily": "text-content",
            "themeFamily": "green",
            "mediaSummary": "",
        },
    ],
    "requiredMedia": [
        {"slotRole": "left-image", "intrinsicWidth": 1600, "intrinsicHeight": 900, "fit": "contain"},
    ],
    "themeOverrides": [],
    "openQuestions": ["Apakah ada media tambahan?"],
}


class TestConfirmationGate(unittest.TestCase):
    def test_build_topic_manifest_requires_non_empty_topic(self):
        with self.assertRaises(ConfirmationGateError):
            build_topic_manifest({"topics": [{"title": ""}]})

    def test_build_topic_manifest_normalizes_topics(self):
        manifest = build_topic_manifest(VALID_BRIEF)
        self.assertEqual(manifest["deckName"], "Test Deck")
        self.assertEqual(len(manifest["topics"]), 1)
        self.assertEqual(manifest["topics"][0]["title"], "Robot A")
        self.assertEqual(manifest["requiredMedia"][0]["fit"], "contain")

    def test_render_confirmation_message_contains_topics_and_open_questions(self):
        manifest = build_topic_manifest(VALID_BRIEF)
        message = render_confirmation_message(manifest)
        self.assertIn("Deck: Test Deck", message)
        self.assertIn("Robot A", message)
        self.assertIn("Open questions:", message)
        self.assertIn("Apakah ada media tambahan?", message)

    def test_record_approval_sets_true_for_approved_replies(self):
        manifest = build_topic_manifest(VALID_BRIEF)
        gate = record_approval(manifest, "Oke, lanjut")
        self.assertTrue(gate["userApproval"])
        self.assertEqual(gate["topicCount"], 1)
        self.assertIn("blue", gate["themeSummary"])

    def test_record_approval_blocks_negative_replies(self):
        manifest = build_topic_manifest(VALID_BRIEF)
        gate = record_approval(manifest, "No, cancel")
        self.assertFalse(gate["userApproval"])

    def test_validate_gate_requires_dict_and_true_approval(self):
        with self.assertRaises(ConfirmationGateError):
            validate_gate(None)

        with self.assertRaises(ConfirmationGateError):
            validate_gate({"userApproval": False, "topicCount": 1})

        gate = {"userApproval": True, "topicCount": 1, "planVersion": "abc"}
        self.assertEqual(validate_gate(gate), gate)


if __name__ == "__main__":
    unittest.main()
