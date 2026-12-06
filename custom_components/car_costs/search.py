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
SPACING = 1.0  # seconds between two requests, for everybody together
KEPT = 200
TTL = 24 * 3600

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
    return {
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
    return list(found.values())[:LIMIT]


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
            return known[1]
        wait = hass.data.get(_LAST, 0.0) + SPACING - time.monotonic()
        if wait > 0:
            await asyncio.sleep(wait)
        try:
            data = await get_json(hass, PHOTON, {"q": words, "limit": LIMIT, "lang": language})
        finally:
            hass.data[_LAST] = time.monotonic()
        result = places_of(data)
        kept[key] = (time.monotonic() + TTL, result)
        while len(kept) > KEPT:
            kept.popitem(last=False)
        return result


async def answer(hass: HomeAssistant, body: Any) -> dict[str, Any]:
    """What the app gets for {"q": …}."""
    query = body.get("q") if isinstance(body, dict) else None
    try:
        return {"places": await find(hass, query if isinstance(query, str) else "")}
    except SourceError:
        return {"places": [], "failed": True}
