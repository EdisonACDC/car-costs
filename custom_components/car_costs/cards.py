"""Charging cards: what a kWh costs with each, on its own network and at other operators.

All prices are what the person entered (the app only offers presets to start from). A card has:

* a monthly fee, counted for every month started since the day it was added,
* prices per kWh, AC and DC, on its own network and elsewhere (roaming),
* optionally a blocking fee: per minute, after some minutes of tolerance from the start of the
  charge, AC and DC. Elsewhere it often depends on the single station, so it can also be set per
  station or per charge.

A card can be switched off: it is then left out of the map, of what is worked out for new
charges and of the notices, and its fee does not count while it is off.

A deleted card is only ended: the fees of the past and the charges made with it stay.
"""

from __future__ import annotations

import re
import uuid
from datetime import date
from typing import Any

from homeassistant.util import dt as dt_util

from .payment import add_months

OWN = "own"
ROAMING = "roaming"
NETWORKS = [OWN, ROAMING]
AC = "ac"
DC = "dc"
CURRENTS = [AC, DC]
PRICES = ("price_ac", "price_dc", "roaming_ac", "roaming_dc")
PENALTIES = ("penalty_ac", "grace_ac", "penalty_dc", "grace_dc")
NUMBERS = ("monthly_fee", *PRICES, *PENALTIES)
MAX_CARDS = 20


def _number(value: Any) -> float | None:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if number >= 0 else None


def held(data: dict[str, Any]) -> list[dict[str, Any]]:
    """The cards I have, switched on or off."""
    return [c for c in data.get("cards", []) if not c.get("ended")]


def active(data: dict[str, Any]) -> list[dict[str, Any]]:
    """The cards that count: for the map, for new charges and for the notices."""
    return [c for c in held(data) if not c.get("off")]


def by_id(data: dict[str, Any], card_id: Any) -> dict[str, Any] | None:
    return next((c for c in data.get("cards", []) if c["id"] == card_id), None)


def usual(data: dict[str, Any]) -> dict[str, Any] | None:
    """The card marked as the usual one, or the only one."""
    found = active(data)
    marked = next((c for c in found if c.get("default")), None)
    return marked or (found[0] if len(found) == 1 else None)


def save(data: dict[str, Any], fields: dict[str, Any], today: date) -> dict[str, Any]:
    """Add a card, or change the one with that id. Only what is given changes; an emptied number
    is forgotten."""
    cards: list[dict[str, Any]] = data.setdefault("cards", [])
    card = by_id(data, fields.get("card_id"))
    if card is None:
        if len(held(data)) >= MAX_CARDS:
            raise ValueError("too many cards")
        card = {"id": uuid.uuid4().hex[:10], "name": "", "network": "", "since": today.isoformat()}
        cards.append(card)
    for key in ("name", "network"):
        if key in fields:
            card[key] = str(fields[key] or "").strip()[:60]
    for key in NUMBERS:
        if key in fields:
            value = _number(fields[key])
            if value is None:
                card.pop(key, None)
            else:
                card[key] = value
    if fields.get("since"):
        card["since"] = str(fields["since"])[:10]
    if "default" in fields:  # only one card is the usual one
        for other in cards:
            if fields["default"] or other is card:
                other.pop("default", None)
        if fields["default"]:
            card["default"] = True
    if "active" in fields:
        switch(card, bool(fields["active"]), today)
    if card.get("off"):
        card.pop("default", None)
    return card


def switch(card: dict[str, Any], on: bool, today: date) -> None:
    if on and (off := card.pop("off", None)):
        card.setdefault("pauses", []).append([off, today.isoformat()])
    elif not on and not card.get("off"):
        card["off"] = today.isoformat()


def delete(data: dict[str, Any], card_id: str, today: date) -> bool:
    card = by_id(data, card_id)
    if card is None or card.get("ended"):
        return False
    used = any(e.get("card") == card_id for e in data.get("log", []))
    if used or card.get("monthly_fee"):
        card["ended"] = today.isoformat()
        card.pop("default", None)
    else:
        data["cards"].remove(card)  # never used, nothing to remember
    return True


def _words(text: str) -> str:
    return " " + " ".join(re.findall(r"[^\W_]+", text.casefold())) + " "


def is_own(card: dict[str, Any], *who: Any) -> bool:
    """Whether a station (its operator, name ...) is of the card's own network. The network may
    name several: "Aral pulse, bp pulse"."""
    text = _words(" ".join(str(w) for w in who if w))
    names = [_words(n) for n in str(card.get("network") or "").split(",")]
    return any(n.strip() and n in text for n in names)


def price(card: dict[str, Any], network: str, current: str) -> float | None:
    """Per kWh; where only AC or only DC is entered it counts for both."""
    head = "price" if network == OWN else "roaming"
    other = DC if current == AC else AC
    value = card.get(f"{head}_{current}")
    return value if value is not None else card.get(f"{head}_{other}")


def penalty_terms(
    card: dict[str, Any], current: str, station: dict[str, Any] | None = None
) -> tuple[float, float]:
    """(per minute, minutes of tolerance). What is set for the station comes first."""
    per_min = card.get(f"penalty_{current}") or 0.0
    grace = card.get(f"grace_{current}") or 0.0
    if station:
        if station.get("per_min") is not None:
            per_min = station["per_min"]
        if station.get("grace_min") is not None:
            grace = station["grace_min"]
    return float(per_min), float(grace)


def penalty(per_min: float, grace: float, minutes: float | None) -> float:
    if not minutes or per_min <= 0:
        return 0.0
    return round(max(0.0, minutes - grace) * per_min, 2)


def station_key(name: Any) -> str:
    return " ".join(str(name or "").casefold().split())[:80]


