"""The Netherlands: NDW's open data of charging points and tariffs (OCPI 2.2.1, CC0)."""

from __future__ import annotations

import gzip
import time
from collections.abc import Iterator
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from homeassistant.core import HomeAssistant

from . import ocpi
from .base import Answer, Provider, charger, download, number, plug_name, text
from .national import National, json_array

LOCATIONS = "https://opendata.ndw.nu/charging_point_locations_ocpi.json.gz"
TARIFFS = "https://opendata.ndw.nu/charging_point_tariffs_ocpi.json.gz"
LIVE_FOR = 30 * 60  # older than this, nobody knows what is free


def read_tariffs(path: Path) -> dict[str, ocpi.Price]:
    now = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%S")
    result = {}
    with gzip.open(path, "rt", encoding="utf-8") as handle:
        for item in json_array(handle):
            if str(item.get("end_date_time") or "9") < now:
                continue
            found = ocpi.tariff_price(item)
            if found[0] is not None:
                result[str(item.get("id"))] = found
    return result


def read_locations(
    path: Path, tariffs: dict[str, ocpi.Price]
) -> Iterator[tuple[float, float, dict[str, Any]]]:
    with gzip.open(path, "rt", encoding="utf-8") as handle:
        for item in json_array(handle):
            where = item.get("coordinates") or {}
            lat, lon = number(where.get("latitude")), number(where.get("longitude"))
            if lat is None or lon is None or item.get("publish") is False:
                continue
            connectors: list[tuple[str, float, bool]] = []
            statuses: list[str] = []
            ids: set[str] = set()
            for evse in item.get("evses") or []:
                status = str(evse.get("status") or "").upper()
                if status == "REMOVED":
                    continue
                statuses.append(status)
                for c in evse.get("connectors") or []:
                    connectors.append(
                        (
                            plug_name(str(c.get("standard") or "")),
                            round((number(c.get("max_electric_power")) or 0) / 1000),
                            str(c.get("power_type")) == "DC",
                        )
                    )
                    ids.update(str(i) for i in c.get("tariff_ids") or [])
            if not statuses:
                continue
            operator = (item.get("operator") or {}).get("name")
            value, extra = ocpi.best(ids, tariffs)
            known = [s for s in statuses if s not in ("UNKNOWN", "")]
            yield (
                lat,
                lon,
                charger(
                    connectors,
                    id=f"nl{item.get('id')}",
                    name=str(item.get("name") or operator or item.get("address") or "?")[:80],
                    operator=operator,
                    address=text(item.get("address"), item.get("city")),
                    total=len(statuses),
                    free=known.count("AVAILABLE") if known else None,
                    price=value,
                    extra_fees=extra,
                    price_text=None,
                    source="ndw",
                ),
            )


async def fetch(hass: HomeAssistant, work: Path) -> None:
    await download(hass, TARIFFS, work / "tariffs.gz")
    await download(hass, LOCATIONS, work / "locations.gz")


def parse(work: Path) -> tuple[Iterator[tuple[float, float, dict[str, Any]]], str]:
    at = datetime.now(UTC).isoformat(timespec="seconds")
    return read_locations(work / "locations.gz", read_tariffs(work / "tariffs.gz")), at


DATA = National("ndw", fetch, parse, lambda fetched, now: now - fetched >= 3 * 3600)


async def ndw(tracker: Any, lat: float, lon: float, radius: int, force: bool) -> Answer:
    answer = await DATA.around(tracker.hass, lat, lon, radius)
    meta = DATA.state(tracker.hass)["meta"] or {}
    if time.time() - meta.get("fetched", 0) > LIVE_FOR:
        answer.items = [{**c, "free": None} for c in answer.items]
    return answer


PROVIDERS = (
    Provider(
        id="ndw",
        kind="charger",
        countries=("NL",),
        name="NDW",
        url="https://opendata.ndw.nu/",
        license="CC0 1.0",
        attribution="NDW open data (CC0)",
        around=ndw,
        updates="every few minutes (kept for 3 hours)",
        prices=True,
        live=True,
    ),
)
