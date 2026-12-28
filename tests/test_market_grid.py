import unittest
from PIL import Image, ImageDraw
from market_grid import detect_listing_grid


class ListingGridDetectionTests(unittest.TestCase):
    def test_requires_market_confirmation(self):
        image = Image.new("RGB", (1200, 800), "#17121f")
        self.assertIsNone(detect_listing_grid(image, market_confirmed=False))

    def test_rejects_plain_screen(self):
        image = Image.new("RGB", (1200, 800), "#17121f")
        self.assertIsNone(detect_listing_grid(image, market_confirmed=True))

    def test_detects_synthetic_regular_grid(self):
        image = Image.new("RGB", (1200, 800), "#17121f")
        draw = ImageDraw.Draw(image)
        left, top, cell_w, cell_h = 150, 170, 90, 75
        for col in range(10):
            x = left + col * cell_w
            draw.line((x, top, x, top + 4*cell_h), fill="#e0dce5", width=3)
        for row in range(5):
            y = top + row * cell_h
            draw.line((left, y, left + 9*cell_w, y), fill="#e0dce5", width=3)
        result = detect_listing_grid(image, market_confirmed=True)
        self.assertIsNotNone(result)
        self.assertEqual(result.columns, 9)
        self.assertEqual(result.rows, 4)
        self.assertGreaterEqual(result.confidence, 0.78)
        self.assertAlmostEqual(result.left, 150, delta=5)
        self.assertAlmostEqual(result.top, 170, delta=5)
        self.assertAlmostEqual(result.width, 810, delta=5)
        self.assertAlmostEqual(result.height, 300, delta=5)


if __name__ == "__main__":
    unittest.main()
