"""Looking for a place to go to: suggestions while typing, from Photon, a search over OpenStreetMap.

Nominatim, which names the stations of the entries (geocode.py), forbids autocomplete:
https://operations.osmfoundation.org/policies/nominatim/ - Photon (https://photon.komoot.io/, run by
komoot, same OpenStreetMap data) is made for it and asks to be used moderately. So it is asked at
most once a second, only for at least three letters, and every answer is kept for a day.
Only what is typed and a language are sent: no position, not home's, nothing about the car. The
words stay in memory; they are neither written to disk nor to the log.
"""

from __future__ import annotations

import asyncio
import time
from collections import OrderedDict
from typing import Any

from homeassistant.core import HomeAssistant

from .const import DOMAIN
from .sources.base import SourceError, get_json, number

PHOTON = "https://photon.komoot.io/api/"
LANGUAGES = ("de", "en", "fr")  # what Photon speaks; else it gives the names used there
MIN_CHARS = 3
MAX_CHARS = 100
LIMIT = 6
ASKED = 10  # asked for more than shown: the town of a province's name is often among them
SPACING = 1.0  # seconds between two requests, for everybody together
KEPT = 200
TTL = 24 * 3600

# What a place is, as the app shows it next to the name (0.5.1 b2). Photon's "type", or the
# OpenStreetMap place=* of a settlement.
KINDS = {
    "city": "city",
    "town": "city",
    "village": "village",
    "hamlet": "village",
    "suburb": "district",
    "quarter": "district",
    "neighbourhood": "district",
    "district": "district",
    "locality": "locality",
    "county": "province",
    "province": "province",
    "state": "region",
    "region": "region",
    "country": "country",
    "street": "street",
    "house": "address",
}
SETTLEMENTS = frozenset({"city", "village"})
AREAS = frozenset({"province", "region", "country"})


def _rank(place: dict[str, Any]) -> int:
    """Towns first, then streets and the rest, wide areas last: "Vercelli" is the town, not the
    middle of its province near another town."""
    kind = place.get("kind")
    return 0 if kind in SETTLEMENTS else 2 if kind in AREAS or kind == "district" else 1


_LOCK = f"{DOMAIN}_search_lock"
_LAST = f"{DOMAIN}_search_last"
_FOUND = f"{DOMAIN}_search_found"


def normalize(query: Any) -> str:
    return " ".join(str(query or "").split())[:MAX_CHARS]


def spot(lat: Any, lon: Any) -> tuple[float, float] | None:
    """A position as a request writes it, if it is one."""
    first, second = number(lat), number(lon)
    if first is None or second is None or not (-90 <= first <= 90 and -180 <= second <= 180):
        return None
    return round(first, 5), round(second, 5)


def _place(feature: Any) -> dict[str, Any] | None:
    if not isinstance(feature, dict):
        return None
    about = feature.get("properties")
    point = (feature.get("geometry") or {}).get("coordinates")
    if not isinstance(about, dict) or not isinstance(point, list) or len(point) < 2:
        return None
    where = spot(point[1], point[0])
    if where is None:
        return None

    def said(*keys: str) -> str:
        return " ".join(str(about[k]).strip() for k in keys if about.get(k))

    street = said("street", "housenumber")
    town = said("postcode", "city")
    name = said("name") or street or said("city")
    if not name:
        return None
    around = [street, town, said("state"), said("country")]
    if about.get("city") == name:  # "Town · 12345 Town" says it twice
        around[1] = said("postcode")
    detail = ", ".join(dict.fromkeys(p for p in around if p and p != name))
    place_tag = about.get("osm_value") if about.get("osm_key") == "place" else None
    kind = KINDS.get(str(place_tag or "")) or KINDS.get(str(about.get("type") or ""))
    return {
        "kind": kind,
        "name": name[:80],
        "detail": detail[:120],
        "lat": where[0],
        "lon": where[1],
        "country": str(about.get("countrycode") or "").upper()[:2],
    }


def places_of(data: Any) -> list[dict[str, Any]]:
    """The places of an answer of Photon, each once."""
    features = data.get("features") if isinstance(data, dict) else None
    if not isinstance(features, list):
        raise SourceError("unexpected answer")
    found: dict[tuple[str, str], dict[str, Any]] = {}
    for feature in features:
        if place := _place(feature):
            found.setdefault((place["name"], place["detail"]), place)
    places = list(found.values())
    towns = {_same(p) for p in places if p["kind"] in SETTLEMENTS}
    # a province or region named as its chief town, the town is there: the town only
    places = [p for p in places if not (p["kind"] in AREAS and _same(p) in towns)]
    places.sort(key=_rank)
    return places[:LIMIT]


def _same(place: dict[str, Any]) -> tuple[str, str]:
    return place["name"].casefold(), place["country"]


def _town_of(data: Any, area: dict[str, Any]) -> dict[str, Any] | None:
    """The town of an answer that has the name of the province or region."""
    try:
        places = places_of(data)
    except SourceError:
        return None
    return next((p for p in places if p["kind"] in SETTLEMENTS and _same(p) == _same(area)), None)


async def find(hass: HomeAssistant, query: Any) -> list[dict[str, Any]]:
    """The places that fit what was typed. Raises SourceError."""
    words = normalize(query)
    if len(words) < MIN_CHARS:
        return []
    spoken = str(hass.config.language or "")[:2].lower()
    language = spoken if spoken in LANGUAGES else "default"
    key = (language, words.casefold())
    kept: OrderedDict[tuple[str, str], tuple[float, list[dict[str, Any]]]]
    kept = hass.data.setdefault(_FOUND, OrderedDict())
    lock: asyncio.Lock = hass.data.setdefault(_LOCK, asyncio.Lock())
    async with lock:
        known = kept.get(key)
        if known and known[0] > time.monotonic():
            kept.move_to_end(key)
            return list(known[1])
        result = places_of(await _ask(hass, {"q": words, "limit": ASKED, "lang": language}))
        area = next((p for p in result if p["kind"] in ("province", "region")), None)
        if area is not None:  # a province or region: its chief town of the same name instead
            try:
                data = await _ask(
                    hass, {"q": area["name"], "limit": ASKED, "lang": language, "layer": "city"}
                )
            except SourceError:
                data = None
            if town := _town_of(data, area):
                result = sorted((town if p is area else p for p in result), key=_rank)
        kept[key] = (time.monotonic() + TTL, result)
        while len(kept) > KEPT:
            kept.popitem(last=False)
        return result


async def _ask(hass: HomeAssistant, params: dict[str, Any]) -> Any:
    """One request to Photon, at most one a second for everybody. Holds the caller's lock."""
    wait = hass.data.get(_LAST, 0.0) + SPACING - time.monotonic()
    if wait > 0:
        await asyncio.sleep(wait)
    try:
        return await get_json(hass, PHOTON, params)
    finally:
        hass.data[_LAST] = time.monotonic()


async def answer(hass: HomeAssistant, body: Any) -> dict[str, Any]:
    """What the app gets for {"q": …}."""
    query = body.get("q") if isinstance(body, dict) else None
    try:
        return {"places": await find(hass, query if isinstance(query, str) else "")}
    except SourceError:
        return {"places": [], "failed": True}
