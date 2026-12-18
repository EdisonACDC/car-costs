"""OpenStreetMap: where the charging and petrol stations are, everywhere, with no key and no
account.

First from GitHub: once a week the repository EdisonACDC/car-costs-data takes the stations of
Europe from Geofabrik's extracts (with the Open Charge Map points under CC BY 4.0) and publishes
squares of 2° in its release "data"; the integration downloads only the squares around the map,
keeps them a week and checks in the background whether a newer one is there. Overpass itself is
only the last resort, when GitHub has nothing.

The base layer of the map: positions, plugs and opening hours, never prices. Overpass is a free
public service, so it is asked politely: one query for the whole circle (both kinds at once),
never more than about 30 an hour, and what it said is kept for a week in squares of 0.1° in Home
Assistant's storage, for every phone. When an instance is busy (429, 50x, or a page instead of
the data) the other one is tried once; then what is kept stands in, however old.
"""

from __future__ import annotations

import asyncio
import gzip
import hashlib
import json
import logging
import math
import re
import time
from collections import deque
from typing import Any

import aiohttp
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from ..const import DOMAIN
from .base import USER_AGENT, Answer, Provider, SourceError, charger, km, number, text
from .countries import country_of
from .ocm import parse_ocm

_LOGGER = logging.getLogger(__name__)

INSTANCES = (
    "https://overpass-api.de/api/interpreter",
    "https://overpass.private.coffee/api/interpreter",
)
QUERY_TIMEOUT = 8  # seconds, for the server and for the wait here (0.5.1b5: was 25)
OVERPASS_BUDGET = 8.0  # seconds for all the tries together: then the squares kept, or nothing
CELL = 0.1  # degrees: the squares answers are kept in
KEEP = 7 * 24 * 3600
MAX_RADIUS = 25  # km: one query covers at most this circle
PER_HOUR = 30
AFTER_FAILURE = 60  # seconds before Overpass is asked again after it failed
BUSY_WAIT = 1.0  # seconds: the wait before the next try grows by this much each time
TRIES = 3  # the instances in turn: the last good one, the other one, the first again
KEEP_PARTIAL = 3600  # seconds a cut-short answer is kept
MAX_CELLS = 2000
SAVE_DELAY = 10
STORE_VERSION = 1
STORE_KEY = f"{DOMAIN}.osm"
CREDIT = "© OpenStreetMap contributors, ODbL"
SOURCE = "openstreetmap"
_STATE = f"{DOMAIN}_osm"

# 0.5.2b1: in a repository of their own, so that HACS never sees a release of data as a version
# of the integration: the assets of the release "data" of EdisonACDC/car-costs-data
DATA_URL = "https://github.com/EdisonACDC/car-costs-data/releases/download/data/"
TILE = 2  # degrees: one file
TILE_KEEP = 7 * 24 * 3600  # a square is checked against the index after a week
INDEX_EVERY = 6 * 3600  # the index is read again at most this often
INDEX_AFTER_FAILURE = 15 * 60  # seconds before GitHub is asked again after it failed
DOWNLOAD_TIMEOUT = 60  # a square, in the background of the map
INDEX_TIMEOUT = 8  # the index: GitHub that does not answer is not waited for long
MAX_TILES = 8
TILES_STORE_KEY = f"{DOMAIN}.osm_tiles2"
FORMAT = 2
OCM_DATA = "openchargemap_data"
OCM_CREDIT = "© Open Charge Map contributors, CC BY 4.0"

# the sockets of OpenStreetMap, as the rest of the app names them: (name, DC)
SOCKETS = {
    "type2": ("Type 2", False),
    "type2_cable": ("Type 2", False),
    "type2_combo": ("CCS", True),
    "tesla_supercharger_ccs": ("CCS", True),
    "chademo": ("CHAdeMO", True),
    "type1": ("Type 1", False),
    "type1_combo": ("CCS 1", True),
    "tesla_supercharger": ("Tesla", True),
    "tesla_destination": ("Tesla", False),
    "schuko": ("Schuko", False),
    "cee_blue": ("CEE", False),
    "cee_red_16a": ("CEE", False),
    "cee_red_32a": ("CEE", False),
    "type3c": ("Type 3", False),
}
# fuel:* -> the grades of the filters (premium products are left out, as for the prices)
GRADES = {
    "fuel:e10": "e10",
    "fuel:octane_95": "e5",
    "fuel:octane_98": "p98",
    "fuel:diesel": "diesel",
    "fuel:lpg": "lpg",
    "fuel:cng": "cng",
}
CLOSED = frozenset({"private", "no", "employees", "delivery", "agricultural", "forestry"})
OPEN_ACCESS = frozenset({"", "yes", "public", "permissive", "destination"})
LIMITED = "customers"
CAR_PLUGS = frozenset({"Type 2", "CCS", "CHAdeMO", "Type 1", "CCS 1", "Tesla"})


