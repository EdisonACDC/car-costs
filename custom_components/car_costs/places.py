"""The map: charging stations, petrol stations and the prices paid before.

Where the stations and their prices come from is in `sources/`: one provider per source, chosen
by the country of the position. Only the area asked about is ever sent out (the centre rounded to
about a kilometre, and a radius), and most national sources get nothing at all: their whole file
is downloaded. No key ever leaves Home Assistant towards the panel or a phone.
"""

from __future__ import annotations

import asyncio
import re
import time
from collections import OrderedDict
from typing import Any

import aiohttp
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from . import cards, parking, sources, vehicle
from .const import DOMAIN, KIND_CHARGE, KIND_REFUEL, LOCATION_HOME, SOURCE_AUTO
from .sources.base import (
    _AREAS,
    _CACHE,
    _FAILED,
    CHARGER_TTL,
    FORCE_AFTER,
    MAX_CHARGERS,
    TIMEOUT,
    USER_AGENT,
    SourceError,
)
from .sources.base import get_json as _get_json
from .sources.base import km as _km
from .sources.base import number as _float
from .sources.countries import country_of
from .sources.de import tariff_price
from .tracker import CarCostTracker

__all__ = [
    "CHARGER_TTL",
    "FORCE_AFTER",
    "LEGAL",
    "RADII",
    "_AREAS",
    "_CACHE",
    "_FAILED",
    "SourceError",
    "_float",
    "_get_json",
    "_km",
    "_tokens",
    "chargers_around",
    "fuel_around",
    "map_data",
    "match_station",
    "my_prices",
    "place_by_name",
    "tariff_price",
    "tile",
]

RADII = (5, 10, 25)
MAX_FUEL = 300
TILES = "https://tile.openstreetmap.org/{z}/{x}/{y}.png"

TILE_KEEP = 7 * 24 * 3600
TILE_MAX = 500
MAX_ZOOM = 19

_TILES = f"{DOMAIN}_tiles"


async def chargers_around(
    tracker: CarCostTracker, lat: float, lon: float, radius: int, force: bool = False
) -> tuple[list[dict[str, Any]], list[str], list[str], str | None, bool]:
    """(chargers, sources used, problems, when the data is from, old because asking failed)."""
    return await sources.around(tracker, "charger", lat, lon, radius, force)


async def fuel_around(
    tracker: CarCostTracker, lat: float, lon: float, radius: int, force: bool = False
) -> tuple[list[dict[str, Any]], list[str], list[str], str | None]:
    return (await sources.around(tracker, "fuel", lat, lon, radius, force))[:4]


# -------------------------------------------------------------- prices paid
MINE_MAX = 40
MATCH_KM = 3  # a position this near to a station of that name was meant to be there


def _is_paid(entry: dict[str, Any]) -> bool:
    """An amount really paid away from home, not our own estimate."""
    if entry.get("location") == LOCATION_HOME:
        return False
    if "priced" in entry:
        return bool(entry["priced"])
    # without the mark: a refuel, or a charge saved before 0.4.0b1 by hand or from a receipt
    return entry.get("source") != SOURCE_AUTO


def my_prices(tracker: CarCostTracker) -> list[dict[str, Any]]:
    """What I paid per kWh or litre away from home, the latest per station; placed or not."""
    log = [e for e in tracker.data["log"] if _is_paid(e)]
    # where a station is, from any of its entries: placing one places them all
    known = {
        (e["kind"], _station(e).lower()): e
        for e in log
        if _station(e) and e.get("latitude") is not None and e.get("longitude") is not None
    }
    seen: dict[str, dict[str, Any]] = {}
    for e in log:
        amount = e.get("liters") if e["kind"] == KIND_REFUEL else e.get("kwh")
        if not amount:
            continue
        name = _station(e)
        at = e
        if (e.get("latitude") is None or e.get("longitude") is None) and name:
            at = known.get((e["kind"], name.lower()), e)
        lat, lon = at.get("latitude"), at.get("longitude")
        spot = f"{lat:.3f},{lon:.3f}" if lat is not None and lon is not None else ""
        key = f"{e['kind']}|{name.lower()}|{spot}" if name or spot else e["id"]
        seen[key] = {
            "id": e["id"],
            "kind": e["kind"],
            "name": name[:80],
            "lat": lat,
            "lon": lon,
            "price": round(e["total_cost"] / amount, 3),
            "date": e.get("date"),
            "guess": bool(at.get("place_guess")),
            "matched": False,
        }
    return sorted(seen.values(), key=lambda p: p["date"] or "", reverse=True)[:MINE_MAX]


def _station(entry: dict[str, Any]) -> str:
    return str(entry.get("station") or "").strip()


