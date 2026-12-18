"""What every source of prices has in common: asking politely, keeping answers, trying again."""

from __future__ import annotations

import asyncio
import logging
import re
import time
from collections import OrderedDict
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from datetime import datetime, tzinfo
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

import aiohttp
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.util import dt as dt_util
from homeassistant.util.location import distance

from ..const import DOMAIN, VERSION

_LOGGER = logging.getLogger(__package__)

CHARGER_TTL = 15 * 60
FUEL_TTL = 5 * 60
FORCE_AFTER = 30  # the refresh button asks the sources again at most this often
MAX_CHARGERS = 300
USER_AGENT = f"CarCosts/{VERSION} (+https://github.com/EdisonACDC/car-costs)"
TIMEOUT = aiohttp.ClientTimeout(total=25)
SLOW_TIMEOUT = aiohttp.ClientTimeout(total=45)
FILE_TIMEOUT = aiohttp.ClientTimeout(total=900, sock_read=60)  # a whole country's file
MAX_FILE = 700 * 1024 * 1024
RETRY_WAITS = (1.0, 3.0)  # three attempts in all
RETRY_AFTER = 60  # a source that failed is left alone this long (the app asks again then)
KEEP_AREAS = 24  # answers kept for when a source does not answer

_CACHE = f"{DOMAIN}_map_cache"
_AREAS = f"{DOMAIN}_charger_areas"
_FAILED = f"{DOMAIN}_charger_failed"


class SourceError(Exception):
    """A source did not answer properly."""


class Loading(SourceError):
    """A whole country's data is still being fetched for the first time."""


class Held(SourceError):
    """0.5.3: a source not asked on purpose. `state` is said in the settings (None: nothing
    new to say), `until` is when it is asked again, `said` what the source answered."""

    def __init__(
        self, state: str | None, until: str | None = None, said: str | None = None
    ) -> None:
        super().__init__(said or state or "held")
        self.state, self.until, self.said = state, until, said


@dataclass
class Answer:
    items: list[dict[str, Any]]
    at: str | None = None  # when the data is from
    stale: bool = False  # old, because asking again failed
    held: Held | None = None  # 0.5.3: kept data given while the source is not asked


@dataclass(frozen=True)
class Provider:
    """One source of prices."""

    id: str
    kind: str  # "fuel" or "charger"
    countries: tuple[str, ...]  # empty: everywhere
    name: str
    url: str
    license: str
    attribution: str
    around: Callable[[Any, float, float, int, bool], Awaitable[Answer]]
    updates: str = ""  # how often the source itself changes
    key: str | None = None  # the option that holds its key
    key_required: bool = False
    prices: bool = False  # gives prices as numbers (not only words)
    live: bool = False  # says which points are free now


async def get_json(
    hass: HomeAssistant,
    url: str,
    params: dict[str, Any] | None = None,
    patience: aiohttp.ClientTimeout = TIMEOUT,
    headers: dict[str, str] | None = None,
) -> Any:
    session = async_get_clientsession(hass)
    try:
        async with session.get(
            url,
            params=params,
            headers={"User-Agent": USER_AGENT, "Accept": "application/json", **(headers or {})},
            timeout=patience,
        ) as response:
            if response.status != 200:
                raise SourceError(f"HTTP {response.status}")
            return await response.json(content_type=None)
    except (aiohttp.ClientError, TimeoutError, ValueError) as err:
        # only the kind of failure: the address may carry a key
        raise SourceError(type(err).__name__) from None


async def patient(ask: Callable[[], Awaitable[Any]]) -> Any:
    """Asked up to three times, waiting longer in between."""
    for wait in (*RETRY_WAITS, None):
        try:
            return await ask()
        except SourceError:
            if wait is None:
                raise
            await asyncio.sleep(wait)
    raise SourceError("no attempt")  # not reached


class NotModified(SourceError):
    """The file is the one already kept (HTTP 304): nothing was downloaded."""


async def download(
    hass: HomeAssistant,
    url: str,
    path: Path,
    headers: dict[str, str] | None = None,
    since: str | None = None,
) -> str | None:
    """A large file, written to disk piece by piece; its Last-Modified. With `since` (a
    Last-Modified kept from before) an unchanged file is not downloaded: NotModified."""
    session = async_get_clientsession(hass)
    asked = {"User-Agent": USER_AGENT, **(headers or {})}
    if since:
        asked["If-Modified-Since"] = since
    try:
        async with session.get(url, headers=asked, timeout=FILE_TIMEOUT) as response:
            if since and response.status == 304:
                raise NotModified("not modified")
            if response.status != 200:
                raise SourceError(f"HTTP {response.status}")
            handle = await hass.async_add_executor_job(path.open, "wb")
            try:
                size = 0
                async for chunk in response.content.iter_chunked(1 << 20):
                    size += len(chunk)
                    if size > MAX_FILE:
                        raise SourceError("file too large")
                    await hass.async_add_executor_job(handle.write, chunk)
            finally:
                await hass.async_add_executor_job(handle.close)
            return response.headers.get("Last-Modified")
    except (aiohttp.ClientError, TimeoutError, OSError) as err:
        raise SourceError(type(err).__name__) from None


