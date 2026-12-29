import unittest
import tempfile
from pathlib import Path

from market_capture import missing_ocr_languages, tessdata_path_for_executable


class MissingOcrLanguagesTests(unittest.TestCase):
    def test_both_required_languages_available(self):
        self.assertEqual(missing_ocr_languages(["eng", "pol", "osd"]), ())

    def test_reports_polish_language_missing(self):
        self.assertEqual(missing_ocr_languages(["eng"]), ("pol",))

    def test_reports_both_languages_missing(self):
        self.assertEqual(missing_ocr_languages(["osd"]), ("eng", "pol"))

    def test_ignores_unrelated_installed_languages(self):
        self.assertEqual(missing_ocr_languages(["deu", "fra"]), ("eng", "pol"))


class TessdataPathTests(unittest.TestCase):
    def test_finds_adjacent_tessdata_directory(self):
        with tempfile.TemporaryDirectory() as folder:
            exe = Path(folder) / "tesseract.exe"
            data = Path(folder) / "tessdata"
            data.mkdir()
            self.assertEqual(tessdata_path_for_executable(exe), str(data.resolve()))

    def test_returns_none_when_tessdata_is_missing(self):
        with tempfile.TemporaryDirectory() as folder:
            exe = Path(folder) / "tesseract.exe"
            self.assertIsNone(tessdata_path_for_executable(exe))

    def test_returns_none_for_empty_executable(self):
        self.assertIsNone(tessdata_path_for_executable(""))


if __name__ == "__main__":
    unittest.main()
