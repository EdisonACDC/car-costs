"""0.5.0b8: the charge points of a station (AC and DC), chosen by their code.

A made-up station in the shape of the usual ones: two pillars, each with a CCS cable (DC 50 kW)
and a Type 2 socket (AC 22 kW), four points with their own IDs. Names, IDs and links are made up.
"""

from __future__ import annotations

from datetime import timedelta
from pathlib import Path

import pytest
from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant
from pytest_homeassistant_custom_component.common import (
    async_fire_time_changed,
    async_mock_service,
)

from custom_components.car_costs import charge_qr, places, points, sources, vehicle
from custom_components.car_costs.const import DOMAIN
from custom_components.car_costs.devices import hub_of
from custom_components.car_costs.sources import bnetza
from custom_components.car_costs.sources.de import parse_mobidata

from .test_car_costs import BASE, _setup

LAT, LON = 49.6200, 9.6600
PILLAR = "DE*XYZ*E0009999CS000"  # + "1" or "2"
CCS, T2 = "IEC_62196_T2_COMBO", "IEC_62196_T2"
WHERE = "device_tracker.muster_position"
MOTION = "binary_sensor.muster_in_motion"
LEVEL = "sensor.muster_battery"
CHARGING = "sensor.muster_charging_state"
METRES = 1 / 111_195


def _evse(pillar: int, n: int, plug: str, kw: int, status: str, tariff: str) -> dict:
    return {
        "evse_id": f"{PILLAR}{pillar}*{n:02d}",
        "status": status,
        "connectors": [
            {
                "standard": plug,
                "max_electric_power": kw * 1000,
                "power_type": "DC" if plug == CCS else "AC_3_PHASE",
                "tariff_ids": [tariff],
            }
        ],
    }


LOCATION = {
    "id": 77,
    "name": "Muster Markt",
    "operator": {"name": "Muster Markt GmbH"},
    "address": "Beispielweg 7",
    "city": "Musterstadt",
    "coordinates": {"lat": str(LAT), "lon": str(LON)},
    "source": "datex2_muster",
    "charging_pool": [
        {
            "evses": [
                _evse(1, 1, CCS, 50, "CHARGING", "dc"),
                _evse(1, 2, T2, 22, "AVAILABLE", "ac"),
                _evse(2, 1, CCS, 50, "AVAILABLE", "dc"),
                _evse(2, 2, T2, 22, "AVAILABLE", "ac"),
            ]
        }
    ],
}
TARIFFS = {"dc": (0.49, False), "ac": (0.39, False)}
POINT_LINK = f"https://laden.m8mit.de/start/{PILLAR}2*01"
PILLAR_LINK = f"https://laden.m8mit.de/start/{PILLAR}2"
BATTERY = {"level": 30.0, "capacity": 19.7, "efficiency": 90.0}
BOTH = {"ac": 11.0, "dc": 50.0}


def station() -> dict:
    found = parse_mobidata([LOCATION], TARIFFS)
    assert len(found) == 1
    return found[0]


def with_ids(found: dict) -> dict:
    """The station as the app sends it when a QR is scanned: with its points' IDs."""
    return {**found, "evse": [*found.get("evse", []), *(p["evse"] for p in found["points"])]}


def shown(found: dict) -> list[tuple]:
    return [(p["short"], p["plug"], p["kw"], p["kw_car"], p["status"]) for p in found["points"]]


class Car:
    """What `describe` needs of a car, without Home Assistant."""

    def __init__(self, data: dict | None = None) -> None:
        self.data: dict = data if data is not None else {"log": []}
        self.data.setdefault("log", [])


