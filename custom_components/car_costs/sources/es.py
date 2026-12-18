"""Spain: the Ministry's REST service of fuel prices (reuse allowed, source to be named).

The prices are asked province by province. Which provinces lie around a position is read from an
index made from the whole country's list, renewed once a month.
"""

from __future__ import annotations

import asyncio
import json
from pathlib import Path
from typing import Any

from homeassistant.core import HomeAssistant

from .base import (
    SLOW_TIMEOUT,
    TZ_MADRID,
    Answer,
    Provider,
    SourceError,
    area,
    download,
    get_json,
    km,
    local_iso,
    number,
    patient,
    price,
    text,
)
from .national import National

SERVICE = (
    "https://energia.serviciosmin.gob.es/ServiciosRESTCarburantes/PreciosCarburantes/"
    "EstacionesTerrestres/"
)
ZONE = TZ_MADRID
GRADES = {
    "Precio Gasolina 95 E10": "e10",
    "Precio Gasolina 95 E5": "e5",
    "Precio Gasolina 98 E5": "p98",
    "Precio Gasoleo A": "diesel",
    "Precio Gases licuados del petróleo": "lpg",
    "Precio Gas Natural Comprimido": "cng",
}
TTL = 30 * 60  # the service renews its file every half hour
PROVINCES = 4


def _where(row: dict[str, Any]) -> tuple[float, float] | None:
    lat, lon = number(row.get("Latitud")), number(row.get("Longitud (WGS84)"))
    if lat is None or lon is None or not (27 < lat < 44.5 and -19 < lon < 5):
        return None
    return lat, lon


def parse(data: dict[str, Any]) -> list[dict[str, Any]]:
    rows = data.get("ListaEESSPrecio") if isinstance(data, dict) else None
    if not isinstance(rows, list):
        raise SourceError("unexpected answer")
    at = local_iso(str(data.get("Fecha")), "%d/%m/%Y %H:%M:%S", ZONE)
    result = []
    for row in rows:
        spot = _where(row)
        if not spot or row.get("Tipo Venta") == "R":  # not for the public
            continue
        prices = {g: v for field, g in GRADES.items() if (v := price(row.get(field))) is not None}
        if not prices:
            continue
        result.append(
            {
                "id": f"es{row.get('IDEESS')}",
                "name": str(row.get("Rótulo") or "?")[:80],
                "address": text(str(row.get("Dirección") or "").title(), row.get("Municipio")),
                "lat": spot[0],
                "lon": spot[1],
                "open": None,
                "prices": prices,
                "source": "geoportal_es",
                "price_at": at,
            }
        )
    return result


def parse_index(path: Path) -> list[tuple[float, float, dict[str, Any]]]:
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    return [
        (spot[0], spot[1], {"p": str(row["IDProvincia"])})
        for row in data.get("ListaEESSPrecio") or []
        if (spot := _where(row)) and row.get("IDProvincia")
    ]


async def fetch_index(hass: HomeAssistant, work: Path) -> None:
    await download(hass, SERVICE, work / "all.json", {"Accept": "application/json"})


INDEX = National(
    "es_provinces",
    fetch_index,
    lambda work: (parse_index(work / "all.json"), None),
    lambda fetched, now: now - fetched >= 30 * 24 * 3600,
)


async def _province(hass: HomeAssistant, code: str, force: bool) -> Answer:
    async def ask() -> list[dict[str, Any]]:
        return parse(
            await get_json(hass, f"{SERVICE}FiltroProvincia/{code}", patience=SLOW_TIMEOUT)
        )

    async def fetch() -> tuple[list[Any], bool, bool]:
        return await patient(ask), True, False

    return await area(hass, f"es{code}", 0.0, 0.0, 0, fetch, force, TTL)


async def geoportal(tracker: Any, lat: float, lon: float, radius: int, force: bool) -> Answer:
    hass = tracker.hass
    index = (await INDEX.around(hass, lat, lon, radius + 3)).items
    nearest: dict[str, float] = {}
    for item in index:
        away = km((lat, lon), item["lat"], item["lon"])
        nearest[item["p"]] = min(away, nearest.get(item["p"], away))
    wanted = sorted(nearest, key=lambda p: nearest[p])[:PROVINCES]
    if not wanted:
        return Answer([])
    answers = await asyncio.gather(
        *(_province(hass, p, force) for p in wanted), return_exceptions=True
    )
    good = [a for a in answers if isinstance(a, Answer)]
    if not good:
        raise SourceError("no province answered")
    items = [s for a in good for s in a.items if km((lat, lon), s["lat"], s["lon"]) <= radius + 1]
    return Answer(
        items,
        min((s["price_at"] for s in items if s["price_at"]), default=None),
        any(a.stale for a in good) or len(good) < len(answers),
    )


PROVIDERS = (
    Provider(
        id="geoportal_es",
        kind="fuel",
        countries=("ES",),
        name="Geoportal Gasolineras",
        url="https://datos.gob.es/es/catalogo/e05068001-precio-de-carburantes-en-las-gasolineras-espanolas",
        license="Ley 37/2007, source to be named",
        attribution="Fuente: Ministerio (España), Precios de carburantes en gasolineras",
        around=geoportal,
        updates="every 30 minutes",
        prices=True,
    ),
)
