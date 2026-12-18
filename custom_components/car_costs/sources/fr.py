"""France: petrol prices (flux instantané v2) and the consolidated register of charging points.

Both under the Licence Ouverte (Etalab). The petrol prices are asked for the circle only. The
register of charging points has no geographic service, so the whole file is kept and renewed
once a week; it is static: no availability, and prices only where an operator wrote them as text.
"""

from __future__ import annotations

import csv
import re
from collections.abc import Iterator
from functools import partial
from pathlib import Path
from typing import Any

from homeassistant.core import HomeAssistant

from .base import (
    FUEL_TTL,
    TZ_PARIS,
    Answer,
    Provider,
    SourceError,
    area,
    charger,
    download,
    get_json,
    local_iso,
    number,
    patient,
    price,
    text,
)
from .national import National

FUEL = (
    "https://data.economie.gouv.fr/api/explore/v2.1/catalog/datasets/"
    "prix-des-carburants-en-france-flux-instantane-v2/records"
)
IRVE = "https://www.data.gouv.fr/api/1/datasets/r/4ca78c71-4ea4-475d-bd3a-d4aef88f7bf8"
ZONE = TZ_PARIS
KEPT = (
    "nom_operateur",
    "nom_enseigne",
    "nom_station",
    "adresse_station",
    "gratuit",
    "tarification",
    "date_maj",
)
ID_NAME = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}")  # a "name" that is only a number
GRADES = {"e10": "e10", "sp95": "e5", "sp98": "p98", "gazole": "diesel", "gplc": "lpg"}
PAGES = 5


# ------------------------------------------------------------------- petrol
def parse_fuel(items: list[dict[str, Any]]) -> list[dict[str, Any]]:
    result = []
    for item in items:
        where = item.get("geom") or {}
        lat, lon = number(where.get("lat")), number(where.get("lon"))
        if lat is None or lon is None:
            continue
        prices, times = {}, []
        for field, grade in GRADES.items():
            if (value := price(item.get(f"{field}_prix"))) is None:
                continue
            prices[grade] = value
            if said := str(item.get(f"{field}_maj") or "")[:19]:
                times.append(said)
        if not prices:
            continue
        town = str(item.get("ville") or "").strip().title()
        street = " ".join(str(item.get("adresse") or "").split()).title()
        result.append(
            {
                "id": f"fr{item.get('id')}",
                # the file has no brands: the town and street are what the station is called
                "name": text(town, street)[:80] or "?",
                "address": text(street, town),
                "lat": lat,
                "lon": lon,
                "open": None,
                "prices": prices,
                "source": "prix_carburants",
                # local time, although it is written with +00:00
                "price_at": local_iso(max(times), "%Y-%m-%dT%H:%M:%S", ZONE) if times else None,
            }
        )
    return result


async def prix_carburants(tracker: Any, lat: float, lon: float, radius: int, force: bool) -> Answer:
    hass = tracker.hass

    async def ask(page: int) -> dict[str, Any]:
        data = await get_json(
            hass,
            FUEL,
            {
                "where": f"within_distance(geom, geom'POINT({lon} {lat})', {radius + 1}km)",
                "limit": 100,
                "offset": page * 100,
            },
        )
        if not isinstance(data, dict) or not isinstance(data.get("results"), list):
            raise SourceError("unexpected answer")
        return data

    async def fetch() -> tuple[list[Any], bool, bool]:
        found: list[dict[str, Any]] = []
        total = 0
        for page in range(PAGES):
            data = await patient(partial(ask, page))
            found += data["results"]
            total = int(data.get("total_count") or 0)
            if len(found) >= total:
                break
        return parse_fuel(found), len(found) >= total, False

    return await area(hass, "prix_carburants", lat, lon, radius, fetch, force, FUEL_TTL)


# ----------------------------------------------------------------- charging
def _yes(value: Any) -> bool:
    return str(value).strip().casefold() in ("true", "1")


