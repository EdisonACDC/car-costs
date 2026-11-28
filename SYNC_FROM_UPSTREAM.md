# Syncing from upstream

This fork patches the following files. When merging upstream `EdisonACDC/car-costs` changes, re-apply these patches:

- `custom_components/car_costs/const.py` — `CONF_CURRENCY`, `DEFAULT_CURRENCY`, `CURRENCIES`, `CURRENCY_SYMBOLS`, DEFAULTS entry.
- `custom_components/car_costs/config_flow.py` — currency SelectSelector, `_sym()`, relaxed maxima, dynamic units.
- `custom_components/car_costs/__init__.py` — `overview()` exposes `currency`.
- `custom_components/car_costs/sensor.py` — `_apply_currency()` dynamic monetary units.
- `custom_components/car_costs/frontend/car-costs-card.js` — `_cur()` dynamic card formatting and labels.
- `custom_components/car_costs/frontend/app/app.js` — card cache version and safe language fallback.
- `custom_components/car_costs/strings.json` and `translations/*.json` — currency-neutral wording, `currency` labels, new `cs.json`.
- `README.md`, `SYNC_FROM_UPSTREAM.md`, `tests/test_currency.py` — fork documentation/tests.

Version marker: `0.2.1` (upstream `0.2.0`).
