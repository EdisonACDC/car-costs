"""The sources of prices, by country, and what they say around a position put together.

Every source is a `Provider` (see base.py). Which are asked depends on the country of the
position, worked out here without asking anybody (countries.py); near a border both sides are.
Prices keep their source, currency and time; nothing is converted.
"""

from __future__ import annotations

import asyncio
import logging
import re
from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.util import dt as dt_util

from ..const import CONF_SOURCES_OFF, DOMAIN
from . import bnetza, de, es, fi, fr, it, nl, ocm, osm, pt
from .base import Answer, Held, Loading, Provider, SourceError, km
from .countries import RINGS, countries_near, country_of
from .evse import merge as merge_points

_LOGGER = logging.getLogger(__name__)

# the order is the priority: where two sources have the same station, the first one's data stays
PROVIDERS: tuple[Provider, ...] = (
    *(p for p in de.PROVIDERS if p.id != "home_assistant"),
    *bnetza.PROVIDERS,
    *it.PROVIDERS,
    *fr.PROVIDERS,
    *es.PROVIDERS,
    *pt.PROVIDERS,
    *nl.PROVIDERS,
    *fi.PROVIDERS,
    *(p for p in de.PROVIDERS if p.id == "home_assistant"),
    *ocm.PROVIDERS,
    *osm.OCM_PROVIDERS,  # 0.5.1b6: Open Charge Map's weekly points, without a key of one's own
    *osm.PROVIDERS,  # last: where any other source has the station, its data stays
)
BY_ID = {p.id: p for p in PROVIDERS}
# asked where the national sources have nothing or there is none; in Germany always, as a third
FALLBACK = "openchargemap"
ALSO_IN = "DE"
SAME_PLACE_KM = 0.03
OSM_CHARGER_KM = 0.04  # OpenStreetMap's station is the same as another's this near, same company
OSM_FUEL_KM = 0.25  # a petrol station is large, and the price sources' positions are rough
OSM = ("openstreetmap", "openstreetmap_fuel")
SAME_ADDRESS_KM = 0.5  # one operator at one address, however far apart the two positions are

# words of a company's name that say nothing about which company it is
_COMPANY = frozenset(
    "gmbh mbh kgaa ohg und and energie energy strom service services stadtwerke werke "  # noqa: SIM905
    "elektro deutschland germany mobility charging solutions".split()
)

_STATUS = f"{DOMAIN}_source_status"
# 0.5.1b5: the sources still asking, by (entry, source, position, radius): a second request
# while one is asking waits for the same answer instead of asking again
_RUNNING = f"{DOMAIN}_source_running"
QUICK_WAIT = 4.0  # seconds the map waits for the sources; the slower ones come at the next ask


def switched_off(tracker: Any) -> set[str]:
    return set(tracker.opt(CONF_SOURCES_OFF) or ())


def _has_key(tracker: Any, provider: Provider) -> bool:
    return bool(str(tracker.opt(provider.key) or "").strip()) if provider.key else True


def _note(hass: HomeAssistant, source: str, state: str, held: Held | None = None) -> None:
    """(state, when, what the source said, when it is asked again)."""
    now = dt_util.utcnow().isoformat("T", "seconds")
    hass.data.setdefault(_STATUS, {})[source] = (
        state,
        now,
        held.said if held else None,
        held.until if held else None,
    )


