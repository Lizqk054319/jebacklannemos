import unittest
from PIL import Image
from market_vision import ScreenWord, analyse_market_screen


def w(text):
    return ScreenWord(text, 95, 10, 10, 30, 12)


class MarketVisionTests(unittest.TestCase):
    def test_multiple_anchors_confirm_market(self):
        report = analyse_market_screen(Image.new("RGB", (800, 600)), [w("Szukaj"), w("Cena"), w("Sprzedawca"), w("Wygasa")])
        self.assertTrue(report.market_detected)
        self.assertEqual(set(report.anchors_found), {"search", "price", "seller", "expiry"})

    def test_search_tooltip_alone_is_not_enough(self):
        report = analyse_market_screen(Image.new("RGB", (800, 600)), [w("Szukaj")])
        self.assertFalse(report.market_detected)

    def test_inventory_is_excluded(self):
        report = analyse_market_screen(Image.new("RGB", (800, 600)), [w("Szukaj"), w("Cena"), w("Sprzedawca"), w("Ekwipunek")])
        self.assertFalse(report.market_detected)
        self.assertIn("Ekwipunek", report.excluded_ui_detected)

    def test_sorting_labels_alone_do_not_confirm_market(self):
        report = analyse_market_screen(
            Image.new("RGB", (800, 600)),
            [w("Najnowsze"), w("Najstarsze"), w("Najtańsze"), w("Najdroższe")],
        )
        self.assertFalse(report.market_detected)

    def test_three_independent_market_anchors_are_sufficient(self):
        report = analyse_market_screen(
            Image.new("RGB", (800, 600)),
            [w("Szukaj"), w("Sprzedawca"), w("Cena")],
        )
        self.assertTrue(report.market_detected)


if __name__ == "__main__":
    unittest.main()
