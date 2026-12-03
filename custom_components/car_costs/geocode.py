"""Where a station is, from its name and town: Nominatim, the search of OpenStreetMap.

Only the station's name as written in the entry is sent, never home's or the car's position and
never amounts or dates. As Nominatim's usage policy asks: the request names this integration, at
most one per second, and every answer (also "nothing found") is kept so it is asked once.
What is found is only a proposal: the entry is marked and the app asks "is this the place?".
"""

from __future__ import annotations

import asyncio
import logging
import time
from typing import Any

from homeassistant.core import HomeAssistant, callback

from . import places
from .const import DOMAIN, KIND_CHARGE, LOCATION_HOME, SOURCE_AUTO
from .tracker import CarCostTracker

_LOGGER = logging.getLogger(__name__)

NOMINATIM = "https://nominatim.openstreetmap.org/search"
SPACING = 1.1  # seconds between two requests, for all cars together
PER_RUN = 10  # entries looked up in one go; the rest the next time
NO_TOWN_KM = 150  # a name alone is only believed this close to home

_LOCK = f"{DOMAIN}_geocode_lock"
_LAST = f"{DOMAIN}_geocode_last"


def queries(station: str) -> list[str]:
    """What is asked, best first: the name as written, then without the company's legal form."""
    text = " ".join(station.split())[:80]
    parts = [p.strip() for p in text.split(",")]
    clean = ", ".join(" ".join(places.LEGAL.sub(" ", p).split()) for p in parts)
    clean = clean.strip(" ,&-")
    found = [q for q in (text, clean) if places._tokens(q)]
    return list(dict.fromkeys(found))


def pick(
    results: list[dict[str, Any]], station: str, home: tuple[float, float]
) -> tuple[float, float] | None:
    """The first answer that is a place of that name, not just the town it speaks of."""
    named, _comma, town = station.partition(",")
    wanted = places._tokens(places.LEGAL.sub(" ", named))
    wanted -= places._tokens(town)
    for item in results:
        lat, lon = places._float(item.get("lat")), places._float(item.get("lon"))
        if lat is None or lon is None:
            continue
        kind = str(item.get("category") or item.get("class") or "")
        if kind in ("boundary", "highway") or (kind == "place" and item.get("type") != "house"):
            continue
        shown = places._tokens(str(item.get("display_name") or ""))
        if not wanted & shown:
            continue
        if not town.strip() and places._km(home, lat, lon) > NO_TOWN_KM:
            continue
        return round(lat, 5), round(lon, 5)
    return None


async def _ask(hass: HomeAssistant, query: str) -> list[dict[str, Any]]:
    lock: asyncio.Lock = hass.data.setdefault(_LOCK, asyncio.Lock())
    async with lock:
        wait = hass.data.get(_LAST, 0.0) + SPACING - time.monotonic()
        if wait > 0:
            await asyncio.sleep(wait)
        try:
            data = await places._get_json(
                hass, NOMINATIM, {"q": query, "format": "jsonv2", "limit": 5}
            )
        finally:
            hass.data[_LAST] = time.monotonic()
    if not isinstance(data, list):
        raise places.SourceError("unexpected answer")
    return [item for item in data if isinstance(item, dict)]


async def find(tracker: CarCostTracker, station: str) -> tuple[float, float] | None:
    """The position of a station, from what is kept or else asked. Raises SourceError."""
    cache: dict[str, Any] = tracker.data.setdefault("geocache", {})
    key = " ".join(station.casefold().split())
    if key in cache:
        kept = cache[key]
        return (kept[0], kept[1]) if kept else None
    hass = tracker.hass
    home = (hass.config.latitude, hass.config.longitude)
    spot = None
    for query in queries(station):
        spot = pick(await _ask(hass, query), station, home)
        if spot:
            break
    cache[key] = list(spot) if spot else None
    tracker.save()
    return spot


def _wanting(tracker: CarCostTracker) -> list[dict[str, Any]]:
    """Entries with a station's name and no position, newest first."""
    log = tracker.data["log"]
    placed = {
        (e["kind"], str(e["station"]).strip().casefold())
        for e in log
        if e.get("station") and e.get("latitude") is not None
    }
    cache = tracker.data.get("geocache", {})
    result = []
    for e in reversed(log):
        name = str(e.get("station") or "").strip()
        if not name or e.get("latitude") is not None or e.get("place_rejected"):
            continue
        if e["kind"] == KIND_CHARGE and (
            e.get("location") == LOCATION_HOME or e.get("source") == SOURCE_AUTO
        ):
            continue
        key = " ".join(name.casefold().split())
        if (e["kind"], name.casefold()) in placed or (key in cache and not cache[key]):
            continue
        result.append(e)
    return result


async def known_station(
    tracker: CarCostTracker, kind: str, name: str
) -> tuple[float, float] | None:
    """A charging or petrol station of the map around home that has that name."""
    home = (tracker.hass.config.latitude, tracker.hass.config.longitude)
    around = (round(home[0], 2), round(home[1], 2), max(places.RADII))
    if kind == KIND_CHARGE:
        found = (await places.chargers_around(tracker, *around))[0]
    else:
        found = (await places.fuel_around(tracker, *around))[0]
    item = places.match_station(name, found, home)
    return (item["lat"], item["lon"]) if item else None


async def locate(tracker: CarCostTracker) -> int:
    """Look up the places that are missing. Returns how many entries got one."""
    done = 0
    for entry in _wanting(tracker)[:PER_RUN]:
        name = str(entry["station"]).strip()
        try:
            spot = await known_station(tracker, entry["kind"], name) or await find(tracker, name)
        except places.SourceError as err:
            _LOGGER.info("The places of the stations could not be looked up: %s", err)
            break  # another time
        # the entry may have been placed, renamed or deleted while we asked
        if spot and entry in tracker.data["log"] and entry in _wanting(tracker):
            tracker.set_guessed_place(entry, *spot)
            done += 1
    return done


@callback
def locate_later(tracker: CarCostTracker) -> None:
    """In the background: nobody waits for Nominatim."""
    if tracker.locating or not _wanting(tracker):
        return
    tracker.locating = True

    async def run() -> None:
        try:
            await locate(tracker)
        finally:
            tracker.locating = False

    tracker.entry.async_create_background_task(tracker.hass, run(), f"{DOMAIN}_geocode")
