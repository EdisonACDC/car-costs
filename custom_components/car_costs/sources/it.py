"""Italy: MIMIT "Osservaprezzi carburanti", the open data of the Ministry (IODL 2.0).

Two files a day, the prices as they were at 8 in the morning. The file of a day comes out the
next morning, between 8 and 10: read once a day from 8, never kept longer than a day, and while
it is older than yesterday's asked again every hour until noon, with If-Modified-Since, so an
unchanged file is not downloaded again (0.5.2: a file kept on the way, or not yet out, kept the
prices of a week before). The day shown is the day of the extraction.
"""

from __future__ import annotations

import csv
import json
import re
from collections.abc import Iterator
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

from homeassistant.core import HomeAssistant

from .base import (
    Answer,
    NotModified,
    Provider,
    SourceError,
    download,
    local_iso,
    number,
    price,
    text,
)
from .national import National, Unchanged, read_meta

PRICES = "https://www.mimit.gov.it/images/exportCSV/prezzo_alle_8.csv"
STATIONS = "https://www.mimit.gov.it/images/exportCSV/anagrafica_impianti_attivi.csv"
ZONE = "Europe/Rome"
# premium and special products are left out: they are not what the filters mean
GRADES = {"benzina": "e5", "gasolio": "diesel", "gpl": "lpg", "metano": "cng"}
TOO_OLD = timedelta(days=30)
OUT_AT = (8, 0)  # the morning's file comes out between 8 and 10
UNTIL = 12  # an old file is asked again every hour until noon
VERSION = 2  # 0.5.3: the day of the extraction, without an hour


def day_of(at: str | None) -> str | None:
    """The day of the extraction, said without an hour: also for data kept by 0.5.2b2 or
    earlier ("…T08:00"), that the map showed as "Prezzi di 10 dic alle 08:00"."""
    if not at:
        return at
    try:
        found = datetime.fromisoformat(at)
    except ValueError:
        return at
    return local_iso(found.date().isoformat(), "%Y-%m-%d", ZONE)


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
    at = local_iso(day, "%Y-%m-%d", ZONE) if day else None  # the day of the extraction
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
    kept = await hass.async_add_executor_job(read_meta, DATA.path(hass))
    same = kept is not None and int(kept.get("version") or 1) == VERSION
    try:
        modified = await download(
            hass,
            PRICES,
            work / "prices.csv",
            NO_CACHE,
            since=kept.get("modified") if same and kept else None,
        )
    except NotModified:
        raise Unchanged from None
    await download(hass, STATIONS, work / "stations.csv", NO_CACHE)
    if modified:
        text = json.dumps({"modified": modified})
        await hass.async_add_executor_job((work / "meta.json").write_text, text, "utf-8")


def _out(now: float) -> datetime:
    """When the newest file came out: this morning after OUT_AT, else yesterday's."""
    local = datetime.fromtimestamp(now, ZoneInfo(ZONE))
    out = local.replace(hour=OUT_AT[0], minute=OUT_AT[1], second=0, microsecond=0)
    return out if local >= out else out - timedelta(days=1)


def due(fetched: float, now: float) -> bool:
    """Once a day, after the morning's file is out."""
    return fetched < _out(now).timestamp()


def behind(at: str | None, now: float) -> bool:
    """Worth asking again: before noon, the kept extraction is older than yesterday's."""
    local = datetime.fromtimestamp(now, ZoneInfo(ZONE))
    if local.hour >= UNTIL:
        return False
    if not at:
        return True
    try:
        day = datetime.fromisoformat(at).date()
    except ValueError:
        return True
    return day < local.date() - timedelta(days=1)


DATA = National(
    "mimit",
    fetch,
    lambda work: parse(work / "prices.csv", work / "stations.csv"),
    due,
    behind,
    max_keep=24 * 3600,
    retry=3600,
    shown=day_of,
    version=VERSION,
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