def status(tracker: Any) -> list[dict[str, Any]]:
    """Every source with what is known about it, for the options and the app."""
    seen = tracker.hass.data.get(_STATUS, {})
    off = switched_off(tracker)
    result = []
    for p in PROVIDERS:
        state, at, said, until = (*seen.get(p.id, ("unused", None)), None, None)[:4]
        key = str(tracker.opt(p.key) or "").strip() if p.key else ""
        if p.id in off:
            state, at = "off", None
        elif p.id == "openchargemap" and ocm.refused(tracker.hass, key):
            state, at = "bad_key", None  # the key is there but refused: until the restart
        elif p.key_required and not _has_key(tracker, p):
            state, at = "needs_key", None
        elif state in ("off", "needs_key", "bad_key"):
            state, at = "unused", None
        if state in ("off", "needs_key", "bad_key", "unused"):
            said = until = None
        result.append(
            {
                "id": p.id,
                "kind": p.kind,
                "countries": list(p.countries),
                "name": p.name,
                "url": p.url,
                "license": p.license,
                "attribution": p.attribution,
                "state": state,
                "at": at,
                "said": said,  # 0.5.3: the source's own words, when it refused
                "until": until,  # 0.5.3: when it is asked again
                "prices": p.prices,
                "live": p.live,
                "key": bool(p.key),
                "key_required": p.key_required,
            }
        )
    return result


async def _ask(
    tracker: Any, provider: Provider, lat: float, lon: float, radius: int, force: bool
) -> Answer | SourceError:
    try:
        answer = await provider.around(tracker, lat, lon, radius, force)
    except Loading as err:
        _note(tracker.hass, provider.id, "loading")
        return err
    except Held as err:  # the source said why itself, in the log
        if err.state:
            _note(tracker.hass, provider.id, err.state, err)
        return err
    except SourceError as err:
        _LOGGER.warning("%s not available: %s", provider.name, err)
        _note(tracker.hass, provider.id, "error")
        return err
    except Exception as err:  # an answer shaped unlike anything known
        _LOGGER.warning("%s: unexpected data (%s)", provider.name, type(err).__name__)
        _note(tracker.hass, provider.id, "error")
        return SourceError("unexpected data")
    if answer.held is not None:
        if answer.held.state:
            _note(tracker.hass, provider.id, answer.held.state, answer.held)
    else:
        _note(tracker.hass, provider.id, "error" if answer.stale else "ok")
    country = provider.countries[0] if len(provider.countries) == 1 else None
    answer.items = [
        {
            **item,
            "provider": provider.id,
            "country": item.get("country") or country,
            "currency": item.get("currency") or "EUR",
            "price_at": item.get("price_at") or answer.at,
        }
        for item in answer.items
    ]
    return answer


def _start(
    tracker: Any, provider: Provider, lat: float, lon: float, radius: int, force: bool
) -> asyncio.Task[Answer | SourceError]:
    """The source asked in a task of its own, which goes on when the map has stopped waiting:
    what it brings is kept by the source and is there at the next ask."""
    hass: HomeAssistant = tracker.hass
    running: dict[tuple[Any, ...], asyncio.Task[Answer | SourceError]]
    running = hass.data.setdefault(_RUNNING, {})
    entry = getattr(getattr(tracker, "entry", None), "entry_id", None) or id(tracker)
    key = (entry, provider.id, lat, lon, radius)
    task = running.get(key)
    if task is not None and not task.done():
        found: asyncio.Task[Answer | SourceError] = task
        return found
    task = hass.async_create_background_task(
        _ask(tracker, provider, lat, lon, radius, force), f"{DOMAIN} {provider.id}"
    )
    running[key] = task

    def finished(done: asyncio.Task[Answer | SourceError]) -> None:
        if running.get(key) is done:
            del running[key]

    task.add_done_callback(finished)
    return task


async def _wait(tasks: list[asyncio.Task[Any]], until: float | None) -> None:
    """All of them; with `until` (the loop's time) at most until then."""
    if not tasks:
        return
    loop = asyncio.get_running_loop()
    timeout = None if until is None else max(0.0, until - loop.time())
    await asyncio.wait(tasks, timeout=timeout)


def _same_place(first: dict[str, Any], second: dict[str, Any]) -> float:
    # Home Assistant's sensors are the same data as Tankerkönig's, with rougher positions
    pair = (first.get("provider"), second.get("provider"))
    if pair == ("tankerkoenig", "home_assistant"):
        return 0.1
    if second.get("provider") == "openstreetmap_fuel":
        return OSM_FUEL_KM
    if second.get("provider") == "openstreetmap":
        return OSM_CHARGER_KM
    return SAME_PLACE_KM


