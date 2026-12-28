import unittest
from app.language_registry import get_registry

class LanguageRegistryTests(unittest.TestCase):
    def test_registry_has_english_and_22_scheduled_languages(self):
        registry = get_registry()
        self.assertEqual(registry["count"], 23)
        self.assertEqual(len({item["code"] for item in registry["items"]}), 23)
        self.assertEqual(len({item["name"] for item in registry["items"]}), 23)

    def test_translation_and_chat_coverage_are_not_conflated(self):
        registry = get_registry()
        self.assertTrue(all(item["sarvam_translate"] for item in registry["items"]))
        self.assertEqual(sum(item["sarvam_105b"] for item in registry["items"]), 11)
        self.assertTrue(all(item["proofloop_status"] == "NOT_TESTED" for item in registry["items"]))

    def test_writing_formats_are_available_as_experiment_tracks(self):
        self.assertEqual(
            {item["id"] for item in get_registry()["formats"]},
            {"native", "romanized", "code_mixed"},
        )

if __name__ == "__main__":
    unittest.main()
