"""0.5.0b3: the register of the Bundesnetzagentur, and one list out of three sources."""

from __future__ import annotations

import re
import time
from pathlib import Path

import pytest
from homeassistant.core import HomeAssistant

from custom_components.car_costs import places, sources
from custom_components.car_costs.sources import bnetza, national
from custom_components.car_costs.sources.base import SourceError

from .test_auto_charge import _car, _charge, _settle
from .test_car_costs import BASE, _setup
from .test_sources import _map

ALL = sources.PROVIDERS  # before the other tests' stub takes the register out
HOME = (48.0, 9.0)
LOOK = places.look_later  # before the other tests' stub
COLUMNS = (
    "Ladeeinrichtungs-ID;Betreiber;Anzeigename (Karte);Status;Anzahl Ladepunkte;"
    "Nennleistung Ladeeinrichtung [kW];Straße;Hausnummer;Postleitzahl;Ort;Breitengrad;"
    "Längengrad;Steckertypen1;Nennleistung Stecker1;Steckertypen2;Nennleistung Stecker2"
)
# made-up operators and places in the shape of the real file
LINES = [
    "1;Musterwerke Beispiel GmbH;;In Betrieb;2;22;Probeweg;1;00001;Beispielstadt;"
    '48,003000;9,000000;AC Typ 2 Steckdose;22;"AC Typ 2 Steckdose; AC Schuko";22',
    "2;Musterwerke Beispiel GmbH;;In Betrieb;1;150;Probeweg;1;00001;Beispielstadt;"
    '48,003050;9,000050;"DC Fahrzeugkupplung Typ Combo 2 (CCS); DC CHAdeMO";"150; 50";;',
    "3;Gasthaus Erfunden;Erfundenes Hotel;In Betrieb;1;11;Talstraße;7;00001;Beispielstadt;"
    "48,010000;9,010000;AC Typ 2 Steckdose;11;;",
    "4;Ohne Ort AG;;In Betrieb;1;11;Nirgendweg;2;00001;Beispielstadt;;;AC Typ 2 Steckdose;11;;",
]


def register_file(path: Path, encoding: str = "cp1252", day: str = "12.11.2026") -> Path:
    preamble = [
        "Ladesäulenregister Bundesnetzagentur;;;",
        ";;;",
        f"Letzte Aktualisierung vom: {day};;;",
        "Allgemeine Informationen;;;1. Ladepunkt",
    ]
    path.write_bytes("\r\n".join([*preamble, COLUMNS, *LINES, ""]).encode(encoding))
    return path


def page(day: str) -> str:
    base = "https://data.bundesnetzagentur.de/Bundesnetzagentur/DE/x/Ladesaeulenregister_BNetzA_"
    return f'<a href="{base}2026-01-01.csv">alt</a><a href="{base}{day}.csv">csv</a>'


@pytest.mark.parametrize("encoding", ["cp1252", "utf-8-sig"])
def test_the_register(tmp_path: Path, encoding: str) -> None:
    rows, at = bnetza.read_register(register_file(tmp_path / "r.csv", encoding))
    assert at == "2026-11-12" and len(rows) == 2  # two devices at one address; one has no place
    first, second = (item for _lat, _lon, item in rows)
    assert first["name"] == "Musterwerke Beispiel GmbH" and first["total"] == 3
    assert first["address"] == "Probeweg 1, Beispielstadt"
    assert (first["ac_kw"], first["dc_kw"], first["price"], first["free"]) == (22, 150, None, None)
    assert {(p["type"], p["kw"], p["count"]) for p in first["plugs"]} == {
        ("CCS", 150, 1),
        ("CHAdeMO", 50, 1),
        ("Type 2", 22, 2),
        ("Schuko", 22, 1),
    }
    assert (
        second["name"] == "Erfundenes Hotel" and second["address"] == "Talstraße 7, Beispielstadt"
    )


def test_the_newest_file_of_the_page() -> None:
    url, day = bnetza.find_file(page("2026-11-12"))
    assert day == "2026-11-12" and url.endswith("_2026-11-12.csv")
    with pytest.raises(SourceError):
        bnetza.find_file("<html>nothing</html>")


def _place(ident: str, provider: str, lat: float, **more) -> dict:
    return {"id": ident, "provider": provider, "lat": lat, "lon": 9.0, "price": None, **more}