# ----------------------------------------------------------------- reading the answer
def _kw(value: Any) -> float:
    """ "22 kW", "22", "50kW;150 kW", "11000 W" -> the largest, in kW; 0: not said."""
    best = 0.0
    for amount, unit in re.findall(r"(\d+(?:[.,]\d+)?)\s*(kw|w|mw)?", str(value or "").lower()):
        found = float(amount.replace(",", "."))
        if unit == "w" or (not unit and found > 1000):
            found /= 1000
        elif unit == "mw":
            found *= 1000
        best = max(best, found)
    return round(best, 1) if best < 1000 else 0.0


def _count(value: Any) -> int:
    """socket:type2=2 -> 2; "yes" -> 1; "no" or nonsense -> 0."""
    said = str(value or "").strip().lower()
    if said == "yes":
        return 1
    found = number(said.split(";")[0])
    return max(0, min(40, int(found))) if found else 0


def _where(element: dict[str, Any]) -> tuple[float | None, float | None]:
    centre = element.get("center") or {}
    return number(element.get("lat", centre.get("lat"))), number(
        element.get("lon", centre.get("lon"))
    )


def _address(tags: dict[str, str]) -> str:
    street = " ".join(p for p in (tags.get("addr:street"), tags.get("addr:housenumber")) if p)
    return text(street, tags.get("addr:city") or tags.get("addr:place"))


def _for_cars(tags: dict[str, str], connectors: list[tuple[str, float, bool]]) -> bool:
    """Not a station for e-bikes or lorries only."""
    if tags.get("motorcar") == "no":
        return False
    if any(t in CAR_PLUGS for t, _kw, _dc in connectors):
        return True
    if tags.get("motorcar") == "yes":
        return True
    bike = tags.get("bicycle") == "yes" or re.search(
        r"e-?bike|bici|fahrrad|vélo|velo", str(tags.get("name") or ""), re.I
    )
    return not bike and tags.get("hgv") != "designated"


def parse_charger(element: dict[str, Any]) -> dict[str, Any] | None:
    tags = element.get("tags") or {}
    lat, lon = _where(element)
    access = str(tags.get("access") or "").strip().lower()
    if lat is None or lon is None or access in CLOSED:
        return None
    connectors: list[tuple[str, float, bool]] = []
    for key, (name, dc) in SOCKETS.items():
        count = _count(tags.get(f"socket:{key}"))
        connectors += [(name, _kw(tags.get(f"socket:{key}:output")), dc)] * count
    if not _for_cars(tags, connectors):
        return None
    operator = tags.get("operator") or tags.get("network") or tags.get("brand")
    capacity = _count(tags.get("capacity"))
    fee = str(tags.get("fee") or "").strip().lower()
    return charger(
        connectors,
        id=f"osm{element.get('type', 'n')[:1]}{element.get('id')}",
        name=str(tags.get("name") or tags.get("brand") or tags.get("network") or operator or "")[
            :80
        ]
        or None,
        operator=operator,
        network=tags.get("network"),
        brand=tags.get("brand"),
        address=_address(tags),
        lat=lat,
        lon=lon,
        total=capacity or len(connectors) or None,
        free=None,
        price=None,
        extra_fees=False,
        # what the mapper wrote about the price, as it was written
        price_text=str(tags.get("charge") or "")[:80] or None,
        fee=False if fee == "no" else True if fee == "yes" else None,
        customers=access == LIMITED,
        hours=str(tags.get("opening_hours") or "")[:80] or None,
        source=SOURCE,
        country=country_of(lat, lon),
        credit=CREDIT,
    )


