"""0.5.0b6: recognised charges estimated and priced without making anything up, one entry for a
charge and its receipt, doubles asked about, PDF receipts. Figures and places are invented."""

from __future__ import annotations

from datetime import timedelta

import aiohttp
import pytest
from homeassistant.core import HomeAssistant
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import async_mock_service

from custom_components.car_costs import consumption, geocode, places, receipt
from custom_components.car_costs.const import DOMAIN
from custom_components.car_costs.devices import HUB_KEY
from custom_components.car_costs.sources.base import evse_key, same_evse

from .fake_car import make_car
from .test_auto_charge import NO_METER, _set, _settle
from .test_car_costs import _setup
from .test_receipt_retry import _ai

AWAY = (48.9, 9.3)
PHONE = "mobile_app_anna"


async def _car(hass: HomeAssistant, **extra):
    device = make_car(hass)
    entry = await _setup(
        hass, {**NO_METER, "car_device": device, "battery_capacity": 19.7, **extra}
    )
    hass.data[HUB_KEY].notify = [PHONE]
    return entry


async def _plug(hass: HomeAssistant, level: str, where: str = "not_home", spot=AWAY) -> None:
    _set(hass, "device_tracker", "location", where, latitude=spot[0], longitude=spot[1])
    _set(hass, "sensor", "battery_percentage", level)
    _set(hass, "sensor", "charging_state", "charging")
    await hass.async_block_till_done()


async def _unplug(hass: HomeAssistant, level: str | None = None) -> None:
    if level is not None:
        _set(hass, "sensor", "battery_percentage", level)
    _set(hass, "sensor", "charging_state", "connect_cable")
    await hass.async_block_till_done()
    await _settle(hass)


async def _charge(hass: HomeAssistant, start: str, end: str, **where) -> None:
    await _plug(hass, start, **where)
    await _unplug(hass, end)


async def _add(hass: HomeAssistant, service: str = "add_charge", **data):
    answer = await hass.services.async_call(
        DOMAIN, service, data, blocking=True, return_response=True
    )
    return answer["entry"]


def _unseen(sent) -> list[str]:
    return [c.data["data"]["url"] for c in sent if c.data["data"]["url"].endswith("?add=charge")]


# ---------------------------------------------------------------------------- the estimate
async def test_from_the_batterys_own_readings_with_the_losses(hass: HomeAssistant) -> None:
    entry = await _car(hass)
    await _charge(hass, "64", "75")
    [item] = entry.runtime_data.data["log"]
    assert item["kwh"] == 2.41  # 11 % of 19.7 kWh, drawn at 90 %
    assert item["soc"] == [64, 75] and item["estimated"] and item["started_at"]


async def test_the_losses_can_be_set(hass: HomeAssistant) -> None:
    entry = await _car(hass, charge_efficiency=80)
    await _charge(hass, "64", "75")
    assert entry.runtime_data.data["log"][0]["kwh"] == 2.71


async def test_a_session_never_closed_does_not_swallow_the_next(hass: HomeAssistant) -> None:
    """The car fell silent in the middle of a charge: yesterday's start is not today's."""
    entry = await _car(hass)
    sent = async_mock_service(hass, "notify", PHONE)
    await _plug(hass, "15")
    _set(hass, "sensor", "battery_percentage", "100")
    _set(hass, "sensor", "charging_state", "unavailable")
    await hass.async_block_till_done()
    session = entry.runtime_data.data["charge_session"]
    session["lost"] = (dt_util.utcnow() - timedelta(hours=14)).isoformat()
    await _charge(hass, "64", "75")
    assert [e["kwh"] for e in entry.runtime_data.data["log"]] == [2.41]
    assert len(_unseen(sent)) == 1  # the one that could not be followed is said


async def test_no_battery_at_the_start_no_entry(hass: HomeAssistant) -> None:
    entry = await _car(hass)
    sent = async_mock_service(hass, "notify", PHONE)
    await _plug(hass, "unavailable")
    entry.runtime_data.data["charge_session"]["started"] = (
        dt_util.utcnow() - timedelta(hours=1)
    ).isoformat()
    await _unplug(hass, "75")
    assert not entry.runtime_data.data["log"]
    assert len(_unseen(sent)) == 1


