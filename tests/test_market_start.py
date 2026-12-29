import unittest

from market_start import grid_bounds_in_capture


class GridBoundsTests(unittest.TestCase):
    def test_primary_screen_origin(self):
        self.assertEqual(
            grid_bounds_in_capture((100, 120, 900, 400), (1920, 1080)),
            (100, 120, 900, 400),
        )

    def test_virtual_desktop_offset_is_removed(self):
        self.assertEqual(
            grid_bounds_in_capture((0, 100, 800, 360), (1920, 1080), (-1920, 0)),
            (1920, 100, 800, 360),
        )

    def test_rejects_negative_local_origin(self):
        self.assertIsNone(
            grid_bounds_in_capture((0, 0, 300, 200), (1920, 1080), (100, 0))
        )

    def test_rejects_right_edge_overflow(self):
        self.assertIsNone(grid_bounds_in_capture((1800, 0, 200, 200), (1920, 1080)))

    def test_rejects_bottom_edge_overflow(self):
        self.assertIsNone(grid_bounds_in_capture((0, 1000, 200, 100), (1920, 1080)))

    def test_rejects_empty_or_invalid_dimensions(self):
        self.assertIsNone(grid_bounds_in_capture((0, 0, 0, 200), (1920, 1080)))
        self.assertIsNone(grid_bounds_in_capture((0, 0, 200, 200), (0, 1080)))


if __name__ == "__main__":
    unittest.main()
