import unittest
from app.language_analysis import analyze_text


class LanguageAnalysisTests(unittest.TestCase):
    def test_detects_latin_and_indic_script_mix_without_guessing_language(self):
        result = analyze_text("The report says भारत is growing")
        self.assertTrue(result["script_mixed"])
        self.assertTrue(result["possible_code_mixing"])
        self.assertEqual(result["language_identification"], "NOT_INFERRED")
        self.assertIn("Devanagari", result["scripts_detected"])

    def test_does_not_call_romanized_text_a_detected_language(self):
        result = analyze_text("Ninna report chala useful ga undi")
        self.assertEqual(result["scripts_detected"], ["Latin"])
        self.assertEqual(result["romanized_language_identification"], "NOT_SUPPORTED")

    def test_rejects_empty_text(self):
        with self.assertRaises(ValueError):
            analyze_text("   ")


if __name__ == "__main__":
    unittest.main()
