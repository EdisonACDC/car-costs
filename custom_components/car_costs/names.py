"""One spelling for a place (0.5.6b3): names that differ only in capitals or commas are the same
place. And a charge whose price per kWh is far from the others' there is said, never changed."""

from __future__ import annotations

from collections import Counter
from statistics import median
from typing import Any

from .const import KIND_CHARGE

ODD = 0.20  # of the usual price
ENOUGH = 2  # other charges at the place to know its usual price


def key(name: Any) -> str:
    return " ".join(str(name or "").replace(",", " ").split()).casefold()


def merge(log: list[dict[str, Any]], known: list[str] | None = None) -> bool:
    """Every entry of a place takes one spelling: that of a place of my own, else the one used
    most, not all in capitals when there is a choice. True when something changed."""
    mine = {key(n): n for n in known or []}
    spellings: dict[str, Counter[str]] = {}
    for e in log:
        if name := e.get("station"):
            spellings.setdefault(key(name), Counter())[name] += 1
    best = {
        k: mine.get(k) or max(found, key=lambda n: (not n.isupper(), "," not in n, found[n]))
        for k, found in spellings.items()
    }
    changed = False
    for e in log:
        if (name := e.get("station")) and best[key(name)] != name:
            e["station"] = best[key(name)]
            changed = True
    return changed


def odd_prices(log: list[dict[str, Any]]) -> set[str]:
    """The ids of the charges priced more than ODD away from the others at the same place."""
    places: dict[str, list[tuple[str, float]]] = {}
    for e in log:
        name = key(e.get("station") or e.get("place"))
        if e["kind"] != KIND_CHARGE or not name or e.get("unpriced") or e.get("estimated"):
            continue
        if e.get("kwh") and e.get("total_cost"):
            places.setdefault(name, []).append((e["id"], e["total_cost"] / e["kwh"]))
    odd: set[str] = set()
    for charges in places.values():
        if len(charges) <= ENOUGH:
            continue
        usual = median(p for _i, p in charges)  # of all of them: one odd price does not move it
        odd.update(entry_id for entry_id, price in charges if abs(price / usual - 1) > ODD)
    return odd
