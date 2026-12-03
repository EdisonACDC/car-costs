"""The map: charging stations, petrol stations and the prices paid before.

Sources:

* MobiData BW's OCPDB (no key): the German AFIR / DATEX II feeds and the Bundesnetzagentur register,
  with live status and ad-hoc prices where the operator publishes them.
* Open Charge Map (optional key): elsewhere, or when the first one has nothing.
* Tankerkönig: the entities of Home Assistant's integration, and/or its API with an optional key.

Only the area asked about is sent out: the centre rounded to about a kilometre, and a radius.
No key ever leaves Home Assistant towards the panel or a phone.
"""

from __future__ import annotations

import asyncio
import logging
import re
import time
from collections import OrderedDict
from collections.abc import Awaitable, Callable
from typing import Any

import aiohttp
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.util import dt as dt_util
from homeassistant.util.location import distance

from . import vehicle
from .const import (
    CONF_OCM_KEY,
    CONF_TANKERKOENIG_KEY,
    DOMAIN,
    KIND_CHARGE,
    KIND_REFUEL,
    LOCATION_HOME,
    SOURCE_AUTO,
    VERSION,
)
from .tracker import CarCostTracker

_LOGGER = logging.getLogger(__name__)

RADII = (5, 10, 25)
CHARGER_TTL = 15 * 60
FUEL_TTL = 5 * 60
FORCE_AFTER = 30  # the refresh button asks the sources again at most this often
MAX_CHARGERS = 300
USER_AGENT = f"CarCosts/{VERSION} (+https://github.com/EdisonACDC/car-costs)"
TIMEOUT = aiohttp.ClientTimeout(total=25)

MOBIDATA = "https://api.mobidata-bw.de/ocpdb/api/public/ocpi/3.0"
OCM = "https://api.openchargemap.io/v3/poi"
TANKERKOENIG = "https://creativecommons.tankerkoenig.de/json/list.php"
TILES = "https://tile.openstreetmap.org/{z}/{x}/{y}.png"
GERMANY = (47.0, 55.1, 5.8, 15.1)  # south, north, west, east

TILE_KEEP = 7 * 24 * 3600
TILE_MAX = 500
MAX_ZOOM = 19

_CACHE = f"{DOMAIN}_map_cache"
_TILES = f"{DOMAIN}_tiles"


class SourceError(Exception):
    """A source did not answer properly."""


async def _get_json(hass: HomeAssistant, url: str, params: dict[str, Any] | None = None) -> Any:
    session = async_get_clientsession(hass)
    try:
        async with session.get(
            url, params=params, headers={"User-Agent": USER_AGENT}, timeout=TIMEOUT
        ) as response:
            if response.status != 200:
                raise SourceError(f"HTTP {response.status}")
            return await response.json(content_type=None)
    except (aiohttp.ClientError, TimeoutError, ValueError) as err:
        # only the kind of failure: the address may carry a key
        raise SourceError(type(err).__name__) from None


async def _cached(
    hass: HomeAssistant,
    key: tuple[Any, ...],
    ttl: float,
    fetch: Callable[[], Awaitable[Any]],
    force: bool = False,
) -> tuple[Any, str]:
    """(value, when it was fetched). `force` asks again; if that fails the kept value stays."""
    cache: dict[tuple[Any, ...], tuple[float, float, str, Any]] = hass.data.setdefault(_CACHE, {})
    now = time.monotonic()
    for old in [k for k, v in cache.items() if v[0] <= now]:
        del cache[old]
    kept = cache.get(key)
    if kept and not (force and now - kept[1] >= FORCE_AFTER):
        return kept[3], kept[2]
    try:
        value = await fetch()
    except SourceError:
        if kept is None:
            raise
        return kept[3], kept[2]
    at = dt_util.utcnow().isoformat(timespec="seconds")
    cache[key] = (now + ttl, now, at, value)
    return value, at


def _float(value: Any) -> float | None:
    if isinstance(value, bool) or value in (None, ""):
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _km(a: tuple[float, float], lat: float, lon: float) -> float:
    meters = distance(a[0], a[1], lat, lon)
    return round((meters or 0.0) / 1000, 2)