def _osm_company(item: dict[str, Any]) -> set[str]:
    names = " ".join(str(item.get(k) or "") for k in ("operator", "network", "brand", "name"))
    return _company({"operator": names})


# words of a petrol station's name that say nothing about its brand
_PUMP = frozenset(
    "self service servizio stazione station tankstelle carburanti di srl spa snc".split()  # noqa: SIM905
)


def _brand(item: dict[str, Any]) -> set[str]:
    """ "Agip Eni" -> {"agip", "eni"}; short brands count here ("IP", "Q8")."""
    names = " ".join(str(item.get(k) or "") for k in ("name", "brand"))
    return {w for w in re.findall(r"[^\W_]+", names.casefold()) if len(w) >= 2} - _PUMP


def _compatible(known: dict[str, Any], osm_item: dict[str, Any]) -> bool:
    """OpenStreetMap's station and another one this near: the same company or brand, or one of
    the two does not say. Two companies side by side are two stations."""
    if osm_item.get("provider") == "openstreetmap":
        mine, theirs = _osm_company(osm_item), _osm_company(known)
    elif osm_item.get("provider") == "openstreetmap_fuel":
        mine, theirs = _brand(osm_item), _brand(known)
    else:
        return True
    return not mine or not theirs or bool(mine & theirs)


def _street(item: dict[str, Any]) -> str:
    """An address as it is compared; empty without a house number."""
    found = str(item.get("address") or "").casefold().replace("ß", "ss").replace("strasse", "str")
    plain = "".join(re.findall(r"[^\W_]+", found))
    return plain if any(c.isdigit() for c in plain) else ""


def _company(item: dict[str, Any]) -> set[str]:
    words = re.findall(r"[^\W_]+", str(item.get("operator") or "").casefold())
    return {w for w in words if len(w) >= 3 and w not in _COMPANY}


def _cell(item: dict[str, Any]) -> tuple[int, int]:
    return int(item["lat"] * 500), int(item["lon"] * 500)  # about 220 m by 130 m


class _Known:
    """The places of the earlier sources, found again by position or by address."""

    def __init__(self) -> None:
        self.cells: dict[tuple[int, int], list[dict[str, Any]]] = {}
        self.streets: dict[str, list[dict[str, Any]]] = {}

    def add(self, item: dict[str, Any]) -> None:
        if item.get("lat") is None:
            return
        self.cells.setdefault(_cell(item), []).append(item)
        if street := _street(item):
            self.streets.setdefault(street, []).append(item)

    def twin(self, item: dict[str, Any]) -> dict[str, Any] | None:
        if item.get("lat") is None:
            return None
        row, column = _cell(item)
        span = 2 if item.get("provider") == "openstreetmap_fuel" else 1
        near = []
        for dr in range(-span, span + 1):
            for dc in range(-span, span + 1):
                for other in self.cells.get((row + dr, column + dc), ()):
                    reach = _same_place(other, item)
                    apart = km((other["lat"], other["lon"]), item["lat"], item["lon"])
                    if apart <= reach and _compatible(other, item):
                        near.append((apart, other))
        if near:
            return min(near, key=lambda n: n[0])[1]
        company = _company(item)
        if not company:
            return None
        return next(
            (
                other
                for other in self.streets.get(_street(item), ())
                if company & _company(other)
                and km((other["lat"], other["lon"]), item["lat"], item["lon"]) <= SAME_ADDRESS_KM
            ),
            None,
        )