async def test_no_battery_at_the_end_no_entry(hass: HomeAssistant) -> None:
    entry = await _car(hass)
    sent = async_mock_service(hass, "notify", PHONE)
    await _plug(hass, "64")
    await _unplug(hass)  # the battery was never reported again
    assert not entry.runtime_data.data["log"]
    assert len(_unseen(sent)) == 1


async def test_the_recorder_fills_what_was_not_seen(hass: HomeAssistant, monkeypatch) -> None:
    entry = await _car(hass)

    async def recorded(_hass, _entity, start, _end):
        return [(start, 64.0), (start + timedelta(minutes=30), 75.0)]

    monkeypatch.setattr(consumption, "recorded", recorded)
    await _plug(hass, "64")
    await _unplug(hass)
    assert entry.runtime_data.data["log"][0]["kwh"] == 2.41


# ------------------------------------------------------------------------ cost and place
async def test_without_a_known_price_it_counts_nowhere(hass: HomeAssistant) -> None:
    entry = await _car(hass, away_price=0.6)
    tracker = entry.runtime_data
    sent = async_mock_service(hass, "notify", PHONE)
    before = tracker.summary()
    await _charge(hass, "20", "80")
    [item] = tracker.data["log"]
    assert item["unpriced"] and item["confirm"] and item["total_cost"] == 0
    after = tracker.summary()
    assert (after.electricity_kwh, after.electricity_cost, after.total_savings) == (
        before.electricity_kwh,
        before.electricity_cost,
        before.total_savings,
    )
    assert sum(m["public_kwh"] for m in tracker.history()["months"]) == 0
    assert [a["action"] for a in sent[0].data["data"]["actions"]] == ["URI"]  # no "fine"
    assert not tracker.confirm_entry(item["id"])
    # looking at it and saving something else leaves it waiting
    tracker.update(item["id"], {"station": "Hofladen Erfunden"})
    assert item["confirm"] and item["unpriced"]
    tracker.update(item["id"], {"total_cost": 6.5})
    assert "confirm" not in item and "unpriced" not in item
    assert tracker.summary().electricity_cost == before.electricity_cost + 6.5


async def test_what_i_paid_there_last_is_the_price(hass: HomeAssistant) -> None:
    entry = await _car(hass)
    tracker = entry.runtime_data
    tracker.add_charge(
        10, 4.7, station="Hofladen Erfunden", latitude=AWAY[0], longitude=AWAY[1], day="2026-01-05"
    )
    await _charge(hass, "20", "80")
    item = tracker.data["log"][-1]
    assert (item["price_source"], item["price"], item["station"]) == (
        "mine",
        0.47,
        "Hofladen Erfunden",
    )
    assert item["total_cost"] == round(item["kwh"] * 0.47, 2)
    assert item["confirm"] and "unpriced" not in item


async def test_the_price_the_station_publishes(hass: HomeAssistant, monkeypatch) -> None:
    async def around(*_args, **_kwargs):
        station = {"id": "x", "name": "Säule Muster", "lat": AWAY[0], "lon": AWAY[1]}
        return [{**station, "price": 0.52}], ["test"], [], None

    monkeypatch.setattr(places, "chargers_around", around)
    entry = await _car(hass)
    await _charge(hass, "20", "80")
    [item] = entry.runtime_data.data["log"]
    assert (item["price_source"], item["price"], item["station"]) == (
        "public",
        0.52,
        "Säule Muster",
    )


async def test_a_position_from_before_is_not_used(hass: HomeAssistant) -> None:
    entry = await _car(hass)
    _set(hass, "device_tracker", "location", "not_home", latitude=AWAY[0], longitude=AWAY[1])
    await hass.async_block_till_done()
    parked = entry.runtime_data.data["parked"]
    parked["at"] = (dt_util.utcnow() - timedelta(days=2)).isoformat()
    await _charge(hass, "20", "80")
    [item] = entry.runtime_data.data["log"]
    assert "latitude" not in item and item["confirm"]


async def test_a_position_of_this_charge_is_used(hass: HomeAssistant) -> None:
    entry = await _car(hass)
    await _charge(hass, "20", "80")
    assert entry.runtime_data.data["log"][0]["latitude"] == AWAY[0]


