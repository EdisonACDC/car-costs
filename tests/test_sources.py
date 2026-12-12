"""The sources of prices, country by country, with small made-up files in their real shapes."""

from __future__ import annotations

import asyncio
import gzip
import io
import json
import re
import time
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest
from homeassistant.core import HomeAssistant

from custom_components.car_costs import sources
from custom_components.car_costs.sources import es, fi, fr, it, national, nl, ocm, ocpi, pt
from custom_components.car_costs.sources.base import SourceError
from custom_components.car_costs.sources.countries import countries_near, country_of

from .flows import section
from .test_car_costs import BASE, _setup

MILAN = (45.4642, 9.19)
SALZBURG = (47.8, 13.05)
STRASBOURG = (48.5734, 7.7521)


# ------------------------------------------------------------------ countries
@pytest.mark.parametrize(
    ("spot", "code"),
    [
        (MILAN, "IT"),
        ((45.764, 4.8357), "FR"),
        ((40.4168, -3.7038), "ES"),
        ((48.2082, 16.3738), "AT"),
        ((38.7223, -9.1393), "PT"),
        ((52.3676, 4.9041), "NL"),
        (SALZBURG, "AT"),
        (STRASBOURG, "FR"),
        ((48.78, 9.18), "DE"),
        ((51.6, 10.66), "DE"),
        ((60.17, 24.94), "FI"),
        ((32.87, -117.22), None),
    ],
)
def test_country(spot, code) -> None:
    assert country_of(*spot) == code


def test_near_a_border_both_sides() -> None:
    assert countries_near(*SALZBURG, 10)[:2] == ["AT", "DE"]
    assert countries_near(*STRASBOURG, 10)[:2] == ["FR", "DE"]
    assert countries_near(*MILAN, 10) == ["IT"]
    assert countries_near(32.87, -117.22, 25) == []


# ---------------------------------------------------------------------- Italy
IT_PRICES = """Estrazione del 2026-12-02
idImpianto|descCarburante|prezzo|isSelf|dtComu
1|Benzina|1.939|0|01/12/2026 20:00:06
1|Benzina|1.749|1|01/12/2026 20:00:04
1|Gasolio|1.659|1|01/12/2026 20:00:05
1|Blue Diesel|1.999|1|01/12/2026 20:00:05
1|GPL|0.729|0|01/12/2026 20:00:07
2|Metano|1.459|0|01/12/2026 09:00:00
3|Benzina|1.500|1|01/09/2026 09:00:00
"""
IT_HEADER = (
    "idImpianto|Gestore|Bandiera|Tipo Impianto|Nome Impianto|"
    "Indirizzo|Comune|Provincia|Latitudine|Longitudine"
)
IT_STATIONS = f"""Estrazione del 2026-12-02
{IT_HEADER}
1|GESTORE PROVA|Marchio Prova|Stradale|Uno	con tab|VIA ESEMPIO 1  |MILANO|MI|45.466|9.191
2|GESTORE DUE|Pompe Bianche|Stradale|Distributore "Due|VIA ESEMPIO 2|MILANO|MI|45.47|9.2
3|GESTORE TRE|Marchio|Stradale|Vecchio|VIA ESEMPIO 3|MILANO|MI|45.46|9.19
4|GESTORE|Marchio|Stradale|Senza posto|VIA|MILANO|MI|NULL|NULL
"""


@pytest.mark.parametrize("separator", ["|", ";"])
def test_italy(tmp_path: Path, separator: str) -> None:
    for name, content in (("p.csv", IT_PRICES), ("s.csv", IT_STATIONS)):
        (tmp_path / name).write_text(content.replace("|", separator), "utf-8")
    rows, at = it.parse(tmp_path / "p.csv", tmp_path / "s.csv")
    assert at == "2026-12-02T00:00:00+01:00"  # 0.5.2: the day of the extraction
    first, second = (item for _lat, _lon, item in rows)
    assert first["name"] == "Marchio Prova" and first["address"] == "Via Esempio 1, Milano"
    # self service is what is compared; the served price is kept; premium fuel is not "Diesel"
    assert first["prices"] == {"e5": 1.749, "diesel": 1.659, "lpg": 0.729}
    assert first["served"] == {"e5": 1.939, "lpg": 0.729}
    assert second["name"] == 'Distributore "Due' and second["prices"] == {"cng": 1.459}