LEGAL = re.compile(
    r"(?<!\w)(gmbh\s*&\s*co\.?\s*kg|gmbh|mbh|kgaa|ohg|kg|ag|ug|e\.\s?k\.|e\.\s?v\.|"
    r"s\.r\.l\.|srl|s\.p\.a\.|spa|a\.s\.|s\.r\.o\.|ltd\.?|handels|& co\.?)(?!\w)",
    re.IGNORECASE,
)

# words that say nothing about which station it is
_COMMON_WORDS = frozenset(
    "gmbh mbh kgaa ohg handels handel strasse straße str weg platz der die das und lade "  # noqa: SIM905
    "ladestation ladepark ladesäule ladepunkt charging charger station parkplatz tankstelle "
    "energie energy stadt markt center centre deutschland germany".split()
)


def _tokens(text: str) -> set[str]:
    return {
        word
        for word in re.findall(r"\w+", text.casefold())
        if len(word) >= 3 and not word.isdigit() and word not in _COMMON_WORDS
    }


def _name(text: str, town: set[str]) -> set[str]:
    """The words of a name that say who it is: without legal forms and without the town."""
    return _tokens(LEGAL.sub(" ", text)) - town


def _plain(text: str) -> str:
    """A name as it is compared letter for letter: numbers count here ("Station 2")."""
    return " ".join(re.findall(r"[^\W_]+", LEGAL.sub(" ", text).casefold()))


def match_station(
    station: str, known: list[dict[str, Any]], near: tuple[float, float] | None = None
) -> dict[str, Any] | None:
    """The charging or petrol station a written name speaks of: the same name before a similar
    one, capitals, "GmbH", "KG" and the town aside; of two equal ones the nearer.

    "Name, Town": the name has to agree and so does the town. Without a comma two words have to
    agree and one of them be more than the town: "Muster Beispielhausen" finds Muster there,
    "Aldi Beispielhausen" does not find Lidl. An equal name needs no second word.
    """
    head, _comma, rest = station.replace("·", ",").partition(",")
    wanted, town = _tokens(LEGAL.sub(" ", station)), _tokens(rest)
    named = _name(head, town)
    best: tuple[tuple[Any, ...], dict[str, Any]] | None = None
    for item in known:
        if item.get("lat") is None or item.get("lon") is None:
            continue
        where = _tokens(str(item.get("address") or ""))
        names = [_tokens(LEGAL.sub(" ", str(item.get(k) or ""))) for k in ("name", "operator")]
        who = names[0] | names[1]
        if town:
            same = [bool(named) and n - town == named for n in names]
            if not named & who or (where and not town & (where | who)):
                continue
        else:
            same = [bool(wanted - where) and n - where == wanted - where for n in names]
            hit = wanted & (who | where)
            if not any(same) and not (len(hit) >= 2 and wanted & (who - where)):
                continue
        looked_for = named or wanted
        own = names[0] - town
        similar = len(looked_for & own) / len(looked_for | own) if looked_for | own else 0.0
        away = _km(near, item["lat"], item["lon"]) if near else 0.0
        letters = _plain(head) in {_plain(str(item.get(k) or "")) for k in ("name", "operator")}
        score = (letters, same[0], same[1], similar, len(wanted & (who | where)), -away)
        if best is None or score > best[0]:
            best = (score, item)
    return best[1] if best else None


def place_by_name(mine: list[dict[str, Any]], stations: list[dict[str, Any]]) -> None:
    """Put a paid price on the station its name speaks of: where it has no position, where the
    position was only a guess, or where it is close by (the car or the phone, not the pump)."""
    for paid in mine:
        here = (paid["lat"], paid["lon"]) if paid["lat"] is not None else None
        found = match_station(paid["name"], stations, here) if paid["name"] else None
        if not found:
            continue
        if here and not paid.get("guess") and _km(here, found["lat"], found["lon"]) > MATCH_KM:
            continue  # set by hand somewhere else
        moved = here is None or _km(here, found["lat"], found["lon"]) > 0.03
        paid.update(
            lat=found["lat"],
            lon=found["lon"],
            at=found.get("id"),
            matched=paid.get("matched", False) or moved,
        )


def _correct_guesses(tracker: CarCostTracker, mine: list[dict[str, Any]]) -> None:
    """A guess (from the name search) that a station of that very name proves wrong is moved."""
    for paid in mine:
        if not paid.get("guess") or "at" not in paid:
            continue
        name = paid["name"].casefold()
        for entry in tracker.data["log"]:
            if (
                entry.get("place_guess")
                and entry["kind"] == paid["kind"]
                and _station(entry).casefold() == name
                and _km((entry["latitude"], entry["longitude"]), paid["lat"], paid["lon"]) > 0.03
            ):
                tracker.data.setdefault("geocache", {})[" ".join(name.split())] = [
                    round(paid["lat"], 5),
                    round(paid["lon"], 5),
                ]
                tracker.set_guessed_place(entry, paid["lat"], paid["lon"])


