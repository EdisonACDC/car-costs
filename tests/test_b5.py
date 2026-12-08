"""The real case after 0.4.0b4: the km before the first reading were counted twice."""

from homeassistant.core import HomeAssistant

from .test_b4 import SOC, _add_board, _car, _fill, _set

CHARGE = {
    "id": "c1", "kind": "charge", "date": "2026-11-30", "created": "x", "kwh": 16.75,
    "total_cost": 8.21, "location": "public", "source": "manual",
}  # fmt: skip


async def _real(hass: HomeAssistant, board: str | None = "7.6", **options):
    tracker = await _car(hass, board=board, ev_consumption=22, **options)
    _add_board(hass, tracker.opt("car_device"), "overall_average_electric_consumption", "26.74")
    tracker.data.setdefault("board", {})["electric"] = 26.74
    tracker.data["log"] = [_fill("01", "2026-12-01"), dict(CHARGE)]
    hass.states.async_set("sensor.odo", "156")
    _set(hass, SOC, 41)  # 23 % of 19.7 kWh since the first reading
    await hass.async_block_till_done()
    return tracker


async def test_the_km_before_are_not_counted_twice(hass: HomeAssistant) -> None:
    tracker = await _real(hass)
    s = tracker.summary()
    assert (s.fuel_before_basis, s.fuel_before_km, s.fuel_before_l) == ("board", 132, 10.03)
    assert (s.electricity_before_basis, s.electricity_before_kwh) == ("none", 0)
    assert s.electricity_used_kwh == 4.53 <= s.electricity_kwh
    assert 20 <= s.real_cost <= 23
    assert (s.fuel_board, s.fuel_board_trips) == (7.6, False)


async def test_the_km_are_split_by_the_energy(hass: HomeAssistant) -> None:
    tracker = await _real(hass)
    s = tracker.summary()
    electric, petrol = 4.53 / 22 * 100, s.fuel_used_l / 7.6 * 100
    assert s.ev_share_pct == round(electric / (electric + petrol) * 100, 1)
    assert not s.ev_share_measured
    assert 0 < s.ev_km < 30 and s.petrol_km > 115
    assert round(s.ev_km + s.petrol_km) == 135


async def test_petrol_burnt_and_no_consumption_is_not_measured(hass: HomeAssistant) -> None:
    tracker = await _real(hass, board=None)
    s = tracker.summary()
    assert s.fuel_used_l > 0
    assert (s.ev_share_pct, s.ev_km, s.petrol_km) == (None, None, None)


async def test_an_electric_car_never_used_more_than_it_charged(hass: HomeAssistant) -> None:
    tracker = await _real(hass, vehicle_type="electric")
    s = tracker.summary()  # 26.74 x 132 km = 35.3 kWh, but only 16.75 were charged before
    assert (s.electricity_before_basis, s.electricity_before_kwh) == ("board", 16.75)
    tracker.data["log"] = []
    s = tracker.summary()
    assert (s.electricity_before_basis, s.electricity_before_kwh) == ("none", 0)
    assert s.electricity_used_kwh == 4.53