def station_of(data: dict[str, Any], name: Any) -> dict[str, Any] | None:
    """The blocking fee set for one charging station, by its name. A charge recorded from the
    map carries the address after the name ("name · address")."""
    kept = data.get("station_penalties", {})
    found: dict[str, Any] | None = kept.get(station_key(name)) or kept.get(
        station_key(str(name or "").split(" · ")[0])
    )
    return found


def set_station(
    data: dict[str, Any], name: str, per_min: float | None, grace: float | None
) -> None:
    kept: dict[str, Any] = data.setdefault("station_penalties", {})
    key = station_key(name)
    if per_min is None and grace is None:
        kept.pop(key, None)
    else:
        kept[key] = {"name": name.strip()[:80], "per_min": per_min, "grace_min": grace}


def charge_cost(data: dict[str, Any], entry: dict[str, Any]) -> tuple[float | None, float]:
    """(what the charge costs with its card, of it the blocking fee). None: no price for it."""
    card = by_id(data, entry.get("card"))
    if card is None:
        return None, 0.0
    network = entry.get("card_network") or OWN
    current = entry.get("current") or AC
    per_kwh = price(card, network, current)
    if per_kwh is None:
        return None, 0.0
    per_min, grace = penalty_terms(card, current, station_of(data, entry.get("station")))
    if entry.get("penalty_per_min") is not None:
        per_min = entry["penalty_per_min"]
    if entry.get("grace_min") is not None:
        grace = entry["grace_min"]
    blocked = penalty(per_min, grace, entry.get("duration_min"))
    return round(entry["kwh"] * per_kwh + blocked, 2), blocked


def compare(data: dict[str, Any], entry: dict[str, Any]) -> dict[str, Any] | None:
    """What a charge paid away from home would have cost with the cheapest of my other cards:
    {"name", "total", "diff"}; diff above zero: dearer than what was paid. Only for amounts
    really paid, never against our own estimates."""
    paid = entry.get("priced", entry.get("source") != "auto")
    if not paid or entry.get("card_cost") or entry.get("location") == "home":
        return None
    if not entry.get("kwh") or entry.get("total_cost") is None:
        return None
    offers = []
    for card in active(data):
        if card["id"] == entry.get("card"):
            continue
        network = OWN if is_own(card, entry.get("station")) else ROAMING
        trial = {
            "card": card["id"],
            "card_network": network,
            **{k: entry.get(k) for k in ("current", "kwh", "station", "duration_min")},
        }
        cost, _blocked = charge_cost(data, trial)
        if cost is not None:
            offers.append((cost, card["name"]))
    if not offers:
        return None
    cost, name = min(offers)
    return {"name": name, "total": cost, "diff": round(cost - entry["total_cost"], 2)}


def fees_by_month(card: dict[str, Any], today: date) -> dict[str, float]:
    """{"2026-12": fee}: one for each month started since the card was added."""
    fee = card.get("monthly_fee") or 0.0
    since = dt_util.parse_date(str(card.get("since") or ""))
    if fee <= 0 or since is None:
        return {}
    stops = [dt_util.parse_date(str(card.get(k) or "")) for k in ("ended", "off")]
    until = min([today, *(d for d in stops if d)])
    pauses = card.get("pauses", [])
    result: dict[str, float] = {}
    count = 0
    while (day := add_months(since, count)) <= until:
        if not any(off < day.isoformat() <= on for off, on in pauses):
            result[day.isoformat()[:7]] = float(fee)
        count += 1
    return result


def fees(data: dict[str, Any], start: date, today: date) -> float:
    """All the monthly fees from the month the car's costs begin."""
    first = start.isoformat()[:7]
    return round(
        sum(
            amount
            for card in data.get("cards", [])
            for month, amount in fees_by_month(card, today).items()
            if month >= first
        ),
        2,
    )


def statistics(data: dict[str, Any], today: date) -> list[dict[str, Any]]:
    """Per month and card: kWh, what the charges cost, the fee."""
    rows: dict[tuple[str, str], dict[str, Any]] = {}

    def row(month: str, card_id: str) -> dict[str, Any]:
        card = by_id(data, card_id)
        return rows.setdefault(
            (month, card_id),
            {
                "month": month,
                "card": card_id,
                "name": card["name"] if card else "?",
                "kwh": 0.0,
                "cost": 0.0,
                "fee": 0.0,
            },
        )

    for entry in data.get("log", []):
        if entry.get("card") and entry.get("kwh"):
            item = row(str(entry.get("date") or today.isoformat())[:7], entry["card"])
            item["kwh"] = round(item["kwh"] + entry["kwh"], 2)
            item["cost"] = round(item["cost"] + entry["total_cost"], 2)
    for card in data.get("cards", []):
        for month, amount in fees_by_month(card, today).items():
            row(month, card["id"])["fee"] = amount
    return [rows[k] for k in sorted(rows)]


def offers(data: dict[str, Any], station: dict[str, Any]) -> list[dict[str, Any]]:
    """What each card would ask per kWh at a charging station of the map."""
    result = []
    for card in active(data):
        network = OWN if is_own(card, station.get("operator"), station.get("name")) else ROAMING
        ac = price(card, network, AC) if station.get("ac_kw") else None
        dc = price(card, network, DC) if station.get("dc_kw") else None
        if ac is None and dc is None:
            if station.get("ac_kw") or station.get("dc_kw"):
                continue
            ac = price(card, network, AC)  # the power is not known
        values = [v for v in (ac, dc) if v is not None]
        if values:
            result.append(
                {
                    "id": card["id"],
                    "name": card["name"],
                    "network": network,
                    "ac": ac,
                    "dc": dc,
                    "best": min(values),
                }
            )
    return sorted(result, key=lambda o: o["best"])
