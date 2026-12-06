"""Finland: Fintraffic's national access point for charging (Digitraffic, CC BY 4.0)."""

from __future__ import annotations

import json
from collections.abc import Iterator
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from homeassistant.core import HomeAssistant

from . import ocpi
from .base import (
    SLOW_TIMEOUT,
    Answer,
    Provider,
    SourceError,
    charger,
    get_json,
    number,
    plug_name,
    text,
)
from .national import National

SERVICE = "https://afir.digitraffic.fi/api/charging-network/v1/"
HEADERS = {"Digitraffic-User": "CarCosts/HomeAssistant"}  # they ask applications to name themselves
PAGES = 80


def parse(
    locations: list[dict[str, Any]], tariffs: list[dict[str, Any]]
) -> Iterator[tuple[float, float, dict[str, Any]]]:
    prices = {str(t.get("id")): ocpi.tariff_price(t) for t in tariffs}
    for feature in locations:
        spot = (feature.get("geometry") or {}).get("coordinates") or []
        item = feature.get("properties") or {}
        if len(spot) < 2:
            continue
        lon, lat = number(spot[0]), number(spot[1])
        if lat is None or lon is None:
            continue
        connectors: list[tuple[str, float, bool]] = []
        ids: set[str] = set()
        evses = item.get("evses") or []
        for evse in evses:
            for c in evse.get("connectors") or []:
                connectors.append(
                    (
                        plug_name(str(c.get("standard") or "")),
                        round((number(c.get("maxElectricPower")) or 0) / 1000),
                        str(c.get("powerType")) == "DC",
                    )
                )
                ids.update(str(i) for i in c.get("tariffIds") or [])
        if not evses:
            continue
        operator = ((item.get("operator") or {}).get("details") or {}).get("name")
        address = item.get("address") or {}
        value, extra = ocpi.best(ids, prices)
        yield (
            lat,
            lon,
            charger(
                connectors,
                id=f"fi{item.get('id')}",
                name=str(item.get("name") or operator or "?")[:80],
                operator=operator,
                address=text(address.get("street"), address.get("city")),
                total=len(evses),
                free=None,
                price=value,
                extra_fees=extra,
                price_text=None,
                source="digitraffic",
            ),
        )


async def fetch(hass: HomeAssistant, work: Path) -> None:
    for what, key in (("locations", "features"), ("tariffs", "tariffs")):
        found: list[Any] = []
        cursor = None
        for _page in range(PAGES):
            data = await get_json(
                hass,
                SERVICE + what,
                {"cursor": cursor} if cursor else None,
                SLOW_TIMEOUT,
                HEADERS,
            )
            if not isinstance(data, dict) or not isinstance(data.get(key), list):
                raise SourceError("unexpected answer")
            found += data[key]
            cursor = (data.get("pagination") or {}).get("nextCursor")
            if not cursor:
                break
        path = work / f"{what}.json"
        await hass.async_add_executor_job(path.write_text, json.dumps(found), "utf-8")


def read(work: Path) -> tuple[Iterator[tuple[float, float, dict[str, Any]]], str]:
    locations, tariffs = (
        json.loads((work / f"{name}.json").read_text("utf-8")) for name in ("locations", "tariffs")
    )
    return parse(locations, tariffs), datetime.now(UTC).isoformat(timespec="seconds")


DATA = National("digitraffic", fetch, read, lambda fetched, now: now - fetched >= 6 * 3600)


async def digitraffic(tracker: Any, lat: float, lon: float, radius: int, force: bool) -> Answer:
    return await DATA.around(tracker.hass, lat, lon, radius)


PROVIDERS = (
    Provider(
        id="digitraffic",
        kind="charger",
        countries=("FI",),
        name="Digitraffic",
        url="https://www.digitraffic.fi/en/road-traffic/afir/",
        license="CC BY 4.0",
        attribution="Source: Fintraffic / digitraffic.fi, license CC 4.0 BY (adapted)",
        around=digitraffic,
        updates="kept for 6 hours",
        prices=True,
    ),
)
