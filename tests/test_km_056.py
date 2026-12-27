"""0.5.6: the litres of a long trip are not lost, no impossible electric km, no false 0 %, one
trip for one journey, and the measured days older than the recorder are kept. Made-up numbers."""

from __future__ import annotations

from typing import Any

from homeassistant.core import HomeAssistant

from custom_components.car_costs import kmmeter

from .test_b4 import _car
from .test_rc3 import _at, _readings
from .test_rc8_rebuild import _recorder

SIZES = kmmeter.Sizes(battery_kwh=20, tank_l=50, ev_per_100=22, petrol_per_100=None)
DAY = "2026-11-10"

# (time, km, battery %, tank %)
JOURNEY = [
    ("04:00", 5000, 100, 100),
    ("05:30", 5000, 70, 100),
    ("06:00", 5100, 70, 98),
    ("07:00", 5100, 55, 98),
    ("07:40", 5230, 55, 80),
    ("09:40", 5230, 8, 80),
    ("09:43", 5450, 8, 46),
    ("10:30", 5450, 4, 46),
    ("10:33", 5500, 4, 38),
    ("11:50", 5590, 4, 38),
    ("11:57", 5590, 0, 38),
    ("12:30", 5610, 0, 20),
    ("16:30", 5610, 0, 20),
]


def _run(rows: list[tuple[str, float, float, float]]) -> dict[str, Any]:
    meter: dict[str, Any] = {}
    for clock, km, soc, tank in rows:
        kmmeter.step(meter, kmmeter.Reading(_at(f"{DAY} {clock}"), km, soc, tank), SIZES)
    return meter


def test_a_long_journey_keeps_its_litres_and_is_one_trip() -> None:
    meter = _run(JOURNEY)
    total = kmmeter.totals(meter)
    assert total is not None
    assert round(total["l"], 2) == 40 and round(total["kwh"], 2) == 20
    assert 480 <= total["petrol_km"] <= 550 and 60 <= total["ev_km"] <= 130
    assert round(total["petrol_km"] + total["ev_km"]) == 610 and meter["pending"] == []
    [trip] = kmmeter.trips(meter)
    assert trip["km"] == 610 and trip["l"] == 40 and trip["kwh"] == 20
    assert trip["kind"] == "mixed"
    hours = (_at(trip["end"][:16]) - _at(trip["start"][:16])).total_seconds() / 3600
    assert trip["km"] / hours <= kmmeter.MAX_KMH


def test_a_false_zero_is_ignored() -> None:
    meter = _run(
        [
            ("08:00", 5000, 100, 60),
            ("09:00", 5000, 0, 60),
            ("09:10", 5002, 0, 60),
            ("09:30", 5002, 99, 60),
            ("11:00", 5002, 99, 60),
        ]
    )
    total = kmmeter.totals(meter)
    assert total is not None
    assert total["kwh"] + total["idle_kwh"] < 1
    assert all(t["kwh"] < 1 for t in kmmeter.trips(meter))


def test_a_true_zero_after_a_trip_counts() -> None:
    meter = _run([("08:00", 5000, 50, 60), ("09:00", 5045, 0, 60)])
    assert round(kmmeter.totals(meter)["kwh"], 2) == 10  # type: ignore[index]


def test_a_zero_that_stays_is_believed() -> None:
    meter = _run([("08:00", 5000, 50, 60), ("09:00", 5000, 0, 60), ("12:00", 5000, 0, 60)])
    assert meter["last"]["battery"] == 0


def test_litres_confirmed_by_a_reading_of_the_battery_alone_go_to_the_last_trip() -> None:
    meter = _run(
        [
            ("08:00", 5000, 90, 80),
            ("09:00", 5040, 50, 80),  # electric
            ("09:05", 5040, 50, 70),  # 10 %: nothing explains it yet
            ("09:20", 5040, 48, 70),  # confirmed, the km still
        ]
    )
    total = kmmeter.totals(meter)
    assert total is not None and round(total["l"], 2) == 5
    assert round(total["ev_km"] + total["petrol_km"]) == 40
    [trip] = kmmeter.trips(meter)
    assert trip["l"] == 5 and trip["petrol_km"] > 0


