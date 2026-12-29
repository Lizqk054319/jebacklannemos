import copy
import unittest

from market_config import create_settings_backup, validate_settings_backup


class SettingsBackupTests(unittest.TestCase):
    def setUp(self):
        self.rules = [{
            "item": "Diamond Sword",
            "limit": 1200,
            "enchants": ["Szybkość II", "Otrucie"],
            "enchant_mode": "required",
            "min_repairs": 0,
            "max_repairs": 3,
            "exact_name": True,
            "ignore_named": False,
            "name_color": "purple",
            "enabled": True,
        }]
        self.config = {
            "sound": False,
            "refresh_delay": 8,
            "transition_delay": 1.2,
            "tooltip_delay": 1.5,
            "auto_refresh_after_scan": True,
            "roblox_nick": "private-user",
            "balance": "123k",
            "screen_capture_consent": True,
            "market_grid": {"left": 1, "top": 2, "width": 3, "height": 4},
        }

    def test_backup_round_trip_preserves_scanner_settings_and_rules(self):
        backup = create_settings_backup(self.config, self.rules)
        restored = validate_settings_backup(backup)
        self.assertEqual(restored["rules"], self.rules)
        self.assertEqual(restored["refresh_delay"], 8)
        self.assertEqual(restored["transition_delay"], 1.2)
        self.assertTrue(restored["auto_refresh_after_scan"])

    def test_backup_excludes_account_details_consent_and_machine_coordinates(self):
        backup = create_settings_backup(self.config, self.rules)
        self.assertNotIn("roblox_nick", backup["settings"])
        self.assertNotIn("balance", backup["settings"])
        self.assertNotIn("screen_capture_consent", backup["settings"])
        self.assertNotIn("market_grid", backup["settings"])

    def test_rejects_wrong_format_and_version(self):
        with self.assertRaises(ValueError):
            validate_settings_backup({"settings": {}})
        backup = create_settings_backup(self.config, self.rules)
        backup["version"] = 99
        with self.assertRaises(ValueError):
            validate_settings_backup(backup)

    def test_rejects_invalid_rule_name_and_repair_range(self):
        backup = create_settings_backup(self.config, self.rules)
        bad_name = copy.deepcopy(backup)
        bad_name["settings"]["rules"][0]["item"] = "  "
        with self.assertRaises(ValueError):
            validate_settings_backup(bad_name)
        bad_repairs = copy.deepcopy(backup)
        bad_repairs["settings"]["rules"][0]["min_repairs"] = 5
        bad_repairs["settings"]["rules"][0]["max_repairs"] = 1
        with self.assertRaises(ValueError):
            validate_settings_backup(bad_repairs)

    def test_rejects_non_finite_or_out_of_range_timing(self):
        backup = create_settings_backup(self.config, self.rules)
        backup["settings"]["refresh_delay"] = float("nan")
        with self.assertRaises(ValueError):
            validate_settings_backup(backup)
        backup["settings"]["refresh_delay"] = 99
        with self.assertRaises(ValueError):
            validate_settings_backup(backup)


if __name__ == "__main__":
    unittest.main()
