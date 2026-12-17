import pytest

from custom_components.car_costs import geocode, places, sources
from custom_components.car_costs.sources import base, national, osm

pytest_plugins = "pytest_homeassistant_custom_component"


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations):
    yield


@pytest.fixture(autouse=True)
def no_geocoding_in_the_background(monkeypatch):
    """No test asks Nominatim by accident; those about it call geocode.locate themselves."""
    monkeypatch.setattr(geocode, "locate_later", lambda tracker: None)


@pytest.fixture(autouse=True)
def no_looking_for_stations_after_a_charge(monkeypatch):
    """A recognised charge asks the sources where the car was; its own tests call that."""
    monkeypatch.setattr(places, "look_later", lambda tracker, item: None)


@pytest.fixture(autouse=True)
def no_waiting_between_attempts(monkeypatch):
    monkeypatch.setattr(base, "RETRY_WAITS", (0, 0))


@pytest.fixture(autouse=True)
def national_files_in_a_temporary_folder(monkeypatch, tmp_path):
    monkeypatch.setattr(national, "folder", lambda hass: tmp_path / "car_costs_cache")


@pytest.fixture(autouse=True)
def without_the_german_register(monkeypatch):
    """The register is a download of the whole country: only its own tests ask for it."""
    others = tuple(p for p in sources.PROVIDERS if p.id != "ladesaeulenregister")
    monkeypatch.setattr(sources, "PROVIDERS", others)


ALL_PROVIDERS = sources.PROVIDERS


@pytest.fixture(autouse=True)
def without_openstreetmap(monkeypatch):
    """Overpass and the weekly squares are asked by every map: only the tests about them
    (test_osm.py, test_osm_github.py, test_osm_geofabrik.py) let them in."""
    monkeypatch.setattr(
        sources,
        "PROVIDERS",
        tuple(p for p in sources.PROVIDERS if p.id not in (*sources.OSM, osm.OCM_DATA)),
    )


@pytest.fixture(autouse=True)
def nothing_blocks_the_event_loop(caplog):
    """Home Assistant watches for file, disk and clock-zone calls on its event loop (blocking
    detection is on in tests): any such call in the integration fails the test (0.5.4b1)."""
    yield
    blocked = [
        r.getMessage()[:300] for r in caplog.records if "Detected blocking call" in r.getMessage()
    ]
    assert not blocked, blocked
