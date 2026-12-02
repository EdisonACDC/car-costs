"""A made-up car device, shaped like the one the MySkoda integration creates."""

from __future__ import annotations

from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant_custom_component.common import MockConfigEntry

# domain, key, device class, unit, state, attributes
ENTITIES: list[tuple[str, str, str | None, str | None, str, dict]] = [
    ("sensor", "milage", "distance", "km", "12345", {}),
    ("sensor", "battery_percentage", "battery", "%", "40", {}),
    ("sensor", "charging_state", "enum", None, "ready_for_charging", {}),
    ("sensor", "charging_power", "power", "kW", "0", {}),
    ("sensor", "remaining_charging_time", "duration", "min", "95", {}),
    ("sensor", "electric_range", "distance", "km", "31", {}),
    ("sensor", "combustion_range", "distance", "km", "520", {}),
    ("sensor", "range", "distance", "km", "551", {}),
    ("sensor", "fuel_level", None, "%", "70", {}),
    ("sensor", "outside_temperature", "temperature", "°C", "6.5", {}),
    ("sensor", "target_battery_percentage", "battery", "%", "80", {}),
    ("device_tracker", "location", None, None, "home", {"latitude": 48.78, "longitude": 9.18}),
    (
        "climate",
        "air_conditioning",
        None,
        None,
        "off",
        {"hvac_modes": ["heat_cool", "off"], "temperature": 21, "current_temperature": 12},
    ),
    ("climate", "auxiliary_heater", None, None, "off", {"hvac_modes": ["heat", "off"]}),
    ("switch", "charging", None, None, "off", {}),
    ("switch", "battery_care_mode", None, None, "on", {}),
    ("switch", "reduced_current", None, None, "off", {}),
    ("switch", "auto_unlock_plug", None, None, "off", {}),
    ("switch", "window_heating", None, None, "off", {}),
    ("number", "charge_limit", "battery", "%", "80", {"min": 50, "max": 100, "step": 10}),
    ("lock", "door_lock", None, None, "locked", {"code_format": "^\\d{4}$"}),
    ("button", "honk_flash", None, None, "unknown", {}),
    ("button", "flash", None, None, "unknown", {}),
    ("button", "wakeup", None, None, "unknown", {}),
    ("binary_sensor", "doors_locked", "lock", None, "off", {}),
    ("binary_sensor", "charger_connected", "plug", None, "off", {}),
    ("binary_sensor", "charger_locked", "lock", None, "off", {}),
    ("binary_sensor", "doors", "door", None, "off", {}),
    ("binary_sensor", "windows", "window", None, "on", {}),
    ("binary_sensor", "trunk", "opening", None, "off", {}),
    ("binary_sensor", "bonnet", "opening", None, "off", {}),
    ("image", "render_url_main", None, None, "2026-12-01T10:00:00+00:00", {}),
]

PREFIX = "balcone_skoda_kodiaq"


def eid(domain: str, key: str) -> str:
    return f"{domain}.{PREFIX}_{key}"


def make_car(hass: HomeAssistant, device_name: str = "Skoda Kodiaq", prefix: str = PREFIX) -> str:
    """Register the device and its entities, set their states; returns the device id."""
    source = MockConfigEntry(domain="myskoda", title="MySkoda")
    source.add_to_hass(hass)
    device = dr.async_get(hass).async_get_or_create(
        config_entry_id=source.entry_id,
        identifiers={("myskoda", prefix)},
        name=device_name,
    )
    registry = er.async_get(hass)
    for domain, key, device_class, unit, state, attributes in ENTITIES:
        entry = registry.async_get_or_create(
            domain,
            "myskoda",
            f"TMBLJ9NS8K1234567_{prefix}_{key}",
            config_entry=source,
            device_id=device.id,
            suggested_object_id=f"{prefix}_{key}",
            translation_key=key,
            original_device_class=device_class,
            unit_of_measurement=unit,
            original_name=key.replace("_", " ").title(),
        )
        extra = dict(attributes)
        if unit:
            extra["unit_of_measurement"] = unit
        if device_class:
            extra["device_class"] = device_class
        extra["friendly_name"] = f"{device_name} {key.replace('_', ' ').title()}"
        hass.states.async_set(entry.entity_id, state, extra)
    return device.id


def record_services(hass: HomeAssistant) -> list[ServiceCall]:
    """Replace the services a command may call; every call is kept for the test to read."""
    calls: list[ServiceCall] = []

    async def handler(call: ServiceCall) -> None:
        calls.append(call)

    for domain, service in (
        ("switch", "turn_on"),
        ("switch", "turn_off"),
        ("number", "set_value"),
        ("climate", "set_hvac_mode"),
        ("lock", "lock"),
        ("lock", "unlock"),
        ("button", "press"),
    ):
        hass.services.async_register(domain, service, handler)
    return calls