def test_the_same_station_by_distance_or_address() -> None:
    live = _place(
        "mb1", "mobidata", 48.0, price=0.6, free=1, operator="Musterwerke Beispiel",
        address="Probestr. 1, Beispielstadt", price_text=None,
    )  # fmt: skip
    near = _place("bna1", "ladesaeulenregister", 48.0002, operator="Anders", address="x")
    same_address = _place(
        "bna2", "ladesaeulenregister", 48.002, operator="Musterwerke Beispiel GmbH",
        address="Probestraße 1, Beispielstadt",
    )  # fmt: skip
    other_operator = _place(
        "bna3", "ladesaeulenregister", 48.0022, operator="Ganz Andere GmbH",
        address="Probestraße 1, Beispielstadt",
    )  # fmt: skip
    far = {**same_address, "id": "bna4", "lat": 48.05}
    no_number = _place(
        "bna5", "ladesaeulenregister", 48.003, operator="Musterwerke Beispiel",
        address="Beispielstadt",
    )  # fmt: skip
    found = sources.merge([[live], [near, same_address, other_operator, far, no_number]])
    assert [c["id"] for c in found] == ["mb1", "bna3", "bna4", "bna5"]
    assert found[0]["price"] == 0.6 and found[0]["free"] == 1  # the live source wins
    words = _place("ocm1", "openchargemap", 48.05, price_text="0,50 €")
    assert sources.merge([[far], [words]])[0]["price_text"] == "0,50 €"


@pytest.fixture
def with_register(monkeypatch):
    monkeypatch.setattr(sources, "PROVIDERS", ALL)


MOBIDATA = {
    "id": 5,
    "name": "Live Station",
    "address": "Probeweg 1",
    "city": "Beispielstadt",
    "operator": {"name": "Musterwerke Beispiel"},
    "coordinates": {"lat": 48.0031, "lon": 9.0001},
    "charging_pool": [{"evses": [{"status": "AVAILABLE", "connectors": []}]}],
}
OCM = [
    {"ID": 1, "AddressInfo": {"Title": "Nur bei OCM", "Latitude": 48.02, "Longitude": 9.0}},
    {"ID": 2, "AddressInfo": {"Title": "Doppelt", "Latitude": 48.01001, "Longitude": 9.01}},
]


async def test_germany_three_sources(
    hass: HomeAssistant, hass_client, aioclient_mock, tmp_path, with_register
) -> None:
    hass.config.latitude, hass.config.longitude = HOME
    entry = await _setup(hass, {**BASE, "ocm_key": "made-up"})
    file = register_file(tmp_path / "r.csv").read_bytes()
    aioclient_mock.get(bnetza.PAGE, text=page("2026-11-12"))
    aioclient_mock.get(re.compile(r".*_2026-11-12\.csv"), content=file)
    aioclient_mock.get(re.compile(r".*/ocpi/3\.0/locations.*"), json={"items": [MOBIDATA]})
    aioclient_mock.get(re.compile(r".*/ocpi/3\.0/tariffs.*"), json={"items": []})
    aioclient_mock.get(re.compile(r".*openchargemap.*"), json=OCM)
    data = await _map(hass_client, entry)
    found = {c["name"]: c["provider"] for c in data["chargers"]}
    assert found == {
        "Live Station": "mobidata",  # the register's entry at the same place is not repeated
        "Erfundenes Hotel": "ladesaeulenregister",  # the one MobiData lacks
        "Nur bei OCM": "openchargemap",  # also asked in Germany, as the third source
    }
    assert "ladesaeulenregister" in data["sources"] and "openchargemap" in data["sources"]
    # nothing about the position goes to the Bundesnetzagentur
    asked = [str(call[1]) for call in aioclient_mock.mock_calls if "bundesnetz" in str(call[1])]
    assert asked and not any("48." in url for url in asked)


async def test_the_file_is_fetched_only_when_newer(
    hass: HomeAssistant, aioclient_mock, tmp_path, with_register
) -> None:
    file = register_file(tmp_path / "r.csv").read_bytes()
    aioclient_mock.get(bnetza.PAGE, text=page("2026-11-12"))
    aioclient_mock.get(re.compile(r".*_2026-11-12\.csv"), content=file)
    assert (await bnetza.DATA.around(hass, 48.0, 9.0, 5)).at == "2026-11-12"
    first = len(aioclient_mock.mock_calls)
    assert first == 2
    await bnetza.DATA.around(hass, 48.0, 9.0, 5)
    assert len(aioclient_mock.mock_calls) == first  # not twice a day

    path = bnetza.DATA.path(hass)
    national.touch(path, time.time() - 25 * 3600)
    bnetza.DATA.state(hass)["meta"] = None  # as after a restart
    answer = await bnetza.DATA.around(hass, 48.0, 9.0, 5)
    await hass.async_block_till_done(wait_background_tasks=True)
    assert len(aioclient_mock.mock_calls) == first + 1  # only the page was looked at
    assert answer.items and not answer.stale
    kept = national.read_meta(path)
    assert kept and kept["at"] == "2026-11-12" and time.time() - kept["fetched"] < 60


