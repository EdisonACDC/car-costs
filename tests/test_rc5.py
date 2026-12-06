"""0.5.0rc5: the point's plug, power, price and state from the QR's own page (m8mit).

The answers are made up (tests/fixtures/m8mit), in the shape of the platform's: no real IDs,
names or addresses. Point 1 of the pillar is CCS (DC, 50 kW, 0.49 €/kWh) with a car just plugged
in, point 2 Type 2 (AC, 22 kW, 0.35 €/kWh) and free.
"""

from __future__ import annotations

import json
from datetime import timedelta
from pathlib import Path
from typing import Any

import aiohttp
from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant
from pytest_homeassistant_custom_component.test_util.aiohttp import (
    AiohttpClientMocker,
    AiohttpClientMockResponse,
)

from custom_components.car_costs import charge_qr, operator_data, phone_api, points
from custom_components.car_costs.const import DOMAIN

from .fake_car import eid
from .test_charges import _car
from .test_qr_points import BATTERY, BOTH, SITE, on_the_map, scanned_at

FIXTURES = Path(__file__).parent / "fixtures" / "m8mit"
PILLAR = f"{SITE}CS0002"
AC_LINK = f"https://laden.m8mit.de/start/{PILLAR}*2"
DC_LINK = f"https://laden.m8mit.de/start/{PILLAR}*1"
API = "https://laden.m8mit.de/api"
STATUS = f"{API}/chargingpointstatus/laden/{PILLAR}/"
TARIFF = f"{API}/loadtariff/"


def fixture(name: str) -> Any:
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))


def pillar_answer(first: str = "Preparing", second: str = "Available") -> dict[str, Any]:
    one, two = fixture("connector_1.json"), fixture("connector_2.json")
    one["connectorStatus"], two["connectorStatus"] = first, second
    return {"chargingPointID": PILLAR, "operatorID": "laden", "connectors": [one, two]}


def _in_the_platform_shape(data: Any) -> bool:
    """The platform answers 503 to any other body (tests/fixtures/m8mit/README.md)."""
    return (
        isinstance(data, dict)
        and isinstance(data.get("connectorID"), dict)
        and isinstance(data["connectorID"].get("chargingPointID"), dict)
        and data.get("paymentType") == "CreditCard"
        and data.get("identification") == "None"
    )


async def _tariff(method: str, url: Any, data: Any) -> AiohttpClientMockResponse:
    if not _in_the_platform_shape(data):
        return AiohttpClientMockResponse(
            method, url, status=503, text="Service temporarily unavailable"
        )
    name = "tariff_dc.json" if data["connectorID"]["connectorID"] == 1 else "tariff_ac.json"
    return AiohttpClientMockResponse(method, url, json=fixture(name))


def _platform(mock: AiohttpClientMocker, **states: str) -> None:
    mock.clear_requests()
    mock.get(STATUS, json=pillar_answer(**states))
    mock.post(TARIFF, side_effect=_tariff)


async def _scan(hass: HomeAssistant, entry, link: str = AC_LINK) -> dict[str, Any]:
    station = scanned_at()
    return await hass.services.async_call(
        DOMAIN,
        "save_charge_qr",
        {
            "config_entry_id": entry.entry_id,
            "url": link,
            "station_id": station["id"],
            "station_name": station["name"],
            "operator": station["operator"],
            "latitude": station["lat"],
            "longitude": station["lon"],
        },
        blocking=True,
        return_response=True,
    )


def _point(found: dict, number: int) -> dict:
    return next(p for p in found["points"] if p.get("evse") and p["evse"].endswith(f"*{number}"))