def merge(lists: list[list[dict[str, Any]]]) -> list[dict[str, Any]]:
    """One list; a station two sources have (30 m, or the same operator at the same address)
    appears once, each price with its source."""
    result: list[dict[str, Any]] = []
    known = _Known()
    for items in lists:
        added: list[dict[str, Any]] = []
        for item in items:
            twin = known.twin(item)
            if twin is None:
                added.append(item)
                continue
            if item.get("provider") in OSM:
                _complete(twin, item)
                continue
            if item.get("points"):  # the same point in two sources: one point
                twin["points"] = merge_points(twin.get("points") or [], item["points"])
            if item.get("evse"):
                twin["evse"] = sorted({*(twin.get("evse") or []), *item["evse"]})
            if "prices" in twin:
                for grade, value in item.get("prices", {}).items():
                    if value is not None and twin["prices"].get(grade) is None:
                        twin["prices"] = {**twin["prices"], grade: value}
                        twin.setdefault("price_sources", {})[grade] = item["provider"]
            elif twin.get("price") is None and item.get("price") is not None:
                for field in ("price", "extra_fees", "price_at", "currency"):
                    twin[field] = item.get(field)
                twin["price_sources"] = {"kwh": item["provider"]}
            elif twin.get("price") is None and not twin.get("price_text"):
                twin["price_text"] = item.get("price_text")
        result += added
        for item in added:  # a source's own places are not merged with each other
            known.add(item)
    return result


def _complete(twin: dict[str, Any], item: dict[str, Any]) -> None:
    """OpenStreetMap's data where the richer source has none: plugs, places, hours."""
    if item.get("plugs") and not twin.get("plugs"):
        for field in ("plugs", "ac_kw", "dc_kw"):
            twin[field] = item.get(field)
    if twin.get("total") is None and item.get("total"):
        twin["total"] = item["total"]
    for field in ("hours", "customers"):
        if item.get(field) and not twin.get(field):
            twin[field] = item[field]
    if twin.get("price") is None and not twin.get("price_text") and item.get("price_text"):
        twin["price_text"] = item["price_text"]


async def around(
    tracker: Any, kind: str, lat: float, lon: float, radius: int, force: bool = False
) -> tuple[list[dict[str, Any]], list[str], list[str], str | None, bool]:
    """(places, sources used, problems, the time of the oldest data, something is old), with
    every source's answer: for what runs by itself (alerts, the place of a charge)."""
    return (await collect(tracker, kind, lat, lon, radius, force))[:5]


