"""Germany: MobiData BW (charging) and Tankerkönig (petrol), plus Home Assistant's own sensors."""

from __future__ import annotations

import json
import logging
import time
from datetime import UTC, datetime
from typing import Any

import aiohttp
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.util import dt as dt_util

from ..const import CONF_TANKERKOENIG_KEY, DOMAIN
from .base import (
    CHARGER_TTL,
    SLOW_TIMEOUT,
    TIMEOUT,
    USER_AGENT,
    Answer,
    Held,
    Provider,
    SourceError,
    area,
    cached,
    charger,
    evse_key,
    get_json,
    km,
    number,
    patient,
    plug_name,
    price,
    text,
)
from .evse import make as make_point
from .evse import merge as merge_points

_LOGGER = logging.getLogger(__package__)

MOBIDATA = "https://api.mobidata-bw.de/ocpdb/api/public/ocpi/3.0"
TANKERKOENIG = "https://creativecommons.tankerkoenig.de/json/list.php"

_PRICES = f"{DOMAIN}_charging_prices"
_TK = f"{DOMAIN}_tankerkoenig"
# 0.5.3: one key is good for a limited number of requests; asked for every move of the map it
# was blocked. At most one request every 5 minutes, for 25 km around; after a refusal not
# again for 15 minutes, then 30, then an hour.
TK_GAP = 5 * 60
TK_RADIUS = 25
TK_WAITS = (15 * 60, 30 * 60, 60 * 60)
BLOCKED = ("too many", "rate", "limit", "block", "sperr", "zu viele", "quota")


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
            value = number(part.get("price"))
            if value is None or value < 0:
                continue
            if part.get("type") != "ENERGY":
                extra = extra or value > 0
                continue
            if part.get("tax_included") is False:
                for tax in part.get("taxes") or []:
                    value *= 1 + (number(tax.get("percentage")) or 0) / 100
            (limited if element.get("restrictions") else plain).append(value)
    prices = plain or limited
    if not prices or min(prices) <= 0:
        return None, extra
    return round(min(prices), 3), extra


async def _page(hass: HomeAssistant, url: str, params: dict[str, Any], slow: bool) -> Any:
    async def ask() -> Any:
        data = await get_json(hass, url, params, SLOW_TIMEOUT if slow else TIMEOUT)
        if not isinstance(data, dict) or not isinstance(data.get("items"), list):
            raise SourceError("unexpected answer")
        return data

    return await patient(ask)


async def _tariffs(hass: HomeAssistant, force: bool) -> dict[str, tuple[float | None, bool]]:
    async def fetch() -> dict[str, tuple[float | None, bool]]:
        result: dict[str, tuple[float | None, bool]] = {}
        offset = 0
        for _round in range(6):
            data = await _page(hass, f"{MOBIDATA}/tariffs", {"limit": 1000, "offset": offset}, True)
            for item in data["items"]:
                if key := item.get("original_id"):
                    result[str(key)] = tariff_price(item)
            offset = data.get("next_offset") or 0
            if not offset:
                break
        return result

    value: dict[str, tuple[float | None, bool]]
    value, _at = await cached(hass, ("tariffs",), CHARGER_TTL, fetch, force)
    return value


def parse_mobidata(
    items: list[dict[str, Any]], tariffs: dict[str, tuple[float | None, bool]]
) -> list[dict[str, Any]]:
    result = []
    for item in items:
        where = item.get("coordinates") or {}
        lat = number(where.get("lat", where.get("latitude")))
        lon = number(where.get("lon", where.get("longitude")))
        if lat is None or lon is None:
            continue
        connectors: list[tuple[str, float, bool]] = []
        statuses: list[str] = []
        prices: list[tuple[float, bool]] = []
        ids: set[str] = set()
        points: list[dict[str, Any]] = []
        for pool in item.get("charging_pool") or []:
            for evse in pool.get("evses") or []:
                status = str(evse.get("status") or "").upper()
                if status == "REMOVED" or str(evse.get("presence")).upper() == "REMOVED":
                    continue
                statuses.append(status)
                ids |= {k for f in ("evse_id", "evseid", "uid") if (k := evse_key(evse.get(f)))}
                own: list[tuple[str, float, bool]] = []
                own_prices: list[tuple[float, bool]] = []
                for c in evse.get("connectors") or []:
                    own.append(
                        (
                            plug_name(str(c.get("standard") or "")),
                            round((number(c.get("max_electric_power")) or 0) / 1000),
                            str(c.get("power_type")) == "DC",
                        )
                    )
                    for key in c.get("tariff_ids") or []:
                        value, extra = tariffs.get(str(key), (None, False))
                        if value is not None:
                            own_prices.append((value, extra))
                connectors += own
                prices += own_prices
                cheapest = min(own_prices, default=None)
                points.append(
                    make_point(
                        next(
                            (e for f in ("evse_id", "evseid") if evse_key(e := evse.get(f))), None
                        ),
                        own,
                        status,
                        cheapest[0] if cheapest else None,
                        cheapest[1] if cheapest else False,
                    )
                )
        if not statuses:
            continue
        live = [s for s in statuses if s not in ("STATIC", "UNKNOWN", "")]
        low = min(prices, default=None)
        operator = (item.get("operator") or {}).get("name")
        result.append(
            charger(
                connectors,
                id=f"mb{item.get('id')}",
                name=str(item.get("name") or operator or item.get("address") or "?")[:80],
                operator=operator,
                address=text(item.get("address"), item.get("city")),
                lat=lat,
                lon=lon,
                total=len(statuses),
                free=live.count("AVAILABLE") if live else None,
                price=low[0] if low else None,
                extra_fees=low[1] if low else False,
                price_text=None,
                source=str(item.get("source") or "mobidata"),
                points=points,
                **({"evse": sorted(ids)} if ids else {}),
            )
        )
    return result


