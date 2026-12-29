import unittest
from types import SimpleNamespace

from market_onboarding import (
    MIN_TOOLTIP_CONFIDENCE, TooltipSample, choose_sample_cards,
    validate_tooltip_sample, build_market_profile, profile_matches_screen,
)


class OnboardingTests(unittest.TestCase):
    def setUp(self):
        self.cards = [
            SimpleNamespace(index=0, item="Diamond Helmet", price=1200),
            SimpleNamespace(index=1, item="Diamond Helmet", price=1100),
            SimpleNamespace(index=2, item="Netherite Sword", price=2500),
            SimpleNamespace(index=3, item="", price=None),
        ]

    def test_sample_selection_skips_duplicates_and_unreadable_cards(self):
        selected = choose_sample_cards(self.cards, 4)
        self.assertEqual([card.index for card in selected], [0, 1, 2])

    def test_tooltip_must_match_card_name_price_and_confidence(self):
        sample = validate_tooltip_sample(
            self.cards[0],
            "Diamond Helmet\nCena: 1.2k\nSprzedawca: Steve\nNaprawy: 2",
            0.91,
        )
        self.assertTrue(sample.verified)
        self.assertTrue(sample.seller_detected)
        self.assertEqual(sample.seller, "Steve")
        self.assertTrue(sample.repairs_detected)
        self.assertEqual(sample.repairs, 2)
        self.assertAlmostEqual(sample.confidence, 0.91)

    def test_low_confidence_matching_tooltip_is_rejected(self):
        sample = validate_tooltip_sample(
            self.cards[0],
            "Diamond Helmet\nCena: 1.2k\nSprzedawca: Steve",
            MIN_TOOLTIP_CONFIDENCE - 0.01,
        )
        self.assertFalse(sample.verified)
        self.assertIn("Pewność OCR", sample.reason)

    def test_mismatched_tooltip_is_rejected(self):
        sample = validate_tooltip_sample(
            self.cards[0], "Netherite Sword\nCena: 2.5k\nSprzedawca: Alex", 0.99
        )
        self.assertFalse(sample.verified)

    def test_profile_requires_three_verified_tooltips_and_seller(self):
        report = SimpleNamespace(
            market_detected=True, screen_width=1920, screen_height=1080,
            market_score=8, anchors_found=["search", "seller", "price"],
        )
        grid = SimpleNamespace(as_dict=lambda: {
            "left": 100, "top": 100, "width": 900, "height": 400
        })
        samples = [
            TooltipSample(i, f"Item {i}", 100.0, f"Item {i}", 100.0,
                          i == 0, False, False, 0.9, True, "ok")
            for i in range(3)
        ]
        profile = build_market_profile(report, grid, samples)
        self.assertIsNotNone(profile)
        self.assertTrue(profile["ready"])
        self.assertTrue(profile_matches_screen(profile, 1920, 1080))
        self.assertFalse(profile_matches_screen(profile, 1280, 720))

    def test_profile_rejects_low_confidence_even_if_marked_verified(self):
        report = SimpleNamespace(
            market_detected=True, screen_width=1920, screen_height=1080,
            market_score=8, anchors_found=["search", "seller", "price"],
        )
        grid = SimpleNamespace(as_dict=lambda: {"left": 0, "top": 0, "width": 900, "height": 400})
        samples = [
            TooltipSample(i, f"Item {i}", 100, f"Item {i}", 100,
                          i == 0, False, False, 0.2, True, "bad OCR")
            for i in range(3)
        ]
        self.assertIsNone(build_market_profile(report, grid, samples))

    def test_profile_rejects_insufficient_or_missing_seller_evidence(self):
        report = SimpleNamespace(
            market_detected=True, screen_width=1920, screen_height=1080,
            market_score=8, anchors_found=["search", "seller", "price"],
        )
        grid = SimpleNamespace(as_dict=lambda: {"left": 0, "top": 0, "width": 900, "height": 400})
        too_few = [TooltipSample(0, "Item", 100, "Item", 100, True, False, False, .9, True, "ok")]
        no_seller = [
            TooltipSample(i, f"Item {i}", 100, f"Item {i}", 100,
                          False, False, False, .9, True, "ok")
            for i in range(3)
        ]
        self.assertIsNone(build_market_profile(report, grid, too_few))
        self.assertIsNone(build_market_profile(report, grid, no_seller))


if __name__ == "__main__":
    unittest.main()