# ------------------------------------------------------------------ reading the answers
def test_the_answers_are_read() -> None:
    dc, ac = operator_data.connectors(pillar_answer())
    assert (dc["n"], dc["plug"], dc["kw"], dc["dc"], dc["raw"], dc["state"]) == (
        1,
        "CCS",
        50.0,  # watts in the answer
        True,
        "preparing",
        "busy",
    )
    assert dc["address"] == "Beispielallee 3, 00000 Musterstadt"
    assert (dc["lat"], dc["lon"]) == (49.5003, 9.7001)
    assert dc["since"].startswith("2026-12-05T13:05:00")
    assert (ac["plug"], ac["kw"], ac["dc"], ac["state"]) == ("Type 2", 22.0, False, "free")
    # one point by itself, as connectorstatus answers
    assert operator_data.connectors(fixture("connector_2.json"))[0]["plug"] == "Type 2"
    states = {"Charging": "charging", "SuspendedEV": "charging", "Faulted": "down"}
    for raw, state in states.items():
        assert operator_data.connector({**fixture("connector_1.json"), "status": raw})
        one = {**fixture("connector_1.json"), "connectorStatus": raw}
        assert operator_data.connector(one)["state"] == state
    assert operator_data.connectors({"error": "unknown"}) == []
    assert operator_data.connectors("<html>") == []


async def test_the_tariff_is_asked_in_the_platform_shape(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker
) -> None:
    asked: list[Any] = []

    async def record(method: str, url: Any, data: Any) -> AiohttpClientMockResponse:
        asked.append(data)
        return await _tariff(method, url, data)

    entry = await _car(hass)
    aioclient_mock.clear_requests()
    aioclient_mock.get(STATUS, json=pillar_answer())
    aioclient_mock.post(TARIFF, side_effect=record)
    live = (await _scan(hass, entry))["live"]
    assert (live["price"]) == 0.35  # the point of the scan is the AC one
    shape = {"paymentType": "CreditCard", "identification": "None"}
    for number in (1, 2):  # the connector's number as an integer, inside its own object
        body = {
            "connectorID": {
                "connectorID": number,
                "chargingPointID": {"operatorID": "laden", "chargingPointID": PILLAR},
            },
            **shape,
        }
        assert body in asked


def test_the_price_per_kwh() -> None:
    assert operator_data.price_of(fixture("tariff_dc.json")) == 0.49
    assert operator_data.price_of(fixture("tariff_ac.json")) == 0.35
    assert operator_data.price_of("NotAvailable") is None
    assert operator_data.price_of({"Case": "NotAvailable"}) is None
    assert operator_data.price_of(None) is None
    assert operator_data.price_of({"price": 0.1, "priceInfo": "0,10 €/min"}) is None  # per minute
    assert operator_data.price_of({"Item2": {"price": 0.59}}) == 0.59
    assert operator_data.price_of(["Tariff", {"price": 59}]) == 0.59  # cents
    assert operator_data.price_of({"priceInfo": "0.45 EUR / kWh"}) == 0.45


def test_the_addresses_of_the_platform() -> None:
    assert operator_data.on_platform(AC_LINK)
    assert not operator_data.on_platform("https://m8mit.de.example.test/x")
    assert not operator_data.on_platform("http://laden.m8mit.de/x")
    assert operator_data.slug_of(AC_LINK) == "laden"
    assert operator_data.slug_of(f"https://laden.m8mit.de/station/laden/{PILLAR}*02") == "laden"
    www = f"https://www.m8mit.de/qrpayment?evseid={PILLAR}*02"
    assert operator_data.slug_of(www) is None  # only where it goes on to
    assert operator_data.evse_in(www) == f"{PILLAR}*02"
    assert operator_data.split_point(f"{PILLAR}*02") == (PILLAR, 2)
    assert operator_data.split_point(PILLAR) is None or operator_data.split_point(PILLAR)[1] < 100
    assert (
        operator_data.pay_url(f"{PILLAR}*1") == f"https://www.m8mit.de/qrpayment?evseid={PILLAR}*1"
    )
    assert operator_data.operator_code("sae") == "sne"
    assert operator_data.operator_code("laden") == "laden"