def _covering(
    areas: list[dict[str, Any]], source: str, lat: float, lon: float, radius: int
) -> dict[str, Any] | None:
    """The newest answer kept that has everything in that circle."""
    found = [
        a
        for a in areas
        if a["source"] == source
        and (
            (a["lat"], a["lon"], a["radius"]) == (lat, lon, radius)
            or (a["complete"] and km((a["lat"], a["lon"]), lat, lon) + radius <= a["radius"])
        )
    ]
    return max(found, key=lambda a: a["at"], default=None)


async def area(
    hass: HomeAssistant,
    source: str,
    lat: float,
    lon: float,
    radius: int,
    fetch: Callable[[], Awaitable[tuple[list[Any], bool, bool]]],
    force: bool,
    ttl: float = CHARGER_TTL,
) -> Answer:
    """What a source says about a circle, kept.

    A smaller circle is taken from a larger one already fetched. `fetch` gives (items, all of
    the circle, something missing); a failure is never kept as an answer, and the last good one
    stands in for it, with its time.
    """
    areas: list[dict[str, Any]] = hass.data.setdefault(_AREAS, [])
    failed: dict[tuple[Any, ...], float] = hass.data.setdefault(_FAILED, {})
    asked = (source, lat, lon, radius)
    now = time.monotonic()
    kept = _covering(areas, source, lat, lon, radius)
    if kept:
        age = now - kept["at"]
        if age < kept["ttl"] and not (force and age >= FORCE_AFTER):
            return Answer(kept["items"], kept["stamp"])
    if not force and now - failed.get(asked, now - RETRY_AFTER) < RETRY_AFTER:
        if kept is None:
            raise SourceError("failed a moment ago")
        return Answer(kept["items"], kept["stamp"], True)
    try:
        items, complete, partial = await fetch()
    except SourceError:
        failed[asked] = time.monotonic()
        if kept is None:
            raise
        return Answer(kept["items"], kept["stamp"], True)
    failed.pop(asked, None)
    stamp = dt_util.utcnow().isoformat(timespec="seconds")
    others = [a for a in areas if (a["source"], a["lat"], a["lon"], a["radius"]) != asked]
    areas[:] = others[-(KEEP_AREAS - 1) :]
    areas.append(
        {
            "source": source,
            "lat": lat,
            "lon": lon,
            "radius": radius,
            "items": items,
            "complete": complete,
            "ttl": RETRY_AFTER if partial else ttl,
            "at": now,
            "stamp": stamp,
        }
    )
    return Answer(items, stamp)


async def cached(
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


def number(value: Any) -> float | None:
    """A number, also when written with a decimal comma."""
    if isinstance(value, bool) or value in (None, ""):
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        try:
            return float(str(value).replace("€", "").strip().replace(",", "."))
        except ValueError:
            return None


def price(value: Any) -> float | None:
    """A price per litre, kilo or kWh that can be one."""
    found = number(value)
    return round(found, 3) if found and 0 < found < 100 else None


def km(a: tuple[float, float], lat: float, lon: float) -> float:
    meters = distance(a[0], a[1], lat, lon)
    return round((meters or 0.0) / 1000, 2)


def text(*parts: Any) -> str:
    return ", ".join(str(p).strip() for p in parts if p and str(p).strip())[:120]


# Built once, when the module is imported (in an executor): ZoneInfo() reads a file.
TZ_MADRID = ZoneInfo("Europe/Madrid")
TZ_PARIS = ZoneInfo("Europe/Paris")
TZ_ROME = ZoneInfo("Europe/Rome")
TZ_LISBON = ZoneInfo("Europe/Lisbon")


def local_iso(value: str, pattern: str, zone: tzinfo) -> str | None:
    """A time as a source writes it, in its own time zone."""
    try:
        found = datetime.strptime(value.strip(), pattern)
    except (ValueError, AttributeError):
        return None
    return found.replace(tzinfo=zone).isoformat(timespec="seconds")


def plugs(connectors: list[tuple[str, float, bool]]) -> list[dict[str, Any]]:
    counted: OrderedDict[tuple[str, float, bool], int] = OrderedDict()
    for item in connectors:
        counted[item] = counted.get(item, 0) + 1
    return [
        {"type": t, "kw": kw or None, "dc": dc, "count": n}
        for (t, kw, dc), n in sorted(counted.items(), key=lambda i: -i[0][1])
    ]


def charger(connectors: list[tuple[str, float, bool]], **fields: Any) -> dict[str, Any]:
    ac = max((kw for _t, kw, dc in connectors if not dc), default=0.0)
    dc = max((kw for _t, kw, is_dc in connectors if is_dc), default=0.0)
    return {**fields, "ac_kw": ac or None, "dc_kw": dc or None, "plugs": plugs(connectors)}


_EVSE = re.compile(r"[A-Z]{2}[A-Z0-9]{3}E[A-Z0-9]{1,30}")


def evse_key(value: Any) -> str | None:
    """The ID of a charge point (EVSE ID, "DE*ABC*E1234*1") as it is compared: letters and
    digits only. None: not such an ID."""
    plain = re.sub(r"[*\- ]", "", str(value or "").strip().upper())
    return plain if _EVSE.fullmatch(plain) else None


def same_evse(a: str, b: str) -> bool:
    """The same point, or a station's ID and that of one of its connectors."""
    short, long = sorted((a, b), key=len)
    return long.startswith(short) and len(long) - len(short) <= 3 and len(short) >= 8


def plug_name(standard: str) -> str:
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