# ---------------------------------------------------------------- one charge, one entry
async def test_the_receipt_takes_the_recognised_charges_place(hass: HomeAssistant) -> None:
    entry = await _car(hass)
    tracker = entry.runtime_data
    await _charge(hass, "20", "80")
    [auto] = tracker.data["log"]
    saved = await _add(
        hass,
        kwh=9.5,  # nowhere near the estimate: it is replaced because I said so
        total_cost=4.66,
        station="Hofladen Erfunden",
        replace=auto["id"],
        time_start="16:10",
        time_end="17:05",
        evse_id="DE*XYZ*E000123CS0001*01",
    )
    assert [e["id"] for e in tracker.data["log"]] == [auto["id"]] == [saved["id"]]
    assert (saved["kwh"], saved["total_cost"], saved["priced"]) == (9.5, 4.66, True)
    assert (saved["time_start"], saved["evse_id"]) == ("16:10", "DE*XYZ*E000123CS0001*01")
    assert not any(k in saved for k in ("confirm", "unpriced", "estimated"))
    assert tracker.doubles() == []


async def test_said_to_be_another_one_it_stays_two(hass: HomeAssistant) -> None:
    entry = await _car(hass)
    tracker = entry.runtime_data
    await _charge(hass, "20", "80")
    kwh = tracker.data["log"][0]["kwh"]
    await _add(hass, kwh=kwh, total_cost=6, separate=True)
    assert len(tracker.data["log"]) == 2


async def test_a_refuel_can_replace_one_too(hass: HomeAssistant) -> None:
    entry = await _car(hass)
    tracker = entry.runtime_data
    auto = tracker.add_refuel(30, 0, source="auto")
    saved = await _add(hass, "add_refuel", liters=31.5, total_cost=55, replace=auto["id"])
    assert len(tracker.data["log"]) == 1 and saved["liters"] == 31.5


def _old(tracker, day: str, kwh: float, cost: float, source: str, **more) -> dict:
    item = tracker.add_charge(kwh, cost, day=day, source=source, **more)
    return item


async def test_doubles_already_saved_are_asked_about(hass: HomeAssistant) -> None:
    entry = await _car(hass)
    tracker = entry.runtime_data
    before = _old(tracker, "2026-03-02", 15.4, 7.55, "manual")
    auto = _old(tracker, "2026-03-03", 15.4, 6.35, "auto", confirm=True)
    [pair] = tracker.doubles()  # the very same kWh as the day before
    assert (pair["auto"], pair["other"], pair["reason"]) == (
        auto["id"],
        before["id"],
        "same_amount",
    )
    slip = _old(tracker, "2026-03-03", 13.1, 6.4, "receipt", separate=True)
    [pair] = tracker.doubles()  # the receipt of that day comes first
    assert (pair["other"], pair["reason"]) == (slip["id"], "same_day")
    assert len(tracker.data["log"]) == 3  # nothing is removed by itself
    await hass.services.async_call(
        DOMAIN,
        "settle_double",
        {"entry_id": auto["id"], "other_id": slip["id"], "merge": True},
        blocking=True,
    )
    assert [e["id"] for e in tracker.data["log"]] == [before["id"], slip["id"]]
    assert (slip["kwh"], slip["total_cost"]) == (13.1, 6.4)
    assert tracker.doubles() == []


async def test_keep_both_is_remembered(hass: HomeAssistant) -> None:
    entry = await _car(hass)
    tracker = entry.runtime_data
    auto = _old(tracker, "2026-03-03", 10, 5, "auto")
    other = _old(tracker, "2026-03-03", 11, 6, "manual", separate=True)
    assert tracker.settle_double(auto["id"], other["id"], False)
    assert tracker.doubles() == [] and len(tracker.data["log"]) == 2
    assert not tracker.settle_double(auto["id"], other["id"], True)  # no longer a pair


async def test_unlike_charges_of_different_days_are_no_pair(hass: HomeAssistant) -> None:
    entry = await _car(hass)
    tracker = entry.runtime_data
    _old(tracker, "2026-03-01", 10, 5, "auto")
    _old(tracker, "2026-03-02", 11, 6, "manual")
    _old(tracker, "2026-03-20", 10, 5, "manual")  # the same kWh, but weeks later
    assert tracker.doubles() == []


async def test_reminded_once_the_day_after(hass: HomeAssistant) -> None:
    entry = await _car(hass)
    tracker = entry.runtime_data
    _old(tracker, "2026-03-03", 10, 0, "auto", confirm=True)
    assert tracker.take_reminders("2026-03-03") == []
    assert len(tracker.take_reminders("2026-03-04")) == 1
    assert tracker.take_reminders("2026-03-05") == []