# ------------------------------------------------- where I charged and no source knows
SPOT = (48.9, 9.3)  # where the made-up car charges away from home


async def test_a_charge_no_source_knows_asks_for_the_name(
    hass: HomeAssistant, hass_client, aioclient_mock, monkeypatch
) -> None:
    hass.config.latitude, hass.config.longitude = 48.897, 9.3
    monkeypatch.setattr(places, "look_later", LOOK)
    aioclient_mock.get(re.compile(r".*/ocpi/3\.0/locations.*"), json={"items": []})
    aioclient_mock.get(re.compile(r".*/ocpi/3\.0/tariffs.*"), json={"items": []})
    entry = await _car(hass, battery_capacity=20)
    tracker = entry.runtime_data
    await _charge(hass, 20, 70, "not_home")
    await _settle(hass)
    await hass.async_block_till_done(wait_background_tasks=True)
    [item] = tracker.data["log"]
    assert item["ask_station"] is True and not item.get("station")

    [point] = (await _map(hass_client, entry))["chargers"]
    assert point["own"] and point["entry"] == item["id"] and point["name"] == ""
    assert point["mine"] is None  # the amount is still our estimate
    tracker.update(item["id"], {"station": "Hofladen Erfunden", "total_cost": 4.0})
    assert "ask_station" not in item and item["named_here"]
    [point] = (await _map(hass_client, entry))["chargers"]
    assert point["name"] == "Hofladen Erfunden" and point["mine"]["price"] == 0.4
    assert point["best_price"] == 0.4

    # the next time it is there: the name is known and nothing is asked
    await _charge(hass, 30, 60, "not_home")
    await _settle(hass)
    await hass.async_block_till_done(wait_background_tasks=True)
    second = next(e for e in tracker.data["log"] if e["id"] != item["id"])
    assert second["station"] == "Hofladen Erfunden" and "ask_station" not in second

    # a source that has the station now: no point of my own any more
    new = {
        "id": 9,
        "name": "Jetzt bekannt",
        "coordinates": {"lat": SPOT[0] + 0.0004, "lon": SPOT[1]},
        "charging_pool": [{"evses": [{"status": "AVAILABLE", "connectors": []}]}],
    }
    aioclient_mock.clear_requests()
    aioclient_mock.get(re.compile(r".*/ocpi/3\.0/locations.*"), json={"items": [new]})
    aioclient_mock.get(re.compile(r".*/ocpi/3\.0/tariffs.*"), json={"items": []})
    hass.data.pop(places._AREAS)
    [only] = (await _map(hass_client, entry))["chargers"]
    assert only["name"] == "Jetzt bekannt" and "own" not in only
    assert only["mine"]["price"] == 0.4


async def test_nothing_is_asked_when_no_source_answers(
    hass: HomeAssistant, aioclient_mock, monkeypatch
) -> None:
    monkeypatch.setattr(places, "look_later", LOOK)
    aioclient_mock.get(re.compile(r".*"), status=500)
    entry = await _car(hass, battery_capacity=20)
    await _charge(hass, 20, 70, "not_home")
    await _settle(hass)
    await hass.async_block_till_done(wait_background_tasks=True)
    [item] = entry.runtime_data.data["log"]
    assert "ask_station" not in item


def test_the_price_paid_goes_to_the_station_by_the_car() -> None:
    paid = {"lat": 48.0, "lon": 9.0, "car": True}
    by_hand = {"lat": 48.0, "lon": 9.0, "car": False}
    chargers = [
        {"id": "far", "lat": 48.0012, "lon": 9.0},
        {"id": "near", "lat": 48.0009, "lon": 9.0},  # 100 m
    ]
    places._at_the_car([paid, by_hand], chargers)
    assert paid["at"] == "near" and "at" not in by_hand
