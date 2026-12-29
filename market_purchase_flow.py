from __future__ import annotations

"""Fail-closed policy gate for a future visible-UI purchase executor.

This module deliberately does not perform input actions. It decides whether
all required evidence exists before any caller may request a confirmation click.
"""
from dataclasses import dataclass

from market_core import Listing, matches_rule
from market_purchase import PurchaseDialog, purchase_dialogs_stable


@dataclass(frozen=True)
class PurchaseAuthorization:
    allowed: bool
    reason: str
    item: str = ""
    price: float | None = None
    seller: str = ""


def authorize_purchase(
    listing: Listing,
    rule: dict,
    first_dialog: PurchaseDialog | None,
    second_dialog: PurchaseDialog | None,
    *,
    auto_buy_enabled: bool,
    expected_item: str,
    expected_price: float | None,
) -> PurchaseAuthorization:
    """Require explicit opt-in, a verified matching listing and stable dialog."""
    if not auto_buy_enabled:
        return PurchaseAuthorization(False, "Automatyczny zakup jest wyłączony.")
    if not expected_item or listing.item.casefold() != expected_item.casefold():
        return PurchaseAuthorization(False, "Nazwa tooltipa nie zgadza się z oczekiwaną ofertą.")
    if expected_price is None or listing.price is None or abs(listing.price - expected_price) > max(1.0, expected_price * .01):
        return PurchaseAuthorization(False, "Cena tooltipa nie zgadza się z ceną odczytaną z karty.")
    if not listing.tooltip_verified:
        return PurchaseAuthorization(False, "Tooltip nie został zweryfikowany.")
    if not listing.seller.strip():
        return PurchaseAuthorization(False, "Brak rozpoznanego sprzedawcy; zakup zablokowany.")
    if not matches_rule(listing, rule):
        return PurchaseAuthorization(False, "Oferta nie spełnia wszystkich aktywnych filtrów.")
    stable = purchase_dialogs_stable(first_dialog, second_dialog)
    if stable is None:
        return PurchaseAuthorization(False, "Dialog zakupu nie został stabilnie potwierdzony w dwóch klatkach.")
    if stable.confirm.color != "green" or stable.back.color != "red":
        return PurchaseAuthorization(False, "Kolory przycisków nie zgadzają się z oczekiwanym układem.")
    if stable.confirm.center[0] >= stable.back.center[0]:
        return PurchaseAuthorization(False, "Przycisk potwierdzenia nie znajduje się po lewej stronie przycisku Wróć.")
    return PurchaseAuthorization(True, "Oferta, filtry, sprzedawca i dialog zostały potwierdzone.", listing.item, listing.price, listing.seller)
