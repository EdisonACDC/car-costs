"""The sources of prices, by country, and what they say around a position put together.

Every source is a `Provider` (see base.py). Which are asked depends on the country of the
position, worked out here without asking anybody (countries.py); near a border both sides are.
Prices keep their source, currency and time; nothing is converted.
"""

from __future__ import annotations

import asyncio
import logging
from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.util import dt as dt_util

from ..const import CONF_SOURCES_OFF, DOMAIN
from . import de, es, fi, fr, it, nl, ocm, pt
from .base import Answer, Loading, Provider, SourceError, km
from .countries import countries_near, country_of

_LOGGER = logging.getLogger(__name__)

# the order is the priority: where two sources have the same station, the first one's data stays
PROVIDERS: tuple[Provider, ...] = (
    *(p for p in de.PROVIDERS if p.id != "home_assistant"),
    *it.PROVIDERS,
    *fr.PROVIDERS,
    *es.PROVIDERS,
    *pt.PROVIDERS,
    *nl.PROVIDERS,
    *fi.PROVIDERS,
    *(p for p in de.PROVIDERS if p.id == "home_assistant"),
    *ocm.PROVIDERS,
)
BY_ID = {p.id: p for p in PROVIDERS}
FALLBACK = "openchargemap"  # asked only where the national sources have nothing
SAME_PLACE_KM = 0.03

_STATUS = f"{DOMAIN}_source_status"


def switched_off(tracker: Any) -> set[str]:
    return set(tracker.opt(CONF_SOURCES_OFF) or ())


def _has_key(tracker: Any, provider: Provider) -> bool:
    return bool(str(tracker.opt(provider.key) or "").strip()) if provider.key else True


def _note(hass: HomeAssistant, source: str, state: str) -> None:
    hass.data.setdefault(_STATUS, {})[source] = (state, dt_util.utcnow().isoformat("T", "seconds"))


def status(tracker: Any) -> list[dict[str, Any]]:
    """Every source with what is known about it, for the options and the app."""
    seen = tracker.hass.data.get(_STATUS, {})
    off = switched_off(tracker)
    result = []
    for p in PROVIDERS:
        state, at = seen.get(p.id, ("unused", None))
        if p.id in off:
            state, at = "off", None
        elif p.key_required and not _has_key(tracker, p):
            state, at = "needs_key", None
        elif state in ("off", "needs_key"):
            state, at = "unused", None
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
    except SourceError as err:
        _LOGGER.warning("%s not available: %s", provider.name, err)
        _note(tracker.hass, provider.id, "error")
        return err
    except Exception as err:  # an answer shaped unlike anything known
        _LOGGER.warning("%s: unexpected data (%s)", provider.name, type(err).__name__)
        _note(tracker.hass, provider.id, "error")
        return SourceError("unexpected data")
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


def _same_place(first: dict[str, Any], second: dict[str, Any]) -> float:
    # Home Assistant's sensors are the same data as Tankerkönig's, with rougher positions
    pair = (first.get("provider"), second.get("provider"))
    return 0.1 if pair == ("tankerkoenig", "home_assistant") else SAME_PLACE_KM


def merge(lists: list[list[dict[str, Any]]]) -> list[dict[str, Any]]:
    """One list; a station two sources have (30 m) appears once, each price with its source."""
    result: list[dict[str, Any]] = []
    for items in lists:
        earlier = len(result)
        for item in items:
            twin = None
            if item.get("lat") is not None:
                twin = next(
                    (
                        other
                        for other in result[:earlier]
                        if other.get("lat") is not None
                        and abs(other["lat"] - item["lat"]) < 0.001
                        and km((other["lat"], other["lon"]), item["lat"], item["lon"])
                        <= _same_place(other, item)
                    ),
                    None,
                )
            if twin is None:
                result.append(item)
            elif "prices" in twin:
                for grade, value in item.get("prices", {}).items():
                    if value is not None and twin["prices"].get(grade) is None:
                        twin["prices"] = {**twin["prices"], grade: value}
                        twin.setdefault("price_sources", {})[grade] = item["provider"]
            elif twin.get("price") is None and item.get("price") is not None:
                for field in ("price", "extra_fees", "price_at", "currency"):
                    twin[field] = item.get(field)
                twin["price_sources"] = {"kwh": item["provider"]}
    return result


async def around(
    tracker: Any, kind: str, lat: float, lon: float, radius: int, force: bool = False
) -> tuple[list[dict[str, Any]], list[str], list[str], str | None, bool]:
    """(places, sources used, problems, the time of the oldest data, something is old)."""
    off = switched_off(tracker)
    near = set(countries_near(lat, lon, radius))
    here = country_of(lat, lon)
    covering = [
        p
        for p in PROVIDERS
        if p.kind == kind and p.id != FALLBACK and (not p.countries or near & set(p.countries))
    ]
    usable = [
        p for p in covering if p.id not in off and (not p.key_required or _has_key(tracker, p))
    ]
    answers = await asyncio.gather(*(_ask(tracker, p, lat, lon, radius, force) for p in usable))
    prefix = "chargers" if kind == "charger" else "fuel"

    sources: list[str] = []
    errors: list[str] = []
    lists: list[list[dict[str, Any]]] = []
    times: dict[bool, list[str]] = {False: [], True: []}  # True: Home Assistant's own sensors
    old: list[bool] = []

    def read(pairs: list[tuple[Provider, Answer | SourceError]]) -> None:
        for provider, answer in pairs:
            if isinstance(answer, Loading):
                errors.append(f"{prefix}_loading")
            elif isinstance(answer, SourceError):
                errors.append(f"{prefix}_failed")
            elif provider.id != "home_assistant" or answer.items:
                sources.append(provider.id)
                lists.append(answer.items)
                if answer.at and answer.items:
                    times[provider.id == "home_assistant"].append(answer.at)
                old.append(answer.stale)

    read(list(zip(usable, answers, strict=True)))
    found = merge(lists)

    national = [p for p in covering if p.countries]
    if kind == "charger":
        other = BY_ID[FALLBACK]
        # is there a source of the country the position is in, and may it be asked?
        here_covered = any(p in usable and (here is None or here in p.countries) for p in national)
        if (not found or not here_covered) and FALLBACK not in off and _has_key(tracker, other):
            read([(other, await _ask(tracker, other, lat, lon, radius, force))])
            found = merge(lists)
        elif not here_covered and FALLBACK not in off:
            errors.append("chargers_need_key")
        elif not here_covered and not found:
            errors.append("chargers_off")
    elif "home_assistant" not in sources:  # its stations are there whatever the country
        if not any(here is None or here in p.countries for p in national):
            errors.append("no_fuel_country")
        if any(p.key_required and not _has_key(tracker, p) and p.id not in off for p in national):
            errors.append("no_fuel_source")
        elif national and all(p.id in off for p in national):
            errors.append("fuel_off")
    at = min(times[False] or times[True], default=None)
    return found, sources, list(dict.fromkeys(errors)), at, any(old)
