"""Germany: the register of public charging points of the Bundesnetzagentur (CC BY 4.0).

The official list of every operator that has completed its notification, published as one CSV
file. Static: no availability and no prices. The file's name carries its date, so its address is
read from the Bundesnetzagentur's page; it is looked at once a day at most, and downloaded only
when there is a newer one. Nothing about the user's position leaves Home Assistant.
"""

from __future__ import annotations

import csv
import re
from pathlib import Path
from typing import Any

import aiohttp
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .base import (
    TIMEOUT,
    USER_AGENT,
    Answer,
    Provider,
    SourceError,
    charger,
    download,
    evse_key,
    number,
    text,
)
from .evse import make as make_point
from .national import National, Unchanged, read_meta

PAGE = (
    "https://www.bundesnetzagentur.de/DE/Fachthemen/ElektrizitaetundGas/E-Mobilitaet/"
    "Ladesaeulenkarte/start.html"
)
FILE = re.compile(
    r"https://data\.bundesnetzagentur\.de/[\w./-]*Ladesaeulenregister_BNetzA_"
    r"(\d{4}-\d{2}-\d{2})\.csv"
)
FIRST_COLUMN = "Ladeeinrichtungs-ID"
UPDATED = re.compile(r"Letzte Aktualisierung vom:\s*(\d{2})\.(\d{2})\.(\d{4})")
POINTS = 6  # the file has columns for this many points of one device


def find_file(page: str) -> tuple[str, str]:
    """(address of the newest CSV file the page links to, its date)."""
    found = max(FILE.finditer(page), key=lambda m: m[1], default=None)
    if found is None:
        raise SourceError("no file on the page")
    return found[0], found[1]


def plug(written: str) -> tuple[str, bool]:
    """(plug, whether DC) from a name as the register writes it."""
    low = written.casefold()
    dc = low.startswith("dc")
    for word, name in (
        ("chademo", "CHAdeMO"),
        ("megawatt", "MCS"),
        ("combo", "CCS"),
        ("ccs", "CCS"),
        ("schuko", "Schuko"),
        ("typ 2", "Type 2"),
        ("typ 1", "Type 1"),
        ("tesla", "Tesla"),
        ("cee", "CEE"),
    ):
        if word in low:
            return name, dc
    return written.split(" ", 1)[-1][:20] or "?", dc


def _evse_column(row: dict[str, str], i: int) -> str | None:
    """The EVSE ID of the device's point i ("EVSE-ID1", however the file spells the column)."""
    for column, value in row.items():
        name = (column or "").upper().replace("_", "-").replace(" ", "")
        if name.startswith("EVSE") and name.endswith(str(i)) and not name[-2:-1].isdigit():
            return value
    return None


def _points(row: dict[str, str]) -> list[dict[str, Any]]:
    """The device's charge points: each with its plugs and, where the file has it, its ID."""
    whole = number(row.get("Nennleistung Ladeeinrichtung [kW]")) or 0.0
    result = []
    for i in range(1, POINTS + 1):
        kinds = [k.strip() for k in (row.get(f"Steckertypen{i}") or "").split(";") if k.strip()]
        powers = [number(p) for p in (row.get(f"Nennleistung Stecker{i}") or "").split(";")]
        plugs: list[tuple[str, float | None, bool]] = []
        for at, written in enumerate(kinds):
            name, dc = plug(written)
            kw = powers[min(at, len(powers) - 1)] if powers else None
            plugs.append((name, round(kw or whole), dc))
        if plugs:
            result.append(make_point(_evse_column(row, i), plugs))
    return result


def _connectors(row: dict[str, str]) -> list[tuple[str, float, bool]]:
    return [(p["type"], p["kw"] or 0.0, p["dc"]) for point in _points(row) for p in point["plugs"]]


def _encoding(path: Path) -> str:
    with path.open("rb") as handle:
        head = handle.read(4096)
    try:
        head.decode("utf-8")
    except UnicodeDecodeError as err:
        if err.start < len(head) - 4:  # not just a letter cut in two at the end
            return "cp1252"
    return "utf-8-sig"


