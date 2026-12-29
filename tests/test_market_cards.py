import unittest
from unittest.mock import patch
from PIL import Image, ImageDraw
from market_cards import read_visible_cards


class VisibleCardTests(unittest.TestCase):
    def test_rejects_invalid_grid(self):
        image = Image.new("RGB", (900, 400), "white")
        with self.assertRaises(ValueError):
            read_visible_cards(image, (0, 0, 900, 400), columns=0)

    def test_rejects_grid_outside_image(self):
        image = Image.new("RGB", (900, 400), "white")
        with self.assertRaises(ValueError):
            read_visible_cards(image, (0, 0, 901, 400))

    @patch("market_cards.pytesseract.image_to_data")
    def test_reads_card_title_price_and_color(self, ocr):
        image = Image.new("RGB", (300, 160), "#15121b")
        draw = ImageDraw.Draw(image)
        draw.text((25, 30), "Diamond Sword", fill="#ff3333")
        draw.text((25, 90), "$500", fill="#ffffff")
        ocr.return_value = {
            "text": ["Diamond", "Sword", "$500"],
            "conf": ["95", "94", "96"],
            "left": [28, 130, 28], "top": [48, 48, 168],
            "width": [100, 90, 70], "height": [30, 30, 30],
        }
        cards = read_visible_cards(image, (0, 0, 300, 160), columns=1, rows=1)
        self.assertEqual(len(cards), 1)
        self.assertEqual(cards[0].item, "Diamond Sword")
        self.assertEqual(cards[0].price, 500)
        self.assertEqual(cards[0].title_color, "red")

    @patch("market_cards.pytesseract.image_to_data")
    def test_combat_stat_is_not_mistaken_for_price(self, ocr):
        image = Image.new("RGB", (300, 160), "#15121b")
        ocr.return_value = {
            "text": ["Diamond", "Sword", "Attack", "Damage", "9"],
            "conf": ["95", "94", "95", "95", "96"],
            "left": [28, 130, 28, 130, 245],
            "top": [48, 48, 110, 110, 110],
            "width": [100, 90, 100, 100, 20],
            "height": [30, 30, 30, 30, 30],
        }
        cards = read_visible_cards(image, (0, 0, 300, 160), columns=1, rows=1)
        self.assertEqual(cards[0].item, "Diamond Sword")
        self.assertIsNone(cards[0].price)


    def test_page_change_requires_multiple_same_slot_differences(self):
        from market_cards import page_change_observed
        before = (("sword", 100), ("helmet", 200), ("boots", 300), ("axe", 400))
        changed = (("sword", 100), ("chestplate", 220), ("bow", 330), ("axe", 400))
        same = before
        self.assertTrue(page_change_observed(before, changed))
        self.assertFalse(page_change_observed(before, same))
        self.assertFalse(page_change_observed(before, (("sword", 100), None, None, None)))
        self.assertFalse(page_change_observed(before, (("sword", 100), ("helmet", 200), ("boots", 301), ("axe", 400))))

    def test_return_to_original_page_is_verified_conservatively(self):
        from market_cards import page_return_observed
        before = (("sword", 100), ("helmet", 200), ("boots", 300), ("axe", 400))
        returned = (("sword", 100), ("helmet", 200), ("boots", 300), ("axe", 400))
        wrong = (("sword", 100), ("chestplate", 220), ("bow", 330), ("axe", 400))
        self.assertTrue(page_return_observed(before, returned))
        self.assertFalse(page_return_observed(before, wrong))
        self.assertFalse(page_return_observed(before, (None, None, None, None)))


    def test_purchase_guard_requires_exact_same_slot_identity(self):
        from market_cards import VisibleCard, card_identity_matches
        expected = VisibleCard(0, 0, 0, "Diamond Sword", 1100.0, "purple", .95, "", ())
        same = VisibleCard(0, 0, 0, "Diamond  Sword", 1100.0, "purple", .94, "", ())
        changed_name = VisibleCard(0, 0, 0, "Diamond Axe", 1100.0, "purple", .95, "", ())
        changed_price = VisibleCard(0, 0, 0, "Diamond Sword", 1099.0, "purple", .95, "", ())
        changed_color = VisibleCard(0, 0, 0, "Diamond Sword", 1100.0, "red", .95, "", ())
        unreadable = VisibleCard(0, 0, 0, "", None, "unknown", 0.0, "", ())
        self.assertTrue(card_identity_matches(expected, same))
        self.assertFalse(card_identity_matches(expected, changed_name))
        self.assertFalse(card_identity_matches(expected, changed_price))
        self.assertFalse(card_identity_matches(expected, changed_color))
        self.assertFalse(card_identity_matches(expected, unreadable))

    def test_purchase_guard_allows_color_comparison_when_original_color_unknown(self):
        from market_cards import VisibleCard, card_identity_matches
        expected = VisibleCard(0, 0, 0, "Iron Helmet", 250.0, "unknown", .90, "", ())
        observed = VisibleCard(0, 0, 0, "Iron Helmet", 250.0, "blue", .93, "", ())
        self.assertTrue(card_identity_matches(expected, observed))



    @patch("market_cards.pytesseract.image_to_data")
    def test_reads_only_requested_card_with_correct_grid_coordinates(self, ocr):
        from market_cards import read_visible_card
        image = Image.new("RGB", (900, 400), "#15121b")
        ocr.return_value = {
            "text": ["Diamond", "Sword", "$500"],
            "conf": ["95", "94", "96"],
            "left": [8, 48, 8], "top": [12, 12, 48],
            "width": [38, 35, 25], "height": [12, 12, 12],
        }
        card = read_visible_card(image, (0, 0, 900, 400), 10, columns=9, rows=4)
        self.assertEqual((card.index, card.row, card.column), (10, 1, 1))
        self.assertEqual(card.item, "Diamond Sword")
        self.assertEqual(card.price, 500)
        self.assertEqual(ocr.call_count, 1)

    def test_single_card_reader_rejects_out_of_range_index(self):
        from market_cards import read_visible_card
        image = Image.new("RGB", (900, 400), "white")
        with self.assertRaises(ValueError):
            read_visible_card(image, (0, 0, 900, 400), 36, columns=9, rows=4)



if __name__ == "__main__":
    unittest.main()