# ------------------------------------------------------------------ at the scan
async def test_the_scan_keeps_plug_power_price_and_state(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker
) -> None:
    entry = await _car(hass)
    tracker = entry.runtime_data
    _platform(aioclient_mock)
    answer = await _scan(hass, entry)
    assert answer["status"] == "saved"
    live = answer["live"]
    assert (live["plug"], live["kw"], live["dc"], live["price"], live["state"]) == (
        "Type 2",
        22.0,
        False,
        0.35,
        "free",
    )
    assert aioclient_mock.call_count == 3  # the pillar, and the tariff of each point
    method, url, body, _headers = aioclient_mock.mock_calls[1]
    assert method.lower() == "post" and body["connectorID"]["chargingPointID"] == {
        "operatorID": "laden",
        "chargingPointID": PILLAR,
    }
    # the address was not known: the page's
    assert charge_qr.saved(tracker.data)[0]["address"] == "Beispielallee 3, 00000 Musterstadt"

    found = points.describe(tracker, on_the_map(), BOTH, BATTERY)
    ac, dc = _point(found, 2), _point(found, 1)
    assert (ac["plug"], ac["dc"], ac["plug_sure"], ac["plug_by"]) == (
        "Type 2",
        False,
        True,
        "operator",
    )
    assert (ac["kw"], ac["price"], ac["status"], ac["live"]["state"]) == (22, 0.35, "free", "free")
    assert ac["qr"] is not None
    assert (dc["plug"], dc["dc"], dc["kw"], dc["price"]) == ("CCS", True, 50, 0.49)
    assert dc["status"] == "busy" and dc["live"]["state"] == "busy"
    assert dc["live"]["since"].startswith("2026-12-05T13:05")
    # AC against DC for this car (11 kW AC at most)
    compare = found["compare"]
    assert (compare["ac"]["price"], compare["dc"]["price"]) == (0.35, 0.49)
    assert (compare["cheaper"], compare["save"], compare["car_ac"]) == ("ac", 29, 11.0)
    assert compare["ac"]["kw_car"] == 11 and compare["dc"]["kw_car"] == 50
    assert compare["ac"]["minutes"] > compare["dc"]["minutes"] > 0


async def test_asked_at_most_every_five_minutes(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, freezer: FrozenDateTimeFactory
) -> None:
    entry = await _car(hass)
    tracker = entry.runtime_data
    _platform(aioclient_mock)
    qr = (await _scan(hass, entry))["qr"]["id"]
    asked = aioclient_mock.call_count
    # the sheet opened at once: what was kept
    seen = await charge_qr.live_points(tracker, [qr])
    assert aioclient_mock.call_count == asked and seen["changed"] is False
    assert seen["points"][f"{PILLAR}*2"]["state"] == "free"
    freezer.tick(timedelta(minutes=4))
    await charge_qr.live_points(tracker, [qr])
    assert aioclient_mock.call_count == asked
    # 5 minutes later: the state again, not the tariffs (once a day)
    freezer.tick(timedelta(minutes=2))
    _platform(aioclient_mock, first="Charging")
    seen = await charge_qr.live_points(tracker, [qr])
    assert aioclient_mock.call_count == 1 and seen["changed"] is True
    assert operator_data.point(tracker.data, f"{PILLAR}*1")["state"] == "charging"
    assert operator_data.point(tracker.data, f"{PILLAR}*1")["price"] == 0.49


# ------------------------------------------------------------------ the point the car is at
async def test_the_car_seems_plugged_in_at_another_point(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker
) -> None:
    """The QR of point 2 (AC, free) was tapped; point 1 (CCS) has a car just plugged in, and the
    car is plugged in: "Your car seems to be at CS0002 · 1 (CCS). Open that one?"."""
    entry = await _car(hass)
    tracker = entry.runtime_data
    _platform(aioclient_mock)
    qr = (await _scan(hass, entry))["qr"]["id"]
    hass.states.async_set(eid("binary_sensor", "charger_connected"), "on")
    seen = await charge_qr.live_points(tracker, [qr])
    other = seen["suggest"][qr]
    assert other["evse"] == f"{PILLAR}*1" and other["short"].startswith("CS0002")
    assert (other["plug"], other["dc"], other["qr"]) == ("CCS", True, None)
    assert other["url"] == operator_data.pay_url(f"{PILLAR}*1")
    # its own QR, once saved, is the one opened
    _platform(aioclient_mock)
    dc_qr = (await _scan(hass, entry, DC_LINK))["qr"]
    other = (await charge_qr.live_points(tracker, [qr]))["suggest"][qr]
    assert (other["qr"], other["url"]) == (dc_qr["id"], DC_LINK)
    # the car not plugged in: nothing to say
    hass.states.async_set(eid("binary_sensor", "charger_connected"), "off")
    assert (await charge_qr.live_points(tracker, [qr]))["suggest"] == {}


