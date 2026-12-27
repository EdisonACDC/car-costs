"""0.5.1b2: the km card of Costs. The measured km apart from the estimate before the first
reading, this week / this month / since always, and the trips. Made-up readings in the shape of
the real ones (tests/test_rc3.py)."""

from __future__ import annotations

from datetime import datetime

from homeassistant.core import HomeAssistant

from custom_components.car_costs import kmmeter

from .test_b4 import SOC, TANK, _car, _set
from .test_rc3 import HISTORY, SIZES, _at, _measured, _readings


def test_the_trips_of_the_real_days() -> None:
    meter = _measured(_readings())
    trips = kmmeter.trips(meter)
    assert [t["kind"] for t in trips] == ["ev"] * len(trips)  # all electric
    assert round(sum(t["km"] for t in trips)) == 53 == round(sum(t["ev_km"] for t in trips))
    assert trips[0]["end"].startswith("2026-12-05T16:00")  # newest first
    # the short trip at noon waited for the drop of the afternoon and has its part of it
    noon = next(t for t in trips if t["end"].startswith("2026-12-05T12:00"))
    assert noon["km"] == 2 and noon["kwh"] > 0
    driving_kwh = kmmeter.totals(meter)["kwh"]  # type: ignore[index]
    assert round(sum(t["kwh"] for t in trips), 1) == round(driving_kwh, 1)


def test_readings_while_moving_are_one_trip() -> None:
    meter: dict = {}
    start = [(_at(w), km, soc) for w, km, soc, *_ in HISTORY[:1]]
    for at, km, soc in start:
        kmmeter.step(meter, kmmeter.Reading(at, km, soc, 64, False, moving=False), SIZES)
    drive = [
        ("2026-12-03 08:00", 158, 58, True),
        ("2026-12-03 08:10", 164, 52, True),
        ("2026-12-03 08:20", 170, 45, False),  # parked
        ("2026-12-03 17:00", 176, 40, True),  # the next trip
    ]
    for w, km, soc, moving in drive:
        kmmeter.step(meter, kmmeter.Reading(_at(w), km, soc, 64, False, moving=moving), SIZES)
    trips = kmmeter.trips(meter)
    assert [t["km"] for t in trips] == [6, 17]
    assert trips[1]["start"].startswith("2026-12-02T22:24") and trips[1]["kind"] == "ev"


def test_what_a_trip_was() -> None:
    def trip(ev: float, petrol: float, wait: float = 0.0) -> dict:
        return {"ev_km": ev, "petrol_km": petrol, "wait": wait}

    assert kmmeter.trip_kind(trip(10, 0)) == "ev"
    assert kmmeter.trip_kind(trip(0, 21)) == "petrol"
    assert kmmeter.trip_kind(trip(6, 3)) == "mixed"
    assert kmmeter.trip_kind(trip(9.8, 0.2)) == "ev"  # 2 %: rounding, not a mixed trip
    assert kmmeter.trip_kind(trip(0, 0, wait=4)) == "unknown"  # waits for the battery


def test_only_the_last_trips_are_kept(monkeypatch) -> None:
    monkeypatch.setattr(kmmeter, "MAX_TRIPS", 60)
    meter: dict = {}
    at = datetime(2026, 12, 1, 6, 0, tzinfo=_at("2026-12-01 06:00").tzinfo)
    soc = 90.0
    for n in range(kmmeter.MAX_TRIPS + 15):
        km = 100 + n * 2
        soc -= 0.5 if n % 2 else 0
        when = at.replace(day=1 + n // 24, hour=n % 24)
        kmmeter.step(meter, kmmeter.Reading(when, km, soc, 64, False, moving=False), SIZES)
    assert len(meter["trips"]) <= kmmeter.MAX_TRIPS + 1
    assert len(kmmeter.trips(meter)) == 20


async def test_the_periods_measured_and_estimated_apart(hass: HomeAssistant) -> None:
    tracker = await _car(hass, ev_consumption=22, battery_capacity=19.7, tank_capacity=45)
    tracker.data["log"] = [
        {"id": "c1", "kind": "charge", "date": "2026-12-02", "created": "2026-12-02T15:00:00+00:00",
         "kwh": 16.75, "total_cost": 8.21, "location": "public", "source": "manual"},
    ]  # fmt: skip
    for r in _readings():
        tracker.meter_step(r)
    hass.states.async_set("sensor.odo", "206")
    _set(hass, SOC, 31)
    _set(hass, TANK, 64)
    await hass.async_block_till_done()
    s = tracker.summary(today=_at("2026-12-05 18:00").date())
    p = s.km_periods
    assert p is not None and set(p) == {"week", "month", "all"}
    # only measured km in each period: all electric since the first reading
    for name in ("week", "month"):
        assert (p[name]["ev_km"], p[name]["petrol_km"], p[name]["ev_pct"]) == (53, 0, 100), name
        # 0.5.6b3: the litres of the km before the readings are on their days, this period's too
        assert 0 < p[name]["l"] < p["all"]["l"]
    # 0.5.6b3: "since always" is the cost box: all the km, the estimated ones included
    assert (p["all"]["ev_km"], p["all"]["petrol_km"]) == (129.1, 55.9)
    assert (p["all"]["l"], p["all"]["cost"]) == (s.fuel_used_l, s.real_cost)
    assert p["all"]["kwh"] == s.electricity_used_kwh
    assert p["week"]["from"] == "2026-11-30"  # Monday
    assert p["month"]["from"] == "2026-12-01"
    # the estimate before the first reading: in "since always", and its December part apart
    # this month, as the month's line of 0.5.0rc9
    assert (p["all"]["est_ev_km"], p["all"]["est_petrol_km"]) == (76.1, 55.9)
    assert p["month"]["est_ev_km"] == round(76.1 * 0.4, 1)
    assert s.trips and all(t["cost"] is not None for t in s.trips if t["kind"] != "unknown")
    assert round(sum(t["km"] for t in s.trips)) == 53
