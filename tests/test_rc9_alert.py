"""0.5.0rc9: the notice of a cheap refuel or charge near the car (off unless turned on).

Demo places only: "Demo Lader" and "Demo Tankstelle" around a made-up spot. The car's levels,
position and charge state are given by hand; the map is given as places.map_data returns it."""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any

import pytest
from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.util import dt as dt_util

from custom_components.car_costs import refuel_alert as ra

from .test_b4 import _car

SPOT = (48.10, 11.50)  # made up


def _charger(name: str, km: float, ac: float | None, dc: float | None, **more: Any) -> dict:
    compare = {}
    if ac is not None:
        compare["ac"] = {"price": ac, "minutes": 80}
    if dc is not None:
        compare["dc"] = {"price": dc, "minutes": 15}
    return {"name": name, "km": km, "lat": 48.11, "lon": 11.51, "compare": compare, **more}


def _station(brand: str, km: float, e10: float | None, diesel: float | None = None) -> dict:
    return {
        "brand": brand,
        "km": km,
        "lat": 48.12,
        "lon": 11.52,
        "prices": {"e10": e10, "diesel": diesel},
    }


MAP = {
    "chargers": [
        _charger(
            "Demo Lader · Musterstraße 1", 1.1, 0.35, 0.49, qr=[{"url": "https://pay.example/demo"}]
        ),
        _charger("Demo Lader Fern", 7.5, 0.20, 0.30),  # cheaper, but outside 3 km
    ],
    "fuel": [_station("Demo Tankstelle", 2.3, 1.689), _station("Demo Teuer", 1.0, 1.799)],
}


def _phones(hass: HomeAssistant, *names: str) -> list[ServiceCall]:
    calls: list[ServiceCall] = []

    async def handler(call: ServiceCall) -> None:
        calls.append(call)

    for name in names:
        hass.services.async_register("notify", name, handler)
    return calls


async def _ready(
    hass: HomeAssistant, monkeypatch, levels: dict, *, charging: bool = False, spot=SPOT, **opts
):
    tracker = await _car(hass, battery_capacity=19.7, tank_capacity=45)
    hass.config.language = "it"
    calls = _phones(hass, "mobile_app_demo_uno", "mobile_app_demo_due")
    state = {"levels": dict(levels), "spot": spot, "charging": charging, "looked": 0}
    monkeypatch.setattr(ra, "_levels", lambda _t: state["levels"])
    monkeypatch.setattr(ra, "_spot", lambda _t: state["spot"])
    monkeypatch.setattr(ra, "_charging", lambda _t: state["charging"])

    async def around(_t, _r):
        state["looked"] += 1
        return MAP

    monkeypatch.setattr(ra, "_around", around)
    ra.set_options(tracker, {"on": True, "notify": ["mobile_app_demo_uno"], "quiet": False, **opts})
    return tracker, calls, state


NOON = dt_util.as_local(datetime(2026, 12, 6, 12, 0))


async def test_off_by_default_and_the_kind_suits_the_car(hass: HomeAssistant) -> None:
    tracker = await _car(hass)
    chosen = ra.options(tracker)
    assert chosen["on"] is False and chosen["radius_km"] == 3.0
    assert chosen["battery_pct"] == 20 and chosen["tank_pct"] == 25
    assert chosen["kind"] == ra.proposed(tracker)
    _phones(hass, "mobile_app_demo_uno")
    changed = ra.set_options(
        tracker,
        {"radius_km": 40, "battery_pct": 1, "notify": ["mobile_app_demo_uno", "persistent"]},
    )
    assert changed["radius_km"] == 10 and changed["battery_pct"] == 5
    assert changed["notify"] == ["mobile_app_demo_uno"]  # only phones that exist


async def test_both_lines_in_one_notice_with_actions(hass: HomeAssistant, monkeypatch) -> None:
    tracker, calls, _ = await _ready(hass, monkeypatch, {"battery": 18, "fuel": 22}, kind="both")
    sent = await ra.check(tracker, NOON)
    await hass.async_block_till_done()
    assert sent is not None and len(calls) == 1
    lines = calls[0].data["message"].split("\n")
    assert len(lines) == 2
    assert "18 %" in lines[0] and "Demo Lader" in lines[0] and "1,1 km" in lines[0]
    assert "AC 0,35 €/kWh (≈80 min)" in lines[0] and "DC 0,49 (≈15 min)" in lines[0]
    assert "Fern" not in lines[0]  # outside the radius
    assert "22 %" in lines[1] and "Demo Tankstelle" in lines[1] and "2,3 km" in lines[1]
    assert "1,689" in lines[1]  # the cheapest, not the nearest
    titles = [a["title"] for a in calls[0].data["data"]["actions"]]
    assert len(titles) == 3  # Portami qui · Apri in Car Costs · Avvia e paga (saved QR)
    assert calls[0].data["data"]["actions"][0]["uri"].startswith("https://www.google.com/maps/dir/")


async def test_thresholds(hass: HomeAssistant, monkeypatch) -> None:
    tracker, calls, state = await _ready(
        hass, monkeypatch, {"battery": 21, "fuel": 26}, kind="both"
    )
    assert await ra.check(tracker, NOON) is None  # both above
    state["levels"] = {"battery": 21, "fuel": 25}
    sent = await ra.check(tracker, NOON)
    assert sent is not None and "\n" not in sent["message"]  # only the tank
    assert "Demo Tankstelle" in sent["message"]