async def test_no_proposal_when_it_is_not_clear(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker
) -> None:
    entry = await _car(hass)
    tracker = entry.runtime_data
    hass.states.async_set(eid("binary_sensor", "charger_connected"), "on")
    _platform(aioclient_mock, first="Available")  # nobody at point 1
    qr = (await _scan(hass, entry))["qr"]["id"]
    assert (await charge_qr.live_points(tracker, [qr]))["suggest"] == {}
    data = tracker.data
    chosen = charge_qr.saved(data)[0]
    pillar = operator_data.pillar(data, chosen["evse"])
    pillar["connectors"]["1"]["raw"] = "preparing"
    pillar["connectors"]["2"]["raw"] = "charging"  # the chosen one is not free: it is mine
    assert operator_data.suggestion(data, chosen, [chosen], True) is None
    pillar["connectors"]["2"]["raw"] = "available"
    assert operator_data.suggestion(data, chosen, [chosen], True) is not None
    # no plug sensor: only a car "preparing" there says it
    assert operator_data.suggestion(data, chosen, [chosen], None) is not None
    pillar["connectors"]["1"]["raw"] = "suspendedev"
    assert operator_data.suggestion(data, chosen, [chosen], None) is None
    assert operator_data.suggestion(data, chosen, [chosen], True) is not None
    # an old state does not propose anything
    pillar["ok_at"] = "2026-01-01T00:00:00+00:00"
    assert operator_data.suggestion(data, chosen, [chosen], True) is None


# ------------------------------------------------------------------ never an error
async def test_a_platform_that_does_not_answer_says_nothing(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, freezer: FrozenDateTimeFactory
) -> None:
    entry = await _car(hass)
    tracker = entry.runtime_data
    for broken in (
        {"status": 500},
        {"exc": aiohttp.ClientError()},
        {"exc": TimeoutError()},
        {"text": "<html>Wartung</html>"},
        {"json": {"unexpected": [1, 2, 3]}},
    ):
        aioclient_mock.clear_requests()
        aioclient_mock.get(STATUS, **broken)
        aioclient_mock.get(f"{API}/connectorstatus/laden/{PILLAR}/2/", **broken)
        aioclient_mock.post(TARIFF, **broken)
        answer = await _scan(hass, entry)
        assert answer["status"] == "saved" and answer["live"] is None
        freezer.tick(timedelta(minutes=2))
    point = _point(points.describe(tracker, on_the_map(), BOTH, BATTERY), 2)
    assert point["plug_sure"] is False and "live" not in point  # as before
    # what was kept stays when the page stops answering
    freezer.tick(timedelta(minutes=10))
    _platform(aioclient_mock)
    await charge_qr.live_points(tracker, [charge_qr.saved(tracker.data)[0]["id"]])
    freezer.tick(timedelta(minutes=10))
    aioclient_mock.clear_requests()
    aioclient_mock.get(STATUS, status=503)
    aioclient_mock.get(f"{API}/connectorstatus/laden/{PILLAR}/2/", status=503)
    seen = await charge_qr.live_points(tracker, [charge_qr.saved(tracker.data)[0]["id"]])
    assert seen["changed"] is False and seen["points"][f"{PILLAR}*2"]["price"] == 0.35
    point = _point(points.describe(tracker, on_the_map(), BOTH, BATTERY), 2)
    assert point["plug"] == "Type 2" and point["plug_by"] == "operator"


async def test_one_point_by_itself_when_the_pillar_is_not_answered(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker
) -> None:
    entry = await _car(hass)
    aioclient_mock.get(STATUS, status=404)
    aioclient_mock.get(f"{API}/connectorstatus/laden/{PILLAR}/2/", json=fixture("connector_2.json"))
    aioclient_mock.post(TARIFF, side_effect=_tariff)
    live = (await _scan(hass, entry))["live"]
    assert (live["plug"], live["price"]) == ("Type 2", 0.35)


