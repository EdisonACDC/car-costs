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
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from . import cards, charge_qr, parking, points, sources, vehicle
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
    evse_key,
    same_evse,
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
QUICK_WAIT = sources.QUICK_WAIT  # 0.5.1b5: what the app's map waits for the sources
MAX_PRICED = 100  # priced charging stations shown beyond the nearest ones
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


# ------------------------------------------------ where I charged and no source knows
OWN_KM = 0.15  # no charging station this near to where the car charged: a place of my own


def _charged_away(entry: dict[str, Any]) -> bool:
    """A charge the car itself reported (also when a receipt took its place), with where."""
    return bool(
        entry["kind"] == KIND_CHARGE
        and entry.get("location") != LOCATION_HOME
        and (entry.get("source") == SOURCE_AUTO or entry.get("merged"))
        and entry.get("latitude") is not None
        and entry.get("longitude") is not None
        and not entry.get("place_guess")
    )


def own_points(
    tracker: CarCostTracker,
    found: list[dict[str, Any]],
    center: tuple[float, float],
    radius: float,
) -> list[dict[str, Any]]:
    """The places in that circle where the car charged and none of the sources has a station."""
    groups: list[list[dict[str, Any]]] = []
    for e in sorted(
        filter(_charged_away, tracker.data["log"]),
        key=lambda e: (e.get("date") or "", e["created"]),
        reverse=True,
    ):
        here = (e["latitude"], e["longitude"])
        # only where the whole neighbourhood was asked for
        if _km(center, *here) > radius - OWN_KM or any(
            c.get("lat") is not None and _km(here, c["lat"], c["lon"]) <= OWN_KM for c in found
        ):
            continue
        group = next(
            (g for g in groups if _km(here, g[0]["latitude"], g[0]["longitude"]) <= OWN_KM), None
        )
        if group is None:
            groups.append([e])
        else:
            group.append(e)
    points = []
    for group in groups:
        newest = group[0]
        name = next((_station(e) for e in group if _station(e)), "")
        paid = next((e for e in group if _is_paid(e) and e.get("kwh")), None)
        points.append(
            {
                "id": f"own{newest['id']}",
                "provider": "own",
                "source": "own",
                "own": True,
                "entry": newest["id"],
                "name": name[:80],
                "operator": None,
                "address": "",
                "lat": newest["latitude"],
                "lon": newest["longitude"],
                "total": None,
                "free": None,
                "price": None,
                "extra_fees": False,
                "price_text": None,
                "currency": tracker.currency,
                "ac_kw": None,
                "dc_kw": None,
                "plugs": [],
                "paid": {
                    "price": round(paid["total_cost"] / paid["kwh"], 3),
                    "date": paid.get("date"),
                    "card": bool(paid.get("card")),
                }
                if paid
                else None,
            }
        )
    return points


@callback
def look_later(tracker: CarCostTracker, item: dict[str, Any]) -> None:
    """After a recognised charge: is there a station where the car was? If not, ask its name."""
    if _charged_away(item) and not _station(item):
        tracker.entry.async_create_background_task(
            tracker.hass, look_for_station(tracker, item), f"{DOMAIN}_where"
        )


async def look_for_station(tracker: CarCostTracker, item: dict[str, Any]) -> None:
    here = (round(item["latitude"], 2), round(item["longitude"], 2))
    found, used, errors, *_rest = await chargers_around(tracker, here[0], here[1], 5)
    if _known_enough(used, errors):
        tracker.ask_where(
            [p["entry"] for p in own_points(tracker, found, here, 5) if not p["name"]]
        )


def _known_enough(used: list[str], errors: list[str]) -> bool:
    """Whether "no station here" can be said: a source answered and none is still loading."""
    return bool(used) and "chargers_loading" not in errors


def _at_the_car(charged: list[dict[str, Any]], chargers: list[dict[str, Any]]) -> None:
    """A price paid where the car reported it charged belongs to the nearest station there
    (the car stands some metres from where the sources put it)."""
    for paid in charged:
        if "at" in paid or not paid.get("car"):
            continue
        near = [
            (_km((c["lat"], c["lon"]), paid["lat"], paid["lon"]), c["id"])
            for c in chargers
            if c.get("lat") is not None
        ]
        if near and min(near)[0] <= OWN_KM:
            paid["at"] = min(near)[1]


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
            "card": bool(e.get("card")),
            "car": _charged_away(e),
            "matched": False,
            **({"evse": k} if (k := evse_key(e.get("evse_id"))) else {}),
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


def station_of_evse(key: str, stations: list[dict[str, Any]]) -> dict[str, Any] | None:
    """The charging station that has this charge point."""
    return next(
        (
            s
            for s in stations
            if s.get("lat") is not None and any(same_evse(key, k) for k in s.get("evse") or [])
        ),
        None,
    )


