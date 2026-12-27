"""Config flow for Car Costs."""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any

import voluptuous as vol
from homeassistant.config_entries import ConfigEntry, ConfigFlow, ConfigFlowResult, OptionsFlow
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import selector
from homeassistant.util import dt as dt_util

from . import keys, lang, payment, sources, vehicle
from .const import (
    COMPARE_MODES,
    COMPARE_NONE,
    COMPARE_OLD,
    COMPARE_REF,
    CONF_AI_TASK_BACKUP,
    CONF_AI_TASK_ENTITY,
    CONF_AWAY_PRICE,
    CONF_BATTERY_CAPACITY,
    CONF_CAR_AC_KW,
    CONF_CAR_ADDRESS,
    CONF_CAR_DC_KW,
    CONF_CAR_DEVICE,
    CONF_CAR_OVERRIDES,
    CONF_CHARGE_EFFICIENCY,
    CONF_COMPARE,
    CONF_CURRENCY,
    CONF_ELECTRICITY_PRICE,
    CONF_ELECTRICITY_PRICE_ENTITY,
    CONF_EV_CONSUMPTION,
    CONF_EV_KM_ENTITY,
    CONF_EXTRA_INVESTMENT,
    CONF_HOME_ENERGY_ENTITY,
    CONF_NAME,
    CONF_NEW_DEPRECIATION,
    CONF_NEW_INSURANCE,
    CONF_NEW_INSURANCE_DUE,
    CONF_NEW_MAINTENANCE,
    CONF_NEW_MAINTENANCE_DUE,
    CONF_NEW_TAX,
    CONF_NEW_TAX_DUE,
    CONF_OCM_KEY,
    CONF_ODOMETER_ENTITY,
    CONF_OLD_CAR_SALE_PRICE,
    CONF_OWN_YEARS,
    CONF_PAY_AMOUNT,
    CONF_PAY_BALLOON,
    CONF_PAY_BALLOON_OLD,
    CONF_PAY_COUNT,
    CONF_PAY_DOWN,
    CONF_PAY_DOWN_OLD,
    CONF_PAY_FIRST,
    CONF_PETROL_KM_ENTITY,
    CONF_PURCHASE_PRICE,
    CONF_REF_CONSUMPTION,
    CONF_REF_FUEL,
    CONF_REF_FUEL_PRICE,
    CONF_REF_FUEL_PRICE_ENTITY,
    CONF_REF_INSURANCE,
    CONF_REF_MAINTENANCE,
    CONF_REF_NAME,
    CONF_REF_PRICE_MODE,
    CONF_REF_PRICE_SCOPE,
    CONF_REF_PURCHASE,
    CONF_REF_REPAIRS,
    CONF_REF_TAX,
    CONF_SHOW_PANEL,
    CONF_SHOW_TCO,
    CONF_SOURCES_OFF,
    CONF_START_DATE,
    CONF_START_ODOMETER,
    CONF_TANK_CAPACITY,
    CONF_TANKERKOENIG_KEY,
    CONF_VEHICLE_TYPE,
    CURRENCIES,
    CURRENCY_SYMBOLS,
    DEFAULTS,
    DOMAIN,
    FUEL_TYPES,
    PRICE_AUTO,
    PRICE_FIXED,
    VEHICLE_TYPES,
)


def _symbol(values: dict[str, Any]) -> str | None:
    """The chosen currency's symbol; None while it is not chosen yet (the first step)."""
    return CURRENCY_SYMBOLS.get(str(values.get(CONF_CURRENCY)))


def _number(unit: str | None, maximum: float, step: float) -> selector.NumberSelector:
    config = selector.NumberSelectorConfig(
        min=0, max=maximum, step=step, mode=selector.NumberSelectorMode.BOX
    )
    if unit:
        config["unit_of_measurement"] = unit
    return selector.NumberSelector(config)


def _amount(values: dict[str, Any], maximum: float = 20_000_000) -> selector.NumberSelector:
    return _number(_symbol(values), maximum, 1)


def _price(values: dict[str, Any], per: str) -> selector.NumberSelector:
    return _number(f"{_symbol(values) or '€'}/{per}", 1000, 0.001)


def _sensor() -> selector.EntitySelector:
    return selector.EntitySelector(
        selector.EntitySelectorConfig(domain=["sensor", "input_number", "number"])
    )


