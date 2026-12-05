"""0.5.0rc1: the QR codes saved at a station whose source does not know its points' IDs.

The source knows four points (plug, power) but not their codes: "Punto", "Punto"… The QR codes
saved there and my receipt give them their codes, the one still missing is filled in, and every
point with a QR offers "Start and pay". Made-up station, codes and links.
"""

from __future__ import annotations

from custom_components.car_costs import charge_qr, points

SITE = "DE*ZZZ*E0004242"
LAT, LON = 49.5000, 9.7000
METRES = 1 / 111_195
LINKS = [f"https://laden.m8mit.de/start/{SITE}CS000{p}*{n}" for p, n in ((1, 2), (2, 1), (2, 2))]
BOTH = {"ac": 11.0, "dc": 50.0}
BATTERY = {"level": 30.0, "capacity": 19.7, "efficiency": 90.0}


def scanned_at() -> dict:
    """The station as it was when the QR codes were scanned: no IDs."""
    return {
        "id": "mb9000001",
        "name": "Erfunden Handel KG",
        "operator": "Erfunden Handel KG",
        "address": "Beispielallee 3, Musterstadt",
        "lat": LAT,
        "lon": LON,
        "evse": [],
    }


def on_the_map(
    station_id: str = "reg-4711", metres: float = 35, operator: str = "Erfunden Handel"
) -> dict:
    """The same station from another source: another ID, a few metres off, points without IDs."""
    return {
        "id": station_id,
        "name": operator,
        "operator": operator,
        "lat": LAT + metres * METRES,
        "lon": LON,
        "evse": [],
        "points": [
            points.make(None, [("CCS", 50, True)]),
            points.make(None, [("Type 2", 22, False)]),
            points.make(None, [("CCS", 50, True)]),
            points.make(None, [("Type 2", 22, False)]),
        ],
    }


class Car:
    def __init__(self, data: dict) -> None:
        self.data = data


def receipt() -> dict:
    return {
        "id": "r1",
        "kind": "charge",
        "date": "2026-12-03",
        "created": "2026-12-03T17:00:00+00:00",
        "kwh": 20.0,
        "total_cost": 9.8,
        "location": "public",
        "source": "receipt",
        "priced": True,
        "evse_id": f"{SITE}CS0002*1",
        "latitude": LAT,
        "longitude": LON,
    }


def saved_three() -> dict:
    data: dict = {"log": [receipt()]}
    for link in LINKS:
        assert charge_qr.save(data, scanned_at(), link)["status"] == "saved"
    del data["charge_qr"][0]["short"]  # saved by an older version: no code on it
    return data


def test_the_points_get_the_codes_of_my_qr_codes_and_receipts() -> None:
    data = saved_three()
    found = points.describe(Car(data), on_the_map(), BOTH, BATTERY)
    by_code = {p["short"]: p for p in found["points"]}
    assert sorted(by_code) == ["CS0001 · 1", "CS0001 · 2", "CS0002 · 1", "CS0002 · 2"]
    assert len(found["points"]) == 4  # the same four points, not four more
    with_qr = sorted(code for code, p in by_code.items() if p["qr"])
    assert with_qr == ["CS0001 · 2", "CS0002 · 1", "CS0002 · 2"]
    assert all(by_code[c]["qr"]["ask"] is False for c in with_qr)
    assert by_code["CS0001 · 1"]["qr"] is None  # the one to scan still
    assert by_code["CS0001 · 1"]["code_from"] == "guess"
    # each point keeps the plug the source gave it
    assert all(p["plug"] in ("CCS", "Type 2") and p["kw"] for p in found["points"])
    # what I paid there, at its point
    assert found["last"]["short"] == "CS0002 · 1" and found["last"]["price"] == 0.49
    assert by_code["CS0002 · 1"]["mine"] == {"price": 0.49, "date": "2026-12-03"}


def test_the_same_id_or_a_point_written_otherwise() -> None:
    data = saved_three()
    # the map's station is the one scanned: its own ID
    found = points.describe(Car(data), on_the_map(station_id="mb9000001", metres=0), BOTH, BATTERY)
    assert sum(1 for p in found["points"] if p["qr"]) == 3
    # "*1" and "*01", in lower case with spaces: the same point
    data["charge_qr"][1]["evse"] = f"{SITE.lower()} cs0002*01".replace("*", "* ", 1)
    found = points.describe(Car(data), on_the_map(), BOTH, BATTERY)
    assert sum(1 for p in found["points"] if p["qr"]) == 3


def test_another_station_nearby_does_not_get_them() -> None:
    data = saved_three()
    other = on_the_map(station_id="reg-9", metres=45, operator="Andere Energie AG")
    found = points.describe(Car(data), other, BOTH, BATTERY)
    assert not any(p["qr"] for p in found["points"])
    assert all(p["short"] is None for p in found["points"])  # nothing to name them with
    assert found["last"] is None


def test_without_the_points_the_qr_codes_and_receipts_make_them() -> None:
    data = saved_three()
    bare = {**on_the_map(metres=0), "points": []}
    found = points.describe(Car(data), bare, BOTH, BATTERY)
    assert sorted(p["short"] for p in found["points"]) == ["CS0001 · 2", "CS0002 · 1", "CS0002 · 2"]
    assert all(p["qr"] for p in found["points"])


def test_old_qr_codes_get_their_code() -> None:
    data = saved_three()
    assert "short" not in data["charge_qr"][0]
    assert charge_qr.migrate(data) is True
    assert data["charge_qr"][0]["short"] == "CS0001 · 2" and data["charge_qr"][0]["point"] == "2"
    assert charge_qr.migrate(data) is False  # once


def test_the_same_qr_again_is_already_saved() -> None:
    data = saved_three()
    first = next(q for q in data["charge_qr"] if q["url"] == LINKS[1])
    again = charge_qr.save(data, scanned_at(), LINKS[1])
    assert again["status"] == "saved" and again["already"] is True
    assert again["qr"]["saved"] == first["saved"] and again["qr"]["short"] == "CS0002 · 1"
    assert len(charge_qr.saved(data)) == 3
    new = charge_qr.save({}, scanned_at(), LINKS[0])
    assert new["already"] is False
