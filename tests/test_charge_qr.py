"""QR codes of charging stations: proposed on arrival, checked before they are kept, "Start and
pay" afterwards. Stations, IDs and links are made up."""

from __future__ import annotations

from datetime import timedelta

import pytest
from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant
from pytest_homeassistant_custom_component.common import (
    async_fire_time_changed,
    async_mock_service,
)

from custom_components.car_costs import charge_qr, places
from custom_components.car_costs.__init__ import overview
from custom_components.car_costs.const import DOMAIN
from custom_components.car_costs.devices import hub_of

from .test_car_costs import BASE, _setup

WHERE = "device_tracker.muster_position"
MOTION = "binary_sensor.muster_in_motion"
STATION = {
    "id": "bn-muster-1",
    "name": "Muster Markt",
    "operator": "Muster Markt GmbH",
    "address": "Beispielweg 7, Musterstadt",
    "lat": 49.6200,
    "lon": 9.6600,
    "evse": ["DE*XYZ*E0001234"],
}
LINK = "https://laden.m8mit.de/start/DE*XYZ*E0001234*01"
LINK_2 = "https://laden.m8mit.de/start/DE*XYZ*E0001234*02"
METRES = 1 / 111_195  # one metre of latitude, in degrees


def _car(hass: HomeAssistant, metres: float, moving: bool = False) -> None:
    hass.states.async_set(
        WHERE,
        "not_home",
        {"latitude": STATION["lat"] + metres * METRES, "longitude": STATION["lon"]},
    )
    hass.states.async_set(MOTION, "on" if moving else "off")


@pytest.fixture(name="phone")
def _phone(hass: HomeAssistant, monkeypatch: pytest.MonkeyPatch):
    async def chargers(tracker, lat, lon, radius, force=False):
        return [dict(STATION)], [], [], None, False

    monkeypatch.setattr(places, "chargers_around", chargers)
    return async_mock_service(hass, "notify", "mobile_app_muster")


async def _start(hass: HomeAssistant, monkeypatch: pytest.MonkeyPatch, metres: float = 5000):
    from custom_components.car_costs import vehicle

    roles = {"location": WHERE, "motion": MOTION}
    monkeypatch.setattr(vehicle, "roles_of", lambda tracker: roles)
    _car(hass, metres)
    entry = await _setup(hass, BASE)
    hub_of(hass).notify = ["mobile_app_muster"]
    return entry


