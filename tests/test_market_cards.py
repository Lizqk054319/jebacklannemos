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
            "left": [60, 300, 60], "top": [90, 90, 270],
            "width": [210, 135, 120], "height": [45, 45, 45],
        }
        cards = read_visible_cards(image, (0, 0, 300, 160), columns=1, rows=1)
        self.assertEqual(len(cards), 1)
        self.assertEqual(cards[0].item, "Diamond Sword")
        self.assertEqual(cards[0].price, 500)
        self.assertEqual(cards[0].title_color, "red")


if __name__ == "__main__":
    unittest.main()