def _opt(key: str, values: dict[str, Any]) -> vol.Optional:
    """Optional field pre-filled with the current value, if any."""
    if values.get(key) not in (None, ""):
        return vol.Optional(key, description={"suggested_value": values[key]})
    return vol.Optional(key)


def _req(key: str, values: dict[str, Any]) -> vol.Required:
    default = values.get(key, DEFAULTS.get(key))
    return vol.Required(key, default=default) if default is not None else vol.Required(key)


def mode_of(values: dict[str, Any]) -> str:
    """What the car is compared with; an installation from before has its old car."""
    mode = values.get(CONF_COMPARE)
    return mode if mode in COMPARE_MODES else COMPARE_OLD


def energy_schema(v: dict[str, Any]) -> dict[Any, Any]:
    return {
        _req(CONF_ELECTRICITY_PRICE, v): _price(v, "kWh"),
        _opt(CONF_ELECTRICITY_PRICE_ENTITY, v): _sensor(),
        _opt(CONF_HOME_ENERGY_ENTITY, v): selector.EntitySelector(
            selector.EntitySelectorConfig(domain="sensor", device_class="energy")
        ),
        _opt(CONF_AWAY_PRICE, v): _price(v, "kWh"),
        _opt(CONF_EV_CONSUMPTION, v): _number("kWh/100 km", 60, 0.1),
        _opt(CONF_EV_KM_ENTITY, v): _sensor(),
        _opt(CONF_PETROL_KM_ENTITY, v): _sensor(),
        _opt(CONF_AI_TASK_ENTITY, v): selector.EntitySelector(
            selector.EntitySelectorConfig(domain="ai_task")
        ),
        _opt(CONF_AI_TASK_BACKUP, v): selector.EntitySelector(
            selector.EntitySelectorConfig(domain="ai_task")
        ),
    }


def reference_schema(v: dict[str, Any]) -> dict[Any, Any]:
    """The old car (sold: what it brought in), or a reference car (a purchase only if given)."""
    schema: dict[Any, Any] = {
        _req(CONF_REF_NAME, v): selector.TextSelector(),
        _req(CONF_REF_FUEL, v): selector.SelectSelector(
            selector.SelectSelectorConfig(options=FUEL_TYPES, translation_key="fuel")
        ),
        _req(CONF_REF_CONSUMPTION, v): _number("L/100 km", 30, 0.1),
        _req(CONF_REF_FUEL_PRICE, v): _price(v, "L"),
        _opt(CONF_REF_FUEL_PRICE_ENTITY, v): _sensor(),
        vol.Required(
            CONF_REF_PRICE_MODE, default=v.get(CONF_REF_PRICE_MODE) or PRICE_FIXED
        ): selector.SelectSelector(
            selector.SelectSelectorConfig(
                options=[PRICE_FIXED, PRICE_AUTO], translation_key="price_mode"
            )
        ),
    }
    if mode_of(v) == COMPARE_OLD:
        schema[_req(CONF_OLD_CAR_SALE_PRICE, v)] = _amount(v)
    else:
        schema[_opt(CONF_REF_PURCHASE, v)] = _amount(v)
    return schema


def reference_step(v: dict[str, Any]) -> str | None:
    """The step about the other car: none when the car is not compared."""
    return {COMPARE_OLD: "reference", COMPARE_REF: "reference_car"}.get(mode_of(v))


def payment_schema(v: dict[str, Any]) -> dict[Any, Any]:
    """How the car is paid; everything may stay empty. The old car's share only with an old car."""
    old = mode_of(v) == COMPARE_OLD
    schema: dict[Any, Any] = {_opt(CONF_PAY_DOWN, v): _amount(v, 5_000_000)}
    if old:
        schema[_opt(CONF_PAY_DOWN_OLD, v)] = _amount(v, 5_000_000)
    schema[_opt(CONF_PAY_COUNT, v)] = selector.NumberSelector(
        selector.NumberSelectorConfig(min=0, max=240, step=1, mode=selector.NumberSelectorMode.BOX)
    )
    schema[_opt(CONF_PAY_AMOUNT, v)] = _amount(v, 1_000_000)
    schema[_opt(CONF_PAY_FIRST, v)] = selector.DateSelector()
    schema[_opt(CONF_PAY_BALLOON, v)] = _amount(v, 5_000_000)
    if old:
        schema[_opt(CONF_PAY_BALLOON_OLD, v)] = _amount(v, 5_000_000)
    return schema


