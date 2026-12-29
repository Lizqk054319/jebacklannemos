import unittest
from market_vision import ScreenWord
from market_inventory import verify_inventory_words


def w(text):
    return ScreenWord(text, 95, 10, 10, 30, 12)


class InventoryVerificationTests(unittest.TestCase):
    def test_requires_inventory_anchor(self):
        result = verify_inventory_words([w("Diamond"), w("Sword")], "Diamond Sword")
        self.assertFalse(result.inventory_detected)
        self.assertFalse(result.item_found)

    def test_detects_exact_item_name_in_inventory(self):
        result = verify_inventory_words(
            [w("Ekwipunek"), w("Diamond"), w("Sword"), w("Other")],
            "Diamond Sword",
        )
        self.assertTrue(result.inventory_detected)
        self.assertTrue(result.item_found)
        self.assertEqual(result.matched_words, ("diamond", "sword"))

    def test_does_not_match_partial_or_reordered_name(self):
        words = [w("Inventory"), w("Diamond"), w("Swordfish")]
        self.assertFalse(verify_inventory_words(words, "Diamond Sword").item_found)
        words = [w("Inventory"), w("Sword"), w("Diamond")]
        self.assertFalse(verify_inventory_words(words, "Diamond Sword").item_found)

    def test_normalizes_accents_and_case(self):
        result = verify_inventory_words([w("EKWIPUNEK"), w("Miecz"), w("Żelazny")],
                                        "miecz żelazny")
        self.assertTrue(result.item_found)

    def test_empty_expected_name_fails_closed(self):
        result = verify_inventory_words([w("Inventory"), w("Diamond")], "")
        self.assertFalse(result.item_found)

    def test_does_not_join_words_from_different_screen_rows(self):
        words = [
            ScreenWord("Inventory", 95, 10, 10, 70, 12),
            ScreenWord("Diamond", 95, 10, 100, 55, 12),
            ScreenWord("Sword", 95, 10, 150, 45, 12),
        ]
        result = verify_inventory_words(words, "Diamond Sword")
        self.assertFalse(result.item_found)

    def test_does_not_join_distant_words_on_same_row(self):
        words = [
            ScreenWord("Inventory", 95, 10, 10, 70, 12),
            ScreenWord("Diamond", 95, 10, 100, 55, 12),
            ScreenWord("Sword", 95, 400, 100, 45, 12),
        ]
        result = verify_inventory_words(words, "Diamond Sword")
        self.assertFalse(result.item_found)


if __name__ == "__main__":
    unittest.main()
