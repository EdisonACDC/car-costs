"""Prices of OCPI tariffs, as the national access points publish them."""

from __future__ import annotations

from typing import Any

from .base import number

Price = tuple[float | None, bool, bool]  # per kWh with VAT, other fees on top, for ad-hoc payment


def tariff_price(tariff: dict[str, Any]) -> Price:
    """Reads both spellings: `price_components` (OCPI) and `priceComponents` (Fintraffic)."""
    kind = str(tariff.get("type") or "")
    ad_hoc = kind == "AD_HOC_PAYMENT"
    if tariff.get("currency", "EUR") != "EUR" or kind.startswith("PROFILE_"):
        return None, False, ad_hoc  # a subscription's price is not what a stranger pays
    plain: list[float] = []
    limited: list[float] = []
    extra = False
    for element in tariff.get("elements") or []:
        restricted = any(
            v not in (None, [], "") for v in (element.get("restrictions") or {}).values()
        )
        for part in element.get("price_components") or element.get("priceComponents") or []:
            value = number(part.get("price"))
            if value is None or value < 0:
                continue
            if part.get("type") != "ENERGY":
                extra = extra or value > 0
                continue
            vat = number(part.get("vat"))
            if vat and vat > 1 and tariff.get("taxIncluded") != "YES":
                value *= 1 + vat / 100
            (limited if restricted else plain).append(value)
    prices = plain or limited
    if not prices or not 0 < min(prices) < 5:
        return None, extra, ad_hoc
    return round(min(prices), 3), extra, ad_hoc


def best(ids: set[str], tariffs: dict[str, Price]) -> tuple[float | None, bool]:
    """The price of a place: the ad-hoc one if there is one, else the lowest."""
    found = [t for t in (tariffs.get(i) for i in ids) if t and t[0] is not None]
    chosen = [t for t in found if t[2]] or found
    if not chosen:
        return None, False
    low = min(chosen, key=lambda t: t[0] or 0)
    return low[0], low[1]