def _payment_problem(
    values: dict[str, Any], seen: dict[str, Any] | None, user_input: dict[str, Any]
) -> tuple[dict[str, str], dict[str, str]]:
    """A warning, once: what does not add up. Sending the same again accepts it."""
    found = payment.mismatches(payment.for_mode(values, mode_of(values)))
    if not found or seen == user_input:
        return {}, {}
    key = "payment_total" if "total" in found else "payment_old"
    numbers = found["total" if "total" in found else "old"]
    return {"base": key}, {k: f"{v:.2f}" for k, v in numbers.items()}


def fixed_schema(v: dict[str, Any]) -> dict[Any, Any]:
    """The yearly costs of my car (with when each is due), those of the old or reference car,
    and the total cost of owning it."""
    mode = mode_of(v)
    schema: dict[Any, Any] = {}
    for key, due in (
        (CONF_NEW_TAX, CONF_NEW_TAX_DUE),
        (CONF_NEW_INSURANCE, CONF_NEW_INSURANCE_DUE),
        (CONF_NEW_MAINTENANCE, CONF_NEW_MAINTENANCE_DUE),
    ):
        schema[_req(key, v)] = _amount(v, 2_000_000)
        schema[_opt(due, v)] = selector.DateSelector()
    ref = (CONF_REF_TAX, CONF_REF_INSURANCE, CONF_REF_MAINTENANCE)
    if mode == COMPARE_OLD:
        schema.update({_req(key, v): _amount(v, 2_000_000) for key in ref})
    elif mode == COMPARE_REF:  # only if wanted: a reference car has no bills of its own
        schema.update({_opt(key, v): _amount(v, 2_000_000) for key in ref})
    if mode != COMPARE_NONE:
        schema[_opt(CONF_REF_REPAIRS, v)] = _amount(v, 2_000_000)
    schema[_opt(CONF_NEW_DEPRECIATION, v)] = _amount(v, 2_000_000)
    schema[vol.Optional(CONF_SHOW_TCO, default=bool(v.get(CONF_SHOW_TCO, False)))] = (
        selector.BooleanSelector()
    )
    schema[_req(CONF_OWN_YEARS, v)] = _number(None, 40, 1)
    return schema


def _secret() -> selector.TextSelector:
    return selector.TextSelector(
        selector.TextSelectorConfig(type=selector.TextSelectorType.PASSWORD)
    )


SOURCES_ON = "sources_on"  # the form asks which are on; what is saved is which are off


def _source_label(hass: HomeAssistant, source: dict[str, Any]) -> str:
    """ "MIMIT · IT · fuel – ok at 10:05"."""
    where = ", ".join(source["countries"]) or lang.text(hass, "src_everywhere")
    label = f"{source['name']} · {where} · {lang.text(hass, 'src_' + source['kind'])}"
    state = source["state"]
    if state == "unused":
        return label
    at = dt_util.parse_datetime(source["at"]) if source["at"] else None
    time = dt_util.as_local(at).strftime("%H:%M") if at else ""
    return f"{label} – {lang.text(hass, 'src_' + state, time=time)}"


def _sources_field(hass: HomeAssistant, v: dict[str, Any]) -> dict[Any, Any]:
    """Every source of prices, to switch on or off, with what is known about it."""
    known = sources.status(SimpleNamespace(hass=hass, opt=v.get))
    off = set(v.get(CONF_SOURCES_OFF) or ())
    options = [
        selector.SelectOptionDict(value=s["id"], label=_source_label(hass, s)) for s in known
    ]
    return {
        vol.Required(
            SOURCES_ON, default=[s["id"] for s in known if s["id"] not in off]
        ): selector.SelectSelector(
            selector.SelectSelectorConfig(
                options=options, multiple=True, mode=selector.SelectSelectorMode.LIST
            )
        )
    }


def _sources_result(user_input: dict[str, Any]) -> dict[str, Any]:
    """The step's answer, with the switched-off sources in place of the switched-on ones."""
    result = dict(user_input)
    if (on := result.pop(SOURCES_ON, None)) is not None:
        result[CONF_SOURCES_OFF] = [p.id for p in sources.PROVIDERS if p.id not in on]
    return result


def _kw(v: dict[str, Any], key: str) -> float:
    value = v.get(key)
    return float(value) if isinstance(value, int | float) else float(str(DEFAULTS[key]))


