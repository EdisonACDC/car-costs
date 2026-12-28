"""Constants for Car Costs."""

from __future__ import annotations

import json
from pathlib import Path

DOMAIN = "car_costs"
# The only place the version is written is manifest.json (the app's files get it when served).
VERSION: str = json.loads(Path(__file__).with_name("manifest.json").read_text("utf-8"))["version"]

STORAGE_VERSION = 1

# One snapshot per day, kept for five years.
HISTORY_MAX_DAYS = 5 * 366

# --- new car -------------------------------------------------------------
CONF_NAME = "name"
CONF_PURCHASE_PRICE = "purchase_price"
CONF_EXTRA_INVESTMENT = "extra_investment"
CONF_START_DATE = "start_date"
CONF_START_ODOMETER = "start_odometer"
CONF_ODOMETER_ENTITY = "odometer_entity"
CONF_SHOW_PANEL = "show_panel"
CONF_HOME_ENERGY_ENTITY = "home_energy_entity"
CONF_ELECTRICITY_PRICE = "electricity_price"
CONF_ELECTRICITY_PRICE_ENTITY = "electricity_price_entity"
CONF_AI_TASK_ENTITY = "ai_task_entity"
CONF_AI_TASK_BACKUP = "ai_task_backup"
CONF_CAR_ADDRESS = "car_address"
CONF_EV_CONSUMPTION = "ev_consumption"
CONF_VEHICLE_TYPE = "vehicle_type"
CONF_CURRENCY = "currency"
CONF_AWAY_PRICE = "away_price"
CONF_EV_KM_ENTITY = "ev_km_entity"
CONF_PETROL_KM_ENTITY = "petrol_km_entity"

# --- the car as Home Assistant knows it, and the map ----------------------
CONF_CAR_DEVICE = "car_device"
CONF_CAR_OVERRIDES = "car_overrides"  # {role: entity} only where it differs from what is found
CONF_BATTERY_CAPACITY = "battery_capacity"  # usable kWh
CONF_CHARGE_EFFICIENCY = "charge_efficiency"  # % of the socket's kWh that reach it
CONF_TANK_CAPACITY = "tank_capacity"  # litres
CONF_CAR_AC_KW = "car_ac_kw"  # the most the car takes from AC (Type 2)
CONF_CAR_DC_KW = "car_dc_kw"  # the most it takes from DC (CCS); 0: none
CONF_OCM_KEY = "ocm_key"
CONF_TANKERKOENIG_KEY = "tankerkoenig_key"
CONF_SOURCES_OFF = "sources_off"  # ids of the price sources switched off

# --- reference (old) car -------------------------------------------------
CONF_REF_NAME = "ref_name"
CONF_REF_FUEL = "ref_fuel"
CONF_REF_CONSUMPTION = "ref_consumption"
CONF_REF_FUEL_PRICE = "ref_fuel_price"
CONF_REF_FUEL_PRICE_ENTITY = "ref_fuel_price_entity"
CONF_REF_PRICE_SCOPE = "ref_price_scope"  # a new price: from today, or for all the km
CONF_REF_PRICE_MODE = "ref_price_mode"  # the other car's fuel: a fixed price, or the market's
PRICE_FIXED = "fixed"
PRICE_AUTO = "auto"
CONF_OLD_CAR_SALE_PRICE = "old_car_sale_price"

# What is the car compared with (0.5.0b10). Missing: an installation from before, with its old car.
CONF_COMPARE = "compare"
COMPARE_NONE = "none"  # only what my car costs
COMPARE_OLD = "old_car"  # my old car: sold, amortization, break-even
COMPARE_REF = "reference"  # a reference car ("a diesel at 6 L/100 km"): what it would have cost
COMPARE_MODES = [COMPARE_NONE, COMPARE_OLD, COMPARE_REF]
CONF_REF_PURCHASE = "ref_purchase_price"  # reference car: a purchase to recover, if any
# the next fixed costs: when each one is due (the amounts are the yearly ones below)
CONF_NEW_TAX_DUE = "new_tax_due"
CONF_NEW_INSURANCE_DUE = "new_insurance_due"
CONF_NEW_MAINTENANCE_DUE = "new_maintenance_due"
CONF_SHOW_TCO = "show_tco"  # the total cost of owning the car, on the overview
CONF_OWN_YEARS = "own_years"  # the purchase spread over these years, without instalments

