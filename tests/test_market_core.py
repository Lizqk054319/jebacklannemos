import unittest
from market_core import Listing, parse_number, parse_tooltip, matches_rule, price_summary, basic_matches_rule, listing_seen_key


class MarketCoreTests(unittest.TestCase):
    def test_compact_prices(self):
        self.assertEqual(parse_number("1.1k"), 1100)
        self.assertEqual(parse_number("1,1k"), 1100)
        self.assertEqual(parse_number("$250"), 250)

    def test_tooltip_fields(self):
        listing = parse_tooltip("""Diamond Helmet
Protection IV
Mending
Naprawy: 2
Cena: 1.1k
Sprzedawca: oskarek_67XD
Wygasa za: 23h 34m""")
        self.assertEqual(listing.item, "Diamond Helmet")
        self.assertEqual(listing.price, 1100)
        self.assertEqual(listing.repairs, 2)
        self.assertEqual(listing.seller, "oskarek_67XD")
        self.assertEqual(listing.expires, "23h 34m")
        self.assertEqual(len(listing.enchants), 2)

    def test_filter_checks_enchants_and_repairs(self):
        listing = parse_tooltip("""Diamond Helmet
Protection IV
Mending
Naprawy: 2
Cena: 1.1k""")
        rule = {"item": "diamond helmet", "limit": 1200,
                "enchants": ["Protection 4", "Mending"],
                "min_repairs": 1, "max_repairs": 3}
        self.assertTrue(matches_rule(listing, rule))
        rule["enchants"] = ["Sharpness I"]
        self.assertFalse(matches_rule(listing, rule))

    def test_lifestealpvp_custom_enchants_are_parsed(self):
        names = [
            "Niepodpalenie", "Szybkość", "Spowolnienie",
            "Wytrzymałość", "Otrucie", "Obrażenia krytyczne",
        ]
        listing = parse_tooltip("Diamond Sword\n" + "\n".join(names) + "\nNaprawy: 1\nCena: 500")
        self.assertEqual(listing.enchants, names)
        rule = {"item": "Diamond Sword", "limit": 500, "enchants": ["Szybkosc", "Otrucie"]}
        self.assertTrue(matches_rule(listing, rule))

    def test_custom_enchant_level_two_is_preserved_and_matches(self):
        # The game may show the same level as an Arabic numeral or a Roman numeral.
        arabic = parse_tooltip("Diamond Sword\nSzybkość 2\nCena: 500")
        roman = parse_tooltip("Diamond Sword\nSzybkość II\nCena: 500")
        self.assertEqual(arabic.enchants, ["Szybkość 2"])
        self.assertEqual(roman.enchants, ["Szybkość II"])
        rule_arabic = {"item": "Diamond Sword", "limit": 500, "enchants": ["Szybkość 2"]}
        rule_roman = {"item": "Diamond Sword", "limit": 500, "enchants": ["Szybkosc II"]}
        self.assertTrue(matches_rule(arabic, rule_roman))
        self.assertTrue(matches_rule(roman, rule_arabic))
        self.assertFalse(matches_rule(arabic, {"item": "Diamond Sword", "limit": 500, "enchants": ["Szybkość 3"]}))

    def test_price_summary_uses_comparable_items(self):
        a = Listing(item="Sword", price=100, enchants=["Sharpness I"], repairs=0)
        b = Listing(item="Sword", price=200, enchants=["Sharpness 1"], repairs=0)
        c = Listing(item="Sword", price=900, enchants=["Sharpness V"], repairs=0)
        result = price_summary([a, b, c])
        self.assertEqual(len(result), 2)
        group = next(v for k, v in result.items() if "sharpness:1" in k[1])
        self.assertEqual(group["median"], 150)
        self.assertEqual(group["count"], 2)

    def test_zero_repairs_is_a_real_filter_value(self):
        listing = Listing(item="Diamond Sword", price=100, repairs=0)
        self.assertTrue(matches_rule(listing, {"item": "Diamond Sword", "limit": 100, "min_repairs": 0, "max_repairs": 0}))
        self.assertFalse(matches_rule(Listing(item="Diamond Sword", price=100, repairs=1), {"item": "Diamond Sword", "limit": 100, "max_repairs": 0}))
        self.assertFalse(matches_rule(Listing(item="Diamond Sword", price=100, repairs=None), {"item": "Diamond Sword", "limit": 100, "min_repairs": 0}))

    def test_enchantment_requirement_modes(self):
        plain = Listing(item="Diamond Sword", price=100, enchants=[], tooltip_verified=True)
        unverified_plain = Listing(item="Diamond Sword", price=100, enchants=[])
        enchanted = Listing(item="Diamond Sword", price=100, enchants=["Sharpness I"], tooltip_verified=True)
        self.assertTrue(matches_rule(plain, {"item": "Diamond Sword", "limit": 100, "enchant_mode": "any"}))
        self.assertTrue(matches_rule(plain, {"item": "Diamond Sword", "limit": 100, "enchant_mode": "none"}))
        self.assertFalse(matches_rule(unverified_plain, {"item": "Diamond Sword", "limit": 100, "enchant_mode": "none"}))
        self.assertFalse(matches_rule(enchanted, {"item": "Diamond Sword", "limit": 100, "enchant_mode": "none"}))
        self.assertTrue(matches_rule(enchanted, {"item": "Diamond Sword", "limit": 100, "enchant_mode": "required", "enchants": ["Sharpness I"]}))
        self.assertFalse(matches_rule(plain, {"item": "Diamond Sword", "limit": 100, "enchant_mode": "required", "enchants": ["Sharpness I"]}))
        self.assertFalse(matches_rule(enchanted, {"item": "Diamond Sword", "limit": 100, "enchant_mode": "required", "enchants": []}))
        self.assertFalse(matches_rule(plain, {"item": "Diamond Sword", "limit": 100, "enchant_mode": "unknown"}))

    def test_no_enchants_mode_ignores_purchase_instruction_text(self):
        listing = parse_tooltip("Diamond Sword\nNaprawy: 0\nCena: 100\nKliknij, aby kupić")
        self.assertTrue(listing.tooltip_verified)
        self.assertEqual(listing.unknown_details, [])
        self.assertTrue(matches_rule(listing, {"item": "Diamond Sword", "limit": 100, "enchant_mode": "none"}))

    def test_no_enchants_mode_rejects_unclassified_tooltip_lines(self):
        listing = parse_tooltip("Diamond Sword\nMystery Rune\nNaprawy: 0\nCena: 100")
        self.assertEqual(listing.unknown_details, ["Mystery Rune"])
        self.assertFalse(matches_rule(listing, {"item": "Diamond Sword", "limit": 100, "enchant_mode": "none"}))

    def test_exact_name_and_custom_name_color_filters(self):
        listing = Listing(item="LifeSteal Pickaxe", price=500, name_color="red")
        base = {"item": "LifeSteal Pickaxe", "limit": 500, "ignore_named": False}
        self.assertTrue(matches_rule(listing, base))
        self.assertFalse(matches_rule(listing, {**base, "exact_name": True, "item": "Pickaxe"}))
        self.assertTrue(matches_rule(listing, {**base, "exact_name": True}))
        self.assertTrue(matches_rule(listing, {**base, "name_color": "red"}))
        self.assertFalse(matches_rule(listing, {**base, "name_color": "blue"}))
        self.assertFalse(matches_rule(listing, {**base, "ignore_named": True}))
        neutral = Listing(item="Diamond Sword", price=500, name_color="unknown")
        self.assertTrue(matches_rule(neutral, {"item": "Diamond Sword", "limit": 500, "name_color": "neutral"}))

    def test_price_summary_keeps_custom_name_colors_separate(self):
        normal = Listing(item="Pickaxe", price=100, name_color="unknown")
        named = Listing(item="Pickaxe", price=200, name_color="red")
        result = price_summary([normal, named])
        self.assertEqual(len(result), 2)

    def test_price_summary_reports_sample_freshness_without_inventing_dates(self):
        older = Listing(item="Sword", price=100, observed_at="2026-12-28 10:00:00")
        newer = Listing(item="Sword", price=200, observed_at="2026-12-29 12:00:00")
        undated = Listing(item="Sword", price=150)
        values = next(iter(price_summary([older, newer, undated]).values()))
        self.assertEqual(values["count"], 3)
        self.assertEqual(values["median"], 150)
        self.assertEqual(values["newest_sample"], "2026-12-29 12:00:00")
        self.assertEqual(values["oldest_sample"], "2026-12-28 10:00:00")

    def test_price_summary_leaves_freshness_blank_for_legacy_records(self):
        values = next(iter(price_summary([Listing(item="Sword", price=100)]).values()))
        self.assertEqual(values["newest_sample"], "")
        self.assertEqual(values["oldest_sample"], "")

    def test_basic_card_filter_applies_exact_name_and_color_before_hover(self):
        rule = {"item": "Diamond Sword", "limit": 700, "exact_name": True,
                "ignore_named": False, "name_color": "red"}
        self.assertTrue(basic_matches_rule("Diamond Sword", 650, "red", rule))
        self.assertFalse(basic_matches_rule("Diamond Sword of Fire", 650, "red", rule))
        self.assertFalse(basic_matches_rule("Diamond Sword", 650, "blue", rule))
        self.assertFalse(basic_matches_rule("Diamond Sword", 701, "red", rule))

    def test_basic_card_filter_respects_default_custom_name_exclusion(self):
        rule = {"item": "Pickaxe", "limit": 1000}
        self.assertTrue(basic_matches_rule("Diamond Pickaxe", 500, "unknown", rule))
        self.assertFalse(basic_matches_rule("Diamond Pickaxe", 500, "purple", rule))
        self.assertFalse(basic_matches_rule("Diamond Pickaxe", None, "unknown", rule))
        self.assertFalse(basic_matches_rule("Diamond Pickaxe", 500, "unknown", {**rule, "enabled": False}))


    def test_disabled_rule_never_matches_detailed_listing(self):
        listing = Listing(item="Diamond Sword", price=100, enchants=["Sharpness I"])
        rule = {"item": "Diamond Sword", "limit": 200, "enchants": ["Sharpness I"], "enabled": False}
        self.assertFalse(matches_rule(listing, rule))

    def test_seen_key_keeps_distinct_slots_with_identical_offers(self):
        listing = Listing(item="Diamond Sword", price=500, name_color="unknown")
        page = (("diamond sword", 500), ("diamond sword", 500))
        first = listing_seen_key(listing, (page, 0))
        second = listing_seen_key(listing, (page, 1))
        repeated_first = listing_seen_key(
            Listing(item="Diamond Sword", price=500, seller="different OCR",
                    enchants=["Sharpness I"], repairs=2),
            (page, 0),
        )
        self.assertNotEqual(first, second)
        self.assertEqual(first, repeated_first)

    def test_seen_key_without_slot_identity_keeps_legacy_deduplication(self):
        listing = Listing(item="Diamond Sword", price=500)
        self.assertEqual(listing_seen_key(listing), listing_seen_key(listing))

    def test_tooltip_must_match_card_item_and_price(self):
        from market_core import tooltip_matches_card
        self.assertTrue(tooltip_matches_card("Diamond Sword", 1100, "Diamond Sword", 1100))
        self.assertTrue(tooltip_matches_card("Diamond Sword", 1100, "DIAMOND SWORD", 1105))
        self.assertFalse(tooltip_matches_card("Diamond Sword", 1100, "Diamond Helmet", 1100))
        self.assertFalse(tooltip_matches_card("Diamond Sword", 1100, "Diamond Sword", 1500))
        self.assertFalse(tooltip_matches_card("Diamond Sword", 1100, "", 1100))
        self.assertFalse(tooltip_matches_card("Diamond Sword", 1100, "Diamond Sword", 0))


if __name__ == "__main__":
    unittest.main()