async def test_nothing_within_the_radius(hass: HomeAssistant, monkeypatch) -> None:
    tracker, calls, _ = await _ready(
        hass, monkeypatch, {"battery": 10}, kind="battery", radius_km=1
    )
    assert await ra.check(tracker, NOON) is None and calls == []


async def test_never_while_charging_nor_in_the_quiet_hours(
    hass: HomeAssistant, monkeypatch
) -> None:
    tracker, calls, state = await _ready(
        hass, monkeypatch, {"battery": 10}, kind="battery", charging=True
    )
    assert await ra.check(tracker, NOON) is None
    state["charging"] = False
    ra.set_options(tracker, {"quiet": True})  # 22–7
    night = NOON.replace(hour=23)
    assert await ra.check(tracker, night) is None
    assert await ra.check(tracker, NOON.replace(hour=6)) is None
    assert await ra.check(tracker, NOON.replace(hour=7)) is not None
    assert state["looked"] == 1


async def test_anti_spam(hass: HomeAssistant, monkeypatch) -> None:
    tracker, calls, state = await _ready(hass, monkeypatch, {"battery": 18}, kind="battery")
    assert await ra.check(tracker, NOON) is not None
    # within 3 hours: never, even 10 points lower
    state["levels"] = {"battery": 5}
    assert await ra.check(tracker, NOON + timedelta(hours=2)) is None
    # after 3 hours, same level and same place: no
    state["levels"] = {"battery": 17}
    assert await ra.check(tracker, NOON + timedelta(hours=4)) is None
    # 10 points lower: yes
    state["levels"] = {"battery": 8}
    assert await ra.check(tracker, NOON + timedelta(hours=4)) is not None
    # moved more than 5 km: yes again (after 3 h)
    state["spot"] = (SPOT[0] + 0.1, SPOT[1])  # ≈11 km north
    assert await ra.check(tracker, NOON + timedelta(hours=8)) is not None
    # back above the threshold, then down again: news again
    state["levels"] = {"battery": 60}
    assert await ra.check(tracker, NOON + timedelta(hours=12)) is None
    state["levels"] = {"battery": 19}
    assert await ra.check(tracker, NOON + timedelta(hours=12, minutes=5)) is not None


def test_cheapest_with_cards_and_blocking_fees() -> None:
    chargers = [
        _charger(
            "A", 1.0, 0.59, 0.69, cards=[{"id": 1, "name": "Demo Karte", "ac": 0.29, "dc": 0.45}]
        ),
        _charger("B", 2.0, 0.39, None),
        _charger("C", 2.0, 0.10, None, fit=False),  # does not fit this car
    ]
    best = ra.cheapest_charger(chargers, 3, 10, [{"id": 1}])
    assert best["charger"]["name"] == "A" and best["card"] == "Demo Karte" and best["price"] == 0.29
    # a blocking fee of 0.10 €/min after 60 min: 20 min of AC = 2 € over 10 kWh → 0.49;
    # the DC card 0.45 with no fee: B at 0.39 is cheaper
    fee = [{"id": 1, "penalty_ac": 0.10, "grace_ac": 60, "penalty_dc": 0.10, "grace_dc": 60}]
    best = ra.cheapest_charger(chargers, 3, 10, fee)
    assert best["charger"]["name"] == "B" and best["price"] == 0.39


def test_cheapest_fuel_by_grade() -> None:
    stations = [
        _station("X", 1.0, 1.70, 1.60),
        _station("Y", 2.9, 1.65, None),
        _station("Z", 4.0, 1.50, 1.40),
    ]
    assert ra.cheapest_fuel(stations, 3, "e10")["station"]["brand"] == "Y"
    assert ra.cheapest_fuel(stations, 3, "diesel")["station"]["brand"] == "X"
    assert ra.cheapest_fuel(stations, 5, "diesel")["station"]["brand"] == "Z"


@pytest.mark.parametrize(
    ("hour", "quiet"), [(21, False), (22, True), (0, True), (6, True), (7, False), (12, False)]
)
def test_quiet_hours_over_midnight(hour: int, quiet: bool) -> None:
    chosen = {**ra.DEFAULTS, "quiet": True}
    assert ra.quiet_now(chosen, datetime(2026, 12, 6, hour, 0)) is quiet


async def test_home_is_said_when_it_costs_less(hass: HomeAssistant, monkeypatch) -> None:
    tracker, calls, _ = await _ready(hass, monkeypatch, {"battery": 18}, kind="battery")
    monkeypatch.setattr(type(tracker), "electricity_price", property(lambda _s: 0.29))
    sent = await ra.check(tracker, NOON)
    assert sent is not None and "0,29" in sent["message"]


# 0.5.1b2: only the kinds that suit the car
async def test_only_the_kinds_that_suit_the_car(hass: HomeAssistant, monkeypatch) -> None:
    tracker = await _car(hass)
    kind = ["phev"]
    monkeypatch.setattr(type(tracker), "vehicle_type", property(lambda _self: kind[0]))
    assert ra.kinds(tracker) == ("battery", "petrol", "both")
    assert ra.set_options(tracker, {"kind": "diesel"})["kind"] == "both"  # no diesel hybrid
    assert ra.set_options(tracker, {"kind": "petrol"})["kind"] == "petrol"
    kind[0] = "electric"
    assert ra.kinds(tracker) == ("battery",)
    assert ra.options(tracker)["kind"] == "battery"  # petrol, chosen before, does not suit it
    kind[0] = "combustion"
    assert ra.kinds(tracker) == ("petrol", "diesel")
    assert ra.options(tracker)["kind"] == "petrol"  # still suits it
    assert ra.set_options(tracker, {"kind": "battery"})["kind"] == "petrol"