# ------------------------------------------------------------------ the codes
def test_short_codes_as_on_the_sticker() -> None:
    assert points.short_code(f"{PILLAR}2*01") == "CS0002 · 01"
    assert points.short_code(f"{PILLAR.lower()}1*2") == "CS0001 · 2"
    assert points.short_code("DE*XYZ*E0001234*01") == "001234 · 01"
    assert points.short_code(f"{PILLAR}2") == "CS0002"
    assert points.short_code("not an id") is None
    # the same point, however it is written
    assert points.same_point(f"{PILLAR}2*01", f"{PILLAR}2*1")
    assert points.same_point(f"{PILLAR}2*01", "DEXYZE0009999CS000201")
    assert not points.same_point(f"{PILLAR}2*01", f"{PILLAR}1*01")
    assert not points.same_point(f"{PILLAR}2*01", f"{PILLAR}2*02")
    assert points.on_pillar(f"{PILLAR}2*02", f"{PILLAR}2")
    assert not points.on_pillar(f"{PILLAR}1*02", f"{PILLAR}2")


# ------------------------------------------------------------------ the groups
def test_dc_and_ac_points_for_a_car_with_both() -> None:
    found = points.describe(Car(), station(), BOTH, BATTERY, [])
    assert shown(found) == [
        ("CS0002 · 01", "CCS", 50, 50, "free"),  # DC first: the car takes it; free before busy
        ("CS0001 · 01", "CCS", 50, 50, "busy"),
        ("CS0001 · 02", "Type 2", 22, 11, "free"),  # 22 kW, the car takes 11
        ("CS0002 · 02", "Type 2", 22, 11, "free"),
    ]
    assert [p["dc"] for p in found["points"]] == [True, True, False, False]
    assert all(p["fit"] for p in found["points"])
    assert [p["price"] for p in found["points"]] == [0.49, 0.49, 0.39, 0.39]
    assert (found["fit"], found["kw_car"]) == (True, 50)
    # 30 % → 80 % of 19.7 kWh with 90 % efficiency: 10.9 kWh from the socket
    assert [p["minutes"] for p in found["points"]] == [15, 15, 60, 60]


def test_a_car_without_dc_gets_the_ac_points_first() -> None:
    found = points.describe(Car(), station(), {"ac": 11.0, "dc": 0.0}, BATTERY, [])
    assert [(p["short"], p["fit"]) for p in found["points"]] == [
        ("CS0001 · 02", True),
        ("CS0002 · 02", True),
        ("CS0002 · 01", False),
        ("CS0001 · 01", False),
    ]
    assert (found["fit"], found["kw_car"]) == (True, 11)


def _plugs(*given: tuple) -> dict:
    return {"plugs": [{"type": t, "kw": kw, "dc": dc} for t, kw, dc in given]}


def test_the_filter_compatible_with_my_car() -> None:
    assert points.station_fit(_plugs(("Type 2", 22, False)), BOTH) == (True, 11)
    assert points.station_fit(_plugs(("CCS", 150, True)), BOTH) == (True, 50)
    unfit = _plugs(("CHAdeMO", 50, True), ("Type 1", 7, False))
    assert points.station_fit(unfit, BOTH) == (False, None)
    assert points.station_fit(_plugs(("?", None, False)), BOTH) == (None, None)
    assert points.station_fit({"plugs": []}, BOTH) == (None, None)
    no_dc = {"ac": 11.0, "dc": 0.0}
    assert points.station_fit(_plugs(("CCS", 150, True)), no_dc) == (False, None)


# ------------------------------------------------------------------ QR for each point
def test_a_qr_with_the_point_code_goes_to_that_point() -> None:
    data: dict = {}
    here = station()
    first = charge_qr.save(data, with_ids(here), POINT_LINK)
    assert first["status"] == "saved"
    assert (first["qr"]["short"], first["qr"]["point"]) == ("CS0002 · 01", "01")
    # the other pillar's point 01 is another point, not a replacement
    other = charge_qr.save(data, with_ids(here), f"https://laden.m8mit.de/start/{PILLAR}1*01")
    assert other["status"] == "saved" and len(charge_qr.saved(data)) == 2
    found = points.describe(Car(data), here, BOTH, BATTERY, [])
    qr = {p["short"]: p["qr"] for p in found["points"]}
    assert qr["CS0002 · 01"]["url"] == POINT_LINK and qr["CS0002 · 01"]["ask"] is False
    assert qr["CS0001 · 01"]["ask"] is False
    assert qr["CS0002 · 02"] is None and qr["CS0001 · 02"] is None