async def test_it_can_be_turned_off(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker
) -> None:
    entry = await _car(hass)
    tracker = entry.runtime_data
    _platform(aioclient_mock)
    await _scan(hass, entry)
    options = await hass.services.async_call(
        DOMAIN,
        "set_charge_qr_options",
        {"config_entry_id": entry.entry_id, "operator_data": False},
        blocking=True,
        return_response=True,
    )
    assert options["options"]["operator_data"] is False
    asked = aioclient_mock.call_count
    assert (await _scan(hass, entry, DC_LINK))["live"] is None
    assert aioclient_mock.call_count == asked
    point = _point(points.describe(tracker, on_the_map(), BOTH, BATTERY), 2)
    assert "live" not in point and point.get("plug_by") != "operator"


# ------------------------------------------------------------------ the plug said
async def test_the_users_word_after_the_page_counts(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, freezer: FrozenDateTimeFactory
) -> None:
    entry = await _car(hass)
    tracker = entry.runtime_data
    points.set_plug(tracker.data, f"{PILLAR}*2", "CCS")  # answered before: the guess, wrong
    freezer.tick(timedelta(minutes=1))
    _platform(aioclient_mock)
    await _scan(hass, entry)
    point = _point(points.describe(tracker, on_the_map(), BOTH, BATTERY), 2)
    assert (point["plug"], point["plug_by"]) == ("Type 2", "operator")
    freezer.tick(timedelta(minutes=1))
    points.set_plug(tracker.data, f"{PILLAR}*2", "CHAdeMO")  # changed after seeing it
    point = _point(points.describe(tracker, on_the_map(), BOTH, BATTERY), 2)
    assert (point["plug"], point["plug_by"]) == ("CHAdeMO", "user")


# ------------------------------------------------------------------ saved before
async def test_the_qr_codes_saved_before_are_fixed_at_the_start(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker
) -> None:
    entry = await _car(hass)
    tracker = entry.runtime_data
    data = tracker.data
    assert charge_qr.save(data, scanned_at(), AC_LINK)["status"] == "saved"
    assert charge_qr.save(data, scanned_at(), "https://example.test/pay/x", confirm=True)
    _platform(aioclient_mock)
    charge_qr.fix_later(tracker)
    await hass.async_block_till_done()
    assert aioclient_mock.call_count == 3  # only the platform's QR
    assert operator_data.point(data, f"{PILLAR}*2")["plug"] == "Type 2"
    # once: a day later at the earliest
    charge_qr.fix_later(tracker)
    await hass.async_block_till_done()
    assert aioclient_mock.call_count == 3


async def test_a_qr_of_the_www_address(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, monkeypatch
) -> None:
    """ "www.m8mit.de/qrpayment?evseid=…" says the operator only where it goes on to."""
    entry = await _car(hass)

    async def goes_to(_hass, url: str) -> str:
        assert url.startswith("https://www.m8mit.de/qrpayment")
        return "laden"

    monkeypatch.setattr(operator_data, "_resolve", goes_to)
    _platform(aioclient_mock)
    live = (await _scan(hass, entry, f"https://www.m8mit.de/qrpayment?evseid={PILLAR}*02"))["live"]
    assert live["plug"] == "Type 2"
    assert operator_data.pillar(entry.runtime_data.data, f"{PILLAR}*2")["slug"] == "laden"


async def test_the_views(hass: HomeAssistant, hass_client, aioclient_mock) -> None:
    entry = await _car(hass)
    _platform(aioclient_mock)
    qr = (await _scan(hass, entry))["qr"]["id"]
    hass.states.async_set(eid("binary_sensor", "charger_connected"), "on")
    client = await hass_client()
    r = await client.get(
        "/api/car_costs/point_live", params={"config_entry_id": entry.entry_id, "qr": qr}
    )
    body = await r.json()
    assert r.status == 200 and body["enabled"] is True
    assert body["suggest"][qr]["evse"] == f"{PILLAR}*1"
    aioclient_mock.get(AC_LINK, status=200)
    r = await client.get(
        "/api/car_costs/qr_check", params={"config_entry_id": entry.entry_id, "qr": qr}
    )
    assert (await r.json())["suggest"]["evse"] == f"{PILLAR}*1"
    assert phone_api.PointLiveView.url.endswith("/point_live")