# ----------------------------------------------------------------------------- receipts
def test_time_and_charge_point_are_read_and_payment_data_dropped() -> None:
    read = receipt.normalise(
        {
            "kind": "charge",
            "kwh": 9.5,
            "total_cost": 4.66,
            "time_start": "03.02.2026 16:10",
            "time_end": "17.05",
            "evse_id": "de*xyz*e000123cs0001*01",
            "station": "Hofladen Erfunden, Karte 4111 1111 1111 1111",
            "fuel": "Visa ****1234",
            "card_number": "4111111111111111",
        }
    )
    assert (read["time_start"], read["time_end"]) == ("16:10", "17:05")
    assert read["evse_id"] == "DE*XYZ*E000123CS0001*01"
    assert read["station"] == "Hofladen Erfunden, Karte"
    assert "1234" not in str(read) and "4111" not in str(read)
    assert "evse_id" not in receipt.normalise({"kind": "charge", "evse_id": "Box 7"})


def test_charge_point_ids() -> None:
    mine = evse_key("DE*XYZ*E000123CS0001*01")
    assert mine == "DEXYZE000123CS000101"
    assert same_evse(mine, "DEXYZE000123CS0001") and not same_evse(mine, "DEXYZE000123CS0002")
    assert evse_key("Säule 3") is None


def test_the_id_says_which_station_not_the_name() -> None:
    def station(id: str, name: str, lat: float, **more):
        return {
            "id": id,
            "name": name,
            "operator": None,
            "address": "",
            "lat": lat,
            "lon": 9.3,
            **more,
        }

    stations = [
        station("a", "Hofladen Erfunden", 48.90, evse=["DEXYZE999CS0001"]),
        station("b", "Ganz anders", 48.91, evse=["DEXYZE000123CS0001"]),
    ]
    paid = {"name": "Hofladen Erfunden", "lat": None, "lon": None, "evse": "DEXYZE000123CS000101"}
    places.place_by_name([paid], stations)
    assert paid["at"] == "b"
    unknown = {"name": "Hofladen Erfunden", "lat": None, "lon": None, "evse": "DEXYZE777CS0001"}
    places.place_by_name([unknown], stations)
    assert "at" not in unknown  # another point's ID: the name alone is not believed


async def test_the_entry_goes_where_the_charge_point_is(hass: HomeAssistant, monkeypatch) -> None:
    async def around(*_args, **_kwargs):
        station = {"id": "b", "name": "Ganz anders", "lat": 48.91, "lon": 9.31}
        return [{**station, "evse": ["DEXYZE000123CS0001"]}], ["test"], [], None

    monkeypatch.setattr(places, "chargers_around", around)
    entry = await _car(hass)
    tracker = entry.runtime_data
    item = tracker.add_charge(9.5, 4.66, session={"evse_id": "DE*XYZ*E000123CS0001*01"})
    assert await geocode.locate_by_id(tracker) == 1
    assert (item["latitude"], item["longitude"]) == (48.91, 9.31)
    assert "place_guess" not in item


def _pdf():
    form = aiohttp.FormData()
    form.add_field("file", b"%PDF-1.4 fake", filename="r.pdf", content_type="application/pdf")
    return form


@pytest.mark.parametrize("works", [True, False])
async def test_a_pdf_is_read_and_never_kept(
    hass: HomeAssistant, hass_client, tmp_path, works
) -> None:
    hass.config.media_dirs = {"local": str(tmp_path)}
    entry = await _car(hass)
    answer = {"kind": "charge", "kwh": 9.5, "total_cost": 4.66}
    _ai(hass, answer if works else "Attachments are not supported by this model")
    client = await hass_client()
    url = f"/api/car_costs/receipt/{entry.entry_id}"
    r = await client.post(url, data=_pdf())
    body = await r.json()
    if works:
        assert r.status == 200 and body["result"]["kwh"] == 9.5
        assert body["result"]["image"] is None
    else:
        assert r.status == 422 and not body["retry"] and "image" not in body
    assert not list((tmp_path / "car_costs").glob("*"))
    assert receipt.pending_receipts(entry.runtime_data) == []
    # a PDF is not attached to an entry either
    r = await client.post(url, params={"read": "0"}, data=_pdf())
    assert r.status == 422