def test_italy_is_fetched_once_a_day() -> None:
    def at(day: int, hour: int) -> float:
        return datetime(2026, 12, day, hour, tzinfo=ZoneInfo("Europe/Rome")).timestamp()

    assert not it.due(at(3, 9), at(3, 23))
    assert not it.due(at(3, 9), at(4, 7))  # the next morning's file is not out yet (8 to 10)
    assert it.due(at(3, 9), at(4, 8))
    assert it.due(at(3, 7), at(3, 9))


def test_italy_an_old_file_is_asked_again_every_hour_until_noon() -> None:
    """0.5.2b2: on the 12th the map still said "Prezzi di 6 dic alle 08:00"; 0.5.2: at 9:05
    "10 dic" while the file of the 11th was out since 8:45."""

    def at(day: int, hour: int, minute: int = 0) -> float:
        when = datetime(2026, 12, day, hour, minute, tzinfo=ZoneInfo("Europe/Rome"))
        return when.timestamp()

    yesterday, older = "2026-12-11T00:00:00+01:00", "2026-12-10T00:00:00+01:00"
    assert not it.behind(yesterday, at(12, 9)) and it.behind(older, at(12, 9))
    assert it.behind(None, at(12, 9)) and it.behind("2026-12-06T00:00:00+01:00", at(12, 11))
    assert not it.behind(older, at(12, 12))  # after noon: tomorrow's file
    data = it.DATA
    kept = {"fetched": at(12, 8, 5), "at": older, "version": it.VERSION}
    assert not data.wanted(kept, at(12, 8, 50))
    assert data.wanted(kept, at(12, 9, 5))  # an hour later: again
    assert not data.wanted(
        {"fetched": at(12, 11, 30), "at": older, "version": it.VERSION}, at(12, 13)
    )
    assert data.wanted({"fetched": at(12, 11, 30), "at": older, "version": it.VERSION}, at(13, 8))
    fresh = {"fetched": at(12, 9), "at": yesterday, "version": it.VERSION}
    assert not data.wanted(fresh, at(12, 23)) and data.wanted(fresh, at(13, 8))
    # data kept by 0.5.2 or earlier ("…T08:00") is downloaded again at once, whatever the hour
    assert data.wanted({"fetched": at(12, 13), "at": "2026-12-10T08:00:00+01:00"}, at(12, 13, 1))
    assert it.day_of("2026-12-10T08:00:00+01:00") == "2026-12-10T00:00:00+01:00"
    assert it.day_of(None) is None
    # never kept longer than a day, whatever the day of the file says
    assert data.wanted(
        {"fetched": at(12, 9), "at": "2026-12-13T00:00:00+01:00", "version": it.VERSION},
        at(13, 9, 1),
    )


async def test_italy_an_unchanged_file_is_not_downloaded(
    hass: HomeAssistant, hass_client, aioclient_mock, monkeypatch
) -> None:
    """With the Last-Modified kept, If-Modified-Since: a 304 downloads nothing."""
    hass.config.latitude, hass.config.longitude = MILAN
    entry = await _setup(hass)
    modified = "Sat, 12 Dec 2026 07:45:07 GMT"
    aioclient_mock.get(
        re.compile(r".*prezzo_alle_8\.csv"),
        content=IT_PRICES.encode(),
        headers={"Last-Modified": modified},
    )
    aioclient_mock.get(
        re.compile(r".*anagrafica_impianti_attivi\.csv"), content=IT_STATIONS.encode()
    )
    await _map(hass_client, entry)
    await hass.async_block_till_done(wait_background_tasks=True)
    assert it.DATA.state(hass)["meta"]["modified"] == modified
    aioclient_mock.clear_requests()
    aioclient_mock.get(re.compile(r".*prezzo_alle_8\.csv"), status=304)
    monkeypatch.setattr(it.DATA, "due", lambda fetched, now: True)
    before = it.DATA.state(hass)["meta"]["fetched"]
    data = await _map(hass_client, entry)
    await hass.async_block_till_done(wait_background_tasks=True)
    [(_method, _url, _data, headers)] = aioclient_mock.mock_calls  # not the stations' file
    assert headers["If-Modified-Since"] == modified
    meta = it.DATA.state(hass)["meta"]
    assert meta["fetched"] > before and meta["modified"] == modified and data["fuel"]
    assert it.DATA.state(hass)["fails"] == 0


