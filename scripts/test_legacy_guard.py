import unittest

from legacy_guard import reject_legacy_path


class LegacyGuardTests(unittest.TestCase):
    def test_legacy_mutation_path_is_blocked(self):
        with self.assertRaisesRegex(RuntimeError, "Legacy CRC Slides path disabled"):
            reject_legacy_path("build_full_cutebot_deck.py")


if __name__ == "__main__":
    unittest.main()