def test_km_the_battery_cannot_have_driven_wait_for_the_tank() -> None:
    meter = _run([("08:00", 5000, 80, 60), ("09:30", 5140, 66, 60)])  # 140 km on 2.8 kWh
    assert [p[1] for p in meter["pending"]] == [140]
    assert kmmeter.trips(meter)[0]["kind"] == "unknown"


def test_a_charge_between_makes_two_trips() -> None:
    meter = _run(
        [
            ("08:00", 5000, 90, 60),
            ("08:30", 5030, 55, 60),
            ("08:50", 5030, 90, 60),
            ("09:10", 5050, 65, 60),
        ]
    )
    assert [t["km"] for t in kmmeter.trips(meter)] == [20, 30]


def test_an_impossible_speed_is_never_shown() -> None:
    meter = _run([("08:00", 5000, 100, 100), ("08:02", 5258, 100, 70)])
    [trip] = kmmeter.trips(meter)
    hours = (_at(trip["end"][:16]) - _at(trip["start"][:16])).total_seconds() / 3600
    assert trip["approx"] and trip["km"] / hours <= kmmeter.MAX_KMH


async def test_days_before_the_recorder_are_kept(hass: HomeAssistant, monkeypatch) -> None:
    tracker = await _car(hass, ev_consumption=22, battery_capacity=19.7, tank_capacity=45)
    old = {
        "since": _at("2026-11-20 08:00").isoformat(),
        "since_day": "2026-11-20",
        "since_odometer": 40,
        "version": 2,
        "days": {
            "2026-11-25": {"ev_km": 30.0, "petrol_km": 5.0, "kwh": 6.0, "l": 0.4,
                           "idle_kwh": 0.0, "climate_kwh": 0.0},
        },
        "trips": [
            {"start": _at("2026-11-25 08:00").isoformat(),
             "end": _at("2026-11-25 09:00").isoformat(),
             "km": 35, "wait": 0.0, "ev_km": 30.0, "petrol_km": 5.0, "kwh": 6.0, "l": 0.4}
        ],
        "before": {"km": 19.0, "ev_km": 10.0, "petrol_km": 9.0, "kwh": 2.0},
    }  # fmt: skip
    tracker.data[kmmeter.KEY] = dict(old)
    _recorder(monkeypatch, tracker)  # what the recorder has: from 02/12
    assert await tracker.async_rebuild_meter() is True
    meter = tracker.data[kmmeter.KEY]
    assert meter["version"] == kmmeter.VERSION
    assert meter["since_day"] == "2026-11-20" and meter["since_odometer"] == 40
    assert meter["days"]["2026-11-25"]["ev_km"] == 30
    assert meter["before"] == old["before"]
    assert kmmeter.trips(meter)[-1]["km"] == 35
    measured = sum(v["ev_km"] for d, v in meter["days"].items() if d >= "2026-12-02")
    assert round(measured) == 53
    assert tracker.data[kmmeter.BACKUP] == old
    assert _readings()  # the sequence the recorder gave


async def test_the_tank_the_fills_show_is_proposed_not_set(hass: HomeAssistant) -> None:
    tracker = await _car(hass, ev_consumption=22, battery_capacity=20, tank_capacity=50)
    meter: dict[str, Any] = {
        "fills": [[_at("2026-11-02 10:00").isoformat(), 60.0],
                  [_at("2026-11-09 10:00").isoformat(), 50.0]]
    }  # fmt: skip
    tracker.data["log"] = [
        {"id": "a", "kind": "refuel", "date": "2026-11-02", "liters": 24.0},
        {"id": "b", "kind": "refuel", "date": "2026-11-09", "liters": 20.0},
    ]
    assert tracker.measured_tank(meter) == 40
    assert tracker.measured_tank({"fills": meter["fills"][:1]}) is None  # one is not enough
    assert tracker._num("tank_capacity") == 50


