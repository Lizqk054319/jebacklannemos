import csv
import tempfile
import unittest
from pathlib import Path

from market_history import HISTORY_CSV_FIELDS, history_query_matches, write_history_csv


class HistoryQueryTests(unittest.TestCase):
    def test_empty_query_matches_everything(self):
        self.assertTrue(history_query_matches("", ["Diamond Sword"]))
        self.assertTrue(history_query_matches("   ", []))

    def test_query_is_case_insensitive_and_searches_all_columns(self):
        self.assertTrue(history_query_matches("seller42", ["Diamond Sword", "Seller42", 500]))
        self.assertTrue(history_query_matches("sharpness", ["Sword", "Sharpness V"]))
        self.assertFalse(history_query_matches("emerald", ["Diamond Sword", "Seller42", 500]))

    def test_none_values_are_ignored(self):
        self.assertTrue(history_query_matches("sword", ["Sword", None]))


class HistoryCsvTests(unittest.TestCase):
    def test_exports_unicode_and_enchant_lists_as_utf8_csv(self):
        records = [{
            "time": "2026-12-29 12:00:00",
            "item": "Miecz Życia",
            "price": 1250,
            "seller": "Gracz",
            "enchants": ["Szybkość II", "Otrucie"],
            "repairs": 2,
            "name_color": "purple",
            "extra_ignored": "not exported",
        }]
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "history.csv"
            count = write_history_csv(path, records)
            self.assertEqual(count, 1)
            raw = path.read_bytes()
            self.assertTrue(raw.startswith(b"\\xef\\xbb\\xbf"))
            with path.open(encoding="utf-8-sig", newline="") as handle:
                rows = list(csv.DictReader(handle))
        self.assertEqual(rows[0]["item"], "Miecz Życia")
        self.assertEqual(rows[0]["enchants"], "Szybkość II, Otrucie")
        self.assertEqual(rows[0]["price"], "1250")
        self.assertEqual(set(rows[0]), set(HISTORY_CSV_FIELDS))

    def test_missing_or_null_enchantments_export_as_empty_text(self):
        records = [{"item": "Sword", "enchants": None}, {"item": "Helmet"}]
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "history.csv"
            self.assertEqual(write_history_csv(path, records), 2)
            with path.open(encoding="utf-8-sig", newline="") as handle:
                rows = list(csv.DictReader(handle))
        self.assertEqual([row["enchants"] for row in rows], ["", ""])


if __name__ == "__main__":
    unittest.main()