# --------------------------------------------------------------------- France
def test_french_petrol() -> None:
    [station] = fr.parse_fuel(
        [
            {
                "id": 1,
                "adresse": "1 RUE EXEMPLE",
                "ville": "Villeprobe",
                "geom": {"lat": 45.76, "lon": 4.83},
                "gazole_prix": 1.71,
                "gazole_maj": "2026-12-03T08:33:29+00:00",
                "sp95_prix": 1.8,
                "e10_prix": 1.74,
                "sp98_prix": 1.9,
                "gplc_prix": 0.99,
                "e85_prix": 0.8,
            },
            {"id": 2, "geom": {"lat": 45.7, "lon": 4.8}},  # no price at all
        ]
    )
    assert station["prices"] == {"diesel": 1.71, "e5": 1.8, "e10": 1.74, "p98": 1.9, "lpg": 0.99}
    assert station["price_at"] == "2026-12-03T08:33:29+01:00"  # local time, whatever it says


IRVE = (
    "nom_operateur,nom_enseigne,id_station_itinerance,nom_station,adresse_station,"
    "id_pdc_itinerance,puissance_nominale,prise_type_ef,prise_type_2,prise_type_combo_ccs,"
    "prise_type_chademo,gratuit,tarification,date_maj,consolidated_longitude,"
    "consolidated_latitude\n"
    "Op,Enseigne Essai,FRXPA,Station Essai,1 rue Exemple,P1,150000,false,false,true,false,"
    "false,0.55 EUR/kWh,2026-11-12,4.8357,45.764\n"
    "Op,Enseigne Essai,FRXPA,Station Essai,1 rue Exemple,P2,22,false,true,false,false,"
    "false,0.55 EUR/kWh,2026-11-12,4.8357,45.764\n"
    "Op,,Non concerne,Gratuite,2 rue Exemple,P3,7,true,false,false,false,true,,2026-11-01,"
    "4.84,45.77\n"
)


def test_french_charging_points(tmp_path: Path) -> None:
    (tmp_path / "irve.csv").write_text(IRVE, "utf-8")
    one, two = (item for _lat, _lon, item in fr.parse_irve(tmp_path / "irve.csv"))
    assert (one["total"], one["dc_kw"], one["ac_kw"]) == (2, 150, 22)
    assert one["price"] is None and one["price_text"] == "0.55 EUR/kWh" and one["free"] is None
    assert two["price_text"] == "gratuit" and two["operator"] == "Op"
    assert one["price_at"].startswith("2026-11-12T00:00:00")


# ---------------------------------------------------------- Spain and Portugal
SPAIN = {
    "Fecha": "03/12/2026 13:57:47",
    "ListaEESSPrecio": [
        {
            "IDEESS": "1",
            "IDProvincia": "28",
            "Rótulo": "MARCA PRUEBA",
            "Dirección": "CALLE EJEMPLO, 1",
            "Municipio": "Villaprueba",
            "Latitud": "40,417000",
            "Longitud (WGS84)": "-3,703000",
            "Precio Gasolina 95 E5": "1,559",
            "Precio Gasolina 95 E10": "",
            "Precio Gasolina 98 E5": "1,709",
            "Precio Gasoleo A": "1,489",
            "Precio Gases licuados del petróleo": "0,999",
            "Precio Gas Natural Comprimido": "1,299",
            "Tipo Venta": "P",
        }
    ],
}


def test_spain() -> None:
    [station] = es.parse(SPAIN)
    assert station["prices"] == {
        "e5": 1.559,
        "p98": 1.709,
        "diesel": 1.489,
        "lpg": 0.999,
        "cng": 1.299,
    }
    assert station["price_at"] == "2026-12-03T13:57:47+01:00"
    assert (station["lat"], station["lon"]) == (40.417, -3.703)
    with pytest.raises(SourceError):
        es.parse({"mensaje": "mantenimiento"})


