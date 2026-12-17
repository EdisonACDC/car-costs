"""Portugal (mainland): DGEG "Preços dos Combustíveis Online".

The site allows free use of the prices if DGEG is named, the time of each price's last update is
shown and the information is reproduced faithfully.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from homeassistant.core import HomeAssistant

from .base import (
    TZ_LISBON,
    Answer,
    Provider,
    SourceError,
    download,
    local_iso,
    number,
    price,
    text,
)
from .national import National

SERVICE = (
    "https://precoscombustiveis.dgeg.gov.pt/api/PrecoComb/PesquisarPostos"
    "?idsTiposComb=3201%2C3400%2C2101%2C1120&qtdPorPagina=20000&pagina=1"
)
ZONE = TZ_LISBON
GRADES = {
    "gasolina simples 95": "e5",
    "gasolina 98": "p98",
    "gasóleo simples": "diesel",
    "gpl auto": "lpg",
}


def parse(path: Path) -> list[tuple[float, float, dict[str, Any]]]:
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    rows = data.get("resultado") if isinstance(data, dict) else None
    if not isinstance(rows, list):
        raise SourceError("unexpected answer")
    stations: dict[Any, dict[str, Any]] = {}
    for row in rows:
        grade = GRADES.get(str(row.get("Combustivel") or "").strip().casefold())
        value = price(row.get("Preco"))
        lat, lon = number(row.get("Latitude")), number(row.get("Longitude"))
        if not grade or value is None or lat is None or lon is None:
            continue
        if not (36.5 < lat < 42.5 and -10 < lon < -6):
            continue
        station = stations.setdefault(
            row.get("Id"),
            {
                "id": f"pt{row.get('Id')}",
                "name": " ".join(str(row.get("Nome") or row.get("Marca") or "?").split())[:80],
                "address": text(row.get("Morada"), row.get("Localidade")),
                "lat": lat,
                "lon": lon,
                "open": None,
                "prices": {},
                "source": "dgeg",
                "price_at": None,
            },
        )
        station["prices"][grade] = value
        said = local_iso(str(row.get("DataAtualizacao")), "%Y-%m-%d %H:%M", ZONE)
        if said:  # the oldest of the shown prices: never claim more than is known
            station["price_at"] = min(station["price_at"] or said, said)
    return [(s["lat"], s["lon"], s) for s in stations.values()]


async def fetch(hass: HomeAssistant, work: Path) -> None:
    await download(hass, SERVICE, work / "pt.json", {"Accept": "application/json"})


DATA = National(
    "dgeg",
    fetch,
    lambda work: (parse(work / "pt.json"), None),
    lambda fetched, now: now - fetched >= 6 * 3600,
    max_keep=24 * 3600,
)


async def dgeg(tracker: Any, lat: float, lon: float, radius: int, force: bool) -> Answer:
    answer = await DATA.around(tracker.hass, lat, lon, radius)
    answer.at = min((s["price_at"] for s in answer.items if s["price_at"]), default=None)
    return answer


PROVIDERS = (
    Provider(
        id="dgeg",
        kind="fuel",
        countries=("PT",),
        name="DGEG",
        url="https://precoscombustiveis.dgeg.gov.pt/",
        license="free use, naming DGEG and the time of the last update",
        attribution="Fonte: DGEG – Direção-Geral de Energia e Geologia",
        around=dgeg,
        updates="as stations report",
        prices=True,
    ),
)