def _text(*parts: Any) -> str:
    return ", ".join(str(p).strip() for p in parts if p and str(p).strip())[:120]


# ----------------------------------------------------------------- MobiData BW
def tariff_price(tariff: dict[str, Any]) -> tuple[float | None, bool]:
    """(price per kWh with VAT, whether time or start fees come on top)."""
    if tariff.get("currency", "EUR") != "EUR":
        return None, False
    plain: list[float] = []
    limited: list[float] = []
    extra = False
    for element in tariff.get("elements") or []:
        for part in element.get("price_components") or []:
            price = _float(part.get("price"))
            if price is None or price < 0:
                continue
            if part.get("type") != "ENERGY":
                extra = extra or price > 0
                continue
            if part.get("tax_included") is False:
                for tax in part.get("taxes") or []:
                    price *= 1 + (_float(tax.get("percentage")) or 0) / 100
            (limited if element.get("restrictions") else plain).append(price)
    prices = plain or limited
    if not prices or min(prices) <= 0:
        return None, extra
    return round(min(prices), 3), extra


async def _tariffs(
    hass: HomeAssistant, force: bool = False
) -> dict[str, tuple[float | None, bool]]:
    async def fetch() -> dict[str, tuple[float | None, bool]]:
        result: dict[str, tuple[float | None, bool]] = {}
        offset = 0
        for _page in range(6):
            data = await _get_json(hass, f"{MOBIDATA}/tariffs", {"limit": 1000, "offset": offset})
            for item in data.get("items") or []:
                if key := item.get("original_id"):
                    result[str(key)] = tariff_price(item)
            offset = data.get("next_offset") or 0
            if not offset:
                break
        return result

    value: dict[str, tuple[float | None, bool]]
    value, _at = await _cached(hass, ("tariffs",), CHARGER_TTL, fetch, force)
    return value


def _plugs(connectors: list[tuple[str, float, bool]]) -> list[dict[str, Any]]:
    counted: OrderedDict[tuple[str, float, bool], int] = OrderedDict()
    for item in connectors:
        counted[item] = counted.get(item, 0) + 1
    return [
        {"type": t, "kw": kw or None, "dc": dc, "count": n}
        for (t, kw, dc), n in sorted(counted.items(), key=lambda i: -i[0][1])
    ]


def _charger(connectors: list[tuple[str, float, bool]], **fields: Any) -> dict[str, Any]:
    ac = max((kw for _t, kw, dc in connectors if not dc), default=0.0)
    dc = max((kw for _t, kw, is_dc in connectors if is_dc), default=0.0)
    return {**fields, "ac_kw": ac or None, "dc_kw": dc or None, "plugs": _plugs(connectors)}


def _plug_name(standard: str) -> str:
    names = {
        "IEC_62196_T2": "Type 2",
        "IEC_62196_T2_COMBO": "CCS",
        "IEC_62196_T1": "Type 1",
        "IEC_62196_T1_COMBO": "CCS 1",
        "CHADEMO": "CHAdeMO",
        "DOMESTIC_F": "Schuko",
        "TESLA_S": "Tesla",
    }
    return names.get(standard, standard.replace("_", " ").title()[:20] or "?")


def parse_mobidata(
    items: list[dict[str, Any]], tariffs: dict[str, tuple[float | None, bool]]
) -> list[dict[str, Any]]:
    result = []
    for item in items:
        where = item.get("coordinates") or {}
        lat = _float(where.get("lat", where.get("latitude")))
        lon = _float(where.get("lon", where.get("longitude")))
        if lat is None or lon is None:
            continue
        connectors: list[tuple[str, float, bool]] = []
        statuses: list[str] = []
        prices: list[tuple[float, bool]] = []
        for pool in item.get("charging_pool") or []:
            for evse in pool.get("evses") or []:
                status = str(evse.get("status") or "").upper()
                if status == "REMOVED" or str(evse.get("presence")).upper() == "REMOVED":
                    continue
                statuses.append(status)
                for c in evse.get("connectors") or []:
                    connectors.append(
                        (
                            _plug_name(str(c.get("standard") or "")),
                            round((_float(c.get("max_electric_power")) or 0) / 1000),
                            str(c.get("power_type")) == "DC",
                        )
                    )
                    for key in c.get("tariff_ids") or []:
                        price, extra = tariffs.get(str(key), (None, False))
                        if price is not None:
                            prices.append((price, extra))
        if not statuses:
            continue
        live = [s for s in statuses if s not in ("STATIC", "UNKNOWN", "")]
        best = min(prices, default=None)
        operator = (item.get("operator") or {}).get("name")
        result.append(
            _charger(
                connectors,
                id=f"mb{item.get('id')}",
                name=str(item.get("name") or operator or item.get("address") or "?")[:80],
                operator=operator,
                address=_text(item.get("address"), item.get("city")),
                lat=lat,
                lon=lon,
                total=len(statuses),
                free=live.count("AVAILABLE") if live else None,
                price=best[0] if best else None,
                extra_fees=best[1] if best else False,
                price_text=None,
                source=str(item.get("source") or "mobidata"),
            )
        )
    return result


