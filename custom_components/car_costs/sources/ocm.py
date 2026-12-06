"""Open Charge Map: the fallback everywhere, with the user's free key."""

from __future__ import annotations

import logging
from typing import Any

from ..const import CONF_OCM_KEY
from .base import MAX_CHARGERS, Answer, Provider, SourceError, area, charger, get_json, number, text

_LOGGER = logging.getLogger(__name__)
OCM = "https://api.openchargemap.io/v3/poi"
BAD_KEYS = (
    "car_costs_bad_keys"  # hass.data: {source: the key the source refused}, until the restart
)


def _credit(item: dict[str, Any]) -> str:
    """Who gave this point to Open Charge Map, and under which licence."""
    provider = item.get("DataProvider") or {}
    parts = [str(provider.get("Title") or "").strip(), str(provider.get("License") or "").strip()]
    return " · ".join(p for p in parts if p)[:200] or "openchargemap.org"


def parse_ocm(items: list[dict[str, Any]]) -> list[dict[str, Any]]:
    result = []
    for item in items:
        info = item.get("AddressInfo") or {}
        lat, lon = number(info.get("Latitude")), number(info.get("Longitude"))
        if lat is None or lon is None:
            continue
        status = item.get("StatusType") or {}
        if status.get("IsOperational") is False:
            continue
        connectors: list[tuple[str, float, bool]] = []
        for c in item.get("Connections") or []:
            one = (
                str((c.get("ConnectionType") or {}).get("Title") or "?")[:20],
                round(number(c.get("PowerKW")) or 0),
                c.get("CurrentTypeID") == 30,
            )
            connectors += [one] * max(1, min(40, int(number(c.get("Quantity")) or 1)))
        operator = (item.get("OperatorInfo") or {}).get("Title")
        result.append(
            charger(
                connectors,
                id=f"ocm{item.get('ID')}",
                name=str(info.get("Title") or operator or "?")[:80],
                operator=operator,
                address=text(info.get("AddressLine1"), info.get("Town")),
                lat=lat,
                lon=lon,
                total=len(connectors),
                free=None,
                price=None,
                extra_fees=False,
                price_text=str(item.get("UsageCost") or "")[:80] or None,  # free text
                source="openchargemap",
                country=(info.get("Country") or {}).get("ISOCode"),
                credit=_credit(item),
            )
        )
    return result


async def openchargemap(tracker: Any, lat: float, lon: float, radius: int, force: bool) -> Answer:
    hass = tracker.hass
    key = str(tracker.opt(CONF_OCM_KEY) or "").strip()  # the spaces around it are not part of it
    if not key or refused(hass, key):  # no key, or one that was refused: nothing is asked
        return Answer([])

    async def fetch() -> tuple[list[Any], bool, bool]:
        data = await get_json(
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
        items = parse_ocm(data)
        return items, len(items) < MAX_CHARGERS, False

    try:
        return await area(hass, "openchargemap", lat, lon, radius, fetch, force)
    except SourceError as err:
        if str(err) not in ("HTTP 401", "HTTP 403"):
            raise
        # the key is there but not valid: written once, the source stays off until the restart
        _LOGGER.warning(
            "Open Charge Map ha rifiutato la chiave (%s): chiave OCM non valida, fonte spenta "
            "fino al riavvio",
            err,
        )
        hass.data.setdefault(BAD_KEYS, {})["openchargemap"] = key
        return Answer([])


def refused(hass: Any, key: str) -> bool:
    """The key was refused (HTTP 401 or 403) since the restart."""
    return bool(key) and hass.data.get(BAD_KEYS, {}).get("openchargemap") == key


PROVIDERS = (
    Provider(
        id="openchargemap",
        kind="charger",
        countries=(),
        name="Open Charge Map",
        url="https://openchargemap.org/",
        license="per data provider (mostly CC BY 4.0)",
        attribution="© Open Charge Map contributors and their data providers",
        around=openchargemap,
        updates="live",
        key=CONF_OCM_KEY,
        key_required=True,
    ),
)
