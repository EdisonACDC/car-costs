"""Italy: MIMIT "Osservaprezzi carburanti", the open data of the Ministry (IODL 2.0).

Two files a day, the prices as they were at 8 in the morning. The file of a day comes out the
next morning, at about a quarter to nine: read once a day after 9:30, never kept longer than a
day, and asked again every two hours while it is older than that (0.5.2b2: a file kept on the way,
or not yet out, kept the prices of a week before). Since 10 February 2026 the fields
are separated by "|"; the separator is read from the header, so the older ";" still works.
"""

from __future__ import annotations

import csv
import re
from collections.abc import Iterator
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

from homeassistant.core import HomeAssistant

from .base import Answer, Provider, SourceError, download, local_iso, number, price, text
from .national import National

PRICES = "https://www.mimit.gov.it/images/exportCSV/prezzo_alle_8.csv"
STATIONS = "https://www.mimit.gov.it/images/exportCSV/anagrafica_impianti_attivi.csv"
ZONE = "Europe/Rome"
# premium and special products are left out: they are not what the filters mean
GRADES = {"benzina": "e5", "gasolio": "diesel", "gpl": "lpg", "metano": "cng"}
TOO_OLD = timedelta(days=30)
OUT_AT = (9, 30)  # the morning's file is out by then (it usually comes at about 8:45)
NO_CACHE = {"Cache-Control": "no-cache", "Pragma": "no-cache"}


def read_csv(path: Path) -> tuple[str | None, Iterator[dict[str, str]]]:
    """(the day of the extraction, the rows). The first line says "Estrazione del ..."."""
    lines = path.read_text(encoding="utf-8-sig", errors="replace").splitlines()
    day = None
    while lines and not lines[0].startswith("idImpianto"):
        if found := re.search(r"\d{4}-\d{2}-\d{2}", lines.pop(0)):
            day = found[0]
    if not lines:
        raise SourceError("no header in the file")
    separator = "|" if "|" in lines[0] else ";"
    header = lines[0].split(separator)
    reader = csv.reader(lines[1:], delimiter=separator, quoting=csv.QUOTE_NONE)
    return day, (dict(zip(header, row, strict=False)) for row in reader)


def parse(prices_file: Path, stations_file: Path) -> tuple[list[Any], str | None]:
    day, rows = read_csv(prices_file)
    at = local_iso(f"{day} 08:00", "%Y-%m-%d %H:%M", ZONE) if day else None
    limit = (datetime.strptime(day, "%Y-%m-%d") if day else datetime.now()) - TOO_OLD
    found: dict[str, dict[str, dict[str, float]]] = {}
    for row in rows:
        grade = GRADES.get(str(row.get("descCarburante") or "").strip().casefold())
        value = price(row.get("prezzo"))
        if not grade or value is None:
            continue
        try:
            said = datetime.strptime(str(row.get("dtComu"))[:10], "%d/%m/%Y")
        except ValueError:
            continue
        if said < limit:
            continue
        kind = "self" if str(row.get("isSelf")).strip() == "1" else "served"
        kept = found.setdefault(row["idImpianto"], {}).setdefault(kind, {})
        kept[grade] = min(value, kept.get(grade, value))
    _day, stations = read_csv(stations_file)
    result = []
    for row in stations:
        known = found.get(row.get("idImpianto", ""))
        lat, lon = number(row.get("Latitudine")), number(row.get("Longitudine"))
        if not known or lat is None or lon is None or not (35 < lat < 48 and 6 < lon < 19):
            continue
        own, served = known.get("self", {}), known.get("served", {})
        brand = str(row.get("Bandiera") or "").strip()
        town = str(row.get("Comune") or "").strip().title()
        item = {
            "id": f"it{row['idImpianto']}",
            "name": (
                brand
                if brand and brand != "Pompe Bianche"
                else str(row.get("Nome Impianto") or row.get("Gestore") or "?")
            )[:80],
            "address": text(" ".join(str(row.get("Indirizzo") or "").split()).title(), town),
            "open": None,
            "prices": {**served, **own},  # self service first: it is what the filter compares
            "served": served if own else {},
            "source": "mimit",
            "price_at": at,
        }
        result.append((lat, lon, item))
    return result, at


async def fetch(hass: HomeAssistant, work: Path) -> None:
    await download(hass, PRICES, work / "prices.csv", NO_CACHE)
    await download(hass, STATIONS, work / "stations.csv", NO_CACHE)


def _out(now: float) -> datetime:
    """When the newest file came out: this morning after OUT_AT, else yesterday's."""
    local = datetime.fromtimestamp(now, ZoneInfo(ZONE))
    out = local.replace(hour=OUT_AT[0], minute=OUT_AT[1], second=0, microsecond=0)
    return out if local >= out else out - timedelta(days=1)


def due(fetched: float, now: float) -> bool:
    """Once a day, after the morning's file is out."""
    return fetched < _out(now).timestamp()


def behind(at: str | None, now: float) -> bool:
    """The kept prices are older than the newest file (of the day before it came out)."""
    if not at:
        return True
    try:
        day = datetime.fromisoformat(at).date()
    except ValueError:
        return True
    return day < _out(now).date() - timedelta(days=1)


DATA = National(
    "mimit",
    fetch,
    lambda work: parse(work / "prices.csv", work / "stations.csv"),
    due,
    behind,
    max_keep=24 * 3600,
)


async def mimit(tracker: Any, lat: float, lon: float, radius: int, force: bool) -> Answer:
    return await DATA.around(tracker.hass, lat, lon, radius)


PROVIDERS = (
    Provider(
        id="mimit",
        kind="fuel",
        countries=("IT",),
        name="MIMIT",
        url="https://www.mimit.gov.it/it/open-data/elenco-dataset/carburanti-prezzi-praticati-e-anagrafica-degli-impianti",
        license="IODL 2.0",
        attribution="Fonte: MIMIT, Osservaprezzi carburanti – IODL 2.0",
        around=mimit,
        updates="daily",
        prices=True,
    ),
)
