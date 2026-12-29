import unittest

from market_capture import missing_ocr_languages


class MissingOcrLanguagesTests(unittest.TestCase):
    def test_both_required_languages_available(self):
        self.assertEqual(missing_ocr_languages(["eng", "pol", "osd"]), ())

    def test_reports_polish_language_missing(self):
        self.assertEqual(missing_ocr_languages(["eng"]), ("pol",))

    def test_reports_both_languages_missing(self):
        self.assertEqual(missing_ocr_languages(["osd"]), ("eng", "pol"))

    def test_ignores_unrelated_installed_languages(self):
        self.assertEqual(missing_ocr_languages(["deu", "fra"]), ("eng", "pol"))


if __name__ == "__main__":
    unittest.main()
