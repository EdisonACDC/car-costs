import pytest

from custom_components.car_costs import geocode
from custom_components.car_costs.sources import base, national

pytest_plugins = "pytest_homeassistant_custom_component"


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations):
    yield


@pytest.fixture(autouse=True)
def no_geocoding_in_the_background(monkeypatch):
    """No test asks Nominatim by accident; those about it call geocode.locate themselves."""
    monkeypatch.setattr(geocode, "locate_later", lambda tracker: None)


@pytest.fixture(autouse=True)
def no_waiting_between_attempts(monkeypatch):
    monkeypatch.setattr(base, "RETRY_WAITS", (0, 0))


@pytest.fixture(autouse=True)
def national_files_in_a_temporary_folder(monkeypatch, tmp_path):
    monkeypatch.setattr(national, "folder", lambda hass: tmp_path / "car_costs_cache")