def test_a_fill_is_remembered_with_its_jump() -> None:
    meter = _run([("08:00", 5000, 50, 20), ("08:05", 5000, 50, 60), ("08:10", 5000, 50, 90)])
    assert [jump for _when, jump in meter["fills"]] == [70]


def _with(rows, motion=(), counter=None) -> dict[str, Any]:
    """The journey with the movement sensor's on/off and/or the car's trip counter."""
    meter: dict[str, Any] = {}
    events = [(c, "reading", (km, soc, tank)) for c, km, soc, tank in rows]
    events += [(c, "motion", on) for c, on in motion]
    for clock, kind, value in sorted(events, key=lambda e: (e[0], e[1] != "motion")):
        at = _at(f"{DAY} {clock}")
        if kind == "motion":
            kmmeter.saw_motion(meter, at, value)
            continue
        km, soc, tank = value
        r = kmmeter.Reading(at, km, soc, tank)
        if counter:
            r.trip_km = counter.get(km)
        kmmeter.step(meter, r, SIZES)
    return meter


MOTION = [("04:20", True), ("09:43", False), ("10:20", True),
          ("10:33", False), ("11:10", True), ("12:30", False)]  # fmt: skip
COUNTER = {5000: 0, 5100: 100, 5230: 230, 5450: 450, 5500: 500, 5590: 590, 5610: 610}


def test_with_the_movement_sensor_one_trip_with_two_stops() -> None:
    [trip] = kmmeter.trips(_with(JOURNEY, motion=MOTION))
    assert (trip["km"], trip["l"], trip["kwh"], trip["stops"]) == (610, 40, 20, 2)
    assert trip["start"].startswith(f"{DAY}T04:20") and trip["end"].startswith(f"{DAY}T12:30")
    assert trip["drive_min"] == 323 + 13 + 80 and not trip["approx"]
    assert len(trip["legs"]) == 6 and round(sum(leg["l"] for leg in trip["legs"]), 1) == 40


def test_with_the_trip_counter_alone_one_trip() -> None:
    [trip] = kmmeter.trips(_with(JOURNEY, counter=COUNTER))
    assert (trip["km"], trip["l"], trip["kwh"], trip["approx"]) == (610, 40, 20, True)


def test_the_counter_starting_again_is_a_new_trip() -> None:
    rows = [("08:00", 5000, 90, 60), ("08:30", 5030, 60, 60), ("08:50", 5050, 40, 60)]
    meter = _with(rows, counter={5000: 0, 5030: 30, 5050: 20})
    assert [t["km"] for t in kmmeter.trips(meter)] == [20, 30]


def test_the_car_s_average_checks_the_litres() -> None:
    meter: dict[str, Any] = {}
    for clock, km, soc, tank, l100 in [("08:00", 5000, 0, 80, None), ("09:00", 5100, 0, 60, 6.0)]:
        r = kmmeter.Reading(_at(f"{DAY} {clock}"), km, soc, tank, trip_km=km - 5000, trip_l100=l100)
        kmmeter.step(meter, r, SIZES)
    [trip] = kmmeter.trips(meter)
    assert trip["l"] == 10 and trip["car_l"] == 6 and trip["check"]


def test_the_app_gets_names_never_positions() -> None:
    meter: dict[str, Any] = {}
    for clock, km, pos in [("08:00", 5000, (10.0, 10.0)), ("09:00", 5040, (11.0, 11.0))]:
        kmmeter.step(meter, kmmeter.Reading(_at(f"{DAY} {clock}"), km, 50, 60, pos=pos), SIZES)
    names = {10.0: {"name": "Città A", "country": "IT"}, 11.0: {"name": "Città B", "country": "DE"}}
    [trip] = kmmeter.trips(meter, place=lambda p: names[p[0]])
    assert (trip["from"]["name"], trip["to"]["name"]) == ("Città A", "Città B")
    assert "11.0" not in str(trip)