async def collect(
    tracker: Any,
    kind: str,
    lat: float,
    lon: float,
    radius: int,
    force: bool = False,
    wait: float | None = None,
) -> tuple[list[dict[str, Any]], list[str], list[str], str | None, bool, list[str]]:
    """As around(), and the sources still asking. With `wait` (seconds) the sources are asked
    all at once and what came in that time is given (0.5.1b5: the map no longer waits for a
    slow Overpass); the others go on and are there at the next ask."""
    loop = asyncio.get_running_loop()
    until = None if wait is None else loop.time() + wait
    off = switched_off(tracker)
    near = set(countries_near(lat, lon, radius))
    here = country_of(lat, lon)
    covering = [
        p
        for p in PROVIDERS
        if p.kind == kind and p.id != FALLBACK and (not p.countries or near & set(p.countries))
    ]
    other = BY_ID[FALLBACK]
    may_ocm = kind == "charger" and FALLBACK not in off and _has_key(tracker, other)
    usable = [
        p
        for p in covering
        if p.id not in off
        and (not p.key_required or _has_key(tracker, p))
        # with a key of one's own Open Charge Map itself is asked, fresher
        and not (p.id == osm.OCM_DATA and may_ocm)
    ]
    national = [p for p in covering if p.countries]
    # is there a source of the country the position is in, and may it be asked?
    here_covered = any(p in usable and (here is None or here in p.countries) for p in national)
    # Open Charge Map asked with the others where it is wanted whatever they find
    ocm_now = may_ocm and (not here_covered or here == ALSO_IN)
    asked = [*usable, other] if ocm_now else list(usable)
    tasks = [_start(tracker, p, lat, lon, radius, force) for p in asked]
    await _wait(tasks, until)
    prefix = "chargers" if kind == "charger" else "fuel"

    sources: list[str] = []
    errors: list[str] = []
    lists: dict[str, list[dict[str, Any]]] = {}
    times: dict[bool, list[str]] = {False: [], True: []}  # True: Home Assistant's own sensors
    old: list[bool] = []
    pending: list[str] = []

    def read(pairs: list[tuple[Provider, asyncio.Task[Answer | SourceError]]]) -> None:
        for provider, task in pairs:
            if not task.done():  # still asking: at the next ask
                pending.append(provider.id)
                continue
            # stopped with Home Assistant: as a source that did not answer
            answer = SourceError("stopped") if task.cancelled() else task.result()
            if isinstance(answer, Loading):
                errors.append(f"{prefix}_loading")
            elif isinstance(answer, SourceError) and provider.id in OSM:
                # 0.5.1b3: neither GitHub nor Overpass, and nothing kept: said as such, and
                # asked again in a while
                errors.append("osm_unavailable" if kind == "charger" else "osm_fuel_unavailable")
            elif isinstance(answer, SourceError):
                errors.append(f"{prefix}_failed")
            elif provider.id not in ("home_assistant", osm.OCM_DATA) or answer.items:
                sources.append(provider.id)
                lists[provider.id] = answer.items
                if provider.id in OSM:  # no prices: its time and age are not theirs
                    continue
                if answer.at and answer.items:
                    times[provider.id == "home_assistant"].append(answer.at)
                old.append(answer.stale)

    def together() -> list[dict[str, Any]]:  # in the order of the sources, whenever asked
        return merge([lists[p.id] for p in PROVIDERS if p.id in lists])

    read(list(zip(asked, tasks, strict=True)))
    found = together()

    if kind == "charger":
        if may_ocm and not ocm_now and not found:  # the country's own sources had nothing
            task = _start(tracker, other, lat, lon, radius, force)
            await _wait([task], until)
            read([(other, task)])
            found = together()
        key = str(tracker.opt(other.key) or "").strip() if other.key else ""
        if FALLBACK not in off and ocm.refused(tracker.hass, key):
            errors.append("ocm_bad_key")  # said, with where to get a new one; the map is full
        # OpenStreetMap is everywhere: only when it too had nothing is a key worth asking for
        if not here_covered and not found and not pending:
            errors.append("chargers_need_key" if FALLBACK not in off else "chargers_off")
    elif "home_assistant" not in sources:  # its stations are there whatever the country
        if not any(here is None or here in p.countries for p in national):
            errors.append("no_fuel_country")
        if any(p.key_required and not _has_key(tracker, p) and p.id not in off for p in national):
            errors.append("no_fuel_source")
        elif national and all(p.id in off for p in national):
            errors.append("fuel_off")
    at = min(times[False] or times[True], default=None)
    return found, sources, list(dict.fromkeys(errors)), at, any(old), pending


def coverage(tracker: Any) -> list[dict[str, Any]]:
    """For each country drawn: who gives the petrol stations and the charging stations, with
    or without prices and free points, and whether a key is needed. The settings show it."""
    off = switched_off(tracker)

    def names(found: list[Provider]) -> list[dict[str, Any]]:
        return [
            {"id": p.id, "name": p.name, "key": p.key_required, "has_key": _has_key(tracker, p)}
            for p in found
            if p.id not in off
        ]

    rows = []
    for country in sorted(RINGS):
        local = [p for p in PROVIDERS if country in p.countries]
        fuel = [p for p in local if p.kind == "fuel"]
        chargers = [p for p in local if p.kind == "charger"]
        rows.append(
            {
                "country": country,
                "fuel_prices": names([p for p in fuel if p.prices]),
                "charger_prices": names([p for p in chargers if p.prices]),
                "charger_live": names([p for p in chargers if p.live]),
                "charger_places": names(chargers),
            }
        )
    everywhere = {p.id: p for p in PROVIDERS if not p.countries and p.id != "home_assistant"}
    return [
        *rows,
        {
            "country": "*",
            "fuel_prices": [],
            "charger_prices": [],
            "charger_live": [],
            "charger_places": [],
            "everywhere": names(list(everywhere.values())),
        },
    ]