_ROLE_DOMAINS = {name: list(role.domains) for name, role in vehicle.ROLES.items()}


def roles_schema(roles: dict[str, Any], odometer: Any) -> dict[Any, Any]:
    """One optional entity per role, pre-filled with what was found; empty switches it off."""
    schema: dict[Any, Any] = {
        _opt(CONF_ODOMETER_ENTITY, {CONF_ODOMETER_ENTITY: odometer}): _sensor()
    }
    for name, domains in _ROLE_DOMAINS.items():
        if name != "odometer":
            schema[_opt(name, roles)] = selector.EntitySelector(
                selector.EntitySelectorConfig(domain=domains)
            )
    schema[_opt(vehicle.OPENINGS, roles)] = selector.EntitySelector(
        selector.EntitySelectorConfig(domain="binary_sensor", multiple=True)
    )
    return schema


def _found_list(hass: HomeAssistant, found: dict[str, Any]) -> str:
    """The found entities, one line each, in Home Assistant's language."""
    lines = []
    for role, value in found.items():
        names = []
        for entity_id in value if isinstance(value, list) else [value]:
            state = hass.states.get(entity_id)
            names.append(
                str(state.attributes.get("friendly_name", entity_id)) if state else entity_id
            )
        lines.append(f"- {lang.text(hass, 'role_' + role)}: {', '.join(names)}")
    return "\n".join(lines) or lang.text(hass, "nothing_found")


def _roles_form(
    hass: HomeAssistant, values: dict[str, Any], stored: dict[str, Any]
) -> tuple[dict[Any, Any], dict[str, Any], dict[str, Any]]:
    """Schema of the roles step, what was found and the placeholders of its description."""
    found = vehicle.discover(hass, values.get(CONF_CAR_DEVICE))
    roles = vehicle.apply_overrides(found, stored)
    odometer = values.get(CONF_ODOMETER_ENTITY) or found.get("odometer")
    return roles_schema(roles, odometer), found, {"found": _found_list(hass, found)}


def _roles_result(found: dict[str, Any], user_input: dict[str, Any]) -> dict[str, Any]:
    chosen = {name: user_input.get(name) for name in vehicle.ALL_ROLES if name != "odometer"}
    odometer = user_input.get(CONF_ODOMETER_ENTITY)
    chosen["odometer"] = odometer
    return {
        CONF_ODOMETER_ENTITY: odometer,
        CONF_CAR_OVERRIDES: vehicle.overrides_from(found, chosen),
    }


# ------------------------------------------------------------------ 0.5.1 b4: sections
# The options are a menu: each section opens alone and is saved with one "Submit".

KEYS_LINKS = {
    "ocm_link": "https://openchargemap.org/site/profile/applications",
    "tk_link": "https://creativecommons.tankerkoenig.de/",
}


def car_section(v: dict[str, Any]) -> dict[Any, Any]:
    """🚗 My car: what it is, its device and sensors, battery, power, tank, when it started."""
    return {
        _req(CONF_NAME, v): selector.TextSelector(),
        _req(CONF_VEHICLE_TYPE, v): selector.SelectSelector(
            selector.SelectSelectorConfig(options=VEHICLE_TYPES, translation_key="vehicle_type")
        ),
        **vehicle_fields(v),
        _opt(CONF_ODOMETER_ENTITY, v): _sensor(),
        _opt(CONF_EV_KM_ENTITY, v): _sensor(),
        _opt(CONF_PETROL_KM_ENTITY, v): _sensor(),
        _opt(CONF_EV_CONSUMPTION, v): _number("kWh/100 km", 60, 0.1),
        _req(CONF_START_ODOMETER, v): _number("km", 2000000, 1),
        _req(CONF_START_DATE, v): selector.DateSelector(),
    }