async def test_spain_asks_only_the_provinces_nearby(
    hass: HomeAssistant, hass_client, aioclient_mock
) -> None:
    hass.config.latitude, hass.config.longitude = 40.42, -3.7
    entry = await _setup(hass)
    aioclient_mock.get(re.compile(r".*/FiltroProvincia/28$"), json=SPAIN)
    aioclient_mock.get(re.compile(r".*/EstacionesTerrestres/$"), content=json.dumps(SPAIN).encode())
    data = await _map(hass_client, entry)
    assert [s["prices"]["e5"] for s in data["fuel"]] == [1.559]
    assert data["fuel"][0]["country"] == "ES" and data["fuel"][0]["currency"] == "EUR"
    asked = " ".join(str(c[1]) for c in aioclient_mock.mock_calls)
    assert "40.42" not in asked and "-3.7" not in asked  # nothing about the position goes out


def test_portugal(tmp_path: Path) -> None:
    row = {
        "Id": 1,
        "Nome": "Posto Exemplo",
        "Morada": "Rua Exemplo 1",
        "Localidade": "Vila Prova",
        "Latitude": 38.72,
        "Longitude": -9.14,
    }
    rows = [
        {
            **row,
            "Combustivel": "Gasolina simples 95",
            "Preco": "1,699 €",
            "DataAtualizacao": "2026-12-01 09:25",
        },
        {
            **row,
            "Combustivel": "Gasóleo simples",
            "Preco": "1,599 €",
            "DataAtualizacao": "2026-11-26 09:25",
        },
        {
            **row,
            "Combustivel": "Gasóleo especial",
            "Preco": "1,899 €",
            "DataAtualizacao": "2026-12-02 09:25",
        },
    ]
    (tmp_path / "pt.json").write_text(json.dumps({"status": True, "resultado": rows}), "utf-8")
    [(_lat, _lon, station)] = pt.parse(tmp_path / "pt.json")
    assert station["prices"] == {"e5": 1.699, "diesel": 1.599}
    assert station["price_at"] == "2026-11-26T09:25:00+00:00"  # the oldest shown


# --------------------------------------------------- the Netherlands, Finland
def test_ocpi_prices() -> None:
    part = {"type": "ENERGY", "price": 0.5, "vat": 21}
    time_part = {"type": "TIME", "price": 1.0}
    plain = ocpi.tariff_price({"elements": [{"price_components": [part, time_part]}]})
    assert plain == (0.605, True, False)
    included = {"taxIncluded": "YES", "elements": [{"priceComponents": [part]}]}
    assert ocpi.tariff_price(included) == (0.5, False, False)
    assert ocpi.tariff_price({"type": "PROFILE_CHEAP", "elements": []})[0] is None
    assert ocpi.tariff_price({"currency": "SEK", "elements": []})[0] is None
    tariffs = {"cheap": (0.3, False, False), "walk": (0.6, False, True)}
    assert ocpi.best({"cheap", "walk"}, tariffs) == (0.6, False)  # what a stranger pays
    assert ocpi.best({"unknown"}, tariffs) == (None, False)


def _packed(path: Path, items: list) -> None:
    path.write_bytes(gzip.compress(json.dumps(items).encode()))


def test_the_netherlands(tmp_path: Path) -> None:
    element = {"price_components": [{"type": "ENERGY", "price": 0.55, "vat": None}]}
    _packed(
        tmp_path / "t.gz",
        [
            {"id": "t1", "currency": "EUR", "type": "AD_HOC_PAYMENT", "elements": [element]},
            {
                "id": "old",
                "currency": "EUR",
                "end_date_time": "2020-01-01T00:00:00Z",
                "elements": [element],
            },
        ],
    )
    connector = {
        "standard": "IEC_62196_T2",
        "power_type": "AC_3_PHASE",
        "max_electric_power": 11000,
        "tariff_ids": ["t1"],
    }
    place = {
        "id": "a",
        "name": "Laadpunt Voorbeeld",
        "operator": {"name": "Proef BV"},
        "coordinates": {"latitude": "52.3676", "longitude": "4.9041"},
        "evses": [
            {"status": "AVAILABLE", "connectors": [connector]},
            {"status": "CHARGING", "connectors": [connector]},
            {"status": "REMOVED", "connectors": [connector]},
        ],
    }
    _packed(tmp_path / "l.gz", [place, {**place, "id": "b", "publish": False}])
    [(_lat, _lon, item)] = nl.read_locations(tmp_path / "l.gz", nl.read_tariffs(tmp_path / "t.gz"))
    assert (item["total"], item["free"], item["price"], item["ac_kw"]) == (2, 1, 0.55, 11)


