"""Other places that count as home, each with its own price (0.5.5).

A second home, a relative's garage: a charge the car is seen doing there is a home charge at
that place's price. The places are kept with the car's data; their position is only used here,
never sent anywhere and never given to the app.
"""

from __future__ import annotations

import uuid
from typing import Any

from homeassistant.util.location import distance

KEY = "home_places"
MAX_PLACES = 20
# the car is "there" within this distance (the same as for a charge point, in km)
AT_PLACE_KM = 0.15


def held(data: dict[str, Any]) -> list[dict[str, Any]]:
    places: list[dict[str, Any]] = data.get(KEY) or []
    return places


def listing(data: dict[str, Any]) -> list[dict[str, Any]]:
    """What the app shows: never the position."""
    return [{k: p[k] for k in ("id", "name", "price")} for p in held(data)]


def by_id(data: dict[str, Any], place_id: str | None) -> dict[str, Any] | None:
    return next((p for p in held(data) if p["id"] == place_id), None)


def save(
    data: dict[str, Any],
    place_id: str | None,
    name: str,
    price: float,
    position: tuple[float, float] | None,
) -> dict[str, Any]:
    """Add a place, or change one; without a position a known place keeps its own.

    Raises ValueError: "place_name", "place_not_found", "place_limit", "place_no_position".
    """
    name = " ".join(str(name or "").split())[:40]
    if not name:
        raise ValueError("place_name")
    known = by_id(data, place_id) if place_id else None
    if place_id and known is None:
        raise ValueError("place_not_found")
    if known is None:
        if len(held(data)) >= MAX_PLACES:
            raise ValueError("place_limit")
        if position is None:
            raise ValueError("place_no_position")
        known = {"id": uuid.uuid4().hex[:10]}
        data[KEY] = [*held(data), known]
    known["name"] = name
    known["price"] = round(float(price), 4)
    if position is not None:
        known["lat"], known["lon"] = round(position[0], 6), round(position[1], 6)
    return known


def delete(data: dict[str, Any], place_id: str) -> bool:
    if by_id(data, place_id) is None:
        return False
    data[KEY] = [p for p in held(data) if p["id"] != place_id]
    return True


def past(log: list[dict[str, Any]], place: dict[str, Any]) -> list[dict[str, Any]]:
    """The charges made at this place and not marked as home."""
    return [
        e
        for e in log
        if e["kind"] == "charge"
        and e.get("location") != "home"
        and e.get("latitude") is not None
        and e.get("longitude") is not None
        and (distance(e["latitude"], e["longitude"], place["lat"], place["lon"]) or 0.0) / 1000
        <= AT_PLACE_KM
    ]


def near(data: dict[str, Any], latitude: float, longitude: float) -> dict[str, Any] | None:
    """The place the car is at, the nearest when two are close by."""
    found = [
        ((distance(latitude, longitude, p["lat"], p["lon"]) or 0.0) / 1000, p) for p in held(data)
    ]
    found = [pair for pair in found if pair[0] <= AT_PLACE_KM]
    return min(found, key=lambda pair: pair[0])[1] if found else None