# --- charging cards (cards.py) --------------------------------------------
ATTR_CARD = "card"
ATTR_CARD_NETWORK = "card_network"
ATTR_CURRENT = "current"
ATTR_DURATION = "duration_min"
ATTR_PENALTY_PER_MIN = "penalty_per_min"
ATTR_GRACE = "grace_min"
CARD_FIELDS = (
    ATTR_CARD,
    ATTR_CARD_NETWORK,
    ATTR_CURRENT,
    ATTR_DURATION,
    ATTR_PENALTY_PER_MIN,
    ATTR_GRACE,
)
SERVICE_SET_CARD = "set_charge_card"
SERVICE_DELETE_CARD = "delete_charge_card"
SERVICE_SET_STATION_PENALTY = "set_station_penalty"
SERVICE_SAVE_CHARGE_QR = "save_charge_qr"
SERVICE_REMOVE_CHARGE_QR = "remove_charge_qr"
SERVICE_SET_CHARGE_QR_OPTIONS = "set_charge_qr_options"
SERVICE_SET_CHARGE_POINT = "set_charge_point"
SERVICE_SET_POINT_PLUG = "set_point_plug"
SERVICE_REPORT_QR_READ = "report_qr_read"

# --- how the car is paid (payment.py) --------------------------------------
CONF_PAY_DOWN = "pay_down"
CONF_PAY_DOWN_OLD = "pay_down_old"
CONF_PAY_COUNT = "pay_count"
CONF_PAY_AMOUNT = "pay_amount"
CONF_PAY_FIRST = "pay_first"
CONF_PAY_BALLOON = "pay_balloon"
CONF_PAY_BALLOON_OLD = "pay_balloon_old"
SERVICE_SET_PAYMENT = "set_payment_plan"
SERVICE_SET_HOME_PLACE = "set_home_place"
SERVICE_DELETE_HOME_PLACE = "delete_home_place"
SERVICE_MARK_HOME_CHARGES = "mark_home_charges"

# --- yearly fixed costs --------------------------------------------------
CONF_NEW_TAX = "new_tax"
CONF_NEW_INSURANCE = "new_insurance"
CONF_NEW_MAINTENANCE = "new_maintenance"
CONF_REF_TAX = "ref_tax"
CONF_REF_INSURANCE = "ref_insurance"
CONF_REF_MAINTENANCE = "ref_maintenance"
CONF_REF_REPAIRS = "ref_repairs"
CONF_NEW_DEPRECIATION = "new_depreciation"

FUEL_TYPES = ["diesel", "petrol", "lpg", "cng"]

# The new car's type. "phev" is the default: it is what every existing installation behaves like.
TYPE_COMBUSTION = "combustion"
TYPE_PHEV = "phev"
TYPE_ELECTRIC = "electric"
VEHICLE_TYPES = [TYPE_COMBUSTION, TYPE_PHEV, TYPE_ELECTRIC]

# Only units and labels: saved amounts are never converted.
CURRENCIES = ["EUR", "CZK", "GBP"]
DEFAULT_CURRENCY = "EUR"
CURRENCY_SYMBOLS = {"EUR": "€", "CZK": "Kč", "GBP": "£"}

# Km needed before the km sensors are trusted for the electric share.
MIN_SPLIT_KM = 50