def vehicle_fields(v: dict[str, Any]) -> dict[Any, Any]:
    """The car's device, its usable battery, charging efficiency and power, the tank."""
    return {
        _opt(CONF_CAR_DEVICE, v): selector.DeviceSelector(),
        _opt(CONF_BATTERY_CAPACITY, v)
        if v.get(CONF_BATTERY_CAPACITY)
        else vol.Optional(
            CONF_BATTERY_CAPACITY,
            description={"suggested_value": DEFAULTS[CONF_BATTERY_CAPACITY]},
        ): _number("kWh", 300, 0.1),
        _opt(CONF_CHARGE_EFFICIENCY, v)
        if v.get(CONF_CHARGE_EFFICIENCY)
        else vol.Optional(
            CONF_CHARGE_EFFICIENCY,
            description={"suggested_value": DEFAULTS[CONF_CHARGE_EFFICIENCY]},
        ): _number("%", 100, 1),
        # 0 is an answer (no DC): kept, not replaced by the usual value
        vol.Optional(CONF_CAR_AC_KW, default=_kw(v, CONF_CAR_AC_KW)): _number("kW", 43, 0.1),
        vol.Optional(CONF_CAR_DC_KW, default=_kw(v, CONF_CAR_DC_KW)): _number("kW", 500, 1),
        _opt(CONF_TANK_CAPACITY, v)
        if v.get(CONF_TANK_CAPACITY)
        else vol.Optional(
            CONF_TANK_CAPACITY,
            description={"suggested_value": DEFAULTS[CONF_TANK_CAPACITY]},
        ): _number("L", 300, 0.5),
    }


def first_car_section(v: dict[str, Any]) -> dict[Any, Any]:
    """The first installation: only what is needed to start; the rest is in the options."""
    return {
        _req(CONF_NAME, v): selector.TextSelector(),
        _req(CONF_VEHICLE_TYPE, v): selector.SelectSelector(
            selector.SelectSelectorConfig(options=VEHICLE_TYPES, translation_key="vehicle_type")
        ),
        _req(CONF_CURRENCY, v): selector.SelectSelector(
            selector.SelectSelectorConfig(options=CURRENCIES)
        ),
        _opt(CONF_CAR_DEVICE, v): selector.DeviceSelector(),
        _opt(CONF_ODOMETER_ENTITY, v): _sensor(),
        _req(CONF_START_ODOMETER, v): _number("km", 2000000, 1),
        _req(CONF_START_DATE, v): selector.DateSelector(),
        vol.Optional(
            CONF_SHOW_PANEL, default=v.get(CONF_SHOW_PANEL, True)
        ): selector.BooleanSelector(),
    }


def compare_section(v: dict[str, Any]) -> dict[Any, Any]:
    """⚖️ What the car is compared with; the other car's data come in the next form."""
    return {
        vol.Required(CONF_COMPARE, default=mode_of(v)): selector.SelectSelector(
            selector.SelectSelectorConfig(
                options=COMPARE_MODES,
                translation_key="compare",
                mode=selector.SelectSelectorMode.LIST,
            )
        ),
    }


def purchase_section(v: dict[str, Any]) -> dict[Any, Any]:
    """💶 Price, extra costs, how it is paid, and over how many years without instalments."""
    return {
        _req(CONF_PURCHASE_PRICE, v): _amount(v),
        _req(CONF_EXTRA_INVESTMENT, v): _amount(v),
        **payment_schema(v),
        _req(CONF_OWN_YEARS, v): _number(None, 40, 1),
    }


def fixed_section(v: dict[str, Any]) -> dict[Any, Any]:
    """📅 The yearly costs with their due dates (the years and the total are elsewhere)."""
    return {
        k: s for k, s in fixed_schema(v).items() if str(k) not in (CONF_OWN_YEARS, CONF_SHOW_TCO)
    }


def energy_section(v: dict[str, Any]) -> dict[Any, Any]:
    """⚡ Electricity at home, its sensors, and the AI Tasks that read receipts."""
    keep = (CONF_EV_CONSUMPTION, CONF_EV_KM_ENTITY, CONF_PETROL_KM_ENTITY)
    return {k: s for k, s in energy_schema(v).items() if str(k) not in keep}


def keys_section(hass: HomeAssistant, v: dict[str, Any]) -> dict[Any, Any]:
    """🔑 The optional keys (hidden while typed) and every source, on or off, with its state."""
    return {
        _opt(CONF_OCM_KEY, v): _secret(),
        _opt(CONF_TANKERKOENIG_KEY, v): _secret(),
        **_sources_field(hass, v),
    }


def map_section(v: dict[str, Any]) -> dict[Any, Any]:
    """🗺️ The map: the parked car's address (QR codes and alerts are set in the app)."""
    return {
        vol.Optional(CONF_CAR_ADDRESS, default=bool(v.get(CONF_CAR_ADDRESS))): (
            selector.BooleanSelector()
        ),
    }