# ---------------------------------------------------------------------- the map
def _near(
    items: list[dict[str, Any]], center: tuple[float, float], radius: int, keep_unplaced: bool
) -> list[dict[str, Any]]:
    result = []
    for item in items:
        if item.get("lat") is None or item.get("lon") is None:
            if keep_unplaced:
                result.append({**item, "km": None})
            continue
        km = _km(center, item["lat"], item["lon"])
        if km <= radius:
            result.append({**item, "km": km})
    return sorted(result, key=lambda i: (i["km"] is None, i["km"] or 0))


async def map_data(
    tracker: CarCostTracker, radius: int, center_on: str, force: bool = False
) -> dict[str, Any]:
    hass = tracker.hass
    radius = radius if radius in RADII else 10
    home = {"lat": hass.config.latitude, "lon": hass.config.longitude}
    where = parking.car_location(tracker, vehicle.roles_of(tracker))
    car: dict[str, Any] | None = None
    if where and "lat" in where:
        car = {"lat": where["lat"], "lon": where["lon"]}
        car |= {k: where.get(k) for k in ("at", "status")}
    kind = "car" if center_on == "car" and car else "home"
    spot = car if kind == "car" and car else home
    center = (spot["lat"], spot["lon"])
    lat, lon = round(center[0], 2), round(center[1], 2)  # about a kilometre: all that is sent

    charging, petrol = await asyncio.gather(
        sources.around(tracker, "charger", lat, lon, radius, force),
        sources.around(tracker, "fuel", lat, lon, radius, force),
    )
    chargers, c_sources, c_errors, c_at, old = charging
    fuel, f_sources, f_errors, f_at, f_old = petrol
    paid_prices = my_prices(tracker)
    place_by_name([p for p in paid_prices if p["kind"] == KIND_CHARGE], chargers)
    place_by_name([p for p in paid_prices if p["kind"] == KIND_REFUEL], fuel)
    _correct_guesses(tracker, paid_prices)
    mine = _near(paid_prices, center, 100000, True)  # all of them, wherever they are
    shown = _near(chargers, center, radius, False)[:MAX_CHARGERS]
    charged = [p for p in mine if p["kind"] == KIND_CHARGE and p["km"] is not None]
    for charger in shown:
        # the station the name spoke of; else, for a price no name claimed, the one it was at
        paid = next((p for p in charged if p.get("at") == charger["id"]), None) or next(
            (
                p
                for p in charged
                if "at" not in p
                and _km((charger["lat"], charger["lon"]), p["lat"], p["lon"]) <= 0.06
            ),
            None,
        )
        charger["mine"] = {"price": paid["price"], "date": paid["date"]} if paid else None
        charger["cards"] = cards.offers(tracker.data, charger)
        charger["penalty"] = cards.station_of(tracker.data, charger["name"])
        # the cheapest way to charge there: the public price or one of my cards
        ways = [charger["price"], *(o["best"] for o in charger["cards"])]
        charger["best_price"] = min((w for w in ways if w is not None), default=None)
    return {
        "center": {**spot, "kind": kind},
        "car": car,
        "home": home,
        "radius": radius,
        "chargers": shown,
        "fuel": _near(fuel, center, radius, True)[:MAX_FUEL],
        "mine": mine,
        "sources": c_sources + f_sources,
        "errors": c_errors + f_errors,
        "updated": {"chargers": c_at, "fuel": f_at},
        "stale": {"chargers": c_at if old else None, "fuel": f_at if f_old else None},
        "country": country_of(lat, lon),
        "providers": sources.status(tracker),
    }


# ------------------------------------------------------------------------ tiles
async def tile(hass: HomeAssistant, z: int, x: int, y: int) -> bytes | None:
    """One map tile of OpenStreetMap, fetched by Home Assistant and kept for a week.

    The browser never talks to the tile server itself, so it does not learn Home Assistant's
    address; the request names this integration, as the tile usage policy asks.
    """
    if not (0 <= z <= MAX_ZOOM and 0 <= x < 2**z and 0 <= y < 2**z):
        return None
    cache: OrderedDict[tuple[int, int, int], tuple[float, bytes]] = hass.data.setdefault(
        _TILES, OrderedDict()
    )
    now = time.monotonic()
    known = cache.get((z, x, y))
    if known and known[0] > now:
        cache.move_to_end((z, x, y))
        return known[1]
    session = async_get_clientsession(hass)
    try:
        async with session.get(
            TILES.format(z=z, x=x, y=y), headers={"User-Agent": USER_AGENT}, timeout=TIMEOUT
        ) as response:
            if response.status != 200:
                return known[1] if known else None
            body = await response.read()
            if len(body) > 512 * 1024:
                return None
    except (aiohttp.ClientError, TimeoutError):
        return known[1] if known else None
    cache[(z, x, y)] = (now + TILE_KEEP, body)
    cache.move_to_end((z, x, y))
    while len(cache) > TILE_MAX:
        cache.popitem(last=False)
    return body