def test_a_qr_without_the_point_is_the_pillars_and_asks() -> None:
    data: dict = {}
    here = station()
    saved = charge_qr.save(data, with_ids(here), PILLAR_LINK)
    assert saved["status"] == "saved"  # known domain, the pillar's ID: nothing odd
    assert (saved["qr"]["point"], saved["qr"]["short"]) == (None, "CS0002")
    found = points.describe(Car(data), here, BOTH, BATTERY, [])
    qr = {p["short"]: p["qr"] for p in found["points"]}
    assert qr["CS0002 · 01"]["ask"] and qr["CS0002 · 02"]["ask"]
    assert qr["CS0001 · 01"] is None and qr["CS0001 · 02"] is None


# ------------------------------------------------------------------ the sources together
def test_the_same_code_is_the_same_point_in_every_source(tmp_path: Path) -> None:
    columns = (
        "Ladeeinrichtungs-ID;Betreiber;Anzeigename (Karte);Status;Anzahl Ladepunkte;"
        "Nennleistung Ladeeinrichtung [kW];Straße;Hausnummer;Postleitzahl;Ort;Breitengrad;"
        "Längengrad;Steckertypen1;Nennleistung Stecker1;EVSE-ID1;Steckertypen2;"
        "Nennleistung Stecker2;EVSE-ID2"
    )
    line = (
        "9;Muster Markt GmbH;;In Betrieb;2;50;Beispielweg;7;00001;Musterstadt;49,620000;"
        f"9,660000;DC Fahrzeugkupplung Typ Combo 2 (CCS);50;{PILLAR}2*1;AC Typ 2 Steckdose;22;"
        f"{PILLAR}2*2"
    )
    path = tmp_path / "r.csv"
    path.write_bytes("\r\n".join([columns, line, ""]).encode("cp1252"))
    rows, _at = bnetza.read_register(path)
    register = [{**item, "lat": lat, "lon": lon, "provider": "x"} for lat, lon, item in rows]
    assert [(p["short"], p["plugs"][0]["type"]) for p in register[0]["points"]] == [
        ("CS0002 · 1", "CCS"),
        ("CS0002 · 2", "Type 2"),
    ]
    merged = sources.merge([[{**station(), "provider": "mobidata"}], register])
    assert len(merged) == 1 and len(merged[0]["points"]) == 4  # "*1" is "*01"
    # a point only one source knows (every point's ID being known) is added
    more = [{**register[0], "points": [points.make(f"{PILLAR}3*01", [("CCS", 150, True)])]}]
    merged = sources.merge([[{**station(), "provider": "mobidata"}], more])
    assert len(merged[0]["points"]) == 5


def test_my_receipt_says_which_point_and_what_it_cost() -> None:
    car = Car()
    car.data["log"] = [
        {
            "id": "a1",
            "kind": "charge",
            "date": "2026-11-28",
            "created": "2026-11-28T18:00:00+00:00",
            "kwh": 12.0,
            "total_cost": 5.88,
            "location": "public",
            "source": "receipt",
            "priced": True,
            "evse_id": f"{PILLAR}2*1",  # the receipt writes "*1"
        }
    ]
    found = points.describe(car, station(), BOTH, BATTERY)
    assert found["last"] == {
        "evse": f"{PILLAR}2*01",
        "short": "CS0002 · 01",
        "date": "2026-11-28",
        "price": 0.49,
    }
    assert found["usual"] == f"{PILLAR}2*01"
    mine = {p["short"]: p["mine"] for p in found["points"]}
    assert mine["CS0002 · 01"] == {"price": 0.49, "date": "2026-11-28"}
    assert mine["CS0001 · 01"] is None


# ------------------------------------------------------------------ on arrival
@pytest.fixture(name="phone")
def _phone(hass: HomeAssistant, monkeypatch: pytest.MonkeyPatch):
    async def chargers(tracker, lat, lon, radius, force=False):
        return [station()], [], [], None, False

    monkeypatch.setattr(places, "chargers_around", chargers)
    return async_mock_service(hass, "notify", "mobile_app_muster")


