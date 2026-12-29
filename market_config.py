from __future__ import annotations

import math
from typing import Any, Mapping


BACKUP_VERSION = 1
BACKUP_FIELDS = (
    "rules",
    "sound",
    "refresh_delay",
    "transition_delay",
    "tooltip_delay",
    "auto_refresh_after_scan",
)


def _number(value: Any, field: str, minimum: float, maximum: float) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"Invalid numeric setting: {field}")
    number = float(value)
    if not math.isfinite(number) or not minimum <= number <= maximum:
        raise ValueError(f"Setting out of range: {field}")
    return number


def _validate_rule(rule: Any, index: int) -> dict[str, Any]:
    if not isinstance(rule, dict):
        raise ValueError(f"Rule {index + 1} must be an object.")
    item = rule.get("item")
    if not isinstance(item, str) or not item.strip():
        raise ValueError(f"Rule {index + 1} needs a non-empty item name.")
    limit = _number(rule.get("limit", 0), f"rules[{index}].limit", 0, 999999999)
    enchants = rule.get("enchants", [])
    if not isinstance(enchants, list) or any(not isinstance(value, str) for value in enchants):
        raise ValueError(f"Rule {index + 1} has an invalid enchantment list.")
    mode = rule.get("enchant_mode", "required" if enchants else "any")
    if mode not in ("any", "none", "required"):
        raise ValueError(f"Rule {index + 1} has an invalid enchantment mode.")
    minimum = rule.get("min_repairs")
    maximum = rule.get("max_repairs")
    for value, label in ((minimum, "min_repairs"), (maximum, "max_repairs")):
        if value is not None and (isinstance(value, bool) or not isinstance(value, int) or value < 0 or value > 999):
            raise ValueError(f"Rule {index + 1} has an invalid {label} value.")
    if minimum is not None and maximum is not None and minimum > maximum:
        raise ValueError(f"Rule {index + 1} has min_repairs greater than max_repairs.")
    color = rule.get("name_color")
    if color not in (None, "", "neutral", "red", "blue", "green", "yellow", "purple"):
        raise ValueError(f"Rule {index + 1} has an unsupported name color.")
    for key in ("exact_name", "ignore_named", "enabled"):
        if key in rule and not isinstance(rule[key], bool):
            raise ValueError(f"Rule {index + 1} has an invalid {key} flag.")
    return {
        "item": item.strip(),
        "limit": limit,
        "enchants": list(enchants),
        "enchant_mode": mode,
        "min_repairs": minimum,
        "max_repairs": maximum,
        "exact_name": bool(rule.get("exact_name", False)),
        "ignore_named": bool(rule.get("ignore_named", True)),
        "name_color": color or None,
        "enabled": bool(rule.get("enabled", True)),
    }


def create_settings_backup(config: Mapping[str, Any], rules: list[dict[str, Any]]) -> dict[str, Any]:
    return {
        "format": "KosaAutoMarketSettings",
        "version": BACKUP_VERSION,
        "settings": {
            "rules": [_validate_rule(rule, index) for index, rule in enumerate(rules)],
            "sound": bool(config.get("sound", True)),
            "refresh_delay": _number(config.get("refresh_delay", 4), "refresh_delay", 2, 30),
            "transition_delay": _number(config.get("transition_delay", 0.7), "transition_delay", 0.3, 3),
            "tooltip_delay": _number(config.get("tooltip_delay", 1.0), "tooltip_delay", 0.4, 4),
            "auto_refresh_after_scan": bool(config.get("auto_refresh_after_scan", False)),
        },
    }


def validate_settings_backup(payload: Any) -> dict[str, Any]:
    if not isinstance(payload, dict) or payload.get("format") != "KosaAutoMarketSettings":
        raise ValueError("This file is not a Kosa AutoMarket settings backup.")
    if payload.get("version") != BACKUP_VERSION:
        raise ValueError("Unsupported settings backup version.")
    settings = payload.get("settings")
    if not isinstance(settings, dict):
        raise ValueError("Settings backup has no valid settings object.")
    rules = settings.get("rules", [])
    if not isinstance(rules, list):
        raise ValueError("Settings backup rules must be a list.")
    sound = settings.get("sound", True)
    auto_refresh = settings.get("auto_refresh_after_scan", False)
    if not isinstance(sound, bool) or not isinstance(auto_refresh, bool):
        raise ValueError("Settings backup has invalid toggle values.")
    return {
        "rules": [_validate_rule(rule, index) for index, rule in enumerate(rules)],
        "sound": sound,
        "refresh_delay": _number(settings.get("refresh_delay", 4), "refresh_delay", 2, 30),
        "transition_delay": _number(settings.get("transition_delay", 0.7), "transition_delay", 0.3, 3),
        "tooltip_delay": _number(settings.get("tooltip_delay", 1.0), "tooltip_delay", 0.4, 4),
        "auto_refresh_after_scan": auto_refresh,
    }