def test_a_large_list_is_read_piece_by_piece() -> None:
    items = [{"id": n, "text": "x" * n} for n in range(40)]
    assert list(national.json_array(io.StringIO(json.dumps(items)), 7)) == items
    with pytest.raises(SourceError):
        list(national.json_array(io.StringIO(json.dumps(items)[:-5]), 7))
    with pytest.raises(SourceError):
        list(national.json_array(io.StringIO('{"error": 1}')))


def test_finland() -> None:
    feature = {
        "geometry": {"coordinates": [24.94, 60.17]},
        "properties": {
            "id": "z",
            "name": "Latauspiste",
            "operator": {"details": {"name": "Koe Oy"}},
            "address": {"street": "Esimerkki 1", "city": "Helsinki"},
            "evses": [
                {
                    "connectors": [
                        {
                            "powerType": "DC",
                            "standard": "IEC_62196_T2_COMBO",
                            "maxElectricPower": 150000,
                            "tariffIds": ["f"],
                        }
                    ]
                }
            ],
        },
    }
    tariff = {
        "id": "f",
        "currency": "EUR",
        "taxIncluded": "NO",
        "elements": [{"priceComponents": [{"type": "ENERGY", "price": 0.4, "vat": 25.5}]}],
    }
    [(lat, lon, item)] = fi.parse([feature], [tariff])
    assert (lat, lon, item["price"], item["dc_kw"]) == (60.17, 24.94, 0.502, 150)


def test_open_charge_map_names_who_gave_each_point() -> None:
    [item] = ocm.parse_ocm(
        [
            {
                "ID": 1,
                "AddressInfo": {"Latitude": 48.2, "Longitude": 16.37, "Country": {"ISOCode": "AT"}},
                "DataProvider": {"Title": "Provider Test", "License": "CC BY 4.0"},
            }
        ]
    )
    assert item["credit"] == "Provider Test · CC BY 4.0" and item["country"] == "AT"


# ---------------------------------------------------------- putting together
def test_the_same_station_of_two_sources_appears_once() -> None:
    first = {
        "id": "a",
        "provider": "mimit",
        "lat": 45.0,
        "lon": 9.0,
        "prices": {"e5": 1.7, "lpg": None},
    }
    second = {
        "id": "b",
        "provider": "prix_carburants",
        "lat": 45.0001,
        "lon": 9.0001,
        "prices": {"e5": 1.9, "lpg": 0.8},
    }
    far = {**second, "id": "c", "lat": 45.001}
    one, other = sources.merge([[first], [second, far]])
    assert one["prices"] == {"e5": 1.7, "lpg": 0.8} and one["price_sources"] == {
        "lpg": "prix_carburants"
    }
    assert other["id"] == "c"
    # two stations of one source stay two, however near
    assert len(sources.merge([[first, {**first, "id": "d"}]])) == 2
    bare = {"id": "x", "provider": "irve", "lat": 48.0, "lon": 7.0, "price": None}
    priced = {
        "id": "y",
        "provider": "openchargemap",
        "lat": 48.0,
        "lon": 7.0,
        "price": 0.5,
        "extra_fees": False,
        "price_at": None,
        "currency": "EUR",
    }
    [merged] = sources.merge([[bare], [priced]])
    assert (
        merged["id"] == "x"
        and merged["price"] == 0.5
        and merged["price_sources"] == {"kwh": "openchargemap"}
    )


async def _map(hass_client, entry, extra: str = ""):
    client = await hass_client()
    url = f"/api/car_costs/map?config_entry_id={entry.entry_id}&radius=10&center=home"
    return await (await client.get(url + extra)).json()


def _italian(aioclient_mock) -> None:
    aioclient_mock.get(re.compile(r".*prezzo_alle_8\.csv"), content=IT_PRICES.encode())
    aioclient_mock.get(
        re.compile(r".*anagrafica_impianti_attivi\.csv"), content=IT_STATIONS.encode()
    )


