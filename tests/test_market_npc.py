import unittest

from market_npc import NPCInteractionPoint, map_picker_point, market_return_verified


class NPCInteractionPointTests(unittest.TestCase):
    def test_round_trip_and_exact_geometry_resolution(self):
        point = NPCInteractionPoint(420, 260, 1920, 1080, -1920, 0)
        restored = NPCInteractionPoint.from_dict(point.as_dict())
        self.assertEqual(restored.global_position((1920, 1080), (-1920, 0)), (-1500, 260))

    def test_refuses_changed_resolution_or_monitor_origin(self):
        point = NPCInteractionPoint(420, 260, 1920, 1080, 0, 0)
        self.assertIsNone(point.global_position((2560, 1440), (0, 0)))
        self.assertIsNone(point.global_position((1920, 1080), (-1920, 0)))

    def test_rejects_out_of_bounds_saved_point(self):
        with self.assertRaises(ValueError):
            NPCInteractionPoint(1920, 10, 1920, 1080, 0, 0)

    def test_preview_mapping_accounts_for_letterboxing(self):
        self.assertEqual(map_picker_point(500, 500, 1000, 1000, 1920, 1080), (960, 540))
        self.assertIsNone(map_picker_point(500, 10, 1000, 1000, 1920, 1080))

    def test_market_return_requires_two_positive_stable_captures(self):
        self.assertTrue(market_return_verified(True, True, (1920, 1080), (1920, 1080), (0, 0), (0, 0)))
        self.assertFalse(market_return_verified(True, False, (1920, 1080), (1920, 1080), (0, 0), (0, 0)))
        self.assertFalse(market_return_verified(True, True, (1920, 1080), (2560, 1440), (0, 0), (0, 0)))
        self.assertFalse(market_return_verified(True, True, (1920, 1080), (1920, 1080), (0, 0), (-1920, 0)))


if __name__ == "__main__":
    unittest.main()
