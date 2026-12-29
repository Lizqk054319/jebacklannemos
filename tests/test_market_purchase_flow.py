import unittest

from market_core import Listing
from market_purchase import PurchaseControl, PurchaseDialog
from market_purchase_flow import authorize_purchase


class PurchaseAuthorizationTests(unittest.TestCase):
    def setUp(self):
        self.listing = Listing(
            item="Diamond Helmet", price=1200, seller="Steve",
            tooltip_verified=True, name_color="white",
        )
        self.rule = {
            "enabled": True, "item": "Diamond Helmet", "limit": 1500,
            "exact_name": True, "ignore_named": True, "enchant_mode": "any",
        }
        self.first = PurchaseDialog(
            PurchaseControl((280, 330), (250, 300, 310, 360), "green"),
            PurchaseControl((530, 330), (500, 300, 560, 360), "red"),
            .95, "Potwierdź zakup", "Wróć",
        )
        self.second = PurchaseDialog(
            PurchaseControl((282, 331), (252, 302, 312, 362), "green"),
            PurchaseControl((532, 331), (502, 302, 562, 362), "red"),
            .94, "Potwierdź zakup", "Wróć",
        )

    def authorize(self, **overrides):
        args = dict(
            listing=self.listing, rule=self.rule,
            first_dialog=self.first, second_dialog=self.second,
            auto_buy_enabled=True, expected_item="Diamond Helmet",
            expected_price=1200,
        )
        args.update(overrides)
        return authorize_purchase(**args)

    def test_all_evidence_and_explicit_opt_in_authorize(self):
        result = self.authorize()
        self.assertTrue(result.allowed)
        self.assertEqual(result.seller, "Steve")

    def test_auto_buy_must_be_explicitly_enabled(self):
        self.assertFalse(self.authorize(auto_buy_enabled=False).allowed)

    def test_tooltip_must_be_verified(self):
        self.listing.tooltip_verified = False
        self.assertFalse(self.authorize().allowed)

    def test_seller_must_be_present(self):
        self.listing.seller = ""
        self.assertFalse(self.authorize().allowed)

    def test_expected_item_must_match_exactly(self):
        self.assertFalse(self.authorize(expected_item="Diamond Sword").allowed)

    def test_expected_price_must_match(self):
        self.assertFalse(self.authorize(expected_price=1000).allowed)

    def test_rule_price_limit_is_enforced(self):
        self.rule["limit"] = 1000
        self.assertFalse(self.authorize().allowed)

    def test_stable_two_frame_dialog_is_required(self):
        self.assertFalse(self.authorize(second_dialog=None).allowed)

    def test_red_confirm_or_reversed_layout_is_not_authorized(self):
        self.second = PurchaseDialog(
            PurchaseControl((530, 330), (500, 300, 560, 360), "red"),
            PurchaseControl((280, 330), (250, 300, 310, 360), "green"),
            .95, "Potwierdź zakup", "Wróć",
        )
        self.assertFalse(self.authorize().allowed)


if __name__ == "__main__":
    unittest.main()
