"""0.5.6b2: which readings are one trip (by the km it started from) and no overlapping times.
Made-up numbers."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from custom_components.car_costs import kmmeter

from .test_km_056 import COUNTER, JOURNEY, MOTION, SIZES, _with
from .test_rc3 import _at


def _counted(rows: list[tuple[str, float, float]], soc: dict[str, float] | None = None) -> Any:
    """(day and time, km, trip counter)."""
    meter: dict[str, Any] = {}
    battery = 90.0
    for when, km, counter in rows:
        battery = (soc or {}).get(when, battery)
        kmmeter.step(meter, kmmeter.Reading(_at(when), km, battery, 60, trip_km=counter), SIZES)
    return meter


def _no_overlap(trips: list[dict[str, Any]]) -> None:
    last = None
    for trip in reversed(trips):
        for part in (trip, *trip["legs"]):
            assert datetime.fromisoformat(part["start"]) <= datetime.fromisoformat(part["end"])
        start = datetime.fromisoformat(trip["start"])
        assert last is None or start >= last
        last = datetime.fromisoformat(trip["end"])
        before = None
        for leg in trip["legs"]:
            assert before is None or datetime.fromisoformat(leg["start"]) >= before
            before = datetime.fromisoformat(leg["end"])


def test_short_trips_on_different_days_stay_apart() -> None:
    meter = _counted(
        [
            ("2026-11-10 08:00", 1000, 0),
            ("2026-11-10 09:00", 1002, 2),
            ("2026-11-11 09:00", 1004, 2),
            ("2026-11-13 09:00", 1018, 13),
        ],
        soc={"2026-11-13 09:00": 70},
    )
    assert [t["km"] for t in kmmeter.trips(meter)] == [14, 2, 2]


def test_a_late_counter_does_not_cut_a_long_trip() -> None:
    rows = [(5000, 0), (5004, 0), (5110, 110), (5450, 450), (5500, 500), (5590, 500), (5610, 610)]
    meter = _counted([(f"2026-11-10 {8 + i:02d}:00", km, c) for i, (km, c) in enumerate(rows)])
    [trip] = kmmeter.trips(meter)
    assert trip["km"] == 610 and len(trip["legs"]) == 6
    _no_overlap([trip])


def test_a_counter_before_the_km_is_not_a_start_further_back() -> None:
    meter = _counted(
        [
            ("2026-11-10 08:00", 7000, 20),
            ("2026-11-10 08:30", 7000, 110),
            ("2026-11-10 09:00", 7090, 110),
        ]
    )
    [trip] = kmmeter.trips(meter)
    assert trip["km"] == 90 and meter["car_trip"]["origin"] == 6980


def test_legs_follow_each_other_and_trips_never_overlap() -> None:
    for meter in (_with(JOURNEY, motion=MOTION), _with(JOURNEY, counter=COUNTER)):
        _no_overlap(kmmeter.trips(meter))
    [trip] = kmmeter.trips(_with(JOURNEY, motion=MOTION))
    starts = [leg["start"][11:16] for leg in trip["legs"]]
    assert starts == ["04:20", "06:00", "07:40", "10:20", "11:10", "11:50"]


def test_a_drive_that_ends_as_the_km_come_belongs_to_the_trip_before() -> None:
    meter: dict[str, Any] = {}

    def read(clock: str, km: float, soc: float) -> None:
        kmmeter.step(meter, kmmeter.Reading(_at(f"2026-11-10 {clock}"), km, soc, 60), SIZES)

    read("07:00", 1000, 80)
    kmmeter.saw_motion(meter, _at("2026-11-10 08:00"), True)
    read("08:29", 1010, 70)
    kmmeter.saw_motion(meter, _at("2026-11-10 08:30"), False)
    read("09:00", 1010, 90)  # a charge
    kmmeter.saw_motion(meter, _at("2026-11-10 10:00"), True)
    kmmeter.saw_motion(meter, _at("2026-11-10 10:30"), False)
    read("10:31", 1020, 80)
    second, first = kmmeter.trips(meter)
    assert first["start"][11:16] == "08:00" and second["start"][11:16] == "10:00"
    assert second["drive_min"] == 30
    _no_overlap([second, first])


def test_a_litre_on_a_short_trip_is_no_warning() -> None:
    meter: dict[str, Any] = {}
    for clock, km, tank, l100 in [("08:00", 5000, 80, None), ("09:00", 5025, 74, 8.0)]:
        r = kmmeter.Reading(_at(f"2026-11-10 {clock}"), km, 0, tank, trip_km=km - 5000)
        r.trip_l100 = l100
        kmmeter.step(meter, r, SIZES)
    [trip] = kmmeter.trips(meter)
    assert (trip["l"], trip["car_l"], trip["check"]) == (3, 2, False)
