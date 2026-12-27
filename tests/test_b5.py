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
    # 0.5.6b3: charged before the first reading and not in the battery then: used
    before = round(16.75 - 0.64 * 19.7 / 0.9, 2)
    assert (s.electricity_before_basis, s.electricity_before_kwh) == ("assumed", before)
    assert s.electricity_used_kwh == round(16.75 - 0.41 * 19.7 / 0.9, 2) <= s.electricity_kwh
    assert s.real_cost == round(s.energy_cost - s.tank_value - s.battery_value, 2)
    assert (s.fuel_board, s.fuel_board_trips) == (7.6, False)


async def test_the_km_are_split_by_the_energy(hass: HomeAssistant) -> None:
    tracker = await _real(hass)
    s = tracker.summary()
    electric, petrol = (16.75 - 0.41 * 19.7 / 0.9) / 22 * 100, s.fuel_used_l / 7.6 * 100
    assert s.ev_share_pct == round(electric / (electric + petrol) * 100, 1)
    assert not s.ev_share_measured
    assert 0 < s.ev_km < 50 and s.petrol_km > 85
    assert round(s.ev_km + s.petrol_km) == 135


async def test_petrol_burnt_and_no_consumption_is_not_measured(hass: HomeAssistant) -> None:
    tracker = await _real(hass, board=None)
    s = tracker.summary()
    assert s.fuel_used_l > 0
    assert (s.ev_share_pct, s.ev_km, s.petrol_km) == (None, None, None)


async def test_an_electric_car_never_used_more_than_it_charged(hass: HomeAssistant) -> None:
    tracker = await _real(hass, vehicle_type="electric")
    s = tracker.summary()  # 16.75 charged before, 14.01 of them still in the battery then
    before = round(16.75 - 0.64 * 19.7 / 0.9, 2)
    assert (s.electricity_before_basis, s.electricity_before_kwh) == ("assumed", before)
    tracker.data["log"] = []
    s = tracker.summary()
    assert (s.electricity_before_basis, s.electricity_before_kwh) == (None, None)
    assert s.real_cost == round(s.energy_cost - (s.battery_value or 0), 2)  # no tank