def read_register(path: Path) -> tuple[list[tuple[float, float, dict[str, Any]]], str | None]:
    """One line per device; the devices of an operator at one address are one station."""
    stations: dict[tuple[str, ...], dict[str, Any]] = {}
    at: str | None = None
    with path.open(encoding=_encoding(path), errors="replace", newline="") as handle:
        lines = csv.reader(handle, delimiter=";")
        header: list[str] = []
        for line in lines:
            if line and line[0].strip() == FIRST_COLUMN:
                header = [column.strip() for column in line]
                break
            if line and (said := UPDATED.search(line[0])):
                at = f"{said[3]}-{said[2]}-{said[1]}"
        if not header:
            raise SourceError("no column names")
        for line in lines:
            row = dict(zip(header, line, strict=False))
            lat, lon = number(row.get("Breitengrad")), number(row.get("Längengrad"))
            if lat is None or lon is None or not (-90 <= lat <= 90 and -180 <= lon <= 180):
                continue
            operator = " ".join((row.get("Betreiber") or "").split())
            street = " ".join(f"{row.get('Straße') or ''} {row.get('Hausnummer') or ''}".split())
            post = (row.get("Postleitzahl") or "").strip()
            spot = (street.casefold(), post) if street else (f"{lat:.4f}", f"{lon:.4f}")
            key = (operator.casefold(), *spot)
            station = stations.get(key)
            if station is None:
                shown = " ".join((row.get("Anzeigename (Karte)") or "").split())
                station = stations[key] = {
                    "lat": lat,
                    "lon": lon,
                    "id": (row.get(FIRST_COLUMN) or "").strip(),
                    "name": shown or operator or street or "?",
                    "operator": operator or None,
                    "address": text(street, (row.get("Ort") or "").strip()),
                    "points": 0,
                    "connectors": [],
                    "point_list": [],
                    "evse": set(),
                }
            connectors = _connectors(row)
            station["point_list"] += _points(row)
            for column, written in row.items():
                if column and column.upper().replace("_", "-").startswith("EVSE"):
                    station["evse"] |= {
                        k for one in str(written or "").split(";") if (k := evse_key(one))
                    }
            station["points"] += int(number(row.get("Anzahl Ladepunkte")) or 0) or 1
            station["connectors"] += connectors
    rows = [
        (
            s["lat"],
            s["lon"],
            charger(
                s["connectors"],
                id=f"bna{s['id']}",
                name=s["name"][:80],
                operator=s["operator"],
                address=s["address"],
                total=s["points"],
                free=None,
                price=None,
                extra_fees=False,
                price_text=None,
                source="bnetza",
                points=s["point_list"],
                **({"evse": sorted(s["evse"])} if s["evse"] else {}),
            ),
        )
        for s in stations.values()
    ]
    return rows, at


async def _page(hass: HomeAssistant) -> str:
    session = async_get_clientsession(hass)
    try:
        async with session.get(PAGE, headers={"User-Agent": USER_AGENT}, timeout=TIMEOUT) as answer:
            if answer.status != 200:
                raise SourceError(f"HTTP {answer.status}")
            return await answer.text()
    except (aiohttp.ClientError, TimeoutError, UnicodeDecodeError) as err:
        raise SourceError(type(err).__name__) from None


async def fetch_register(hass: HomeAssistant, work: Path) -> None:
    url, day = find_file(await _page(hass))
    kept = await hass.async_add_executor_job(read_meta, DATA.path(hass))
    if kept and kept.get("at") and kept["at"] >= day:
        raise Unchanged
    await download(hass, url, work / "register.csv")


DATA = National(
    "ladesaeulenregister",
    fetch_register,
    lambda work: read_register(work / "register.csv"),
    lambda fetched, now: now - fetched >= 24 * 3600,
)


async def register(tracker: Any, lat: float, lon: float, radius: int, force: bool) -> Answer:
    return await DATA.around(tracker.hass, lat, lon, radius)


PROVIDERS = (
    Provider(
        id="ladesaeulenregister",
        kind="charger",
        countries=("DE",),
        name="Ladesäulenregister (BNetzA)",
        url=PAGE,
        license="CC BY 4.0",
        attribution="Bundesnetzagentur.de, CC BY 4.0",
        around=register,
        updates="about monthly",
    ),
)