async def _parked(hass: HomeAssistant, monkeypatch, charging: bool = False):
    roles = {"location": WHERE, "motion": MOTION, "battery": LEVEL, "charge_state": CHARGING}
    monkeypatch.setattr(vehicle, "roles_of", lambda tracker: roles)
    hass.states.async_set(WHERE, "not_home", {"latitude": LAT + 0.05, "longitude": LON})
    hass.states.async_set(MOTION, "on")
    hass.states.async_set(LEVEL, "30")
    hass.states.async_set(CHARGING, "charging" if charging else "not_charging")
    entry = await _setup(hass, BASE)
    hub_of(hass).notify = ["mobile_app_muster"]
    return entry.runtime_data


async def _arrive(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    hass.states.async_set(WHERE, "not_home", {"latitude": LAT + 20 * METRES, "longitude": LON})
    hass.states.async_set(MOTION, "off")
    freezer.tick(timedelta(seconds=charge_qr.SETTLE_S + 1))
    async_fire_time_changed(hass)
    await hass.async_block_till_done(wait_background_tasks=True)


async def test_the_notice_offers_my_usual_point_and_the_free_ones(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, monkeypatch, phone
) -> None:
    tracker = await _parked(hass, monkeypatch)
    here = station()
    for link in (POINT_LINK, f"https://laden.m8mit.de/start/{PILLAR}1*02"):
        assert charge_qr.save(tracker.data, with_ids(here), link)["status"] == "saved"
    tracker.add_charge(12.0, 5.88, source="receipt", session={"evse_id": f"{PILLAR}2*01"})
    await _arrive(hass, freezer)
    assert len(phone) == 1
    sent = phone[0].data
    assert "CS0002 · 01 CCS" in sent["message"] and "CS0001 · 02 Type 2" in sent["message"]
    assert [a["title"] for a in sent["data"]["actions"]] == [
        "⚡ CS0002 · 01 CCS",
        "⚡ CS0001 · 02 Type 2",
    ]
    assert sent["data"]["actions"][0]["uri"] == POINT_LINK
    found = await charge_qr.arrival(tracker)
    assert found is not None
    assert found["offer"] == [f"{PILLAR}2*01", f"{PILLAR}1*02"]
    assert found["ask_point"] is False


async def test_a_pillar_qr_asks_which_point_and_the_charge_keeps_it(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, monkeypatch, phone
) -> None:
    tracker = await _parked(hass, monkeypatch, charging=True)
    here = station()
    charge_qr.save(tracker.data, with_ids(here), PILLAR_LINK)
    await _arrive(hass, freezer)
    found = await charge_qr.arrival(tracker)
    assert found is not None
    assert found["ask_point"] is True  # charging there with the pillar's QR: which point?
    answer = await hass.services.async_call(
        DOMAIN,
        "set_charge_point",
        {"evse": f"{PILLAR}2*02", "station_id": here["id"], "latitude": LAT, "longitude": LON},
        blocking=True,
        return_response=True,
    )
    assert answer["point"]["short"] == "CS0002 · 02"
    again = await charge_qr.arrival(tracker)
    assert again is not None and again["ask_point"] is False
    item = tracker.add_charge(8.2, source="auto", latitude=LAT, longitude=LON)
    assert item["evse_id"] == f"{PILLAR}2*02"
    assert points.describe(tracker, station())["usual"] == f"{PILLAR}2*02"


async def test_the_map_shows_the_points_and_the_cars_power(
    hass: HomeAssistant, monkeypatch, phone
) -> None:
    tracker = await _parked(hass, monkeypatch)

    async def around(tracker, kind, lat, lon, radius, force=False):
        return ([station()] if kind == "charger" else []), ["mobidata"], [], None, False

    monkeypatch.setattr(places.sources, "around", around)
    shown_map = await places.map_data(tracker, 10, "car")
    item = shown_map["chargers"][0]
    assert shown_map["car_kw"] == BOTH
    assert (item["fit"], item["kw_car"]) == (True, 50)
    assert [p["short"] for p in item["points"]][:2] == ["CS0002 · 01", "CS0001 · 01"]
    assert item["points"][0]["minutes"] == 15  # the battery is at 30 %