def parse_irve(path: Path) -> Iterator[tuple[float, float, dict[str, Any]]]:
    """One line per charging point; the points of a station are put together."""
    stations: dict[str, dict[str, Any]] = {}
    with path.open(encoding="utf-8-sig", errors="replace", newline="") as handle:
        for row in csv.DictReader(handle):
            lat = number(row.get("consolidated_latitude"))
            lon = number(row.get("consolidated_longitude"))
            if lat is None or lon is None:
                continue
            key = str(row.get("id_station_itinerance") or "")
            if not key or key.casefold().startswith("non"):
                key = f"{lat:.5f},{lon:.5f}"
            station = stations.get(key)
            if station is None:  # only what is needed: the file has hundreds of thousands of lines
                kept = {name: row.get(name) for name in KEPT}
                station = stations[key] = {"lat": lat, "lon": lon, "row": kept, "points": {}}
            kw = number(row.get("puissance_nominale")) or 0.0
            if kw > 1000:
                kw /= 1000  # written in watts
            plugs = []
            if _yes(row.get("prise_type_combo_ccs")):
                plugs.append(("CCS", round(kw), True))
            if _yes(row.get("prise_type_chademo")):
                plugs.append(("CHAdeMO", round(kw), True))
            dc = bool(plugs)
            if _yes(row.get("prise_type_2")):
                plugs.append(("Type 2", round(min(kw, 22) if dc else kw), False))
            if _yes(row.get("prise_type_ef")):
                plugs.append(("Schuko", round(min(kw, 4)), False))
            point = row.get("id_pdc_itinerance") or f"{len(station['points'])}"
            station["points"][point] = plugs
    for key, station in stations.items():
        row = station["row"]
        operator = str(row.get("nom_enseigne") or row.get("nom_operateur") or "").strip() or None
        free = _yes(row.get("gratuit"))
        name = str(row.get("nom_station") or "").strip()
        if ID_NAME.search(name):
            name = ""
        said = " ".join(str(row.get("tarification") or "").split())[:80]
        yield (
            station["lat"],
            station["lon"],
            charger(
                [plug for plugs in station["points"].values() for plug in plugs],
                id=f"irve{key}",
                name=(name or operator or "?")[:80],
                operator=operator,
                address=text(row.get("adresse_station"))[:120],
                total=len(station["points"]),
                free=None,
                price=None,
                extra_fees=False,
                price_text=said or ("gratuit" if free else None),
                source="irve",
                price_at=local_iso(str(row.get("date_maj")), "%Y-%m-%d", ZONE),
            ),
        )


async def fetch_irve(hass: HomeAssistant, work: Path) -> None:
    await download(hass, IRVE, work / "irve.csv")


DATA = National(
    "irve",
    fetch_irve,
    lambda work: (parse_irve(work / "irve.csv"), None),
    lambda fetched, now: now - fetched >= 7 * 24 * 3600,
)


async def irve(tracker: Any, lat: float, lon: float, radius: int, force: bool) -> Answer:
    return await DATA.around(tracker.hass, lat, lon, radius)


PROVIDERS = (
    Provider(
        id="prix_carburants",
        kind="fuel",
        countries=("FR",),
        name="Prix des carburants",
        url="https://www.data.gouv.fr/datasets/prix-des-carburants-en-france-flux-instantane-v2-amelioree",
        license="Licence Ouverte 2.0",
        attribution="Prix des carburants, data.economie.gouv.fr – Licence Ouverte 2.0",
        around=prix_carburants,
        updates="every 10 minutes",
        prices=True,
    ),
    Provider(
        id="irve",
        kind="charger",
        countries=("FR",),
        name="IRVE",
        url="https://www.data.gouv.fr/datasets/beta-bases-nationales-des-points-de-recharge-pour-vehicules-electriques-en-france-irve",
        license="Licence Ouverte 2.0",
        attribution="Base nationale IRVE, transport.data.gouv.fr – Licence Ouverte 2.0",
        around=irve,
        updates="daily (kept for a week)",
    ),
)
