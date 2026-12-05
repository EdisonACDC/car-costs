"""0.5.0rc4: the plug of a charge point only from what is certain.

Operators number their points as they like: the QR of a point "*1" may be the Type 2 socket. The
plug comes from a source with the point's ID, the user's answer, or a charge there faster than
the car charges with AC. A point given its ID only in order is "to be confirmed". Made-up
station, codes and links (as in test_qr_points).
"""

from __future__ import annotations

import pytest
import voluptuous as vol
from homeassistant.core import HomeAssistant

from custom_components.car_costs import charge_qr, phone_api, points
from custom_components.car_costs.const import DOMAIN

from .test_car_costs import BASE, _setup
from .test_qr_points import BATTERY, BOTH, SITE, Car, on_the_map, scanned_at

AC_POINT = f"{SITE}CS0002*1"  # its QR says "*1": the operator's AC socket
LINK = f"https://laden.m8mit.de/start/{AC_POINT}"


def _scanned(*extra: dict) -> dict:
    data: dict = {"log": list(extra)}
    assert charge_qr.save(data, scanned_at(), LINK)["status"] == "saved"
    return data


def _point(found: dict, short: str = "CS0002 · 1") -> dict:
    return next(p for p in found["points"] if p["short"] == short)


def _charge(**fields) -> dict:
    return {
        "id": "c18",
        "kind": "charge",
        "date": "2026-12-05",
        "created": "2026-12-05T17:00:00+00:00",
        "kwh": 18.0,
        "total_cost": 8.82,
        "location": "public",
        "source": "receipt",
        "priced": True,
        "evse_id": AC_POINT,
        **fields,
    }


def test_the_number_of_a_point_does_not_say_its_plug() -> None:
    found = points.describe(Car(_scanned()), on_the_map(), BOTH, BATTERY)
    point = _point(found)
    assert point["qr"] is not None
    assert point["plug_sure"] is False  # "*1" was given the first point, a CCS: not certain
    assert point["plug_guess"] == "CCS"  # proposed when asking
    # the notice does not name an uncertain plug
    assert charge_qr._point_label(point) == "CS0002 · 1"


def test_all_points_alike_need_no_question() -> None:
    station = on_the_map()
    station["points"] = [points.make(None, [("Type 2", 22, False)]) for _ in range(4)]
    point = _point(points.describe(Car(_scanned()), station, BOTH, BATTERY))
    assert point["plug_sure"] is True and point["plug"] == "Type 2"


def test_the_answer_is_kept_and_moves_the_point() -> None:
    data = _scanned()
    kept = points.set_plug(data, AC_POINT.replace("*1", "*01"), "Type 2")
    assert kept and kept["plug"] == "Type 2"
    point = _point(points.describe(Car(data), on_the_map(), BOTH, BATTERY))
    assert (point["plug"], point["dc"], point["plug_sure"], point["plug_by"]) == (
        "Type 2",
        False,
        True,
        "user",
    )
    assert point["kw"] == 22  # the source's Type 2 point: its power
    assert "plug_check" not in point
    # changed again ("Change plug type"): CCS, to the DC group
    points.set_plug(data, AC_POINT, "CCS")
    point = _point(points.describe(Car(data), on_the_map(), BOTH, BATTERY))
    assert (point["plug"], point["dc"], point["kw"]) == ("CCS", True, 50)
    assert points.set_plug(data, AC_POINT, "Schuko") is None
    assert points.set_plug(data, "not an id", "CCS") is None


def test_a_charge_faster_than_ac_is_dc() -> None:
    data = _scanned(_charge(time_start="16:20", time_end="17:20"))  # 18 kWh in 1 h: 18 kW
    point = _point(points.describe(Car(data), on_the_map(), BOTH, BATTERY))
    assert point["plug"] == "CCS" and point["dc"] is True and point["plug_sure"] is True
    # 18 kWh in 2 h is 9 kW: AC or a slow DC, not known
    data = _scanned(_charge(time_start="16:20", time_end="18:20"))
    assert _point(points.describe(Car(data), on_the_map(), BOTH, BATTERY))["plug_sure"] is False


def test_a_dc_charge_on_a_point_marked_ac_is_asked() -> None:
    data = _scanned(_charge(duration_min=60))
    points.set_plug(data, AC_POINT, "Type 2")
    point = _point(points.describe(Car(data), on_the_map(), BOTH, BATTERY))
    assert point["plug"] == "Type 2"
    assert point["plug_check"] == {"kw": 18.0, "date": "2026-12-05", "entry": "c18"}
    # "No, it is AC": not asked again for that charge
    points.set_plug(data, AC_POINT, "Type 2", seen="c18")
    assert "plug_check" not in _point(points.describe(Car(data), on_the_map(), BOTH, BATTERY))
    # a source that says AC, and a charge said DC: asked too
    station = on_the_map()
    station["points"] = [points.make(AC_POINT, [("Type 2", 22, False)])]
    data = {"log": [_charge(id="c2", kwh=10.0, current="dc")]}
    point = _point(points.describe(Car(data), station, BOTH, BATTERY))
    assert point["plug_by"] == "source"
    assert point["plug_check"]["entry"] == "c2" and point["plug_check"]["kw"] is None


def test_the_kw_of_a_charge() -> None:
    assert points.charge_kw({"kwh": 18, "duration_min": 60}) == 18.0
    assert points.charge_kw({"kwh": 10, "time_start": "23:30", "time_end": "00:30"}) == 10.0
    assert (
        points.charge_kw(
            {
                "kwh": 5.5,
                "started_at": "2026-12-05T10:00:00+01:00",
                "ended_at": "2026-12-05T10:30:00+01:00",
            }
        )
        == 11.0
    )
    assert points.charge_kw({"kwh": 5, "duration_min": 2}) is None  # too short to tell
    assert points.charge_kw({"kwh": 5}) is None
    # AC is never certain: the cards say AC when nothing was said
    assert points.was_dc({"kwh": 7, "duration_min": 60, "current": "ac"}, 11) is None
    assert points.was_dc({"kwh": 12, "duration_min": 60}, 11) is True
    assert points.was_dc({"kwh": 11.4, "duration_min": 60}, 11) is None
    assert points.was_dc({"current": "dc"}, 11) is True


def test_a_linked_phone_may_say_the_plug() -> None:
    """The app on a linked phone calls the services through phone_api: allowed to who edits."""
    assert phone_api.SERVICES["set_point_plug"] == phone_api.EDIT


async def test_the_service_keeps_the_answer(hass: HomeAssistant) -> None:
    entry = await _setup(hass, BASE)
    tracker = entry.runtime_data
    answer = await hass.services.async_call(
        DOMAIN,
        "set_point_plug",
        {"evse": AC_POINT, "plug": "Type 2", "seen": "c18"},
        blocking=True,
        return_response=True,
    )
    assert answer["point"]["plug"] == "Type 2" and answer["point"]["seen"] == ["c18"]
    assert tracker.data["point_plugs"][points.point_id(AC_POINT)]["plug"] == "Type 2"
    with pytest.raises(vol.Invalid):
        await hass.services.async_call(
            DOMAIN, "set_point_plug", {"evse": AC_POINT, "plug": "Schuko"}, blocking=True
        )