def drop_register_doubles(chargers: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """The register (no status, no price) is left out where an operator's own feed has the place."""
    own = [c for c in chargers if not c["source"].startswith("bnetza")]
    return own + [
        c
        for c in chargers
        if c["source"].startswith("bnetza")
        and not any(_km((c["lat"], c["lon"]), o["lat"], o["lon"]) <= 0.03 for o in own)
    ]


async def _mobidata(
    hass: HomeAssistant, lat: float, lon: float, radius: int, force: bool = False
) -> list[Any]:
    items: list[dict[str, Any]] = []
    offset = 0
    for _page in range(3):
        data = await _get_json(
            hass,
            f"{MOBIDATA}/locations",
            {
                "lat": lat,
                "lon": lon,
                "radius": radius * 1000 + 1000,
                "limit": 1000,
                "offset": offset,
            },
        )
        items += data.get("items") or []
        offset = data.get("next_offset") or 0
        if not offset:
            break
    try:
        tariffs = await _tariffs(hass, force)
    except SourceError as err:
        _LOGGER.warning("Charging prices not available: %s", err)
        tariffs = {}
    return drop_register_doubles(parse_mobidata(items, tariffs))


# ------------------------------------------------------------- Open Charge Map
def parse_ocm(items: list[dict[str, Any]]) -> list[dict[str, Any]]:
    result = []
    for item in items:
        info = item.get("AddressInfo") or {}
        lat, lon = _float(info.get("Latitude")), _float(info.get("Longitude"))
        if lat is None or lon is None:
            continue
        status = item.get("StatusType") or {}
        if status.get("IsOperational") is False:
            continue
        connectors: list[tuple[str, float, bool]] = []
        for c in item.get("Connections") or []:
            one = (
                str((c.get("ConnectionType") or {}).get("Title") or "?")[:20],
                round(_float(c.get("PowerKW")) or 0),
                c.get("CurrentTypeID") == 30,
            )
            connectors += [one] * max(1, min(40, int(_float(c.get("Quantity")) or 1)))
        operator = (item.get("OperatorInfo") or {}).get("Title")
        result.append(
            _charger(
                connectors,
                id=f"ocm{item.get('ID')}",
                name=str(info.get("Title") or operator or "?")[:80],
                operator=operator,
                address=_text(info.get("AddressLine1"), info.get("Town")),
                lat=lat,
                lon=lon,
                total=len(connectors),
                free=None,
                price=None,
                extra_fees=False,
                price_text=str(item.get("UsageCost") or "")[:80] or None,  # free text
                source="openchargemap",
            )
        )
    return result


async def _ocm(hass: HomeAssistant, key: str, lat: float, lon: float, radius: int) -> list[Any]:
    data = await _get_json(
        hass,
        OCM,
        {
            "latitude": lat,
            "longitude": lon,
            "distance": radius + 1,
            "distanceunit": "KM",
            "maxresults": MAX_CHARGERS,
            "key": key,
        },
    )
    if not isinstance(data, list):
        raise SourceError("unexpected answer")
    return parse_ocm(data)


def _in_germany(lat: float, lon: float) -> bool:
    south, north, west, east = GERMANY
    return south <= lat <= north and west <= lon <= east


async def chargers_around(
    tracker: CarCostTracker, lat: float, lon: float, radius: int, force: bool = False
) -> tuple[list[dict[str, Any]], list[str], list[str], str | None]:
    """(chargers, sources used, problems, when they were fetched)."""
    hass = tracker.hass
    key = str(tracker.opt(CONF_OCM_KEY) or "").strip()
    sources: list[str] = []
    errors: list[str] = []
    found: list[dict[str, Any]] = []
    updated: str | None = None
    if _in_germany(lat, lon):
        try:
            found, updated = await _cached(
                hass,
                ("mobidata", lat, lon, radius),
                CHARGER_TTL,
                lambda: _mobidata(hass, lat, lon, radius, force),
                force,
            )
            sources.append("mobidata")
        except SourceError as err:
            _LOGGER.warning("MobiData BW not available: %s", err)
            errors.append("chargers_failed")
    if not found and key:
        try:
            found, updated = await _cached(
                hass,
                ("ocm", lat, lon, radius),
                CHARGER_TTL,
                lambda: _ocm(hass, key, lat, lon, radius),
                force,
            )
            sources.append("openchargemap")
        except SourceError as err:
            _LOGGER.warning("Open Charge Map not available: %s", err)
            errors.append("chargers_failed")
    if not found and not key and not _in_germany(lat, lon):
        errors.append("chargers_need_key")
    return found, sources, errors, updated


# ----------------------------------------------------------------- Tankerkönig
def _price_of(value: Any) -> float | None:
    number = _float(value)
    return round(number, 3) if number and number > 0 else None


def parse_tankerkoenig(data: dict[str, Any]) -> list[dict[str, Any]]:
    result = []
    for item in data.get("stations") or []:
        lat, lon = _float(item.get("lat")), _float(item.get("lng"))
        if lat is None or lon is None:
            continue
        street = " ".join(str(item.get(k) or "") for k in ("street", "houseNumber")).strip()
        result.append(
            {
                "id": f"tk{item.get('id')}",
                "name": str(item.get("brand") or item.get("name") or "?")[:80],
                "address": _text(street, item.get("place")),
                "lat": lat,
                "lon": lon,
                "open": item.get("isOpen"),
                "prices": {f: _price_of(item.get(f)) for f in ("e10", "e5", "diesel")},
                "source": "tankerkoenig",
            }
        )
    return result


def ha_stations(hass: HomeAssistant) -> list[dict[str, Any]]:
    """The petrol stations followed by Home Assistant's Tankerkönig integration."""
    stations: dict[str, dict[str, Any]] = {}
    registry = er.async_get(hass)
    for entry in registry.entities.values():
        if entry.platform != "tankerkoenig" or entry.domain != "sensor" or entry.disabled:
            continue
        state = hass.states.get(entry.entity_id)
        if state is None:
            continue
        attrs = state.attributes
        fuel = str(attrs.get("fuel_type") or "").lower()
        if fuel not in ("e10", "e5", "diesel"):
            continue
        key = entry.device_id or str(attrs.get("station_name"))
        street = " ".join(str(attrs.get(k) or "") for k in ("street", "house_number")).strip()
        station = stations.setdefault(
            key,
            {
                "id": f"ha{key}",
                "name": str(attrs.get("brand") or attrs.get("station_name") or "?")[:80],
                "address": _text(street, attrs.get("city")),
                "lat": _float(attrs.get("latitude")),
                "lon": _float(attrs.get("longitude")),
                "open": None,
                "prices": {"e10": None, "e5": None, "diesel": None},
                "source": "home_assistant",
                "updated": None,
            },
        )
        station["prices"][fuel] = _price_of(state.state)
        seen = getattr(state, "last_reported", state.last_updated).isoformat(timespec="seconds")
        station["updated"] = max(station["updated"] or seen, seen)
    return list(stations.values())


async def _tankerkoenig(
    hass: HomeAssistant, key: str, lat: float, lon: float, radius: int
) -> list[Any]:
    data = await _get_json(
        hass,
        TANKERKOENIG,
        {
            "lat": lat,
            "lng": lon,
            "rad": min(25, radius + 1),
            "sort": "dist",
            "type": "all",
            "apikey": key,
        },
    )
    if not isinstance(data, dict) or not data.get("ok"):
        raise SourceError("refused")
    return parse_tankerkoenig(data)


async def fuel_around(
    tracker: CarCostTracker, lat: float, lon: float, radius: int, force: bool = False
) -> tuple[list[dict[str, Any]], list[str], list[str], str | None]:
    hass = tracker.hass
    key = str(tracker.opt(CONF_TANKERKOENIG_KEY) or "").strip()
    sources: list[str] = []
    errors: list[str] = []
    found: list[dict[str, Any]] = []
    updated: str | None = None
    if key:
        try:
            value, updated = await _cached(
                hass,
                ("fuel", lat, lon, radius),
                FUEL_TTL,
                lambda: _tankerkoenig(hass, key, lat, lon, radius),
                force,
            )
            found = list(value)
            sources.append("tankerkoenig")
        except SourceError as err:
            _LOGGER.warning("Tankerkönig not available: %s", err)
            errors.append("fuel_failed")
    own = ha_stations(hass)
    if own:
        sources.append("home_assistant")
        found += [
            s
            for s in own
            if s["lat"] is None
            or s["lon"] is None
            or not any(_km((s["lat"], s["lon"]), f["lat"], f["lon"]) <= 0.1 for f in found)
        ]
        # without the API the age is the one of Home Assistant's own sensors
        updated = updated or min((s["updated"] for s in own if s["updated"]), default=None)
    if not key and not own:
        errors.append("no_fuel_source")
    return found, sources, errors, updated


# -------------------------------------------------------------- prices paid
MINE_MAX = 40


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


def place_by_name(mine: list[dict[str, Any]], chargers: list[dict[str, Any]]) -> None:
    """Put a paid price without a position on the charger its station name speaks of.

    Two words must agree, and one of them must be more than the town: "Muster … Tauberbischofsheim"
    finds Muster's charger there, "Aldi Tauberbischofsheim" does not find Lidl's.
    """
    for paid in mine:
        if paid["lat"] is not None:
            continue
        wanted = _tokens(paid["name"])
        best: tuple[int, dict[str, Any]] | None = None
        for charger in chargers:
            who = _tokens(f"{charger['name']} {charger.get('operator') or ''}")
            town = _tokens(str(charger.get("address") or ""))
            hit = wanted & (who | town)
            if len(hit) >= 2 and wanted & (who - town) and (best is None or len(hit) > best[0]):
                best = (len(hit), charger)
        if best:
            paid.update(lat=best[1]["lat"], lon=best[1]["lon"], matched=True)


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
    where = vehicle.position(hass, vehicle.roles_of(tracker))
    car = {"lat": where["lat"], "lon": where["lon"]} if where and "lat" in where else None
    kind = "car" if center_on == "car" and car else "home"
    spot = car if kind == "car" and car else home
    center = (spot["lat"], spot["lon"])
    lat, lon = round(center[0], 2), round(center[1], 2)  # about a kilometre: all that is sent

    (chargers, c_sources, c_errors, c_at), (fuel, f_sources, f_errors, f_at) = await asyncio.gather(
        chargers_around(tracker, lat, lon, radius, force),
        fuel_around(tracker, lat, lon, radius, force),
    )
    paid_prices = my_prices(tracker)
    place_by_name([p for p in paid_prices if p["kind"] == KIND_CHARGE], chargers)
    place_by_name([p for p in paid_prices if p["kind"] == KIND_REFUEL], fuel)
    mine = _near(paid_prices, center, 100000, True)  # all of them, wherever they are
    shown = _near(chargers, center, radius, False)[:MAX_CHARGERS]
    for charger in shown:
        paid = next(
            (
                p
                for p in mine
                if p["kind"] == KIND_CHARGE
                and p["km"] is not None
                and _km((charger["lat"], charger["lon"]), p["lat"], p["lon"]) <= 0.06
            ),
            None,
        )
        charger["mine"] = {"price": paid["price"], "date": paid["date"]} if paid else None
    return {
        "center": {**spot, "kind": kind},
        "car": car,
        "home": home,
        "radius": radius,
        "chargers": shown,
        "fuel": _near(fuel, center, radius, True),
        "mine": mine,
        "sources": c_sources + f_sources,
        "errors": c_errors + f_errors,
        "updated": {"chargers": c_at, "fuel": f_at},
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
