"""The map's data, with made-up answers of the services."""

from __future__ import annotations

import re

from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er

from custom_components.car_costs import places
from custom_components.car_costs.const import DOMAIN

from .fake_car import make_car
from .test_car_costs import BASE, _setup
from .test_phones import APP, _auth, _pair

HOME = (48.78, 9.18)


def _location(number: int, lat: float, lon: float, source: str, status: str, tariff=None):
    connector = {
        "standard": "IEC_62196_T2",
        "power_type": "AC_3_PHASE",
        "max_electric_power": 22000,
        "tariff_ids": [tariff] if tariff else [],
    }
    fast = {"standard": "IEC_62196_T2_COMBO", "power_type": "DC", "max_electric_power": 150000}
    return {
        "id": str(number),
        "source": source,
        "address": f"Street {number}",
        "city": "Stuttgart",
        "operator": {"name": f"Operator {number}"},
        "coordinates": {"lat": lat, "lon": lon},
        "charging_pool": [
            {"evses": [{"status": status, "connectors": [connector]}]},
            {
                "evses": [
                    {"status": "CHARGING" if status != "STATIC" else status, "connectors": [fast]}
                ]
            },
        ],
    }


LOCATIONS = [
    _location(1, 48.781, 9.181, "datex2_enbw", "AVAILABLE", "abc"),
    _location(2, 48.79, 9.2, "datex2_ecomovement", "AVAILABLE"),
    _location(3, 48.7811, 9.1811, "bnetza_api", "STATIC"),  # the same place as 1
    _location(4, 48.8, 9.15, "bnetza_api", "STATIC"),
    _location(5, 49.5, 9.18, "bnetza_api", "STATIC"),  # 80 km away
]
TARIFFS = [
    {
        "original_id": "abc",
        "currency": "EUR",
        "elements": [
            {
                "price_components": [
                    {
                        "type": "ENERGY",
                        "price": 0.5,
                        "taxes": [{"percentage": "19"}],
                        "tax_included": False,
                    }
                ]
            },
            {"price_components": [{"type": "TIME", "price": 0.1}]},
        ],
    }
]
FUEL = {
    "ok": True,
    "stations": [
        {
            "id": "x",
            "brand": "Aral",
            "street": "Hauptstr.",
            "houseNumber": "1",
            "place": "Stuttgart",
            "lat": 48.782,
            "lng": 9.182,
            "e10": 1.689,
            "e5": 1.749,
            "diesel": 1.599,
            "isOpen": True,
        },
        {
            "id": "y",
            "brand": "Jet",
            "lat": 48.76,
            "lng": 9.17,
            "e10": False,
            "e5": None,
            "diesel": 1.579,
        },
    ],
}


def _mock(aioclient_mock) -> None:
    aioclient_mock.get(re.compile(r".*/ocpi/3\.0/locations.*"), json={"items": LOCATIONS})
    aioclient_mock.get(re.compile(r".*/ocpi/3\.0/tariffs.*"), json={"items": TARIFFS})
    aioclient_mock.get(re.compile(r".*tankerkoenig.*"), json=FUEL)


def _at_home(hass: HomeAssistant) -> None:
    hass.config.latitude, hass.config.longitude = HOME


async def test_map(hass: HomeAssistant, hass_client, aioclient_mock) -> None:
    _at_home(hass)
    entry = await _setup(
        hass, {**BASE, "tankerkoenig_key": "secret-key", "car_device": make_car(hass)}
    )
    _mock(aioclient_mock)
    await hass.services.async_call(
        DOMAIN,
        "add_charge",
        {
            "kwh": 10,
            "total_cost": 4.9,
            "station": "Operator 1",
            "latitude": 48.781,
            "longitude": 9.181,
        },
        blocking=True,
    )
    await hass.services.async_call(
        DOMAIN, "add_charge", {"kwh": 10, "station": "estimate only"}, blocking=True
    )
    client = await hass_client()
    url = f"/api/car_costs/map?config_entry_id={entry.entry_id}&radius=10&center=car"
    res = await client.get(url)
    assert res.status == 200
    text = await res.text()
    assert "secret-key" not in text
    data = await res.json()
    assert data["center"]["kind"] == "car" and data["errors"] == []
    names = [c["name"] for c in data["chargers"]]
    assert names == ["Operator 1", "Operator 2", "Operator 4"]
    first = data["chargers"][0]
    assert (first["price"], first["extra_fees"]) == (0.595, True)
    assert (first["free"], first["total"], first["ac_kw"], first["dc_kw"]) == (1, 2, 22, 150)
    assert first["mine"]["price"] == 0.49
    assert data["chargers"][2]["free"] is None and data["chargers"][2]["price"] is None
    assert [p["name"] for p in data["mine"]] == ["Operator 1"]
    assert [(s["name"], s["prices"]["e10"]) for s in data["fuel"]] == [
        ("Aral", 1.689),
        ("Jet", None),
    ]

    # cached, and only the rounded centre was sent
    calls = len(aioclient_mock.mock_calls)
    assert (await client.get(url)).status == 200
    assert len(aioclient_mock.mock_calls) == calls
    sent = [str(c[1]) for c in aioclient_mock.mock_calls]
    assert any("lat=48.78" in u for u in sent)
    assert not any("48.781" in u or "9.181" in u for u in sent)