def drop_register_doubles(chargers: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """The register (no status, no price) is left out where an operator's own feed has the place."""
    own = [c for c in chargers if not c["source"].startswith("bnetza")]
    kept = []
    for c in chargers:
        if not c["source"].startswith("bnetza"):
            continue
        near = [o for o in own if km((c["lat"], c["lon"]), o["lat"], o["lon"]) <= 0.03]
        if not near:
            kept.append(c)
            continue
        twin = min(near, key=lambda o: km((c["lat"], c["lon"]), o["lat"], o["lon"]))
        twin["points"] = merge_points(twin.get("points") or [], c.get("points") or [])
    return own + kept


async def _stations(
    hass: HomeAssistant, lat: float, lon: float, radius: int, force: bool
) -> tuple[list[Any], bool, bool]:
    """(charging stations, all of the circle, the prices are missing or old)."""
    items: list[dict[str, Any]] = []
    offset = 0
    for page in range(3):
        data = await _page(
            hass,
            f"{MOBIDATA}/locations",
            {
                "lat": lat,
                "lon": lon,
                "radius": radius * 1000 + 1000,
                "limit": 1000,
                "offset": offset,
            },
            page == 0,
        )
        items += data["items"]
        offset = data.get("next_offset") or 0
        if not offset:
            break
    partial = False
    try:
        tariffs = await _tariffs(hass, force)
        hass.data[_PRICES] = tariffs
    except SourceError as err:
        _LOGGER.warning("Charging prices not available: %s", err)
        tariffs, partial = hass.data.get(_PRICES, {}), True
    return drop_register_doubles(parse_mobidata(items, tariffs)), not offset, partial


async def mobidata(tracker: Any, lat: float, lon: float, radius: int, force: bool) -> Answer:
    hass = tracker.hass
    return await area(
        hass, "mobidata", lat, lon, radius, lambda: _stations(hass, lat, lon, radius, force), force
    )


# ----------------------------------------------------------------- Tankerkönig
def parse_tankerkoenig(data: dict[str, Any]) -> list[dict[str, Any]]:
    result = []
    for item in data.get("stations") or []:
        lat, lon = number(item.get("lat")), number(item.get("lng"))
        if lat is None or lon is None:
            continue
        street = " ".join(str(item.get(k) or "") for k in ("street", "houseNumber")).strip()
        result.append(
            {
                "id": f"tk{item.get('id')}",
                "name": str(item.get("brand") or item.get("name") or "?")[:80],
                "address": text(street, item.get("place")),
                "lat": lat,
                "lon": lon,
                "open": item.get("isOpen"),
                "prices": {f: price(item.get(f)) for f in ("e10", "e5", "diesel")},
                "source": "tankerkoenig",
            }
        )
    return result


class Refused(SourceError):
    """Tankerkönig answered, but without the stations: its words, without the key."""

    def __init__(self, said: str, status: int) -> None:
        super().__init__(said)
        self.said, self.status = said, status


def ha_keys(hass: HomeAssistant) -> set[str]:
    """The keys of Home Assistant's own Tankerkönig integration."""
    return {
        str(entry.data.get("api_key") or "").strip()
        for entry in hass.config_entries.async_entries("tankerkoenig")
    }


async def _list(hass: HomeAssistant, key: str, lat: float, lon: float) -> list[dict[str, Any]]:
    params: dict[str, str | float] = {
        "lat": lat,
        "lng": lon,
        "rad": TK_RADIUS,
        "sort": "dist",
        "type": "all",
        "apikey": key,
    }
    session = async_get_clientsession(hass)
    try:
        async with session.get(
            TANKERKOENIG,
            params=params,
            headers={"User-Agent": USER_AGENT, "Accept": "application/json"},
            timeout=TIMEOUT,
        ) as response:
            status, body = response.status, await response.text()
    except (aiohttp.ClientError, TimeoutError, UnicodeDecodeError) as err:
        raise SourceError(type(err).__name__) from None  # the address carries the key
    try:
        data = json.loads(body)
    except ValueError:
        data = None
    if status == 200 and isinstance(data, dict) and data.get("ok"):
        return parse_tankerkoenig(data)
    said = data.get("message") if isinstance(data, dict) else None
    words = " ".join(str(said or f"HTTP {status}").split())[:200]
    raise Refused(words.replace(key, "***") if key else words, status)


async def tankerkoenig(tracker: Any, lat: float, lon: float, radius: int, force: bool) -> Answer:
    hass = tracker.hass
    key = str(tracker.opt(CONF_TANKERKOENIG_KEY) or "").strip()
    if key in ha_keys(hass):
        # the same key as Home Assistant's integration: its sensors are used, nothing is asked
        raise Held("ha_sensors")
    kept: dict[str, Any] = hass.data.setdefault(
        _TK,
        {"lat": None, "lon": None, "items": [], "at": None, "last": 0.0, "until": 0.0, "fails": 0},
    )
    now = time.time()
    covers = (
        kept["lat"] is not None and km((kept["lat"], kept["lon"]), lat, lon) + radius <= TK_RADIUS
    )

    def iso(moment: float) -> str:
        return datetime.fromtimestamp(moment, UTC).isoformat(timespec="seconds")

    def held() -> Held:
        state = "blocked" if kept.get("blocked") else "refused"
        return Held(state, iso(kept["until"]), kept.get("said"))

    if now < kept["until"]:  # refused a while ago: not asked again before then
        if kept["items"]:
            return Answer(kept["items"], kept["at"], True, held())
        raise held()
    if now - kept["last"] < TK_GAP:  # at most once every 5 minutes, wherever the map is
        if kept["items"] or covers:
            return Answer(kept["items"], kept["at"])
        raise Held(None, iso(kept["last"] + TK_GAP))
    kept["last"] = now
    try:
        items = await _list(hass, key, lat, lon)
    except Refused as err:
        kept["fails"] += 1
        wait = TK_WAITS[min(kept["fails"], len(TK_WAITS)) - 1]
        blocked = err.status in (429, 503) or any(w in err.said.casefold() for w in BLOCKED)
        kept.update(until=now + wait, said=err.said, blocked=blocked)
        _LOGGER.warning(
            "Tankerkönig not available: %s (HTTP %s); asked again in %d minutes",
            err.said,
            err.status,
            wait // 60,
        )
        if kept["items"]:
            return Answer(kept["items"], kept["at"], True, held())
        raise held() from None
    kept.update(
        lat=lat,
        lon=lon,
        items=items,
        at=dt_util.utcnow().isoformat(timespec="seconds"),
        fails=0,
        until=0.0,
        said=None,
        blocked=False,
    )
    return Answer(items, kept["at"])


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
                "address": text(street, attrs.get("city")),
                "lat": number(attrs.get("latitude")),
                "lon": number(attrs.get("longitude")),
                "open": None,
                "prices": {"e10": None, "e5": None, "diesel": None},
                "source": "home_assistant",
                "updated": None,
            },
        )
        station["prices"][fuel] = price(state.state)
        seen = getattr(state, "last_reported", state.last_updated).isoformat(timespec="seconds")
        station["updated"] = max(station["updated"] or seen, seen)
    return list(stations.values())


