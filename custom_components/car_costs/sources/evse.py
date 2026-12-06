"""The IDs of charge points (EVSE IDs) and the points of a station, as the sources give them.

"DE*XYZ*E0009999CS0002*01": country, operator, the pillar ("E0009999CS0002", shown "CS0002") and the
point on it ("01"). Sources and receipts write them with or without the stars, "*1" or "*01": the
same point all the same.
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from typing import Any

from .base import evse_key, same_evse

# OCPI's states of a point, as the app shows them
STATES = {
    "AVAILABLE": "free",
    "CHARGING": "busy",
    "BLOCKED": "busy",
    "RESERVED": "busy",
    "OUTOFORDER": "down",
    "INOPERATIVE": "down",
}


# ------------------------------------------------------------------ the IDs
def written(value: Any) -> str | None:
    """An EVSE ID as it is shown: upper case, no spaces. None: not such an ID."""
    text = re.sub(r"\s+", "", str(value or "")).upper()[:48]
    return text if evse_key(text) else None


def _parts(value: Any) -> list[str]:
    text = written(value)
    return [p for p in re.split(r"[*\-]", text) if p] if text else []


def point_id(value: Any) -> str | None:
    """The ID as points are compared: "*01" and "*1" are the same point."""
    parts = _parts(value)
    if len(parts) >= 4 and parts[-1].isdigit():
        return "".join(parts[:-1]) + "*" + str(int(parts[-1]))
    return "".join(parts) or None


def pillar_of(value: Any) -> str | None:
    """The pillar's ID ("DE*XYZ*E0009999CS0002") of a point's ID; a pillar's is itself."""
    parts = _parts(value)
    if len(parts) >= 4:
        return "*".join(parts[:3])
    return "*".join(parts) if len(parts) == 3 else None


def site_of(value: Any) -> str | None:
    """The station's part of an ID ("DEXYZE0009999"): what its pillars ("CS0001", "CS0002") share.
    None: not such an ID, or one without a pillar of its own."""
    parts = _parts(value)
    if len(parts) < 3:
        return None
    found = re.search(r"[A-Z]+\d+$", parts[2])
    station = parts[2][: found.start()] if found and found.start() > 1 else parts[2]
    return "".join(parts[:2]) + station


def number_of(value: Any) -> str | None:
    """The point's number on its pillar ("01"), as written."""
    parts = _parts(value)
    return parts[-1] if len(parts) >= 4 else None


def short_code(value: Any) -> str | None:
    """ "CS0002 · 01": the pillar and the point, as on the sticker."""
    parts = _parts(value)
    if not parts:
        return None
    if len(parts) < 3:
        key = evse_key(value) or ""
        return key[-8:] or None
    station = parts[2]
    found = re.search(r"[A-Z]+\d+$", station)
    pillar = found.group(0) if found and found.start() > 0 else station[1:][-6:] or station
    return f"{pillar} · {'*'.join(parts[3:])}" if len(parts) >= 4 else pillar


def same_point(a: Any, b: Any) -> bool:
    first, second = point_id(a), point_id(b)
    if not first or not second:
        return False
    if first == second or evse_key(a) == evse_key(b):
        return True
    # "DE*XYZ*E0009999CS0002*1" and "DEXYZE0009999CS000201", written without the stars
    for one, other in ((a, b), (b, a)):
        number, pillar = number_of(one), evse_key(pillar_of(one))
        if number and number.isdigit() and pillar and number_of(other) is None:
            plain = evse_key(other) or ""
            if plain in {pillar + number, *(pillar + number.zfill(n) for n in (2, 3))}:
                return True
    return False


def on_pillar(point: Any, pillar: Any) -> bool:
    """Whether the point belongs to that pillar (or is it)."""
    other = evse_key(pillar_of(pillar) or pillar)
    own = evse_key(pillar_of(point))
    if own and other:  # both written with their stars: the pillars are the same
        return own == other
    plain = evse_key(point)
    return bool(other and plain and same_evse(other, plain))


# ------------------------------------------------------------------ from the sources
def make(
    evse: Any,
    plugs: Sequence[tuple[str, float | None, bool]],
    status: Any = None,
    price: float | None = None,
    extra_fees: bool = False,
) -> dict[str, Any]:
    """One charge point as the sources give it."""
    found = written(evse)
    return {
        "evse": found,
        "short": short_code(found),
        "plugs": [
            {"type": t, "kw": round(kw) if kw else None, "dc": bool(dc)} for t, kw, dc in plugs
        ],
        "status": STATES.get(str(status or "").upper()),
        "price": price,
        "extra_fees": bool(extra_fees),
    }


def merge(into: list[dict[str, Any]], more: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Another source's points of the same station: the same ID is the same point (what is
    missing is filled in); a point is added only where every point has an ID, else it may be
    one already there."""
    if not into:
        return [dict(p) for p in more]
    sure = all(p.get("evse") for p in into)
    for point in more:
        twin = next(
            (p for p in into if p.get("evse") and same_point(p["evse"], point.get("evse"))), None
        )
        if twin is not None:
            if not twin.get("plugs") and point.get("plugs"):
                twin["plugs"] = point["plugs"]
            for field in ("status", "price"):
                if twin.get(field) is None and point.get(field) is not None:
                    twin[field] = point[field]
        elif sure and point.get("evse"):
            into.append(dict(point))
    return into