async def test_map_without_keys_and_with_ha_stations(
    hass: HomeAssistant, hass_client, aioclient_mock
) -> None:
    _at_home(hass)
    entry = await _setup(hass)
    aioclient_mock.get(re.compile(r".*/ocpi/3\.0/.*"), status=500)
    client = await hass_client()
    url = f"/api/car_costs/map?config_entry_id={entry.entry_id}&radius=7&center=car"
    data = await (await client.get(url)).json()
    assert data["radius"] == 10 and data["center"]["kind"] == "home"
    assert data["errors"] == ["chargers_failed", "no_fuel_source"]

    registry = er.async_get(hass)
    for fuel, price in (("e10", "1.659"), ("diesel", "1.559")):
        made = registry.async_get_or_create("sensor", "tankerkoenig", f"s1_{fuel}")
        hass.states.async_set(
            made.entity_id,
            price,
            {
                "fuel_type": fuel,
                "brand": "Shell",
                "station_name": "Shell A8",
                "latitude": 48.785,
                "longitude": 9.19,
            },
        )
    data = await (await client.get(url)).json()
    assert data["fuel"][0]["name"] == "Shell" and data["fuel"][0]["source"] == "home_assistant"
    assert data["errors"] == ["chargers_failed"]


async def test_outside_germany_uses_open_charge_map(
    hass: HomeAssistant, hass_client, aioclient_mock
) -> None:
    hass.config.latitude, hass.config.longitude = 45.46, 9.19  # Milan
    entry = await _setup(hass, {**BASE, "ocm_key": "ocm-secret"})
    aioclient_mock.get(
        re.compile(r".*openchargemap.*"),
        json=[
            {
                "ID": 7,
                "AddressInfo": {"Title": "Colonnina", "Latitude": 45.461, "Longitude": 9.191},
                "Connections": [{"PowerKW": 50, "CurrentTypeID": 30, "Quantity": 2}],
                "UsageCost": "0,65 €/kWh",
            }
        ],
    )
    client = await hass_client()
    res = await client.get(f"/api/car_costs/map?config_entry_id={entry.entry_id}")
    data = await res.json()
    assert data["sources"] == ["openchargemap"]
    assert data["chargers"][0]["total"] == 2 and data["chargers"][0]["price_text"] == "0,65 €/kWh"
    assert "ocm-secret" not in await res.text()


async def test_tiles_and_phone(
    hass: HomeAssistant, hass_ws_client, hass_client, hass_client_no_auth, aioclient_mock
) -> None:
    _at_home(hass)
    entry = await _setup(hass)
    hass.config.external_url = "https://ha.example.com"
    aioclient_mock.get(re.compile(r"https://tile\.openstreetmap\.org/.*"), content=b"PNG")
    _mock(aioclient_mock)
    client = await hass_client_no_auth()
    assert (await client.get(f"{APP}/tile/10/1/1")).status == 404  # no phone linked at all
    phone = await _pair(hass, hass_ws_client, client, [entry.entry_id], "view")
    res = await client.get(f"{APP}/tile/10/537/353", headers=_auth(phone))
    assert res.status == 200 and await res.read() == b"PNG"
    assert "CarCosts/" in aioclient_mock.mock_calls[-1][3]["User-Agent"]
    assert (await client.get(f"{APP}/tile/10/537/353")).status == 401
    for bad in ("30/1/1", "2/9/1", "a/b/c"):
        assert (await client.get(f"{APP}/tile/{bad}", headers=_auth(phone))).status == 404
    res = await client.get(f"{APP}/map?config_entry_id={entry.entry_id}", headers=_auth(phone))
    assert res.status == 200 and (await res.json())["chargers"]
    logged_in = await hass_client()
    assert (await logged_in.get("/api/car_costs/tile/10/537/353")).status == 200


def test_prices() -> None:
    assert places.tariff_price({"currency": "CHF", "elements": []}) == (None, False)
    part = {"type": "ENERGY", "price": 0.41, "tax_included": True}
    assert places.tariff_price({"elements": [{"price_components": [part]}]}) == (0.41, False)