def app_section(v: dict[str, Any]) -> dict[Any, Any]:
    """🖥️ The side menu, the currency and the total cost on the overview."""
    return {
        vol.Optional(
            CONF_SHOW_PANEL, default=v.get(CONF_SHOW_PANEL, True)
        ): selector.BooleanSelector(),
        _req(CONF_CURRENCY, v): selector.SelectSelector(
            selector.SelectSelectorConfig(options=CURRENCIES)
        ),
        vol.Optional(CONF_SHOW_TCO, default=bool(v.get(CONF_SHOW_TCO, False))): (
            selector.BooleanSelector()
        ),
    }


FIXED_KEYS = (CONF_NEW_TAX, CONF_NEW_INSURANCE, CONF_NEW_MAINTENANCE)


def fixed_missing(values: dict[str, Any]) -> bool:
    """The yearly costs were never entered (a car installed with the short first steps)."""
    return not any(key in values for key in FIXED_KEYS)


class CarCostsConfigFlow(ConfigFlow, domain=DOMAIN):
    """Short: 🚗 my car (and what was found on its device), then ⚖️ what it is compared with.
    Everything else is completed later in the options' menu."""

    VERSION = 1

    def __init__(self) -> None:
        self._data: dict[str, Any] = {
            CONF_START_DATE: dt_util.now().date().isoformat(),
            CONF_EV_CONSUMPTION: 22,  # suggested; clear it to hide the estimate
        }

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        if user_input is not None:
            self._data.update(user_input)
            if self._data.get(CONF_CAR_DEVICE):
                return await self.async_step_roles()
            return await self.async_step_compare()
        return self.async_show_form(
            step_id="user", data_schema=vol.Schema(first_car_section(self._data))
        )

    async def async_step_roles(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        schema, found, placeholders = _roles_form(self.hass, self._data, {})
        if user_input is not None:
            self._data.update(_roles_result(found, user_input))
            return await self.async_step_compare()
        return self.async_show_form(
            step_id="roles", data_schema=vol.Schema(schema), description_placeholders=placeholders
        )

    async def async_step_compare(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        if user_input is not None:
            self._data.update(user_input)
            if reference_step(self._data) is None:
                return self._create()
            return await self.async_step_reference()
        return self.async_show_form(
            step_id="compare", data_schema=vol.Schema(compare_section(self._data))
        )

    async def async_step_reference(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        if user_input is not None:
            self._data.update(user_input)
            return self._create()
        return self.async_show_form(
            step_id=reference_step(self._data) or "reference",
            data_schema=vol.Schema(reference_schema(self._data)),
        )

    async def async_step_reference_car(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        return await self.async_step_reference(user_input)

    def _create(self) -> ConfigFlowResult:
        data = {k: v for k, v in self._data.items() if v is not None}
        return self.async_create_entry(title=data[CONF_NAME], data=data)

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        return CarCostsOptionsFlow()


SECTIONS = ("car", "compare", "purchase", "fixed", "energy", "keys", "map", "app")


class CarCostsOptionsFlow(OptionsFlow):
    """A menu of sections: each one is pre-filled, saved alone, and leaves the rest as it was.
    Empty optional fields clear their value."""

    def __init__(self) -> None:
        self._data: dict[str, Any] = {}
        self._warned: dict[str, Any] | None = None

    def _current(self) -> dict[str, Any]:
        return {**self.config_entry.data, **self.config_entry.options, **self._data}

    def _store(self, user_input: dict[str, Any], schema: dict[Any, Any]) -> None:
        for key in schema:
            name = str(key)
            self._data[name] = user_input.get(name)

    def _save(self) -> ConfigFlowResult:
        return self.async_create_entry(data={**self.config_entry.options, **self._data})

    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        menu = list(SECTIONS)
        if self._current().get(CONF_CAR_DEVICE):
            menu.insert(1, "roles")  # what was found on the car's device
        return self.async_show_menu(step_id="init", menu_options=menu)

    async def _section(
        self, step_id: str, schema: dict[Any, Any], user_input: dict[str, Any] | None
    ) -> ConfigFlowResult:
        if user_input is not None:
            self._store(user_input, schema)
            return self._save()
        return self.async_show_form(step_id=step_id, data_schema=vol.Schema(schema))

    async def async_step_car(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        schema = car_section(self._current())
        if user_input is not None:
            before = self._current().get(CONF_CAR_DEVICE)
            self._store(user_input, schema)
            if self._data.get(CONF_CAR_DEVICE) != before:
                self._data[CONF_CAR_OVERRIDES] = {}  # another car: nothing to carry over
                if self._data.get(CONF_CAR_DEVICE):
                    return await self.async_step_roles()
            return self._save()
        return self.async_show_form(step_id="car", data_schema=vol.Schema(schema))

    async def async_step_roles(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        current = self._current()
        schema, found, placeholders = _roles_form(
            self.hass, current, current.get(CONF_CAR_OVERRIDES) or {}
        )
        if user_input is not None:
            self._data.update(_roles_result(found, user_input))
            return self._save()
        return self.async_show_form(
            step_id="roles", data_schema=vol.Schema(schema), description_placeholders=placeholders
        )

    async def async_step_compare(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        schema = compare_section(self._current())
        if user_input is not None:
            self._store(user_input, schema)
            if reference_step(self._current()) is None:
                return self._save()
            return await self.async_step_reference()
        return self.async_show_form(step_id="compare", data_schema=vol.Schema(schema))

    async def async_step_reference(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Only the fields shown are stored: what belongs to another mode stays as it was."""
        schema = reference_schema(self._current())
        if user_input is not None:
            price = (CONF_REF_FUEL_PRICE, CONF_REF_FUEL_PRICE_ENTITY)
            before = [self._current().get(k) for k in price]
            # "fixed" is what there is without the option: shown and saved as it was, not stored
            unset = CONF_REF_PRICE_MODE not in self._current()
            self._store(user_input, schema)
            if unset and user_input.get(CONF_REF_PRICE_MODE) == PRICE_FIXED:
                del self._data[CONF_REF_PRICE_MODE]
            if before != [self._current().get(k) for k in price]:
                return await self.async_step_price_scope()
            return self._save()
        return self.async_show_form(
            step_id=reference_step(self._current()) or "reference",
            data_schema=vol.Schema(schema),
        )

    async def async_step_reference_car(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        return await self.async_step_reference(user_input)

    async def async_step_price_scope(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """A new price of the other car's fuel: from today, or for all the km so far."""
        if user_input is not None:
            self._data[CONF_REF_PRICE_SCOPE] = user_input[CONF_REF_PRICE_SCOPE]
            return self._save()
        scopes = selector.SelectSelectorConfig(
            options=["today", "all"],
            translation_key="price_scope",
            mode=selector.SelectSelectorMode.LIST,
        )
        schema = {
            vol.Required(CONF_REF_PRICE_SCOPE, default="today"): selector.SelectSelector(scopes)
        }
        return self.async_show_form(step_id="price_scope", data_schema=vol.Schema(schema))

    async def async_step_purchase(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        numbers: dict[str, str] = {}
        schema = purchase_section(self._current())
        if user_input is not None:
            values = {**self._current(), **{str(k): user_input.get(str(k)) for k in schema}}
            errors, numbers = _payment_problem(values, self._warned, user_input)
            self._warned = user_input
            if not errors:
                self._store(user_input, schema)
                return self._save()
            schema = purchase_section(values)
        return self.async_show_form(
            step_id="purchase",
            data_schema=vol.Schema(schema),
            errors=errors,
            description_placeholders=numbers,
        )

    async def async_step_fixed(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        return await self._section("fixed", fixed_section(self._current()), user_input)

    async def async_step_energy(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        return await self._section("energy", energy_section(self._current()), user_input)

    async def async_step_keys(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        schema = keys_section(self.hass, self._current())
        if user_input is not None:
            self._store(user_input, {k: v for k, v in schema.items() if str(k) != SOURCES_ON})
            for key in (CONF_OCM_KEY, CONF_TANKERKOENIG_KEY):  # the spaces are not part of it
                self._data[key] = str(self._data.get(key) or "").strip() or None
            if SOURCES_ON in user_input:
                self._data[CONF_SOURCES_OFF] = _sources_result(user_input)[CONF_SOURCES_OFF]
            keys.forget_refusals(self.hass)  # a new key is tried again at once
            return self._save()
        return self.async_show_form(
            step_id="keys", data_schema=vol.Schema(schema), description_placeholders=KEYS_LINKS
        )

    async def async_step_map(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        return await self._section("map", map_section(self._current()), user_input)

    async def async_step_app(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        return await self._section("app", app_section(self._current()), user_input)