def parse_fuel(element: dict[str, Any]) -> dict[str, Any] | None:
    tags = element.get("tags") or {}
    lat, lon = _where(element)
    access = str(tags.get("access") or "").strip().lower()
    if lat is None or lon is None or access in CLOSED:
        return None
    grades = [g for key, g in GRADES.items() if tags.get(key) == "yes"]
    return {
        "id": f"osm{element.get('type', 'n')[:1]}{element.get('id')}",
        "name": str(tags.get("brand") or tags.get("name") or tags.get("operator") or "?")[:80],
        "address": _address(tags),
        "lat": lat,
        "lon": lon,
        "open": None,
        "prices": {},
        "grades": grades,
        "hours": str(tags.get("opening_hours") or "")[:80] or None,
        "source": SOURCE,
        "country": country_of(lat, lon),
        "credit": CREDIT,
    }


def parse(elements: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """(charging stations, petrol stations) of an Overpass answer."""
    chargers: list[dict[str, Any]] = []
    fuel: list[dict[str, Any]] = []
    for element in elements:
        amenity = (element.get("tags") or {}).get("amenity")
        if amenity == "charging_station" and (found := parse_charger(element)):
            chargers.append(found)
        elif amenity == "fuel" and (found := parse_fuel(element)):
            fuel.append(found)
    return chargers, fuel


# ------------------------------------------------------------------------ the squares
def _cell(lat: float, lon: float) -> tuple[int, int]:
    return math.floor(lat / CELL + 1e-9), math.floor(lon / CELL + 1e-9)


def _key(cell: tuple[int, int]) -> str:
    return f"{cell[0]},{cell[1]}"


def cells_around(lat: float, lon: float, radius: float) -> list[tuple[int, int]]:
    """The squares the circle touches."""
    radius = min(radius, MAX_RADIUS)
    dlat = radius / 110.57
    dlon = radius / (111.32 * max(0.1, math.cos(math.radians(lat))))
    south, west = _cell(lat - dlat, lon - dlon)
    north, east = _cell(lat + dlat, lon + dlon)
    return [(r, c) for r in range(south, north + 1) for c in range(west, east + 1)]


def query(cells: list[tuple[int, int]]) -> tuple[str, list[tuple[int, int]]]:
    """One Overpass query for the box around those squares; the squares it covers."""
    rows = [r for r, _c in cells]
    columns = [c for _r, c in cells]
    box = (
        f"{min(rows) * CELL:.1f},{min(columns) * CELL:.1f},"
        f"{(max(rows) + 1) * CELL:.1f},{(max(columns) + 1) * CELL:.1f}"
    )
    covered = [
        (r, c)
        for r in range(min(rows), max(rows) + 1)
        for c in range(min(columns), max(columns) + 1)
    ]
    found = (
        f"[out:json][timeout:{QUERY_TIMEOUT}];"
        f'(nwr["amenity"="charging_station"]({box});nwr["amenity"="fuel"]({box}););'
        "out center tags;"
    )
    return found, covered


class Busy(SourceError):
    """This instance is overloaded or answered with something that is not the data."""


# ------------------------------------------------- the squares of 2° published on GitHub
def tile_name(lat: float, lon: float) -> str:
    """As car-costs-data's tools/osm_export.py: "n44_e008" covers 44–46° N, 8–10° E."""
    south = math.floor(lat / TILE + 1e-9) * TILE
    west = math.floor(lon / TILE + 1e-9) * TILE
    return (
        f"{'n' if south >= 0 else 's'}{abs(south):02d}_{'e' if west >= 0 else 'w'}{abs(west):03d}"
    )


def tiles_around(lat: float, lon: float, radius: float) -> list[str]:
    """The squares of 2° the circle touches."""
    radius = min(radius, MAX_RADIUS)
    dlat = radius / 110.57
    dlon = radius / (111.32 * max(0.1, math.cos(math.radians(lat))))
    found = [tile_name(a, b) for a in (lat - dlat, lat + dlat) for b in (lon - dlon, lon + dlon)]
    return list(dict.fromkeys(found))


def elements_of(data: Any) -> list[dict[str, Any]]:
    """The GeoJSON of a square as the elements of an Overpass answer, for parse()."""
    if not isinstance(data, dict) or not isinstance(data.get("features"), list):
        raise SourceError("not a square of OpenStreetMap data")
    elements = []
    for feature in data["features"]:
        try:
            kind, number_ = str(feature["id"]).split("/")
            lon, lat = feature["geometry"]["coordinates"][:2]
        except (KeyError, TypeError, ValueError):
            continue
        tags = feature.get("properties") or {}
        elements.append({"type": kind, "id": number_, "lat": lat, "lon": lon, "tags": tags})
    return elements


def _read_square(name: str, raw: bytes, sha256: str) -> dict[str, Any]:
    """A downloaded square checked against the index and parsed (blocking: run in an executor)."""
    if hashlib.sha256(raw).hexdigest() != sha256:
        raise SourceError(f"{name}: not the file of the index")
    try:
        data = json.loads(gzip.decompress(raw))
    except (OSError, ValueError, EOFError):
        raise SourceError(f"{name}: not readable") from None
    chargers, fuel = parse(elements_of(data))
    points = data.get("ocm") if isinstance(data, dict) else None
    found = parse_ocm(points) if isinstance(points, list) else []
    return {"chargers": chargers, "fuel": fuel, "ocm": found}


class _Tiles:
    """The squares downloaded from GitHub, kept in Home Assistant's storage for every phone."""

    def __init__(self, hass: HomeAssistant) -> None:
        self.hass = hass
        self.store: Store[dict[str, Any]] = Store(hass, STORE_VERSION, TILES_STORE_KEY)
        self.tiles: dict[str, dict[str, Any]] = {}
        self.index: dict[str, Any] | None = None
        self.index_at = 0.0
        self.failed_at = 0.0
        self.loaded = False
        self.refreshing: asyncio.Task[None] | None = None

    async def load(self) -> None:
        if self.loaded:
            return
        saved = await self.store.async_load() or {}
        self.tiles = dict(saved.get("tiles") or {})
        self.loaded = True

    def save(self) -> None:
        if len(self.tiles) > MAX_TILES:
            oldest = sorted(self.tiles, key=lambda k: self.tiles[k].get("used", 0))
            for key in oldest[: len(self.tiles) - MAX_TILES]:
                del self.tiles[key]
        self.store.async_delay_save(lambda: {"tiles": self.tiles}, SAVE_DELAY)

    async def _get(self, path: str, patience: float = DOWNLOAD_TIMEOUT) -> bytes:
        session = async_get_clientsession(self.hass)
        try:
            async with session.get(
                DATA_URL + path,
                headers={"User-Agent": USER_AGENT},
                timeout=aiohttp.ClientTimeout(total=patience),
            ) as response:
                if response.status != 200:
                    raise SourceError(f"HTTP {response.status}")
                return await response.read()
        except SourceError:
            raise
        except Exception as err:  # noqa: BLE001 - whatever it is, GitHub did not give it
            raise SourceError(type(err).__name__ or "no answer") from None

    async def read_index(self, now: float) -> dict[str, Any] | None:
        """The index, read again after INDEX_EVERY; None when GitHub does not give it."""
        if self.index is not None and now - self.index_at < INDEX_EVERY:
            return self.index
        if now - self.failed_at < INDEX_AFTER_FAILURE:
            return self.index
        try:
            data = json.loads(await self._get("index.json", INDEX_TIMEOUT))
            if not isinstance(data, dict) or not isinstance(data.get("tiles"), dict):
                raise SourceError("not the index")
            if data.get("format") != FORMAT:
                raise SourceError(f"format {data.get('format')}")
        except (SourceError, ValueError) as err:
            self.failed_at = now
            _LOGGER.info("OpenStreetMap data from GitHub not available: %s", err)
            return self.index
        self.index, self.index_at, self.failed_at = data, now, 0.0
        return data

    async def _download(self, name: str, line: dict[str, Any], now: float) -> dict[str, Any]:
        entry: dict[str, Any] = {"at": now, "used": now, "sha256": line.get("sha256")}
        entry["updated"] = line.get("updated")
        if not line.get("sha256"):  # nothing there
            return entry | {"chargers": [], "fuel": [], "ocm": []}
        raw = await self._get(f"{name}.geojson.gz")
        # hashing, unpacking and parsing a whole square: one job, off the event loop
        found = await self.hass.async_add_executor_job(_read_square, name, raw, line["sha256"])
        return entry | found

    async def need(self, names: list[str]) -> dict[str, dict[str, Any]] | None:
        """The squares, downloaded when missing; None when one of them can not be had (GitHub
        down): then Overpass is asked. A square the index does not list has nothing (the sea);
        one of a country that failed keeps its file of last time."""
        await self.load()
        now = time.time()
        missing = [n for n in names if n not in self.tiles]
        if missing:
            index = await self.read_index(now)
            if index is None:
                return None
            try:
                for name in missing:
                    line = index["tiles"].get(name, {})  # 0.5.1b6: not there: nothing there
                    if not isinstance(line, dict):
                        return None
                    self.tiles[name] = await self._download(name, line, now)
            except SourceError as err:
                _LOGGER.info("OpenStreetMap square from GitHub not available: %s", err)
                self.failed_at = now
                return None
            finally:
                self.save()
        for name in names:
            self.tiles[name]["used"] = now
        old = any(now - self.tiles[n]["at"] >= TILE_KEEP for n in names)
        if (old or now - self.index_at >= INDEX_EVERY) and self.refreshing is None:
            self.refreshing = self.hass.async_create_background_task(
                self._refresh(list(names)), f"{DOMAIN} OpenStreetMap squares", eager_start=False
            )
        return {n: self.tiles[n] for n in names}

    async def _refresh(self, names: list[str]) -> None:
        """In the background: a newer square, if the index has one."""
        try:
            now = time.time()
            index = await self.read_index(now)
            if index is None or self.index_at != now:
                return  # not read again now: nothing new to compare
            for name in names:
                line = index["tiles"].get(name)
                held = self.tiles.get(name)
                if held is None or not isinstance(line, dict):
                    continue
                if line.get("sha256") != held.get("sha256"):
                    try:
                        self.tiles[name] = await self._download(name, line, now)
                    except SourceError as err:
                        _LOGGER.info("OpenStreetMap square %s not updated: %s", name, err)
                else:
                    held["at"] = now  # the same: good for another week
            self.save()
        finally:
            self.refreshing = None


class _Osm:
    """What Overpass said, by square, kept in Home Assistant's storage."""

    def __init__(self, hass: HomeAssistant) -> None:
        self.hass = hass
        self.store: Store[dict[str, Any]] = Store(hass, STORE_VERSION, STORE_KEY)
        self.cells: dict[str, dict[str, Any]] = {}
        self.loaded = False
        self.lock = asyncio.Lock()
        self.asked: deque[float] = deque()  # when Overpass was asked, the last hour
        self.failed_at = 0.0
        self.preferred = 0  # the instance that answered last
        self.tiles = _Tiles(hass)

    async def load(self) -> None:
        if self.loaded:
            return
        saved = await self.store.async_load() or {}
        self.cells = dict(saved.get("cells") or {})
        self.loaded = True

    def save(self) -> None:
        if len(self.cells) > MAX_CELLS:
            oldest = sorted(self.cells, key=lambda k: self.cells[k]["at"])
            for key in oldest[: len(self.cells) - MAX_CELLS]:
                del self.cells[key]
        self.store.async_delay_save(lambda: {"cells": self.cells}, SAVE_DELAY)

    def may_ask(self, now: float) -> bool:
        while self.asked and now - self.asked[0] >= 3600:
            self.asked.popleft()
        return len(self.asked) < PER_HOUR and now - self.failed_at >= AFTER_FAILURE

    async def _post(
        self, url: str, body: str, patience: float = QUERY_TIMEOUT
    ) -> tuple[list[dict[str, Any]], bool]:
        """(what one instance answered, cut short). Any failure is a Busy with the reason."""
        self.asked.append(time.time())
        session = async_get_clientsession(self.hass)
        try:
            async with session.post(
                url,
                data={"data": body},
                headers={"User-Agent": USER_AGENT, "Accept": "application/json"},
                timeout=aiohttp.ClientTimeout(total=patience),
            ) as response:
                if response.status != 200:
                    raise Busy(f"HTTP {response.status}")
                try:
                    data = await response.json(content_type=None)
                except ValueError:
                    raise Busy("HTTP 200, not JSON") from None  # an error page
        except (aiohttp.ClientError, TimeoutError) as err:
            raise Busy("timeout" if isinstance(err, TimeoutError) else type(err).__name__) from None
        if not isinstance(data, dict) or not isinstance(data.get("elements"), list):
            raise Busy("HTTP 200, no elements")
        remark = str(data.get("remark") or "")
        elements: list[dict[str, Any]] = data["elements"]
        return elements, "error" in remark.lower()  # cut short: what came is not all there is

    async def fetch(self, body: str) -> tuple[list[dict[str, Any]], bool]:
        """(the answer, cut short): the instances in turn, the last good one first, with a
        short wait between tries. Raises SourceError with what each one said."""
        order = [(self.preferred + i) % len(INSTANCES) for i in range(TRIES)]
        until = time.monotonic() + OVERPASS_BUDGET  # 0.5.1b5: all the tries, not each one
        said: list[str] = []
        partial: tuple[list[dict[str, Any]], int] | None = None
        for attempt, index in enumerate(order):
            if attempt:
                if not self.may_ask(time.time()):
                    said.append("30 questions an hour reached")
                    break
                await asyncio.sleep(BUSY_WAIT * attempt)
            left = until - time.monotonic()
            if left <= 0.5:
                said.append(f"no answer within {OVERPASS_BUDGET:g} s")
                break
            url = INSTANCES[index]
            try:
                elements, cut = await self._post(url, body, min(QUERY_TIMEOUT, left))
            except Busy as err:
                said.append(f"{_host(url)}: {err}")
                continue
            except Exception as err:  # noqa: BLE001 - whatever happens, the next one is tried
                said.append(f"{_host(url)}: {type(err).__name__}")
                continue
            if cut:
                said.append(f"{_host(url)}: incomplete answer, {len(elements)} kept")
                if partial is None or len(elements) > len(partial[0]):
                    partial = (elements, index)
                continue
            self.preferred = index
            if said:
                _LOGGER.info("Overpass: %s answered (%s)", _host(url), "; ".join(said))
            else:
                _LOGGER.debug("Overpass: %s answered", _host(url))
            return elements, False
        if partial is not None:
            self.preferred = partial[1]
            _LOGGER.warning("Overpass: only part of the answer kept (%s)", "; ".join(said))
            return partial[0], True
        _LOGGER.warning("Overpass not available (%s)", "; ".join(said))
        raise SourceError("Overpass not available: " + "; ".join(said))

    async def ocm_around(
        self, lat: float, lon: float, radius: int
    ) -> tuple[list[dict[str, Any]], float] | None:
        """The Open Charge Map points of the squares around, and when they were downloaded."""
        async with self.lock:
            tiles = await self.tiles.need(tiles_around(lat, lon, radius))
        if tiles is None:
            return None
        squares = list(tiles.values())
        points = [dict(i) for t in squares for i in t.get("ocm") or []]
        return points, min(t["at"] for t in squares)

    def _expired(self, key: str, now: float) -> bool:
        square = self.cells.get(key)
        if square is None:
            return True
        return bool(now - square["at"] >= (KEEP_PARTIAL if square.get("partial") else KEEP))

    async def around(
        self, lat: float, lon: float, radius: int
    ) -> tuple[list[dict[str, Any]], list[dict[str, Any]], float | None, bool]:
        """(chargers, petrol stations, when the oldest square was asked, old because asking
        failed)."""
        async with self.lock:
            tiles = await self.tiles.need(tiles_around(lat, lon, radius))
            if tiles is not None:  # 0.5.1b3: from GitHub, Overpass not asked
                squares = list(tiles.values())
                return (
                    [i for t in squares for i in t["chargers"]],
                    [i for t in squares for i in t["fuel"]],
                    min(t["at"] for t in squares),
                    False,
                )
            await self.load()
            wanted = cells_around(lat, lon, radius)
            now = time.time()
            missing = [c for c in wanted if self._expired(_key(c), now)]
            stale = False
            if missing:
                if self.may_ask(now):
                    body, covered = query(missing)
                    try:
                        elements, cut = await self.fetch(body)
                    except SourceError:
                        self.failed_at = time.time()
                        stale = True
                    else:
                        self.failed_at = 0.0
                        self._keep(elements, covered, cut)
                else:
                    stale = True
                if stale and not any(_key(c) in self.cells for c in wanted):
                    wait = max(0, int(AFTER_FAILURE - (time.time() - self.failed_at)))
                    why = f"asked again in {wait} s" if self.failed_at else "30 questions an hour"
                    raise SourceError(f"Overpass not available, nothing kept ({why})")
            kept = [self.cells[_key(c)] for c in wanted if _key(c) in self.cells]
            chargers = [i for square in kept for i in square["chargers"]]
            fuel = [i for square in kept for i in square["fuel"]]
            at = min((square["at"] for square in kept), default=None)
            return chargers, fuel, at, stale

    def _keep(
        self, elements: list[dict[str, Any]], covered: list[tuple[int, int]], cut: bool = False
    ) -> None:
        """Keep the answer by square; a cut-short one only for KEEP_PARTIAL, and never in
        place of a whole one still valid."""
        chargers, fuel = parse(elements)
        now = time.time()
        fresh: dict[str, dict[str, Any]] = {
            _key(c): {"at": now, "chargers": [], "fuel": []} for c in covered
        }
        if cut:
            for key in list(fresh):
                if not self._expired(key, now):
                    del fresh[key]
                else:
                    fresh[key]["partial"] = True
        for kind, items in (("chargers", chargers), ("fuel", fuel)):
            for item in items:
                square = fresh.get(_key(_cell(item["lat"], item["lon"])))
                if square is not None:
                    square[kind].append(item)
        self.cells.update(fresh)
        self.save()


def _host(url: str) -> str:
    return url.split("/")[2] if "//" in url else url


def state(hass: HomeAssistant) -> _Osm:
    found = hass.data.get(_STATE)
    if found is None:
        found = hass.data[_STATE] = _Osm(hass)
    return found


def _iso(at: float | None) -> str | None:
    if at is None:
        return None
    return dt_util.utc_from_timestamp(at).isoformat(timespec="seconds")


async def ocm_data(tracker: Any, lat: float, lon: float, radius: int, force: bool) -> Answer:
    """0.5.1b6: the Open Charge Map points of the weekly squares, for who has no key of their
    own; never Overpass. Squares not available: nothing, and nothing said."""
    found = await state(tracker.hass).ocm_around(lat, lon, radius)
    if found is None:
        return Answer([])
    points, at = found
    near = [
        {**i, "credit": i.get("credit") or OCM_CREDIT}
        for i in points
        if km((lat, lon), i["lat"], i["lon"]) <= radius
    ]
    return Answer(near, _iso(at))


async def _around(tracker: Any, kind: str, lat: float, lon: float, radius: int) -> Answer:
    chargers, fuel, at, stale = await state(tracker.hass).around(lat, lon, radius)
    items = chargers if kind == "chargers" else fuel
    near = [i for i in items if km((lat, lon), i["lat"], i["lon"]) <= radius]
    return Answer([dict(i) for i in near], _iso(at), stale)


async def osm_chargers(tracker: Any, lat: float, lon: float, radius: int, force: bool) -> Answer:
    return await _around(tracker, "chargers", lat, lon, radius)


async def osm_fuel(tracker: Any, lat: float, lon: float, radius: int, force: bool) -> Answer:
    return await _around(tracker, "fuel", lat, lon, radius)


# 0.5.1b6: asked only without a key of one's own (sources.collect), before OpenStreetMap
OCM_PROVIDERS = (
    Provider(
        id=OCM_DATA,
        kind="charger",
        countries=(),
        name="Open Charge Map (CC BY 4.0)",
        url="https://openchargemap.org",
        license="CC BY 4.0",
        attribution=OCM_CREDIT,
        around=ocm_data,
        updates="weekly",
    ),
)

PROVIDERS = (
    Provider(
        id="openstreetmap",
        kind="charger",
        countries=(),
        name="OpenStreetMap",
        url="https://www.openstreetmap.org/copyright",
        license="ODbL 1.0",
        attribution=CREDIT,
        around=osm_chargers,
        updates="weekly",
    ),
    Provider(
        id="openstreetmap_fuel",
        kind="fuel",
        countries=(),
        name="OpenStreetMap",
        url="https://www.openstreetmap.org/copyright",
        license="ODbL 1.0",
        attribution=CREDIT,
        around=osm_fuel,
        updates="weekly",
    ),
)