async def test_the_map_in_italy_and_the_kept_file(
    hass: HomeAssistant, hass_client, aioclient_mock, monkeypatch
) -> None:
    hass.config.latitude, hass.config.longitude = MILAN
    entry = await _setup(hass)
    _italian(aioclient_mock)
    monkeypatch.setattr(it.DATA, "due", lambda fetched, now: False)
    data = await _map(hass_client, entry)
    assert [s["name"] for s in data["fuel"]] == ["Marchio Prova", 'Distributore "Due']
    assert data["fuel"][0]["price_at"] == data["updated"]["fuel"] == "2026-12-02T00:00:00+01:00"
    assert data["country"] == "IT" and data["sources"] == ["mimit"]
    assert data["errors"] == ["chargers_need_key"]
    state = {p["id"]: p["state"] for p in data["providers"]}
    assert state["mimit"] == "ok" and state["openchargemap"] == "needs_key"
    files = len(aioclient_mock.mock_calls)
    await _map(hass_client, entry, "&force=1")  # never more often than the source changes
    assert len(aioclient_mock.mock_calls) == files

    # a restart reads the file kept on disk; when a new one cannot be had, the old one stands
    hass.data.pop(national._STATE)
    aioclient_mock.clear_requests()
    aioclient_mock.get(re.compile(r".*mimit.*"), status=503)
    monkeypatch.setattr(it.DATA, "due", lambda fetched, now: True)
    await _map(hass_client, entry)
    await hass.async_block_till_done(wait_background_tasks=True)
    asked = len(aioclient_mock.mock_calls)
    data = await _map(hass_client, entry)
    assert len(data["fuel"]) == 2 and data["stale"]["fuel"] == "2026-12-02T00:00:00+01:00"
    assert len(aioclient_mock.mock_calls) == asked  # it waits before trying again
    it.DATA.state(hass)["failed"] = time.time() - national.BACKOFF[0] - 1
    await _map(hass_client, entry)
    await hass.async_block_till_done(wait_background_tasks=True)
    assert len(aioclient_mock.mock_calls) > asked


async def test_a_download_that_never_ends_is_started_again(
    hass: HomeAssistant, hass_client, aioclient_mock, monkeypatch, caplog
) -> None:
    """0.5.2b2: a download still running after half an hour is stopped and started again."""
    hass.config.latitude, hass.config.longitude = MILAN
    entry = await _setup(hass)
    _italian(aioclient_mock)
    await _map(hass_client, entry)
    await hass.async_block_till_done(wait_background_tasks=True)
    state = it.DATA.state(hass)
    hung = asyncio.Event()

    async def never(hass, work):
        await hung.wait()

    monkeypatch.setattr(it.DATA, "fetch", never)
    monkeypatch.setattr(it.DATA, "due", lambda fetched, now: True)
    await _map(hass_client, entry)
    await asyncio.sleep(0)
    stuck = state["task"]
    assert stuck is not None and not stuck.done()
    state["started"] -= national.STUCK + 1
    monkeypatch.setattr(it.DATA, "fetch", it.fetch)
    data = await _map(hass_client, entry)
    assert data["fuel"]  # the kept prices meanwhile
    await hass.async_block_till_done(wait_background_tasks=True)
    assert stuck.cancelled() and state["task"] is None and state["fails"] == 0
    assert "did not end in 30 minutes" in caplog.text


async def test_a_country_file_that_never_came(
    hass: HomeAssistant, hass_client, aioclient_mock
) -> None:
    hass.config.latitude, hass.config.longitude = MILAN
    entry = await _setup(hass)
    aioclient_mock.get(re.compile(r".*mimit.*"), status=500)
    data = await _map(hass_client, entry)
    assert data["fuel"] == [] and "fuel_failed" in data["errors"]
    assert next(p for p in data["providers"] if p["id"] == "mimit")["state"] == "error"
    assert not list(national.folder(hass).glob("*.db"))


async def test_a_slow_first_download_says_so(
    hass: HomeAssistant, hass_client, aioclient_mock, monkeypatch
) -> None:
    hass.config.latitude, hass.config.longitude = MILAN
    entry = await _setup(hass)
    _italian(aioclient_mock)
    monkeypatch.setattr(national, "FIRST_WAIT", 0)
    data = await _map(hass_client, entry)
    assert "fuel_loading" in data["errors"]
    await hass.async_block_till_done(wait_background_tasks=True)
    assert (await _map(hass_client, entry))["fuel"]