async def home_assistant(tracker: Any, lat: float, lon: float, radius: int, force: bool) -> Answer:
    own = ha_stations(tracker.hass)
    return Answer(
        [{**s, "price_at": s["updated"]} for s in own],
        min((s["updated"] for s in own if s["updated"]), default=None),
    )


PROVIDERS = (
    Provider(
        id="mobidata",
        kind="charger",
        countries=("DE",),
        name="MobiData BW",
        url="https://www.mobidata-bw.de/",
        license="per data set (AFIR feeds, Bundesnetzagentur CC BY 4.0)",
        attribution="MobiData BW (AFIR, Bundesnetzagentur)",
        around=mobidata,
        updates="live",
        prices=True,
        live=True,
    ),
    Provider(
        id="tankerkoenig",
        kind="fuel",
        countries=("DE",),
        name="Tankerkönig",
        url="https://creativecommons.tankerkoenig.de/",
        license="CC BY 4.0",
        attribution="Daten: Tankerkönig / MTS-K, CC BY 4.0",
        around=tankerkoenig,
        updates="live",
        key=CONF_TANKERKOENIG_KEY,
        key_required=True,
        prices=True,
    ),
    Provider(
        id="home_assistant",
        kind="fuel",
        countries=(),
        name="Home Assistant",
        url="https://www.home-assistant.io/integrations/tankerkoenig/",
        license="CC BY 4.0 (Tankerkönig)",
        attribution="Daten: Tankerkönig / MTS-K, CC BY 4.0",
        around=home_assistant,
        updates="as the integration",
        prices=True,
    ),
)
