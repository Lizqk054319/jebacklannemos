import unittest

from market_enchants import CONFIRMED_ENCHANTS, find_enchant, search_enchants


class ConfirmedEnchantTests(unittest.TestCase):
    def test_six_player_confirmed_enchants(self):
        self.assertEqual(len(CONFIRMED_ENCHANTS), 6)
        self.assertEqual(
            [x.display_name for x in CONFIRMED_ENCHANTS],
            ["Niepodpalenie", "Szybkość", "Spowolnienie", "Wytrzymałość", "Otrucie", "Obrażenia krytyczne"],
        )

    def test_ocr_and_diacritic_variants(self):
        self.assertEqual(find_enchant("SZYBKOSC").key, "szybkosc")
        self.assertEqual(find_enchant("obrazenia krytyczne").key, "obrazenia_krytyczne")
        self.assertEqual(find_enchant("Niepodpalanie").key, "niepodpalenie")

    def test_search(self):
        self.assertEqual([x.key for x in search_enchants("kryty")], ["obrazenia_krytyczne"])
        self.assertEqual(len(search_enchants()), 6)
        self.assertEqual(search_enchants("nieistnieje"), [])


if __name__ == "__main__":
    unittest.main()