async def test_at_the_austrian_border(hass: HomeAssistant, hass_client, aioclient_mock) -> None:
    hass.config.latitude, hass.config.longitude = SALZBURG
    entry = await _setup(hass, {**BASE, "tankerkoenig_key": "made-up", "ocm_key": "made-up"})
    german = {
        "id": "g",
        "brand": "Marke",
        "lat": 47.82,
        "lng": 12.98,
        "e10": 1.7,
        "e5": 1.8,
        "diesel": 1.6,
    }
    aioclient_mock.get(re.compile(r".*tankerkoenig.*"), json={"ok": True, "stations": [german]})
    aioclient_mock.get(re.compile(r".*/ocpi/3\.0/.*"), json={"items": []})
    aioclient_mock.get(
        re.compile(r".*openchargemap.*"),
        json=[
            {
                "ID": 1,
                "AddressInfo": {
                    "Title": "Ladepunkt",
                    "Latitude": 47.801,
                    "Longitude": 13.051,
                    "Country": {"ISOCode": "AT"},
                },
            }
        ],
    )
    data = await _map(hass_client, entry)
    assert [(s["country"], s["provider"]) for s in data["fuel"]] == [("DE", "tankerkoenig")]
    # the Austrian side has no national source: said, and Open Charge Map stands in
    assert data["errors"] == ["no_fuel_country"]
    assert [(c["country"], c["provider"]) for c in data["chargers"]] == [("AT", "openchargemap")]


async def test_at_the_french_border_both_countries_are_asked(
    hass: HomeAssistant, hass_client, aioclient_mock
) -> None:
    hass.config.latitude, hass.config.longitude = STRASBOURG
    entry = await _setup(hass, {**BASE, "tankerkoenig_key": "made-up"})
    german = {"id": "g", "brand": "Marke", "lat": 48.575, "lng": 7.81, "e10": 1.7}
    french = {"id": 7, "ville": "Ville", "geom": {"lat": 48.58, "lon": 7.75}, "gazole_prix": 1.6}
    aioclient_mock.get(re.compile(r".*tankerkoenig.*"), json={"ok": True, "stations": [german]})
    aioclient_mock.get(
        re.compile(r".*data\.economie\.gouv\.fr.*"), json={"total_count": 1, "results": [french]}
    )
    aioclient_mock.get(re.compile(r".*/ocpi/3\.0/.*"), json={"items": []})
    irve = IRVE.replace("4.8357,45.764", "7.752,48.574")
    aioclient_mock.get(re.compile(r".*data\.gouv\.fr/api/1/datasets.*"), content=irve.encode())
    data = await _map(hass_client, entry)
    assert sorted(s["country"] for s in data["fuel"]) == ["DE", "FR"]
    assert [c["country"] for c in data["chargers"]] == ["FR"] and data["errors"] == []


async def test_a_source_switched_off_is_not_asked(
    hass: HomeAssistant, hass_client, aioclient_mock
) -> None:
    hass.config.latitude, hass.config.longitude = MILAN
    entry = await _setup(hass, {**BASE, "sources_off": ["mimit"]})
    data = await _map(hass_client, entry)
    assert not aioclient_mock.mock_calls
    assert "fuel_off" in data["errors"]
    assert next(p for p in data["providers"] if p["id"] == "mimit")["state"] == "off"


async def test_sources_are_switched_in_my_car(hass: HomeAssistant) -> None:
    entry = await _setup(hass)
    result = await section(hass, entry, "keys")  # 0.5.1 b4: 🔑 Keys and sources
    field = next(v for k, v in result["data_schema"].schema.items() if str(k) == "sources_on")
    labels = {o["value"]: o["label"] for o in field.config["options"]}
    assert "needs a key" in labels["openchargemap"] and "IT · fuel" in labels["mimit"]
    on = [i for i in labels if i not in ("mimit", "irve")]
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"sources_on": on}
    )
    assert result["type"] == "create_entry"
    assert set(entry.options["sources_off"]) == {"mimit", "irve"}
