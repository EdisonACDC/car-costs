"""Germany: MobiData BW (charging) and Tankerkönig (petrol), plus Home Assistant's own sensors."""

from __future__ import annotations

import logging
from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er

from ..const import CONF_TANKERKOENIG_KEY, DOMAIN
from .base import (
    CHARGER_TTL,
    FUEL_TTL,
    SLOW_TIMEOUT,
    TIMEOUT,
    Answer,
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


async def tankerkoenig(tracker: Any, lat: float, lon: float, radius: int, force: bool) -> Answer:
    hass = tracker.hass
    key = str(tracker.opt(CONF_TANKERKOENIG_KEY) or "").strip()

    async def fetch() -> list[Any]:
        data = await get_json(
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

    value, at = await cached(hass, ("fuel", lat, lon, radius), FUEL_TTL, fetch, force)
    return Answer(list(value), at)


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