def place_by_name(mine: list[dict[str, Any]], stations: list[dict[str, Any]]) -> None:
    """Put a paid price on the station its name speaks of: where it has no position, where the
    position was only a guess, or where it is close by (the car or the phone, not the pump)."""
    for paid in mine:
        here = (paid["lat"], paid["lon"]) if paid["lat"] is not None else None
        known = stations
        exact = None
        if paid.get("evse"):
            exact = station_of_evse(paid["evse"], stations)
            # the ID says which one: a name may then only speak of a station that gives no IDs
            known = [s for s in stations if not s.get("evse")]
        found = exact or (match_station(paid["name"], known, here) if paid["name"] else None)
        if not found:
            continue
        if (
            not exact
            and here
            and not paid.get("guess")
            and _km(here, found["lat"], found["lon"]) > MATCH_KM
        ):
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
def _best_way(charger: dict[str, Any]) -> None:
    """The cheapest way to charge there: the public price, one of my cards that are switched on,
    or what I paid there last; and whether paying there without a card beats my cards."""
    mine = charger.get("mine")
    own = mine["price"] if mine else None
    direct = [charger.get("price"), own if mine and not mine.get("card") else None]
    card = min((o["best"] for o in charger["cards"]), default=None)
    ways = [charger.get("price"), own, card]
    charger["best_price"] = min((w for w in ways if w is not None), default=None)
    straight = min((w for w in direct if w is not None), default=None)
    charger["direct_wins"] = straight is not None and card is not None and straight < card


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
    tracker: CarCostTracker,
    radius: int,
    center_on: str,
    force: bool = False,
    place: tuple[float, float] | None = None,
    wait: float | None = None,
) -> dict[str, Any]:
    """What is around the car, home or a place looked at (which is not remembered). With
    `wait` (the app's map) the sources that did not answer by then are in "pending"."""
    hass = tracker.hass
    radius = radius if radius in RADII else 10
    home = {"lat": hass.config.latitude, "lon": hass.config.longitude}
    where = parking.car_location(tracker, vehicle.roles_of(tracker))
    car: dict[str, Any] | None = None
    if where and "lat" in where:
        car = {"lat": where["lat"], "lon": where["lon"]}
        car |= {k: where.get(k) for k in ("at", "status")}
    if center_on == "place" and place:
        kind, spot = "place", {"lat": place[0], "lon": place[1]}
    else:
        kind = "car" if center_on == "car" and car else "home"
        spot = car if kind == "car" and car else home
    center = (spot["lat"], spot["lon"])
    lat, lon = round(center[0], 2), round(center[1], 2)  # about a kilometre: all that is sent

    async def ask(kind: str) -> tuple[Any, ...]:
        if wait is None:  # every answer (the alerts)
            return (*await sources.around(tracker, kind, lat, lon, radius, force), [])
        return await sources.collect(tracker, kind, lat, lon, radius, force, wait)

    charging, petrol = await asyncio.gather(ask("charger"), ask("fuel"))
    chargers, c_sources, c_errors, c_at, old, c_pending = charging
    fuel, f_sources, f_errors, f_at, f_old, f_pending = petrol
    own = own_points(tracker, chargers, (lat, lon), radius)
    if _known_enough(c_sources, c_errors):
        tracker.ask_where([p["entry"] for p in own if not p["name"]])
    else:  # nothing certain is known: only the places already named
        own = [p for p in own if p["name"]]
    chargers = chargers + own
    paid_prices = my_prices(tracker)
    place_by_name([p for p in paid_prices if p["kind"] == KIND_CHARGE], chargers)
    place_by_name([p for p in paid_prices if p["kind"] == KIND_REFUEL], fuel)
    _correct_guesses(tracker, paid_prices)
    mine = _near(paid_prices, center, 100000, True)  # all of them, wherever they are
    around = _near(chargers, center, radius, False)
    shown = around[:MAX_CHARGERS]
    # in a town the nearest are mostly without a price: the priced ones farther out stay too
    shown += [c for c in around[MAX_CHARGERS:] if c.get("price") is not None][:MAX_PRICED]
    charged = [p for p in mine if p["kind"] == KIND_CHARGE and p["km"] is not None]
    charged.sort(key=lambda p: str(p.get("date") or ""), reverse=True)  # the last price paid
    _at_the_car(charged, [c for c in shown if not c.get("own")])
    car_kw, power, at_points = points.car_power(tracker), points.battery(tracker), None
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
        charger["mine"] = {k: paid[k] for k in ("price", "date", "card")} if paid else None
        if "paid" in charger:  # a place of my own: what I paid there is all that is known
            charger["mine"] = charger.pop("paid")
        charger["cards"] = cards.offers(tracker.data, charger)
        charger["penalty"] = cards.station_of(tracker.data, charger["name"])
        charger["qr"] = charge_qr.for_station(tracker.data, charger)  # "Start and pay"
        at_points = (
            at_points if at_points is not None else points.paid_points(tracker, car_kw["ac"])
        )
        seen = points.describe(tracker, charger, car_kw, power, at_points)
        charger.update({k: seen[k] for k in ("points", "fit", "kw_car", "usual", "last")})
        if charger["mine"] is None and seen["last"] and seen["last"]["price"] is not None:
            # what I paid at one of its points, where the place of the receipt did not say it
            last = seen["last"]
            charger["mine"] = {"price": last["price"], "date": last["date"], "card": None}
        _best_way(charger)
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
        "pending": {"chargers": c_pending, "fuel": f_pending},  # 0.5.1b5: asked again soon
        "updated": {"chargers": c_at, "fuel": f_at},
        "stale": {"chargers": c_at if old else None, "fuel": f_at if f_old else None},
        "country": country_of(lat, lon),
        "providers": sources.status(tracker),
        "coverage": sources.coverage(tracker),
        "car_kw": car_kw,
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