async def _settle(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    freezer.tick(timedelta(seconds=charge_qr.SETTLE_S + 1))
    async_fire_time_changed(hass)
    await hass.async_block_till_done(wait_background_tasks=True)


async def _save(hass: HomeAssistant, url: str = LINK, **extra):
    data = {
        "url": url,
        "station_id": STATION["id"],
        "station_name": STATION["name"],
        "operator": STATION["operator"],
        "address": STATION["address"],
        "latitude": STATION["lat"],
        "longitude": STATION["lon"],
        "evse": STATION["evse"],
        **extra,
    }
    return await hass.services.async_call(
        DOMAIN, "save_charge_qr", data, blocking=True, return_response=True
    )


# ------------------------------------------------------------------ on arrival
async def test_parked_30_m_away_proposes_the_scan(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, monkeypatch, phone
) -> None:
    entry = await _start(hass, monkeypatch)
    _car(hass, 30)
    await _settle(hass, freezer)

    found = await charge_qr.arrival(entry.runtime_data)
    assert found is not None
    assert found["via"] == "car"
    assert found["propose_scan"] is True
    assert 25 <= found["metres"] <= 35
    assert found["station"]["short"] == "Muster Beispielweg"
    assert len(phone) == 1
    message = phone[0].data["message"]
    assert "Muster Beispielweg" in message
    assert "Scan the QR" in message
    assert phone[0].data["data"]["url"] == "/costi-auto?scan=1"

    # the same parking: no second notice, also after the car reports again
    hass.states.async_set(MOTION, "off", {"refreshed": 1})
    _car(hass, 30)
    await _settle(hass, freezer)
    assert len(phone) == 1


async def test_driving_past_proposes_nothing(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, monkeypatch, phone
) -> None:
    entry = await _start(hass, monkeypatch)
    _car(hass, 30, moving=True)
    await _settle(hass, freezer)
    assert await charge_qr.arrival(entry.runtime_data) is None
    assert phone == []


async def test_too_far_proposes_nothing(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, monkeypatch, phone
) -> None:
    entry = await _start(hass, monkeypatch)
    _car(hass, 80)
    await _settle(hass, freezer)
    assert await charge_qr.arrival(entry.runtime_data) is None
    assert phone == []
    # with a wider radius the same place counts
    await hass.services.async_call(
        DOMAIN, "set_charge_qr_options", {"radius_m": 100}, blocking=True
    )
    assert await charge_qr.arrival(entry.runtime_data) is not None


async def test_qr_already_saved_no_proposal_but_start_and_pay(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, monkeypatch, phone
) -> None:
    entry = await _start(hass, monkeypatch)
    assert (await _save(hass))["status"] == "saved"
    _car(hass, 30)
    await _settle(hass, freezer)

    found = await charge_qr.arrival(entry.runtime_data)
    assert found is not None
    assert found["propose_scan"] is False
    assert [q["url"] for q in found["qr"]] == [LINK]
    assert len(phone) == 1
    sent = phone[0].data
    assert "start charging" in sent["message"]
    assert sent["data"]["clickAction"] == LINK
    assert sent["data"]["actions"][0] == {"action": "URI", "title": "⚡ Start and pay", "uri": LINK}


async def test_options_switch_the_proposal_and_the_notice_off(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, monkeypatch, phone
) -> None:
    entry = await _start(hass, monkeypatch)
    await hass.services.async_call(
        DOMAIN,
        "set_charge_qr_options",
        {"propose_scan": False, "notify_arrival": False},
        blocking=True,
    )
    _car(hass, 30)
    await _settle(hass, freezer)
    found = await charge_qr.arrival(entry.runtime_data)
    assert found is not None and found["propose_scan"] is False
    assert phone == []
    assert overview(entry.runtime_data)["charge_qr_options"] == {
        "propose_scan": False,
        "notify_arrival": False,
        "radius_m": 50,
        "operator_data": True,
    }


async def test_the_phone_at_the_station_counts_too(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, monkeypatch, phone
) -> None:
    entry = await _start(hass, monkeypatch)
    assert await charge_qr.arrival(entry.runtime_data) is None
    found = await charge_qr.arrival(entry.runtime_data, (STATION["lat"] + 20 * METRES, 9.66))
    assert found is not None and found["via"] == "phone" and found["propose_scan"]
    assert phone == []  # only a parked car sends the notice


async def test_a_stale_position_proposes_nothing(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, monkeypatch, phone
) -> None:
    entry = await _start(hass, monkeypatch)
    _car(hass, 30)
    await _settle(hass, freezer)
    monkeypatch.setattr(charge_qr.parking, "outdated", lambda kept: True)
    assert await charge_qr.arrival(entry.runtime_data) is None


# ------------------------------------------------------------------ the link
def test_only_https_links() -> None:
    for link in (
        "http://laden.m8mit.de/start/DE*XYZ*E0001234*01",
        "javascript:alert(1)",
        "laden.m8mit.de/x",
        "",
        "https://user:pw@laden.m8mit.de/x",
    ):
        assert charge_qr.check(link, STATION)["refused"] == "not_https", link
    assert charge_qr.save({}, STATION, "http://laden.m8mit.de/")["status"] == "refused"


def test_known_domain_with_the_station_id() -> None:
    looked = charge_qr.check(LINK, STATION)
    assert looked["refused"] is None
    assert looked["domain"] == "laden.m8mit.de"
    assert looked["known"] is True
    assert looked["warn"] == []
    assert looked["point"] == "01"
    # %2A for the stars, and an ID without them
    encoded = charge_qr.check("https://laden.m8mit.de/s?evse=DE%2AXYZ%2AE0001234%2A02", STATION)
    assert encoded["warn"] == [] and encoded["point"] == "02"
    plain = charge_qr.check("https://laden.m8mit.de/s/DEXYZE000123403", STATION)
    assert plain["warn"] == [] and plain["point"] == "03"


def test_warnings_before_saving() -> None:
    unknown = charge_qr.check("https://pay-quick.example/DE*XYZ*E0001234*01", STATION)
    assert unknown["warn"] == ["unknown_domain"]
    assert charge_qr.check("https://laden.m8mit.de/start", STATION)["warn"] == ["no_id"]
    other = charge_qr.check("https://laden.m8mit.de/start/DE*QQQ*E9999999*01", STATION)
    assert other["warn"] == ["other_station"]
    assert "shortener" in charge_qr.check("https://bit.ly/3xYz", STATION)["warn"]
    assert (
        "unknown_domain"
        in charge_qr.check("https://192.168.1.9/DE*XYZ*E0001234*01", STATION)["warn"]
    )
    assert "unknown_domain" in charge_qr.check("https://xn--m8mt-pra.de/x", STATION)["warn"]
    # an unknown domain is never kept without asking
    data: dict = {}
    asked = charge_qr.save(data, STATION, "https://pay-quick.example/DE*XYZ*E0001234*01")
    assert asked["status"] == "check" and charge_qr.saved(data) == []
    kept = charge_qr.save(data, STATION, "https://pay-quick.example/DE*XYZ*E0001234*01", True)
    assert kept["status"] == "saved" and kept["qr"]["warned"] is True


def test_another_domain_for_the_same_point_asks_first() -> None:
    data: dict = {}
    assert charge_qr.save(data, STATION, LINK)["status"] == "saved"
    other = "https://laden.allego.eu/DE*XYZ*E0001234*01"
    asked = charge_qr.save(data, STATION, other)
    assert asked["status"] == "check"
    assert asked["old_domain"] == "laden.m8mit.de"
    assert [q["url"] for q in charge_qr.saved(data)] == [LINK]  # not replaced by itself
    assert charge_qr.save(data, STATION, other, confirm=True)["status"] == "saved"
    assert [q["url"] for q in charge_qr.saved(data)] == [other]


def test_one_qr_for_each_charge_point() -> None:
    data: dict = {}
    charge_qr.save(data, STATION, LINK)
    charge_qr.save(data, STATION, LINK_2)
    codes = charge_qr.for_station(data, STATION)
    assert [q["point"] for q in codes] == ["01", "02"]
    # the same station from another source (other id) is still found by its charge point IDs
    assert len(charge_qr.for_station(data, {**STATION, "id": "ocm-77", "lat": 0, "lon": 0})) == 2
    assert charge_qr.remove(data, codes[0]["id"])
    assert [q["point"] for q in charge_qr.saved(data)] == ["02"]


async def test_saved_qr_codes_are_in_the_overview_and_on_the_map(
    hass: HomeAssistant, monkeypatch, phone
) -> None:
    entry = await _start(hass, monkeypatch)
    response = await _save(hass)
    assert response["status"] == "saved"
    assert response["qr"]["domain"] == "laden.m8mit.de"
    ov = overview(entry.runtime_data)
    assert [q["url"] for q in ov["charge_qr"]] == [LINK]

    async def around(tracker, kind, lat, lon, radius, force=False):
        return ([dict(STATION)] if kind == "charger" else []), [], [], None, False

    monkeypatch.setattr(places.sources, "around", around)
    shown = await places.map_data(entry.runtime_data, 5, "car")
    assert [q["url"] for q in shown["chargers"][0]["qr"]] == [LINK]
    await hass.services.async_call(
        DOMAIN, "remove_charge_qr", {"qr_id": response["qr"]["id"]}, blocking=True
    )
    assert overview(entry.runtime_data)["charge_qr"] == []