DEFAULTS = {
    CONF_NAME: "Skoda Kodiaq iV",
    CONF_PURCHASE_PRICE: 0.0,
    CONF_EXTRA_INVESTMENT: 0.0,
    CONF_START_ODOMETER: 0.0,
    CONF_ELECTRICITY_PRICE: 0.32,
    CONF_REF_NAME: "VW Passat B8",
    CONF_REF_FUEL: "diesel",
    CONF_REF_CONSUMPTION: 5.8,
    CONF_REF_FUEL_PRICE: 1.65,
    CONF_OLD_CAR_SALE_PRICE: 0.0,
    CONF_NEW_TAX: 0.0,
    CONF_NEW_INSURANCE: 0.0,
    CONF_NEW_MAINTENANCE: 0.0,
    CONF_REF_TAX: 0.0,
    CONF_REF_INSURANCE: 0.0,
    CONF_REF_MAINTENANCE: 0.0,
    CONF_VEHICLE_TYPE: TYPE_PHEV,
    CONF_CURRENCY: DEFAULT_CURRENCY,
    CONF_BATTERY_CAPACITY: 19.7,
    CONF_CHARGE_EFFICIENCY: 90,
    CONF_TANK_CAPACITY: 45.0,
    CONF_CAR_AC_KW: 11.0,
    CONF_CAR_DC_KW: 50.0,
    CONF_COMPARE: COMPARE_OLD,
    CONF_OWN_YEARS: 8,
}

# --- log entries ---------------------------------------------------------
KIND_REFUEL = "refuel"
KIND_CHARGE = "charge"
LOCATION_HOME = "home"
LOCATION_PUBLIC = "public"
SOURCE_MANUAL = "manual"
SOURCE_RECEIPT = "receipt"
SOURCE_AUTO = "auto"  # recognised from the car's charging state

# --- services ------------------------------------------------------------
SERVICE_ADD_REFUEL = "add_refuel"
SERVICE_ADD_CHARGE = "add_charge"
SERVICE_DELETE_ENTRY = "delete_entry"
SERVICE_SETTLE_DOUBLE = "settle_double"
SERVICE_SCAN_RECEIPT = "scan_receipt"
SERVICE_UPDATE_ENTRY = "update_entry"

ATTR_CONFIG_ENTRY_ID = "config_entry_id"
ATTR_LITERS = "liters"
ATTR_REF_PRICE = "ref_price"
ATTR_KWH = "kwh"
ATTR_TOTAL_COST = "total_cost"
ATTR_REPLACE = "replace"  # the recognised entry that this one really is
ATTR_SEPARATE = "separate"  # another one, although it looks like a recognised one
ATTR_ODOMETER = "odometer"
ATTR_DATE = "date"
ATTR_STATION = "station"
ATTR_ICON = "icon"
# the icons a charge can be marked with; the app and the card draw them
CHARGE_ICONS = ("mum", "friends", "family", "work", "holiday", "house", "star")
ATTR_NOTE = "note"
ATTR_LOCATION = "location"
ATTR_ENTRY_ID = "entry_id"
ATTR_IMAGE = "image"
ATTR_AUTO_ADD = "auto_add"
ATTR_LATITUDE = "latitude"
ATTR_LONGITUDE = "longitude"
ATTR_PHONE_LATITUDE = "phone_latitude"  # only if the car's position is not known
ATTR_PHONE_LONGITUDE = "phone_longitude"
ATTR_LEVEL_AFTER = "level_after"  # tank level right after a refuel, %

# A position closer to home than this says nothing about a station away from home.
NEAR_HOME_KM = 0.15

EVENT_UPDATED = f"{DOMAIN}_updated"
EVENT_RECEIPT_SCANNED = f"{DOMAIN}_receipt_scanned"

MEDIA_SUBDIR = "car_costs"
FRONTEND_URL = "/car_costs_static"
CARD_FILENAME = "car-costs-card.js"
PANEL_URL_PATH = "costi-auto"
PANEL_ICON = "mdi:car-electric"
