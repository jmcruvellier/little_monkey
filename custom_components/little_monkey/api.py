"""API Client for little_monkey."""
from __future__ import annotations

import asyncio
import calendar
from collections import OrderedDict, deque
from contextvars import ContextVar
import copy
import datetime as dt
import json
import math
import socket
import time
import aiohttp
from .const import (
    CONF_API_ACTIVITY_TIMEOUT,
    CONF_API_TIMEOUT,
    CONF_API_STAT_MARGIN,
    CONF_API_STAT_REFRESH,
    CONF_API_DAY_END_GRACE,
    CONF_ASSISTANT_FROZEN,
    CONF_API_STAT_SPREAD,
    CONF_API_STAT_TIMEOUT,
    CONF_API_KEEP_LIVE,
    CONF_API_KEEP_LIVE_RETRY,
    CONF_API_CONTRACT_REFRESH,
    CONF_API_CONTRACT_RETRY,
    ECOJOKO_ACTIVITY_URL,
    ECOJOKO_LOGIN_URL,
    ECOJOKO_GATEWAYS_URL,
    ECOJOKO_GATEWAY_URL,
    LOGGER,
    VERSION
)
from .utils import (
    get_current_date,
    get_paris_timezone,
    finite_number,
    round_value)
from .tariff import (
    OFF_PEAK,
    PEAK,
    PRICE_DAYS,
    BAND_COLORS,
    active_contract,
    band_colors,
    bands_of,
    is_color,
    TOTAL_BANDS,
    bands_of_offer,
    day_costs,
    band_category,
    energies_of_points,
    entered_prices,
    price_gap,
    subscription_gap,
    day_values,
    estimate_prices,
    exact_prices,
    local_date)

# What sends the requests to ecojoko, for the diagnostics: the polls by
# default, "service" for a service read by a card or an automation
REQUEST_SOURCE: ContextVar[str] = ContextVar("little_monkey_request_source", default="poll")
# Times of the last requests of an API kept for the diagnostics
REQUEST_TIMES_KEPT = 20
# Answers of the services kept for the cards, browsers and automations
SERVICE_CACHE_SIZE = 200

TZ = get_paris_timezone()


# Response headers left out of the diagnostics: they hold the session
HIDDEN_HEADERS = {"set-cookie", "set-cookie2"}

# Errors raised when an API response does not have the expected format
PARSE_ERRORS = (KeyError, IndexError, TypeError, ValueError, AttributeError)


class LittleMonkeyApiClientError(Exception):
    """Exception to indicate a general API error."""


class LittleMonkeyApiClientCommunicationError(
    LittleMonkeyApiClientError
):
    """Exception to indicate a communication error.

    ``status`` is the HTTP status of an answer in error, None for a timeout
    or a network error.
    """

    def __init__(self, message: str, status: int | None = None) -> None:
        """Keep the message, and the HTTP status of the answer if there is one."""
        super().__init__(message)
        self.status = status


class LittleMonkeyApiClientAuthenticationError(
    LittleMonkeyApiClientError
):
    """Exception to indicate an authentication error."""


def _daily_consumption(data) -> list | None:
    """Return the consumption of each of the last 7 days, in kWh.

    ecojoko gives the mean power of each day, in W, the oldest first.
    """
    if not isinstance(data, list):
        return None
    days = [finite_number(power) for power in data]
    if any(power is None for power in days):
        return None
    return [round_value(power * 24 / 1000) for power in days]


def parse_activity(payload) -> dict:
    """Return the values of an answer of the activity API, by sensor key.

    savings_7_days: gap in % between the consumption of the last 7 days and
    the reference consumption, negative for a saving. ecojoko gives it only
    once a reference week is known: None before.
    """
    activity = payload["activity"]
    savings = activity.get("savings_7j") or {}
    consumption = activity.get("conso_7j") or {}
    max_power = activity.get("max_power") or {}
    reference_week = activity.get("week_reference") == 1
    return {
        "savings_7_days": (
            finite_number(savings.get("value")) if reference_week else None),
        "reference_consumption_7_days": (
            finite_number(savings.get("ref_kwh")) if reference_week else None),
        "consumption_7_days": finite_number(consumption.get("kwh")),
        "daily_consumption_7_days": _daily_consumption(consumption.get("data")),
        "cost_7_days": finite_number(consumption.get("value")),
        "total_savings": finite_number(
            (activity.get("conso_all") or {}).get("value")),
        "max_power_month": finite_number(max_power.get("month")),
        "max_power_year": finite_number(max_power.get("year")),
        "max_power_alltime": finite_number(max_power.get("alltime")),
    }


def parse_savings_summary(payload) -> dict:
    """Return the savings over the last 12 months, by key.

    In euros: the cost of the consumption, the cost of the reference
    consumption and their difference, the savings; in kWh: the consumption,
    the reference one and their difference. The level of the savings goes
    from 1 to 5.
    """
    savings = payload["savings"]
    mine = (savings.get("savings") or {}).get("me") or {}
    consumption = finite_number(savings.get("kwh"))
    reference = finite_number(savings.get("profil_initial_kwh"))
    return {
        "consumption_cost_12_months": finite_number(savings.get("conso")),
        "reference_cost_12_months": finite_number(savings.get("profil_initial")),
        "savings_12_months": finite_number(mine.get("data")),
        "consumption_12_months": consumption,
        "reference_consumption_12_months": reference,
        "savings_kwh_12_months": (
            None if consumption is None or reference is None
            else round_value(reference - consumption)),
        "savings_level": finite_number(mine.get("level")),
    }


def _savings_values(item) -> dict:
    """Return the savings of a period or of a bar of savingstat.

    ecojoko gives the savings in euros with their sign, negative for an
    overconsumption, and their difference in kWh without it. For a period,
    this difference is even the sum of the differences of its bars without
    their sign (26.53 kWh for a week of +12.94, -9.37 and +4.22 kWh, November
    2026). The savings in kWh are therefore the reference consumption minus
    the consumption, as the savings in euros are the reference cost minus
    the cost; ecojoko's difference only stands in when one of them is
    missing, with the sign of the euros.
    """
    savings = finite_number(item.get("val"))
    consumption = finite_number(item.get("kwh", item.get("conso_kwh")))
    reference_consumption = finite_number(item.get("ref_kwh"))
    if consumption is not None and reference_consumption is not None:
        savings_kwh = round_value(reference_consumption - consumption)
    else:
        savings_kwh = finite_number(item.get("val_kwh"))
        if savings_kwh is not None and savings is not None and savings < 0:
            savings_kwh = -abs(savings_kwh)
    return {
        "savings": savings,
        "savings_kwh": savings_kwh,
        "cost": finite_number(item.get("price", item.get("conso"))),
        "consumption": consumption,
        "reference_cost": finite_number(item.get("ref")),
        "reference_consumption": reference_consumption,
    }


def parse_savingstat(payload, today) -> dict:
    """Return the savings of a week, a month or a year, and their bars.

    The bars are the days of a week, the weeks of a month or the months of
    a year. A bar after today has no value yet: ecojoko gives zeros, which
    are replaced by None.
    """
    stat = payload["stat"]
    period = stat["period"]
    start = local_date(period.get("this"))
    bars = []
    for item in stat["data"]:
        day = local_date(item.get("time"))
        values = _savings_values(item)
        if day is None or day > today:
            values = dict.fromkeys(values)
        bars.append({"date": None if day is None else day.isoformat(), **values})
    return {
        **_savings_values(period),
        "start": None if start is None else start.isoformat(),
        "missing_data": bool(period.get("missing_data")),
        "bars": bars,
    }


def period_start(period, day):
    """Return the first day of the week, month or year holding a day."""
    if period == "week":
        return day - dt.timedelta(days=day.weekday())
    if period == "month":
        return day.replace(day=1)
    return day.replace(month=1, day=1)


def empty_savings(period, day) -> dict:
    """Return the savings of a period ecojoko has no data of yet.

    On the first days of a month, ecojoko answers its savings without
    content (HTTP 204): the month has no savings yet, nor bars.
    """
    return {
        **_savings_values({}),
        "start": period_start(period, day).isoformat(),
        "missing_data": True,
        "bars": [],
    }


# Periods of the detail of the savings, and their letter in the ecojoko URL
SAVINGS_PERIODS = {"week": "w", "month": "m", "year": "y"}

# Trend of a category of the analysis, from its evol_status
ANALYSIS_TRENDS = {1: "up", 2: "down"}


def _range_energies(energies, first, last) -> dict:
    """Return the kWh of each band of the dates from first to last."""
    total = {}
    for date, bands in energies.items():
        if first <= date <= last:
            for band_id, kwh in bands.items():
                total[band_id] = total.get(band_id, 0.0) + kwh
    return total


def _apply_savings_gaps(values, gap, reference_gap) -> None:
    """Add the gaps to a cost and its reference cost; the savings follow."""
    values["cost"] = round_value(values["cost"] + gap)
    if values.get("reference_cost") is not None:
        values["reference_cost"] = round_value(values["reference_cost"] + reference_gap)
        values["savings"] = round_value(values["reference_cost"] - values["cost"])


def _apply_reference(values, kwh, cost) -> None:
    """Set the reference of savings: its kWh and cost; the savings follow."""
    values["reference_consumption"] = round_value(kwh)
    values["reference_cost"] = round_value(cost)
    values["savings"] = round_value(cost - values["cost"])
    consumption = finite_number(values.get("consumption"))
    if consumption is not None:
        values["savings_kwh"] = round_value(kwh - consumption)


def _answered_day(period, savings, day):
    """Return a day of the period ecojoko answered with, else the day asked.

    Until it has the data of the day, ecojoko answers with the period
    before; asked for a period before its first measures, with its first
    one. A month (or a year) may start a few days before its first day
    (its first Monday): a week after its start is inside it.
    """
    start = _date_of(savings.get("start"))
    if start is None:
        return day
    return start + dt.timedelta(days=7) if period in ("month", "year") else start


def _days(first, last):
    """Return the days from first to last, both included."""
    return [first + dt.timedelta(days=offset) for offset in range((last - first).days + 1)]


def _measured(bands) -> bool:
    """Tell whether a day has measures: some energy, the base load at least.

    A day without any (the assistant away for repair) has none at all.
    """
    return bool(bands) and sum(value or 0 for value in bands.values()) > 0


def _same_day_last_year(day):
    """Return the same date of last year, None for a 29 February."""
    try:
        return day.replace(year=day.year - 1)
    except ValueError:
        return None


def _paired_reference(pairs, now, before, now_costs=None, before_costs=None):
    """Return last year's energy (and cost) to compare with days of this year.

    pairs: (day of this year, the same day last year or None); now and
    before: the energy of each band of the days, by day, and their costs
    for the prices paid. Only the days measured both years are compared:
    a day without any measure this year counts on neither side, a day not
    measured last year is its own reference, without savings. Returns
    (energies, costs or None, the number of days left out).
    """
    energies, costs, left_out = {}, ({} if now_costs is not None else None), 0

    def add(total, values):
        for band_id, value in (values or {}).items():
            total[band_id] = total.get(band_id, 0.0) + (value or 0.0)

    for date, previous in pairs:
        if not _measured(now.get(date)):
            left_out += 1
            continue
        if previous is not None and _measured(before.get(previous)):
            add(energies, before[previous])
            if costs is not None:
                add(costs, before_costs.get(previous))
        else:
            left_out += 1
            add(energies, now[date])
            if costs is not None:
                add(costs, now_costs.get(date))
    return energies, costs, left_out


def _year_before(day):
    """Return the same day of last year, the 28th for a 29 February."""
    try:
        return day.replace(year=day.year - 1)
    except ValueError:
        return day.replace(year=day.year - 1, day=28)


def _date_of(text):
    """Return the date of an ISO day, None when it is not one."""
    try:
        return dt.date.fromisoformat(text)
    except (TypeError, ValueError):
        return None


def _iso_day(milliseconds) -> str | None:
    """Return a time in milliseconds as an ISO date in Paris, or None."""
    day = local_date(milliseconds)
    return None if day is None else day.isoformat()


def _iso_time(seconds, scale=1) -> str | None:
    """Return a time as an ISO date and time in Paris, or None.

    The time is in seconds, or in milliseconds with a scale of 1000.
    """
    number = finite_number(seconds)
    if number is None:
        return None
    return dt.datetime.fromtimestamp(number / scale, TZ).isoformat()


def _analysis_category(item, children=True) -> dict:
    """Return a category of the analysis of the consumption."""
    category = item.get("category") or {}
    result = {
        "id": category.get("id"),
        "name": category.get("name"),
        "color": category.get("color"),
        "cost": finite_number(item.get("price")),
        "consumption": finite_number(item.get("kwh")),
        "percentage": finite_number(item.get("percentage")),
    }
    if children:
        result["trend"] = ANALYSIS_TRENDS.get(item.get("evol_status"))
        result["beta"] = bool(item.get("is_beta"))
        result["children"] = [
            _analysis_category(child, children=False)
            for child in item.get("usage_childrens") or []
        ]
    return result


def parse_analysis(payload) -> dict:
    """Return the analysis of the consumption of a period, by category.

    ecojoko analyses a period once it is over: before, it answers with an
    error and its explanation, returned as unavailable with its message.
    """
    if payload.get("error_id"):
        period = (payload.get("stat") or {}).get("period") or payload.get("period") or {}
        return {
            "available": False,
            "message": payload.get("error_desc"),
            "start": _iso_day(period.get("this")),
        }
    stat = payload["stat"]
    period = stat["period"]
    return {
        "available": True,
        "start": _iso_day(period.get("this")),
        "cost": finite_number(period.get("price")),
        "consumption": finite_number(period.get("kwh")),
        "categories": [_analysis_category(item) for item in stat["data"]],
    }


def parse_category_history(payload) -> dict:
    """Return the consumption of a category, week by week over a year.

    ecojoko gives two points a week, its start and its end, for a chart in
    steps: one bar a week is kept.
    """
    history = payload["usage_history"]
    category = history.get("category") or {}
    weeks = {}
    for item in history["data"]:
        week = item.get("dtime", item.get("time"))
        if week not in weeks:
            weeks[week] = {
                "date": _iso_day(week),
                "cost": finite_number(item.get("price")),
                "consumption": finite_number(item.get("kwh")),
                "percentage": finite_number(item.get("percentage")),
            }
    return {
        "category": {
            "id": category.get("id"),
            "name": category.get("name"),
            "color": category.get("color"),
        },
        "start": _iso_day((history.get("period") or {}).get("this")),
        "bars": list(weeks.values()),
    }


def parse_activations(payload) -> dict:
    """Return the activations of the appliances detected over 48 hours.

    Each one has its start, its end, its mean power, its energy and the
    shape ecojoko draws for it: width, height and color.
    """
    activations = []
    for item in payload["appliances"]:
        picto = item.get("picto") or {}
        activations.append({
            "start": _iso_time(item.get("start_date"), 1000),
            "end": _iso_time(item.get("end_date"), 1000),
            "power": finite_number(item.get("power")),
            "energy": finite_number(item.get("kwh")),
            "shape": {
                "width": finite_number(picto.get("w")),
                "height": finite_number(picto.get("h")),
                "color": picto.get("color"),
            },
        })
    return {
        "start": _iso_time(payload.get("start_time")),
        "end": _iso_time(payload.get("stop_time")),
        "pending": bool(payload.get("is_pending")),
        "activations": activations,
    }


# Scales of the measures of ecojoko, by period: as its page « Mesures », a
# day of power every few minutes, the 7 days of a week, the days of the
# calendar month holding the date (its « Mois »), and the 12 months of a year
MEASURE_PERIODS = {"day": "d4", "week": "w", "month": "m6", "year": "y"}
# Kinds of measures: the API and the device that measures them
MEASURES = {"electricity": "powerstat", "temperature": "tempstat", "humidity": "humstat"}
# The temperature and humidity sensor has another scale for its calendar
# month (m6 gives a single day)
CLIMATE_MONTH = "m"


def _unpolled_day_of_week(day):
    """Return a day of the week of a day, other than today.

    The polls read the week of today at its date. ecojoko answers that URL,
    and only it, without the period nor its totals: on 19/11/2026, for two
    accounts, the week was read whole at any other date of the same week.
    Another day of the week of today is therefore asked for.
    """
    if day != get_current_date(TZ):
        return day
    return day + dt.timedelta(days=1 if day.weekday() < 6 else -1)


def missing_kind(real_time, key):
    """Return why a real-time measure has no usable value: absent, null, zero or invalid."""
    if key not in real_time:
        return "absent"
    if real_time[key] is None:
        return "null"
    return "zero" if finite_number(real_time[key]) == 0 else "invalid"


def other_day_of_week(day, today):
    """Return another day of the week of a day, which is not today.

    The energy of the day is read in the week ecojoko gives for any of its
    dates: the 7 days, today included. Asked at the date of today, ecojoko
    answers late, and some days too high (issue #293, 12/2026: 1.4 to 12 kWh
    off for a day, while the same week asked at another date matched the
    application and Enedis). The next day, else the day before, else another
    one of the same week; never today, even for the day before after
    midnight.
    """
    monday = day - dt.timedelta(days=day.weekday())
    for offset in (1, -1, 2, -2, 3, -3, 4, -4, 5, -5, 6, -6):
        other = day + dt.timedelta(days=offset)
        if other != today and monday <= other < monday + dt.timedelta(days=7):
            return other
    return day


def parse_resale_price(payload):
    """Return the price of a kWh of the solar surplus sold, None without a sale.

    From the settings of the solar production, as the page « Production
    solaire » of ecojoko: the surplus is sold when sell_solar_excess is not
    0 (9 when the choice is locked, « Oui (Édition bloquée) »).
    """
    if not payload.get("is_producer") or not payload.get("sell_solar_excess"):
        return None
    # Prices of a kWh have four decimals (0.1109 €): not rounded to the cent
    try:
        price = float(payload.get("repurchase_price"))
    except (TypeError, ValueError):
        return None
    return round(price, 4) if math.isfinite(price) and price > 0 else None


def _measure_period(period) -> dict:
    """Return the start of a period of measures, and of the ones around it.

    ecojoko sometimes answers without the period: its dates are then left
    out, so that nothing tells the period has none before or after it.
    """
    if not period:
        return {}
    return {
        "start": _iso_time(period.get("this"), 1000),
        "previous": _iso_time(period.get("prev"), 1000),
        "next": _iso_time(period.get("next"), 1000),
    }


def _stat_of(payload) -> dict:
    """Return the statistics of a response of measures, empty without any.

    For a period without measures (the assistant away for repair in
    February 2026), ecojoko answers an empty body: a period without bars,
    not an error.
    """
    if payload is None or payload == "":
        return {}
    return payload["stat"] or {}


def _stat_period(stat) -> dict:
    """Return the period of a statistics response, empty when it has none.

    ecojoko answers without it at a URL the polls read, as the week of
    today at its date (see _unpolled_day_of_week): the measures are read
    all the same, and the answer is logged to tell what ecojoko gave.
    """
    period = stat.get("period")
    if not period:
        LOGGER.debug("ecojoko gave measures without their period: %s",
                     json.dumps(stat, default=str)[:2000])
    return period or {}


def _measure_bands(stat) -> list:
    """Return the tariff bands of a statistics response: id, label and color."""
    return [
        {"id": item.get("id"), "label": item.get("label"), "color": item.get("color")}
        for item in stat.get("pricing_details") or []
        if isinstance(item, dict)
    ]


def parse_power_day(payload) -> dict:
    """Return the power of a day, every few minutes, with its tariff band.

    Each point has its power and the base load (consobase) in watts, and the
    id of the band of its time.
    """
    stat = _stat_of(payload)
    period = _stat_period(stat)
    return {
        **_measure_period(period),
        "energy": finite_number(period.get("kwh")),
        "cost": finite_number(period.get("price")),
        "production": _positive(period.get("kwh_prod")),
        # Amount of the surplus sold, given negative by ecojoko
        "resale": _positive(period.get("price_prod")),
        "bands": _measure_bands(stat),
        "points": [
            {
                "time": _iso_time(item.get("time"), 1000),
                "power": finite_number(item.get("value")),
                "base": finite_number(item.get("consobase")),
                "band": item.get("pricing"),
            }
            for item in stat.get("data") or []
        ],
    }


def _positive(value):
    """Return a production, given negative by ecojoko, as a positive number."""
    number = finite_number(value)
    return None if number is None else abs(number)


def parse_energy_bars(payload) -> dict:
    """Return the energy of the days or months of a period, by tariff band.

    Each bar has its energy and cost, those of each band, its base load and
    the production injected into the grid.
    """
    stat = _stat_of(payload)
    period = _stat_period(stat)
    bars = []
    for item in stat.get("data") or []:
        bands = [
            {
                "id": band.get("id"),
                "energy": finite_number(band.get("kwh")),
                "cost": finite_number(band.get("price")),
            }
            for band in item.get("subconsumption") or []
            if isinstance(band, dict)
        ]
        bars.append({
            "date": _iso_day(item.get("time")),
            "energy": finite_number(item.get("kwh")),
            "cost": _bar_cost(item, bands),
            "base_energy": finite_number(item.get("consobase_kwh")),
            "production": _positive(item.get("kwh_prod")),
            # Amount of the surplus sold: 0 the days it is not (no_prod_sale)
            "resale": _positive(item.get("value_prod")),
            "bands": bands,
        })
    energy = finite_number(period.get("kwh"))
    cost = finite_number(period.get("price"))
    production = _positive(period.get("kwh_prod"))
    resale = _positive(period.get("price_prod"))
    if not period:
        # Without the period, its totals are those of its days
        energy, cost, production, resale = (
            _bars_total(bars, key) for key in ("energy", "cost", "production", "resale"))
    return {
        **_measure_period(period),
        "energy": energy,
        "cost": cost,
        "production": production,
        "resale": resale,
        "bands": _measure_bands(stat),
        "bars": bars,
    }


def _bar_cost(item, bands):
    """Return the cost of a day or month, base load included.

    ecojoko gives in « value » the cost without the base load, whose cost is
    « consobase »: on 19/11/2026, 1.08 € and 0.04 €, where its page
    « Mesures » shows 1.12 €, the sum of the costs of the bands.
    """
    costs = [band["cost"] for band in bands if band["cost"] is not None]
    if costs:
        return round_value(sum(costs))
    value = finite_number(item.get("value"))
    base = finite_number(item.get("consobase"))
    if value is None or base is None:
        return value
    return round_value(value + base)


def _bars_total(bars, key):
    """Return the total of a value of the bars, None when none has it."""
    values = [bar[key] for bar in bars if bar[key] is not None]
    return round_value(sum(values)) if values else None


def parse_climate(payload) -> dict:
    """Return the temperature or humidity of a period, inside and outside.

    Just after midnight, a day may come without its period yet.
    """
    stat = payload["stat"]
    period = stat.get("period") or {}
    return {
        **_measure_period(period),
        "unit": period.get("measure_unit"),
        "points": [
            {
                "time": _iso_time(item.get("time"), 1000),
                "inside": finite_number(item.get("value")),
                "outside": finite_number(item.get("ext_value")),
            }
            for item in stat.get("data") or []
        ],
    }


# Origin of the last change of state of a piloted equipment, by ecojoko id
SWITCH_SOURCES = {1: "command", 2: "schedule", 3: "timer"}
# ecojoko gives this battery level to an equipment plugged in the mains
MAINS_BATTERY_LEVEL = 255


def battery_percent(level) -> int | None:
    """Return the battery of an equipment as ecojoko shows it, in percent.

    ecojoko gives a level from 0 to 10 (the voltage of the batteries apart),
    which its application draws as a battery of five bars: 7 is shown as
    80 %. None for an equipment plugged in the mains or without a level.
    """
    level = finite_number(level)
    if level is None or level == MAINS_BATTERY_LEVEL or level < 0:
        return None
    for top, percent in ((0, 0), (2, 20), (4, 40), (6, 60), (8, 80)):
        if level <= top:
            return percent
    return 100


def _percent(value) -> float | None:
    """Return a percentage given as a number or as a text such as "66%"."""
    if isinstance(value, str):
        value = value.strip().rstrip("%").strip()
        try:
            value = float(value)
        except ValueError:
            return None
    number = finite_number(value)
    return number if number is not None and 0 <= number <= 100 else None


def _voltage(value) -> float | None:
    """Return a voltage given as a text such as "5.09V", or None."""
    if isinstance(value, str):
        value = value.strip().upper().rstrip("V").strip().replace(",", ".")
        try:
            value = float(value)
        except ValueError:
            return None
    number = finite_number(value)
    return number if number is not None and number > 0 else None


def _local_time(text) -> dt.datetime | None:
    """Return a time "YYYY-MM-DD HH:MM:SS" in Paris, or None."""
    try:
        return dt.datetime.strptime(str(text), "%Y-%m-%d %H:%M:%S").replace(tzinfo=TZ)
    except ValueError:
        return None


def equipment_controls(commands, showable) -> list:
    """Return the controls ecojoko offers for an equipment.

    Its web application shows the same buttons: forced, absence and back to
    automatic when the equipment has a forced mode, on and off otherwise,
    nothing when ecojoko hides them. An equipment of an unknown type is
    piloted the same way as soon as it has these commands.
    """
    commands = set(commands)
    showable = showable if isinstance(showable, dict) else {}
    if showable.get("show_switch_buttons", 1) != 1:
        return []
    if showable.get("switch_forced_mode", 1) and {"on_forced", "off_forced"} <= commands:
        return ["forced", "absence", "auto"]
    if {"on", "off"} <= commands:
        return ["on", "off"]
    return []


def _equipment_state(state, controls) -> dict:
    """Return the state of an equipment: power, on, forced, mode..."""
    state = state if isinstance(state, dict) else {}
    on = state.get("onoff")
    forced = state.get("forced")
    mode = None
    if "auto" in controls and forced is not None:
        # Forced on, or off for an absence; automatic otherwise
        mode = ("forced" if on else "absence") if forced else "auto"
    elif "on" in controls and on is not None:
        mode = "on" if on else "off"
    until = finite_number(state.get("switch_until"))
    # A temperature sensor gives tenths of a degree
    temperature = finite_number(state.get("temperature"))
    return {
        "power": finite_number(state.get("power_level")),
        "on": None if on is None else bool(on),
        "forced": None if forced is None else bool(forced),
        "mode": mode,
        # As ecojoko words it: "Éteint depuis 05:24"
        "switch_state": state.get("switch_state"),
        "since": _iso_time(state.get("switch_time"), 1000),
        # Only while a forced mode lasts: -1 or the end of the last one otherwise
        "until": _iso_time(until, 1000) if forced and until and until > 0 else None,
        "source": SWITCH_SOURCES.get(state.get("switch_last_source")),
        "voltage": finite_number(state.get("voltage")),
        "max_power": finite_number(state.get("max_power_level")),
        "temperature": None if temperature is None else round_value(temperature / 10, 1),
        "humidity": finite_number(state.get("humidity")),
    }


def parse_equipment(device) -> dict:
    """Return an equipment of the gateway: its identity, status and state.

    Every equipment has the same description in ecojoko, whatever its type:
    its controls and measures come from the commands it accepts.
    """
    settings = device.get("device_settings") or {}
    commands = [command for command in device.get("device_commands") or []
                if isinstance(command, str)]
    controls = equipment_controls(commands, device.get("device_showable_settings"))
    battery = device.get("battery") or {}
    device_state = device.get("device_state") if isinstance(device.get("device_state"), dict) else {}
    wifi = (device.get("lulo_network_status") or {}).get("wifi") or {}
    status = device.get("device_status")
    return {
        "id": str(device["device_id"]),
        "type": device.get("device_type"),
        "model": device.get("device_model"),
        "name": settings.get("name") or device.get("device_type"),
        "firmware": device.get("device_fw_ver"),
        "connected": None if status is None else status == 1,
        "status": device.get("device_status_desc"),
        "signal": _percent((device.get("signal") or {}).get("value")),
        "battery": battery_percent(battery.get("level")),
        # The voltage of the batteries, "5.09V" (empty on the mains)
        "battery_voltage": _voltage(battery.get("value")),
        # Where the electricity sensor is placed, as ecojoko words it: "Bien placé"
        "install_state": device_state.get("install_state_desc") or None,
        "wifi_signal": _percent(wifi.get("signal")) if wifi.get("state") == 1 else None,
        "controls": controls,
        # Measures of the day: power and energy, and the changes of state
        "measures": "plugstat" in commands,
        "switches": "switchstat" in commands,
        "state": _equipment_state(device.get("device_state"), controls),
    }


# Durations accepted for a forced mode and an absence, in seconds. ecojoko
# offers 1 to 4 hours of forced mode and an absence until a day, but accepts
# any duration
EQUIPMENT_DURATIONS = {"forced": (60, 24 * 3600), "absence": (60, 366 * 24 * 3600)}


def equipment_command(mode, seconds=None) -> str:
    """Return the ecojoko command of a mode of a piloted equipment.

    Forced on or off (absence) for a number of seconds, back to automatic
    (what the "Automatique" button of ecojoko sends), or on and off for an
    equipment without a forced mode.
    """
    if mode == "auto":
        return "off_forced/1"
    if mode in ("on", "off"):
        return mode
    if mode in EQUIPMENT_DURATIONS:
        low, high = EQUIPMENT_DURATIONS[mode]
        if seconds is None or not low <= int(seconds) <= high:
            raise ValueError(f"Duration of {mode} out of range: {seconds}")
        return f"{'on' if mode == 'forced' else 'off'}_forced/{int(seconds)}"
    raise ValueError(f"Unknown mode {mode}")


def _retrieve_exception(task) -> None:
    """Mark the failure of a task as read: it is handled where it is used."""
    if not task.cancelled():
        task.exception()


def pick_gateway(gateways) -> dict:
    """Return the gateway of the installation among the gateways of the account.

    After an assistant is replaced, the account may list the old gateway and
    the new one (12/2026). The one with a connected electricity sensor first,
    then one with an electricity sensor, else the first one.
    """
    def meters(gateway):
        return [device for device in gateway.get("devices") or []
                if isinstance(device, dict) and device.get("device_type") == "POWER_METER"]

    for connected_only in (True, False):
        for gateway in gateways:
            found = meters(gateway)
            if found and (not connected_only
                          or any(device.get("device_status") == 1 for device in found)):
                return gateway
    return gateways[0]


def parse_equipments(payload, gateway=None) -> list:
    """Return the equipments of a gateway, the first one of the list by default."""
    gateway = gateway if gateway is not None else payload["gateways"][0]
    devices = gateway.get("devices") or []
    return [parse_equipment(device) for device in devices if "device_id" in device]


def parse_equipment_power(payload) -> dict:
    """Return the energy, cost and power curve of an equipment over a day."""
    stat = payload["stat"]
    period = stat.get("period") or {}
    return {
        "energy": finite_number(period.get("kwh")),
        "cost": finite_number(period.get("price")),
        "power": [
            {"time": _iso_time(item.get("time"), 1000), "value": finite_number(item.get("value"))}
            for item in stat.get("data") or []
        ],
    }


def _switched_on(state) -> bool:
    """Tell whether a change of state switched the equipment on.

    The name says it, "Allumé" or "Allumé (forcé)" against "Eteint": the
    value is 1 for "Allumé" but another one for a forced state. The value
    decides only for a name in another language.
    """
    name = str(state.get("name", "")).strip().lower()
    if name.startswith(("allum", "on")):
        return True
    if name.startswith(("etein", "étein", "off")):
        return False
    return state.get("val") == 1


def parse_equipment_switches(payload) -> list:
    """Return the changes of state of an equipment over a day, the oldest first.

    Each one has its start, its end (None while it lasts), whether the
    equipment was on, whether it was forced, and its origin.
    """
    switches = []
    for item in payload.get("switch_state_logs") or []:
        start = _local_time(item.get("state_time"))
        if start is None:
            continue
        state = item.get("switch_state") or {}
        duration = finite_number(item.get("duration"))
        end = None if duration is None or duration < 0 else start + dt.timedelta(seconds=duration)
        switches.append({
            "start": start.isoformat(),
            "end": None if end is None else end.isoformat(),
            "on": _switched_on(state),
            # "Allumé (forcé)", "Eteint (forcé)"
            "forced": "forc" in str(state.get("name", "")).lower(),
            "source": SWITCH_SOURCES.get((item.get("switch_source") or {}).get("val")),
        })
    switches.sort(key=lambda switch: switch["start"])
    return switches


class LittleMonkeyApiClient:
    """API Client to retrieve ecojoko data."""

    def __init__(
        self,
        username: str,
        password: str,
        poll_interval: int,
        use_hchp: bool,
        use_temphum: bool,
        use_prod: bool,
        session: aiohttp.ClientSession,
        bands: list | None = None,
        removed_bands: list | None = None,
        contract_prices: dict | None = None,
        reference: str = "ecojoko",
    ) -> None:
        """Initialize."""
        self._username = username
        self._password = password
        self._poll_interval = poll_interval
        self._use_hchp = use_hchp
        # Configured tariff bands (see tariff.py)
        self._configured_bands = list(bands or [])
        # Bands removed by the user: never reported as missing
        self._removed_bands = set(removed_bands or [])
        # Colors ecojoko gives the bands {id: "#rrggbb"}, in its statistics
        self._ecojoko_colors = {}
        # Prices of the contract entered by the user, None without them
        self._contract_prices = contract_prices
        # Reference consumption of the savings: "ecojoko", "last_year" (at
        # the prices of today) or "last_year_paid" (at the prices paid)
        self._reference = reference
        self._use_temphum = use_temphum
        self._use_prod = use_prod
        self._session = session
        # ecojoko sorts its answers by User-Agent. To the default one of
        # Home Assistant it returns degraded powerstat data (fixed in 1.2.8);
        # to one that does not start like a browser's, the temperature and
        # humidity of a period as a single point of now (20/11/2026, for
        # little_monkey/<version> and HomeAssistant/<version> alike). The
        # integration therefore names itself the way crawlers do
        self._headers = {
            "Content-type": "application/json",
            "User-Agent": f"Mozilla/5.0 (compatible; little_monkey/{VERSION})",
        }
        self._cookies = None
        self._gateway_id = None
        self._power_meter_id = None
        self._temp_hum_id = None
        # Properties
        self._gateway_firmware_version = None
        self._realtime_conso = None
        self._realtime_va = None
        # Readings without a usable apparent power, by reason, and the last
        # one: it comes and goes on some installations (discussion #323)
        self._va_missing = {}
        self._va_last_missing = None
        # Monotonic time the real-time consumption started to be answered
        # HTTP 400 (the assistant sends nothing any more), None otherwise
        self._realtime_missing_since = None
        self._kwh = None
        self._kwh_hc_ns = None
        self._kwh_hp_ns = None
        # Energy of the day by sensor key of the configured bands
        self._band_values = {}
        self._kwh_prod = None
        self._indoor_temp = None
        self._outdoor_temp = None
        self._indoor_hum = None
        self._outdoor_hum = None
        # Active contract of the installation, and tariff bands {id: label}
        # met in the statistics since the start
        self._contract = None
        # Price of a kWh of the solar surplus sold, None without a sale
        self._resale_price = None
        self._bands = {}
        # Equipments of the gateway, read with the list of the gateways
        self._equipments = []
        # Energy and cost of each band, each day of the last two weeks, for
        # the estimation of the price of a kWh; the exact prices when
        # ecojoko gives them (with a water heater it pilots)
        self._day_costs = {}
        self._exact_prices = None
        # ecojoko's price of a kWh of each band, month by month, estimated
        # from the days of each month: {first day of the month: {band id: €}}
        self._month_prices = {}
        # Weeks of statistics the last setup of the tariff bands could not
        # read: its bands may then be incomplete
        self.tariff_weeks_missed = 0

        # Internal
        # Monotonic time the contract is due to be read again
        self._contract_due = None
        # Labels of the bands counted in neither HC nor HP, logged once
        self._unclassified_bands = set()
        # Bands of the day not configured {id: label}, None until the
        # bands of a day are read
        self._unknown_bands = None
        # Monotonic time of the last call of each statistics API
        self._last_stat_refresh = {
            "powerstat": None,
            "tempstat": None,
            "humstat": None,
        }
        # Statistics being read in the background: {name: (task, API name,
        # day of the poll that started it)}
        self._stat_tasks = {}
        # APIs whose failure has already been logged as a warning
        self._warned = set()
        # Statistics APIs that failed once to answer, not yet a warning
        self._failed_once = set()
        # Day (in Paris) the energy properties belong to
        self._stat_date = None
        # After midnight: monotonic time the day before was last asked from,
        # and the new day once its energy is read
        self._day_end_since = None
        self._day_end_over = None
        # Monotonic time of the last login
        self._last_login = None
        # Monotonic time the list of the gateways is due again, and number
        # of times it was read, for the diagnostics
        self._gateways_due = None
        self._gateways_count = 0
        # Monotonic time of the last reading of the list of the gateways, and
        # number of changes of gateway (assistant replaced) since the start
        self._gateways_read_at = None
        self._gateway_changes = 0
        # Status and headers of the last response of each API, for the
        # diagnostics: they tell whether a proxy answered from its cache
        self._last_responses = {}
        # Requests of each API since the start, for the diagnostics: how
        # often ecojoko is called
        self._requests_start = None
        self._request_stats = {}
        # Answers of the services by key: (monotonic time, answer), the
        # oldest first; readings in progress, shared by the same requests;
        # answers served from the cache or read, for the diagnostics
        self._service_cache = OrderedDict()
        self._service_reads = {}
        self._service_hits = 0
        self._service_misses = 0
        # Number of logins since the start, for the diagnostics
        self._login_count = 0
        # Last real-time values and monotonic time of their last change
        self._last_reading = None
        self._last_reading_change = None

    @property
    def contract(self) -> dict | None:
        """Return the active contract, None until it is read.

        With a subscription entered by the user for today, its price
        replaces ecojoko's.
        """
        entered = self.entered_prices
        if self._contract is None or entered is None or entered["subscription"] is None:
            return self._contract
        return {**self._contract, "subscription_price": entered["subscription"]}

    @property
    def entered_prices(self) -> dict | None:
        """Return the prices entered by the user that apply today, or None."""
        return entered_prices(self._contract_prices, get_current_date(TZ))

    @property
    def resale_price(self) -> float | None:
        """Return the price of a kWh of the solar surplus sold, None without a sale."""
        return self._resale_price

    @property
    def equipments(self) -> list:
        """Return the equipments of the gateway, read every five minutes."""
        return list(self._equipments)

    @property
    def band_prices(self) -> dict:
        """Return the price of a kWh of each band {band id: {price, exact, source}}.

        The prices entered by the user for today ("entered"), else given by
        ecojoko when it has them ("ecojoko"), else estimated from the
        statistics of the last two weeks ("estimated").
        """
        exact, estimated = self._ecojoko_prices()
        result = {
            band_id: {"price": price, "exact": False, "source": "estimated"}
            for band_id, price in estimated.items()}
        result.update({
            band_id: {"price": price, "exact": True, "source": "ecojoko"}
            for band_id, price in exact.items()})
        entered = self.entered_prices
        if entered is not None:
            result.update({
                band_id: {"price": price, "exact": True, "source": "entered"}
                for band_id, price in entered["prices"].items()})
        return result

    def _ecojoko_prices(self) -> tuple[dict, dict]:
        """Return ecojoko's prices of a kWh by band: the exact and the estimated.

        Estimated from the complete days of the last two weeks: today, not
        over yet, would change them all day long.
        """
        today = get_current_date(TZ).isoformat()
        return self._exact_ecojoko_prices(), estimate_prices({
            day: bands for day, bands in self._day_costs.items() if day != today})

    def _exact_ecojoko_prices(self) -> dict:
        """Return the prices of a kWh by band given by ecojoko, empty without them."""
        labels = dict(self._bands)
        for band in self._configured_bands:
            labels.setdefault(band.get("id"), band.get("label"))
        return exact_prices(self._exact_prices, labels) if self._exact_prices else {}

    def _month_base(self, day) -> dict | None:
        """Return ecojoko's prices of a kWh by band in the month of a day, or None.

        Estimated from the days of that month (see _async_month_prices), the
        exact ones given by ecojoko winning; None when they were not read.
        """
        prices = self._month_prices.get(day.replace(day=1))
        if prices is None:
            return None
        return {**prices, **self._exact_ecojoko_prices()}

    async def _async_month_prices(self, month) -> dict:
        """Return ecojoko's prices of a kWh by band of a month, estimated from its days.

        The slope of the costs of its complete days against their energy
        (see estimate_prices): its share of the subscription each day is
        left out, and a change of ecojoko's prices applies from its month
        on. A band without enough days takes its price over this month and
        the one before. The days of a month are kept a day, an hour for
        this one.
        """
        today = get_current_date(TZ)

        async def days_of(first):
            ttl = 3600 if first == today.replace(day=1) else 86400
            measures = await self.async_cached(
                ("month_days", first.isoformat()), ttl,
                lambda: self._async_get_slow(
                    "powerstat (m6)", f"powerstat/m6/{first.isoformat()}", parse_energy_bars))
            return {
                bar["date"]: {
                    band["id"]: (band["energy"], band["cost"]) for band in bar.get("bands") or []
                    if band.get("energy") and band.get("cost") is not None}
                for bar in measures.get("bars") or []
                if bar.get("date") and bar["date"] < today.isoformat()}

        days = await days_of(month)
        prices = estimate_prices(days)
        bands = {band_id for day_bands in days.values() for band_id in day_bands}
        if not days or bands - set(prices):
            before = (month - dt.timedelta(days=1)).replace(day=1)
            prices = {**estimate_prices({**await days_of(before), **days}), **prices}
        self._month_prices[month] = prices
        return prices

    async def _async_load_month_prices(self, dates) -> None:
        """Read ecojoko's prices of the months of some dates, for the prices entered.

        Only the months the prices entered cover; a month not read keeps
        ecojoko's costs.
        """
        if not self._contract_prices:
            return
        today = get_current_date(TZ)
        start, end = self._contract_prices.get("start"), self._contract_prices.get("end")
        months = sorted({date.replace(day=1) for date in dates if date and date <= today})
        for month in months:
            month_end = month.replace(day=calendar.monthrange(month.year, month.month)[1])
            if (start and start > month_end.isoformat()) or (end and end < month.isoformat()):
                continue
            try:
                await self._async_month_prices(month)
            except LittleMonkeyApiClientError as exception:
                LOGGER.debug("Prices of %s not estimated: %r", month, exception)

    def cost_gap(self, first, last, energies) -> float | None:
        """Return the euros to add to ecojoko's cost of the days first to last.

        Only when prices entered by the user apply on both days: the energy of
        each band at the price entered instead of ecojoko's of the month of
        the first day, and the gap of the subscription entered over these
        days, until today: ecojoko counts no cost for the days to come. None
        otherwise, and for days all to come.
        """
        entered = entered_prices(self._contract_prices, first)
        if entered is None or entered_prices(self._contract_prices, last) is None:
            return None
        today = get_current_date(TZ)
        if first > today:
            return None
        last = min(last, today)
        base = self._month_base(first)
        gap = None if base is None else price_gap(energies, base, entered["prices"])
        base_subscription = (self._contract or {}).get("subscription_price")
        days = (last - first).days + 1
        extra = subscription_gap(entered["subscription"], finite_number(base_subscription), days)
        if gap is None and not extra:
            return None
        return (gap or 0.0) + extra

    @property
    def ecojoko_colors(self) -> dict:
        """Return the colors ecojoko gave the bands {id: "#rrggbb"}."""
        return dict(self._ecojoko_colors)

    @property
    def band_colors(self) -> dict:
        """Return the color of each configured band (see tariff.band_colors)."""
        return band_colors(self._configured_bands, self._ecojoko_colors)

    def _keep_ecojoko_colors(self, items) -> None:
        """Keep the colors of the bands of a statistics response."""
        for item in items or []:
            if not isinstance(item, dict):
                continue
            band_id = item.get("id")
            if isinstance(band_id, int) and not isinstance(band_id, bool)                     and is_color(item.get("color")):
                self._ecojoko_colors[band_id] = item["color"].lower()

    def color_measures(self, measures) -> dict:
        """Return the measures with the color of each configured band.

        A band unknown to the entry keeps the color ecojoko gives it, but
        for the HC/HP pair and the Tempo days, which keep their palette:
        ecojoko gives Heures Pleines and Heures Creuses the other way round.
        The measures are not changed in place: they may be kept in a cache.
        """
        bands = measures.get("bands")
        if not bands:
            return measures
        self._keep_ecojoko_colors(bands)
        colors = self.band_colors

        def color_of(band):
            band_id = band.get("id")
            if band_id in colors:
                return colors[band_id]["color"]
            return BAND_COLORS.get(band_id, band.get("color"))

        return {**measures, "bands": [{**band, "color": color_of(band)} for band in bands]}

    def correct_measures(self, measures, period, day) -> dict:
        """Return the measures of electricity at the prices entered by the user.

        The cost of each day or month, and of each of its bands, of the days
        the prices apply. A month counts only when they apply to all of it.
        The measures tell whether a cost was corrected ("entered_prices").
        """
        if not self._contract_prices:
            return measures
        total = 0.0
        corrected = False
        if period == "day":
            gap = self.cost_gap(day, day, energies_of_points(measures.get("points") or []))
            if gap is not None and measures.get("cost") is not None:
                measures["cost"] = round_value(measures["cost"] + gap)
                corrected = True
        for bar in measures.get("bars") or []:
            first = _date_of(bar.get("date"))
            if first is None or bar.get("cost") is None:
                continue
            last = first if period != "year" else first.replace(
                day=calendar.monthrange(first.year, first.month)[1])
            energies = {band["id"]: band["energy"] for band in bar.get("bands") or []}
            gap = self.cost_gap(first, last, energies)
            if gap is None:
                continue
            entered = entered_prices(self._contract_prices, first)
            base = self._month_base(first) or {}
            for band in bar.get("bands") or []:
                if band["id"] in entered["prices"] and band["id"] in base \
                        and band.get("energy") is not None and band.get("cost") is not None:
                    band["cost"] = round_value(band["cost"] + band["energy"] * (
                        entered["prices"][band["id"]] - base[band["id"]]))
            bar["cost"] = round_value(bar["cost"] + gap)
            total += gap
            corrected = True
        if measures.get("bars") is not None and corrected and measures.get("cost") is not None:
            measures["cost"] = round_value(measures["cost"] + total)
        measures["entered_prices"] = corrected
        return measures

    def correct_day_cost(self, day, cost, energy) -> float | None:
        """Return a cost of a day at the prices entered, from its share of the house.

        For a cost ecojoko gives without its bands (an equipment): the cost of
        the energy of the house this day changes in the same proportion.
        """
        bands = self._day_costs.get(day.isoformat())
        if cost is None or not energy or not bands:
            return cost
        gap = self.cost_gap(day, day, {band_id: kwh for band_id, (kwh, _cost) in bands.items()})
        house = sum(eco_cost for _kwh, eco_cost in bands.values())
        if gap is None or house <= 0:
            return cost
        return round_value(cost * (house + gap) / house)

    async def _async_period_energies(self, period, day, key="energy") -> dict:
        """Return the kWh of each band by date over the week, month or year of a day.

        The dates are days, or the first day of each month for a year; kept
        an hour, as the answers of the services. With key "cost", the costs
        of each band instead, from the same measures.
        """
        # A past period no longer changes: it is kept a day
        today = get_current_date(TZ)
        ends = {"week": day + dt.timedelta(days=6 - day.weekday()),
                "month": day.replace(day=calendar.monthrange(day.year, day.month)[1]),
                "year": day.replace(month=12, day=31)}
        ttl = 86400 if ends.get(period, today) < today - dt.timedelta(days=1) else 3600
        measures = await self.async_cached(
            ("energies", period, day.isoformat()), ttl,
            lambda: self.async_get_measures("electricity", period, day))
        energies = {}
        for bar in measures.get("bars") or []:
            date = _date_of(bar.get("date"))
            if date is not None:
                energies[date] = {
                    band["id"]: band[key] for band in bar.get("bands") or []
                    if band.get(key) is not None}
        return energies

    def _savings_gaps(self, values, first, last, energies) -> tuple | None:
        """Return the gaps of the cost and of the reference cost of some days, or None.

        The cost at the prices entered (see cost_gap). ecojoko values its
        reference consumption at a single price of a kWh: it takes the gap
        of the average price of the energy consumed, and the gap of the
        subscription entered as the cost does.
        """
        gap = self.cost_gap(first, last, energies)
        if gap is None:
            return None
        subscription = self.cost_gap(first, last, {}) or 0.0
        consumption = finite_number(values.get("consumption"))
        reference = finite_number(values.get("reference_consumption"))
        reference_gap = subscription
        if consumption and reference is not None:
            reference_gap += (gap - subscription) * reference / consumption
        return gap, reference_gap

    def correct_savings(self, savings, period, energies) -> dict:
        """Return the savings of a period at the prices entered by the user.

        Each bar (a day of a week, a week of a month, a month of a year)
        takes the gaps of its cost and of its reference cost, and its savings
        follow; the totals of the period, the sums of these gaps.
        """
        if not self._contract_prices:
            return savings
        total, total_reference, corrected = 0.0, 0.0, False
        for bar in savings.get("bars") or []:
            first = _date_of(bar.get("date"))
            if first is None or bar.get("cost") is None:
                continue
            month_end = first.replace(day=calendar.monthrange(first.year, first.month)[1])
            last = {"week": first, "month": min(first + dt.timedelta(days=6), month_end)}.get(
                period, month_end)
            gaps = self._savings_gaps(bar, first, last, _range_energies(energies, first, last))
            if gaps is None:
                continue
            _apply_savings_gaps(bar, *gaps)
            total += gaps[0]
            total_reference += gaps[1]
            corrected = True
        if corrected and savings.get("cost") is not None:
            _apply_savings_gaps(savings, total, total_reference)
        savings["entered_prices"] = corrected
        return savings

    async def _async_day_energies(self, first, last, key="energy") -> dict:
        """Return the kWh (or the costs) of each band of the days first to last, by day."""
        energies = {}
        month = first.replace(day=1)
        while month <= last:
            energies.update(await self._async_period_energies("month", month, key))
            month = (month + dt.timedelta(days=32)).replace(day=1)
        return {day: bands for day, bands in energies.items() if first <= day <= last}

    def _reference_prices(self, day) -> dict:
        """Return the prices a reference is valued at: those of a day, by band.

        The prices entered by the user for that day, else ecojoko's.
        """
        exact, estimated = self._ecojoko_prices()
        prices = {**estimated, **exact}
        entered = entered_prices(self._contract_prices, day)
        if entered is not None:
            prices.update(entered["prices"])
        return prices

    @property
    def _last_year(self) -> bool:
        """Return whether the savings are against the same period of last year."""
        return self._reference in ("last_year", "last_year_paid")

    @property
    def _paid(self) -> bool:
        """Return whether last year is valued at the prices paid then."""
        return self._reference == "last_year_paid"

    def _last_year_values(self, cost, consumed, reference, day, paid=None) -> tuple | None:
        """Return the kWh and the cost of a reference of last year, or None.

        The energy of each band of last year at the prices of today: the
        savings tell a change of habits, not of prices. The cost keeps the
        part of the cost of the period that is not energy (its share of the
        subscription). None without energy last year.

        paid: the costs of each band of the period and of last year, to
        value last year at the prices paid then: a better offer is then a
        saving too. None without the costs of last year.
        """
        kwh = sum(reference.values())
        if cost is None or kwh <= 0:
            return None
        if paid is not None:
            consumed_costs, reference_costs = paid
            if not reference_costs:
                return None
            return kwh, cost + sum(reference_costs.values()) - sum(consumed_costs.values())
        price_of = self._equal_price(self._reference_prices(day))

        def value(energies):
            return sum(energy * price_of(band_id) for band_id, energy in energies.items())

        return kwh, cost + value(reference) - value(consumed)

    async def _async_share_until_now(self, day) -> tuple[dict, float]:
        """Return the share of the energy of each band of a day used before this time.

        From the power of that day, kept a day; for a band it does not tell,
        the share of the day gone by.
        """
        measures = await self.async_cached(
            ("day_until_now", day.isoformat()), 86400,
            lambda: self.async_get_measures("electricity", "day", day))
        now = dt.datetime.now(TZ)
        points = measures.get("points") or []
        earlier = []
        for point in points:
            try:
                if dt.datetime.fromisoformat(point["time"]).time() < now.time():
                    earlier.append(point)
            except (KeyError, TypeError, ValueError):
                continue
        whole, part = energies_of_points(points), energies_of_points(earlier)
        shares = {band: part.get(band, 0.0) / kwh for band, kwh in whole.items() if kwh > 0}
        gone_by = (now - now.replace(hour=0, minute=0, second=0, microsecond=0)).total_seconds()
        return shares, gone_by / 86400

    async def _async_last_year_days(self, first, last, keys, until) -> list[dict]:
        """Return the kWh, or the costs, of each band of the days first to last, by day.

        One dictionary for each key. The day `until`, matching today, counts
        only until the time of now: the period in progress is compared with
        the same part of last year.
        """
        values = [await self._async_day_energies(first, last, key) for key in keys]
        if first <= until <= last and any(until in days for days in values):
            shares, gone_by = await self._async_share_until_now(until)
            for days in values:
                if until in days:
                    days[until] = {
                        band: value * shares.get(band, gone_by)
                        for band, value in days[until].items()}
        return values

    def _equal_price(self, prices):
        """Return the price of a kWh of a band at today's prices, even an old band.

        A band of another contract than today's (Tempo last year, HC/HP
        now) takes today's price of its category (HP Bleu the HP price);
        without a known category, the average price of today's bands.
        """
        by_category = {}
        for band in self._configured_bands:
            price = prices.get(band.get("id"))
            if band.get("category") in ("hc", "hp") and price is not None:
                by_category.setdefault(band["category"], []).append(price)
        by_category = {category: sum(values) / len(values)
                       for category, values in by_category.items()}
        today = [prices[band.get("id")] for band in self._configured_bands
                 if band.get("id") in prices] or list(prices.values())
        average = sum(today) / len(today) if today else 0.0

        def price_of(band_id):
            if band_id in prices:
                return prices[band_id]
            category = band_category(band_id, self._bands.get(band_id))
            return by_category.get(category, average)

        return price_of

    async def _async_last_year_savings(self, savings, period, day, energies=None) -> dict:
        """Return the savings of a period against the same period of last year.

        A day is compared with the same day of the week 52 weeks before, a
        week with the same week, a month with the same month of last year;
        the bar in progress with the same part of last year, until the same
        day and time. Day by day, only the days measured both years are
        compared (see _paired_reference). A bar without energy last year
        keeps ecojoko's reference; a bar without any measure this year has
        no savings.
        """
        bars = [bar for bar in savings.get("bars") or [] if bar.get("cost") is not None]
        if not bars:
            return savings
        today = get_current_date(TZ)
        keys = ("energy", "cost") if self._paid else ("energy",)
        if period == "year":
            # The days of the months of the year, not the months
            first_day = dt.date(day.year, 1, 1)
            last_day = min(dt.date(day.year, 12, 31), today)
            now = [await self._async_day_energies(first_day, last_day, key) for key in keys]
        else:
            if energies is None:
                energies = await self._async_period_energies(period, day)
            now = [energies]
            if self._paid:
                now.append(await self._async_period_energies(period, day, "cost"))
        spans = []
        for bar in bars:
            first = _date_of(bar.get("date"))
            if first is None:
                continue
            month_end = first.replace(day=calendar.monthrange(first.year, first.month)[1])
            last = {"week": first, "month": min(first + dt.timedelta(days=6), month_end)}.get(
                period, month_end)
            # The bar in progress, until today
            spans.append((bar, first, min(last, max(today, first))))
        if not spans:
            return savings
        if period == "year":
            shift = _same_day_last_year
            before = await self._async_last_year_days(
                _year_before(spans[0][1]), _year_before(spans[-1][2]), keys, _year_before(today))
        else:
            year = dt.timedelta(weeks=52)

            def shift(date):
                return date - year

            before = await self._async_last_year_days(
                min(first for _bar, first, _last in spans) - year,
                max(last for _bar, _first, last in spans) - year, keys, today - year)
        replaced = left_out = 0
        reference_gap = reference_kwh_gap = 0.0
        for bar, first, last in spans:
            pairs = [(date, shift(date)) for date in _days(first, last)]
            if not any(_measured(now[0].get(date)) for date, _before in pairs):
                # No measure this year (the assistant away): no savings
                left_out += len(pairs)
                consumption = finite_number(bar.get("consumption")) or 0.0
                reference_kwh_gap += consumption - (
                    finite_number(bar.get("reference_consumption")) or 0.0)
                reference_gap += bar["cost"] - (finite_number(bar.get("reference_cost")) or 0.0)
                _apply_reference(bar, consumption, bar["cost"])
                replaced += 1
                continue
            reference, reference_costs, missing = _paired_reference(
                pairs, now[0], before[0], *((now[1], before[1]) if self._paid else ()))
            paid = (_range_energies(now[1], first, last), reference_costs) \
                if self._paid else None
            if not any(_measured(before[0].get(previous)) for _date, previous in pairs):
                # Nothing measured last year: ecojoko's reference stays
                continue
            values = self._last_year_values(
                bar["cost"], _range_energies(now[0], first, last), reference, first, paid)
            if values is None:
                continue
            left_out += missing
            kwh, cost = values
            reference_kwh_gap += kwh - (finite_number(bar.get("reference_consumption")) or 0.0)
            reference_gap += cost - (finite_number(bar.get("reference_cost")) or 0.0)
            _apply_reference(bar, kwh, cost)
            replaced += 1
        if replaced and savings.get("cost") is not None:
            _apply_reference(
                savings,
                (finite_number(savings.get("reference_consumption")) or 0.0) + reference_kwh_gap,
                (finite_number(savings.get("reference_cost")) or 0.0) + reference_gap)
        savings["reference_source"] = (
            "last_year" if replaced == len(spans) else "ecojoko" if not replaced else "mixed")
        # Days left out of the comparison: not measured one of the two years
        savings["unmeasured_days"] = left_out
        return savings

    async def _async_last_year_summary(self, summary, today) -> None:
        """Change the savings over 12 months to a reference of the 12 months before.

        Only with the energy of each of these 12 months a year earlier; the
        month in progress against the same days of last year, until the
        same time.
        """
        months = []
        month = today.replace(day=1)
        for _index in range(12):
            months.append(month)
            month = (month - dt.timedelta(days=1)).replace(day=1)
        keys = ("energy", "cost") if self._paid else ("energy",)
        first = months[-1]
        now = [await self._async_day_energies(first, today, key) for key in keys]
        before = await self._async_last_year_days(
            _year_before(first), _year_before(today), keys, _year_before(today))
        # More than a year of history: the first month of last year measured
        if not any(_measured(before[0].get(date))
                   for date in _days(_year_before(first), _year_before(months[-2]) - dt.timedelta(
                       days=1))):
            summary["reference_source"] = "ecojoko"
            return
        pairs = [(date, _same_day_last_year(date)) for date in _days(first, today)]
        reference, reference_costs, missing = _paired_reference(
            pairs, now[0], before[0], *((now[1], before[1]) if self._paid else ()))
        consumed = _range_energies(now[0], first, today)
        costs = (_range_energies(now[1], first, today), reference_costs) if self._paid else None
        summary["unmeasured_days_12_months"] = missing
        values = self._last_year_values(
            finite_number(summary.get("consumption_cost_12_months")), consumed, reference, today,
            costs)
        if values is None:
            summary["reference_source"] = "ecojoko"
            return
        kwh, cost = values
        summary["reference_consumption_12_months"] = round_value(kwh)
        summary["reference_cost_12_months"] = round_value(cost)
        summary["savings_12_months"] = round_value(cost - summary["consumption_cost_12_months"])
        consumption = finite_number(summary.get("consumption_12_months"))
        if consumption is not None:
            summary["savings_kwh_12_months"] = round_value(kwh - consumption)
        summary["reference_source"] = "last_year"

    async def _async_last_year_activity(self, activity, today) -> None:
        """Change the gap over 7 days to a reference of the same days 52 weeks before.

        Today against the same day of last year until the same time.
        """
        year = dt.timedelta(weeks=52)
        first, last = today - dt.timedelta(days=6) - year, today - year
        (before,) = await self._async_last_year_days(first, last, ("energy",), last)
        consumption = finite_number(activity.get("consumption_7_days"))
        if len(before) < 7 or consumption is None:
            return
        # Only the days measured both years
        now = await self._async_day_energies(today - dt.timedelta(days=6), today)
        bands, _costs, _missing = _paired_reference(
            [(date, date - year) for date in _days(today - dt.timedelta(days=6), today)],
            now, before)
        reference = sum(bands.values())
        if reference <= 0:
            return
        activity["reference_consumption_7_days"] = round_value(reference)
        activity["savings_7_days"] = round((consumption - reference) / reference * 100)

    async def _async_correct_summary(self, summary, today) -> None:
        """Change the savings over 12 months to the prices entered by the user.

        Month by month, from the energy of the months of this year and of the
        last one; the months the prices do not cover keep ecojoko's costs.
        """
        energies = await self._async_period_energies("year", today)
        if today.month < 12:
            energies.update(await self._async_period_energies(
                "year", dt.date(today.year - 1, 12, 1)))
        months, month = [], today.replace(day=1)
        for _index in range(12):
            months.append(month)
            month = (month - dt.timedelta(days=1)).replace(day=1)
        await self._async_load_month_prices(months)
        gap = subscription = 0.0
        corrected = False
        month = today.replace(day=1)
        for _index in range(12):
            last = min(today, month.replace(
                day=calendar.monthrange(month.year, month.month)[1]))
            month_gap = self.cost_gap(month, last, energies.get(month, {}))
            if month_gap is not None:
                gap += month_gap
                subscription += self.cost_gap(month, last, {}) or 0.0
                corrected = True
            month = (month - dt.timedelta(days=1)).replace(day=1)
        if not corrected:
            return
        values = {
            "consumption": summary.get("consumption_12_months"),
            "reference_consumption": summary.get("reference_consumption_12_months")}
        consumption = finite_number(values["consumption"])
        reference = finite_number(values["reference_consumption"])
        reference_gap = subscription
        if consumption and reference is not None:
            reference_gap += (gap - subscription) * reference / consumption
        cost = finite_number(summary.get("consumption_cost_12_months"))
        reference_cost = finite_number(summary.get("reference_cost_12_months"))
        if cost is None or reference_cost is None:
            return
        summary["consumption_cost_12_months"] = round_value(cost + gap)
        summary["reference_cost_12_months"] = round_value(reference_cost + reference_gap)
        summary["savings_12_months"] = round_value(
            summary["reference_cost_12_months"] - summary["consumption_cost_12_months"])

    async def _async_correct_analysis(self, analysis, period) -> dict:
        """Return an analysis at the prices entered, its categories in proportion.

        ecojoko gives the categories without their tariff bands: each one
        changes as the cost of the energy of the whole period.
        """
        start = _date_of(analysis.get("start"))
        cost = finite_number(analysis.get("cost"))
        if not self._contract_prices or not analysis.get("available") or start is None or not cost:
            return analysis
        last = start + dt.timedelta(days=6) if period == "week" else start.replace(
            day=calendar.monthrange(start.year, start.month)[1])
        try:
            energies = await self._async_period_energies(period, start)
        except LittleMonkeyApiClientError as exception:
            LOGGER.debug("Energy of the analysis not read: %r", exception)
            return analysis
        await self._async_load_month_prices([start, last])
        gap = self.cost_gap(start, last, _range_energies(energies, start, last))
        if gap is None:
            return analysis
        ratio = (cost + gap) / cost
        analysis["cost"] = round_value(cost + gap)
        for category in analysis.get("categories") or []:
            for item in [category, *(category.get("children") or [])]:
                if item.get("cost") is not None:
                    item["cost"] = round_value(item["cost"] * ratio)
        analysis["entered_prices"] = True
        return analysis

    @property
    def bands(self) -> dict:
        """Return the tariff bands {id: label} met since the start."""
        return dict(self._bands)

    @property
    def stat_date(self) -> str | None:
        """Return the day the energy values belong to, as an ISO date."""
        return None if self._stat_date is None else self._stat_date.isoformat()

    @property
    def gateway_firmware_version(self) -> str | None:
        """Return the firmware version."""
        return self._gateway_firmware_version

    @property
    def realtime_conso(self) -> float | None:
        """Return the realtime consumption, None while the assistant is silent."""
        return None if self.assistant_silent else self._realtime_conso

    @property
    def realtime_va(self) -> float | None:
        """Return the apparent power, when ecojoko gives it."""
        return None if self.assistant_silent else self._realtime_va

    @property
    def assistant_silent(self) -> bool:
        """Tell whether the ecojoko assistant has stopped sending its measures.

        ecojoko then repeats the last power for a while, then answers the
        real-time consumption with HTTP 400 (10/12/2026, until the assistant
        was unplugged and plugged in again). A power of 0 can stay the same
        for long (all from the panels), it is not taken for a frozen one.
        """
        if self._realtime_missing_since is not None:
            return True
        if self._last_reading_change is None or self._realtime_conso in (None, 0):
            return False
        return time.monotonic() - self._last_reading_change >= CONF_ASSISTANT_FROZEN

    @property
    def kwh(self) -> float | None:
        """Return the grid consumption."""
        return self._kwh

    @property
    def kwh_hc_ns(self) -> float | None:
        """Return the HC consumption."""
        return self._kwh_hc_ns

    @property
    def kwh_hp_ns(self) -> float | None:
        """Return the HP consumption."""
        return self._kwh_hp_ns

    @property
    def unknown_bands(self) -> dict | None:
        """Return the bands of the day not configured, None if not known."""
        return None if self._unknown_bands is None else dict(self._unknown_bands)

    @property
    def band_values(self) -> dict:
        """Return the energy of the day by sensor key of the configured bands."""
        return dict(self._band_values)

    @property
    def kwh_prod(self) -> float | None:
        """Return the production surplus."""
        return self._kwh_prod

    @property
    def indoor_temp(self) -> float | None:
        """Return the indoor temperature."""
        return self._indoor_temp

    @property
    def outdoor_temp(self) -> float | None:
        """Return the outdoor temperature."""
        return self._outdoor_temp

    @property
    def indoor_hum(self) -> float | None:
        """Return the indoor humidity."""
        return self._indoor_hum

    @property
    def outdoor_hum(self) -> float | None:
        """Return the outdoor humidity."""
        return self._outdoor_hum

    def diagnostics(self) -> dict:
        """Return the state of the client for the diagnostics.

        It holds no credential, cookie or device identifier.
        """
        now = time.monotonic()
        return {
            "logged_in": self._cookies is not None,
            "login_count": self._login_count,
            "seconds_since_login": (
                None if self._last_login is None
                else round(now - self._last_login, 1)
            ),
            "gateways_count": self._gateways_count,
            # Changes of gateway since the start: an assistant replaced
            "gateway_changes": self._gateway_changes,
            "seconds_since_realtime_change": (
                None if self._last_reading_change is None
                else round(now - self._last_reading_change, 1)
            ),
            "assistant_silent": self.assistant_silent,
            # Always missing, as zero, without a Linky meter read by ecojoko
            "apparent_power_missing": {
                "readings": dict(self._va_missing),
                "last": None if self._va_last_missing is None else {
                    "seconds_ago": round(now - self._va_last_missing["time"], 1),
                    **{key: value for key, value in self._va_last_missing.items()
                       if key != "time"},
                },
            },
            "seconds_without_realtime": (
                None if self._realtime_missing_since is None
                else round(now - self._realtime_missing_since, 1)
            ),
            "gateway_found": self._gateway_id is not None,
            "power_meter_found": self._power_meter_id is not None,
            "temp_hum_found": self._temp_hum_id is not None,
            # Their type, status and controls; no identifier nor network name
            "equipments": [
                {key: equipment.get(key) for key in (
                    "type", "model", "firmware", "connected", "controls", "measures", "switches")}
                for equipment in self._equipments
            ],
            "gateway_firmware_version": self._gateway_firmware_version,
            "seconds_since_stat_refresh": {
                name: None if last is None else round(now - last, 1)
                for name, last in self._last_stat_refresh.items()
            },
            "failing_apis": sorted(self._warned | self._failed_once),
            # Without its price
            "contract": None if self._contract is None else {
                key: value for key, value in self._contract.items()
                if key != "subscription_price"},
            "tariff_bands": {
                str(band_id): label
                for band_id, label in sorted(self._bands.items())
            },
            "last_responses": {
                name: {
                    "seconds_ago": round(now - last["time"], 1),
                    "status": last["status"],
                    "headers": last["headers"],
                }
                for name, last in self._last_responses.items()
            },
            "requests": self._requests_diagnostics(now),
            # Answers of the services served from the cache, or read
            "service_cache": {
                "entries": len(self._service_cache),
                "hits": self._service_hits,
                "misses": self._service_misses,
            },
        }

    async def async_get_cookiesdata(self) -> None:
        """Perform login and return cookies."""
        login_data = {
            "l": f"{self._username}",
            "p": f"{self._password}"
        }
        try:
            payload_json = json.dumps(login_data)
            # A new session: the cookies of the previous one are not sent
            self._session.cookie_jar.clear()
            return await self._cookiesapi_wrapper(data=payload_json)
        except LittleMonkeyApiClientError:
            raise
        except Exception as exception:  # pylint: disable=broad-except
            raise LittleMonkeyApiClientError(
                f"Unexpected error during ecojoko login: {exception!r}"
            ) from exception

    async def async_get_gatewaydata(self) -> None:
        """Get Ecojoko gateway data."""
        try:
            if self._cookies is None:
                LOGGER.debug("Pas de cookies")
            await self._gatewayapi_wrapper()
        except LittleMonkeyApiClientError:
            raise
        except Exception as exception:  # pylint: disable=broad-except
            raise LittleMonkeyApiClientError(
                f"Unexpected error reading the ecojoko gateway: {exception!r}"
            ) from exception
        if self._gateway_id is None or self._power_meter_id is None:
            raise LittleMonkeyApiClientError(
                "No ecojoko gateway or power meter found for this account"
            )

    async def async_get_tariff_setup(self, weeks=4):
        """Return the active contract and its tariff bands, for the setup.

        The bands {id: label} are the ones of the offer type, completed by
        the ones met in the statistics of the last weeks since the start of
        the contract. The contract is None and the bands are empty when
        ecojoko does not give them: the setup goes on without them.
        tariff_weeks_missed counts the weeks that could not be read: a band
        met only in them is missing from the answer.
        Must be called after a successful login.
        """
        self.tariff_weeks_missed = 0
        if self._gateway_id is None:
            await self.async_get_gatewaydata()
        gateway_url = f"{ECOJOKO_GATEWAY_URL}/{self._gateway_id}"
        try:
            payload, _cookies = await self._async_request(
                "suppliers", f"{gateway_url}/suppliers", cookies=self._cookies)
            contract = None if payload is None else active_contract(payload)
        except LittleMonkeyApiClientAuthenticationError:
            raise
        except (LittleMonkeyApiClientError, *PARSE_ERRORS) as exception:
            LOGGER.warning("The ecojoko contract was not read: %r", exception)
            return None, {}
        start = None
        if contract is not None and contract.get("start_date"):
            start = dt.date.fromisoformat(contract["start_date"])
        today = get_current_date(TZ)
        observed = {}
        for week in range(weeks):
            day = today - dt.timedelta(weeks=week)
            sunday = day + dt.timedelta(days=6 - day.weekday())
            if start is not None and sunday < start:
                break
            url = (f"{gateway_url}/device/{self._power_meter_id}"
                   f"/powerstat/w/{day.isoformat()}")
            try:
                payload, _cookies = await self._async_request(
                    "powerstat (w)", url, cookies=self._cookies)
                for item in payload['stat']['data']:
                    item_day = local_date(item.get('time'))
                    if start is not None and (item_day is None or item_day < start):
                        continue
                    observed.update(bands_of({}, item))
            except LittleMonkeyApiClientAuthenticationError:
                raise
            except (LittleMonkeyApiClientError, *PARSE_ERRORS) as exception:
                self.tariff_weeks_missed += 1
                LOGGER.debug("Statistics of %s not read: %r", day, exception)
        offer_type = None if contract is None else contract.get("offer_type")
        return contract, bands_of_offer(offer_type, observed)

    async def fetch_data(self, api):
        """Retrieve data from a given URL using aiohttp.

        Return None when the API is not called or does not answer with JSON.
        """
        if api['call'] is not True:
            return None
        payload, _cookies = await self._async_request(
            api['name'], api['url'], cookies=self._cookies)
        return payload

    async def async_get_activity(self) -> dict:
        """Return the activity of the account: savings, last 7 days...

        Called apart from the polls, with its own timeout. It does not log
        in: before the first login, or when the session has expired, it
        fails and the next poll logs in again.
        """
        if self._cookies is None:
            raise LittleMonkeyApiClientCommunicationError(
                "API activity not called: not logged in")
        payload, _cookies = await self._async_request(
            "activity", ECOJOKO_ACTIVITY_URL, cookies=self._cookies,
            timeout=CONF_API_ACTIVITY_TIMEOUT)
        try:
            activity = parse_activity(payload)
        except PARSE_ERRORS as exception:
            raise LittleMonkeyApiClientError(
                f"Unexpected data from API activity: {exception!r}"
            ) from exception
        # The cost of the last 7 days, today included, at the prices entered
        today = get_current_date(TZ)
        if self._contract_prices and activity.get("cost_7_days") is not None:
            await self._async_load_month_prices([today - dt.timedelta(days=6), today])
            gaps = [
                self.cost_gap(day, day, {
                    band_id: kwh for band_id, (kwh, _cost)
                    in self._day_costs.get(day.isoformat(), {}).items()})
                for day in (today - dt.timedelta(days=offset) for offset in range(7))]
            if any(gap is not None for gap in gaps):
                activity["cost_7_days"] = round_value(
                    activity["cost_7_days"] + sum(gap or 0.0 for gap in gaps))
        if self._last_year:
            try:
                await self._async_last_year_activity(activity, today)
            except LittleMonkeyApiClientError as exception:
                LOGGER.debug("Energy of the same days of last year not read: %r", exception)
        return activity

    def _check_slow_api(self, name) -> None:
        """Fail when an API read apart from the polls cannot be called yet.

        Such an API does not log in: before the first login, or when the
        session has expired, it fails and the next poll logs in again.
        """
        if self._cookies is None or self._gateway_id is None or self._power_meter_id is None:
            raise LittleMonkeyApiClientCommunicationError(
                f"API {name} not called: not logged in")

    async def async_get_savings_period(self, period, day) -> dict:
        """Return the savings of the week, month or year holding a day."""
        self._check_slow_api("savingstat")
        url = (f"{ECOJOKO_GATEWAY_URL}/{self._gateway_id}"
               f"/device/{self._power_meter_id}"
               f"/savingstat/{SAVINGS_PERIODS[period]}/{day.isoformat()}")
        name = f"savingstat ({SAVINGS_PERIODS[period]})"
        payload, _cookies = await self._async_request(
            name, url, cookies=self._cookies, timeout=CONF_API_ACTIVITY_TIMEOUT)
        if payload is None and self._last_responses.get(name, {}).get("status") == 204:
            # No content: a period without data yet, the month on its first
            # days. Another answer that is not JSON stays an error
            return empty_savings(period, day)
        try:
            savings = parse_savingstat(payload, get_current_date(TZ))
        except PARSE_ERRORS as exception:
            raise LittleMonkeyApiClientError(
                f"Unexpected data from API savingstat: {exception!r}"
            ) from exception
        if not self._contract_prices and not self._last_year:
            return savings
        # The energy of the period ecojoko answered with: on a Monday
        # morning, until it has the day, the week before
        day = _answered_day(period, savings, day)
        try:
            energies = await self._async_period_energies(period, day)
            await self._async_load_month_prices(
                [_date_of(bar.get("date")) for bar in savings.get("bars") or []])
            savings = self.correct_savings(savings, period, energies)
            if self._last_year:
                savings = await self._async_last_year_savings(savings, period, day, energies)
        except LittleMonkeyApiClientError as exception:
            LOGGER.debug("Energy of the savings not read: %r", exception)
        return savings

    async def _async_get_slow(self, name, path, parse, error_payload=False, device=None):
        """Read an API of a device apart from the polls, and parse it.

        The power meter by default.
        """
        self._check_slow_api(name)
        url = (f"{ECOJOKO_GATEWAY_URL}/{self._gateway_id}"
               f"/device/{device or self._power_meter_id}/{path}")
        payload, _cookies = await self._async_request(
            name, url, cookies=self._cookies, timeout=CONF_API_ACTIVITY_TIMEOUT,
            error_payload=error_payload)
        try:
            return parse(payload)
        except PARSE_ERRORS as exception:
            raise LittleMonkeyApiClientError(
                f"Unexpected data from API {name}: {exception!r}"
            ) from exception

    async def async_get_analysis(self, period, day=None) -> dict:
        """Return the analysis of the consumption of a week or a month.

        Without a day, the last period analysed by ecojoko.
        """
        path = f"ia/conso/{SAVINGS_PERIODS[period]}"
        if day is not None:
            path += f"/{day.isoformat()}"
        analysis = await self._async_get_slow(
            "analysis", path, parse_analysis, error_payload=True)
        return await self._async_correct_analysis(analysis, period)

    async def async_get_category_history(self, category, day) -> dict:
        """Return the consumption of a category, week by week over a year."""
        return await self._async_get_slow(
            "category history", f"usage/{int(category)}/history/y/{day.isoformat()}",
            parse_category_history)

    async def async_get_measures(self, measure, period, day) -> dict:
        """Return the measures of a period holding a day, as the page « Mesures ».

        The electricity of a day is its power every few minutes, of a longer
        period the energy of its days or months by tariff band. The
        temperature and humidity are inside and outside, as curves.
        """
        scale = MEASURE_PERIODS[period]
        if measure == "electricity" and period == "week":
            day = _unpolled_day_of_week(day)
        if measure != "electricity" and period == "month":
            scale = CLIMATE_MONTH
        path = f"{MEASURES[measure]}/{scale}/{day.isoformat()}"
        if measure != "electricity":
            if self._temp_hum_id is None:
                raise LittleMonkeyApiClientError("No temperature and humidity sensor")
            return await self._async_get_slow(
                f"{MEASURES[measure]} ({scale})", path, parse_climate, device=self._temp_hum_id)
        parse = parse_power_day if period == "day" else parse_energy_bars
        measures = await self._async_get_slow(f"powerstat ({scale})", path, parse)
        await self._async_load_month_prices(
            [day] if period == "day"
            else [_date_of(bar.get("date")) for bar in measures.get("bars") or []])
        return self.color_measures(self.correct_measures(measures, period, day))

    async def async_get_activations(self, page=0) -> dict:
        """Return the activations of the appliances over 48 hours.

        Page 0 for the last 48 hours, 1 for the 48 hours before, and so on.
        """
        return await self._async_get_slow(
            "activations", f"ia/appliances/0/{int(page)}", parse_activations)

    def _equipment_url(self, equipment_id) -> str:
        """Return the URL of an equipment of the gateway, known or not."""
        if str(equipment_id) not in {equipment["id"] for equipment in self._equipments}:
            raise LittleMonkeyApiClientError(f"Unknown equipment {equipment_id}")
        return f"{ECOJOKO_GATEWAY_URL}/{self._gateway_id}/device/{int(equipment_id)}"

    async def async_get_equipment(self, equipment_id) -> dict:
        """Return an equipment read now: its state is more recent than the list."""
        self._check_slow_api("equipment")
        payload, _cookies = await self._async_request(
            "equipment", self._equipment_url(equipment_id), cookies=self._cookies,
            timeout=CONF_API_ACTIVITY_TIMEOUT)
        try:
            return parse_equipment(payload)
        except PARSE_ERRORS as exception:
            raise LittleMonkeyApiClientError(
                f"Unexpected data from API equipment: {exception!r}"
            ) from exception

    async def async_send_equipment_command(self, equipment_id, mode, seconds=None) -> None:
        """Pilot an equipment: forced, absence, automatic, on or off.

        Only the controls ecojoko offers for the equipment are sent. ecojoko
        answers an error id, 0 when the command is accepted. When it does
        not answer, the command may have been applied all the same.
        """
        self._check_slow_api("command")
        equipment = next(
            (item for item in self._equipments if item["id"] == str(equipment_id)), None)
        if equipment is None:
            raise LittleMonkeyApiClientError(f"Unknown equipment {equipment_id}")
        if mode not in equipment["controls"]:
            raise LittleMonkeyApiClientError(
                f"Mode {mode} not offered by ecojoko for this equipment")
        command = equipment_command(mode, seconds)
        payload, _cookies = await self._async_request(
            "command", f"{self._equipment_url(equipment_id)}/{command}",
            cookies=self._cookies, timeout=CONF_API_ACTIVITY_TIMEOUT)
        error = payload.get("error_id") if isinstance(payload, dict) else None
        if error not in (0, None):
            raise LittleMonkeyApiClientError(
                f"ecojoko refused the command: {payload.get('error_desc') or error}")

    async def async_get_equipment_day(self, equipment, day, parts=("power", "switches")) -> dict:
        """Return the measures of an equipment over a day.

        Its energy, cost and power curve when it measures its power (part
        "power"), and its changes of state when it has some (part
        "switches"). Only the parts asked for are read and returned.
        """
        self._check_slow_api("equipment day")
        url = self._equipment_url(equipment["id"])

        async def read(name, path, parse):
            payload, _cookies = await self._async_request(
                name, f"{url}/{path}/{day.isoformat()}", cookies=self._cookies,
                timeout=CONF_API_ACTIVITY_TIMEOUT)
            try:
                return parse(payload)
            except PARSE_ERRORS as exception:
                raise LittleMonkeyApiClientError(
                    f"Unexpected data from API {name}: {exception!r}"
                ) from exception

        reads = {}
        if equipment.get("measures") and "power" in parts:
            reads["power"] = read("plugstat", "plugstat/d4", parse_equipment_power)
        if equipment.get("switches") and "switches" in parts:
            reads["switches"] = read("switchstat", "switchstat/d", parse_equipment_switches)
        results = dict(zip(reads, await asyncio.gather(*reads.values())))
        if "power" in parts:
            await self._async_load_month_prices([day])
        measures = {"date": day.isoformat()}
        if "power" in parts:
            power = results.get("power") or {}
            measures.update(
                energy=power.get("energy"),
                # At the prices entered by the user, when they apply
                cost=self.correct_day_cost(day, power.get("cost"), power.get("energy")),
                power=power.get("power", []))
        if "switches" in parts:
            measures["switches"] = results.get("switches", [])
        return measures

    async def async_get_savings(self) -> dict:
        """Return the savings over 12 months, this week, month and year.

        Called apart from the polls, like the activity.
        """
        self._check_slow_api("savings")
        payload, _cookies = await self._async_request(
            "savings", f"{ECOJOKO_GATEWAY_URL}/{self._gateway_id}/savings/m/12",
            cookies=self._cookies, timeout=CONF_API_ACTIVITY_TIMEOUT)
        try:
            data = parse_savings_summary(payload)
        except PARSE_ERRORS as exception:
            raise LittleMonkeyApiClientError(
                f"Unexpected data from API savings: {exception!r}"
            ) from exception
        today = get_current_date(TZ)
        periods = await asyncio.gather(*(
            self.async_get_savings_period(period, today)
            for period in SAVINGS_PERIODS), return_exceptions=True)
        errors = [result for result in periods if isinstance(result, BaseException)]
        if len(errors) == len(periods):
            raise errors[0]
        for period, result in zip(SAVINGS_PERIODS, periods):
            # A period not read leaves the others: its sensor is unknown
            if isinstance(result, BaseException):
                if not isinstance(result, LittleMonkeyApiClientError):
                    raise result
                LOGGER.debug("Savings of the %s not read: %r", period, result)
                result = None
            data[period] = result
        try:
            if self._contract_prices:
                await self._async_correct_summary(data, today)
            if self._last_year:
                await self._async_last_year_summary(data, today)
        except LittleMonkeyApiClientError as exception:
            LOGGER.debug("Energy of the last 12 months not read: %r", exception)
        return data

    async def async_cached(self, key, ttl, read):
        """Return the answer of a service, read at most once every `ttl` seconds.

        The answer is shared by the cards, the browsers and the automations
        that ask for the same data: the same requests at the same time wait
        for a single reading. A failure is not kept. Each caller gets its
        own copy of the answer.
        """
        cached = self._service_cache.get(key)
        if cached is not None and time.monotonic() - cached[0] < ttl:
            self._service_cache.move_to_end(key)
            self._service_hits += 1
            return copy.deepcopy(cached[1])
        task = self._service_reads.get(key)
        if task is None:
            self._service_misses += 1
            task = asyncio.ensure_future(self._async_fill_cache(key, read))
            self._service_reads[key] = task

            def done(task):
                self._service_reads.pop(key, None)
                # Retrieved even when every caller gave up, not to be logged
                if not task.cancelled():
                    task.exception()

            task.add_done_callback(done)
        else:
            self._service_hits += 1
        # A caller that gives up does not stop the reading for the others
        return copy.deepcopy(await asyncio.shield(task))

    async def _async_fill_cache(self, key, read):
        """Read the answer of a service and keep it, the least recent out first."""
        answer = await read()
        self._service_cache[key] = (time.monotonic(), answer)
        self._service_cache.move_to_end(key)
        while len(self._service_cache) > SERVICE_CACHE_SIZE:
            self._service_cache.popitem(last=False)
        return answer

    def _count_request(self, name) -> None:
        """Count a request of an API, by what sends it: a poll or a service."""
        now = time.monotonic()
        if self._requests_start is None:
            self._requests_start = now
        stats = self._request_stats.setdefault(name, {
            "poll": 0, "service": 0, "times": deque(maxlen=REQUEST_TIMES_KEPT)})
        stats[REQUEST_SOURCE.get()] += 1
        stats["times"].append(now)

    def _requests_diagnostics(self, now) -> dict:
        """Return the requests of each API since the start, for the diagnostics.

        By API: the requests of the polls and of the services, per hour on
        average, and the seconds between the last requests.
        """
        def intervals(times):
            times = list(times)
            return [round(after - before) for before, after in zip(times, times[1:])]

        hours = (now - self._requests_start) / 3600 if self._requests_start else 0
        apis = {}
        for name, stats in sorted(self._request_stats.items()):
            total = stats["poll"] + stats["service"]
            apis[name] = {
                "poll": stats["poll"],
                "service": stats["service"],
                "per_hour": round(total / hours, 1) if hours >= 1 / 60 else None,
                # Right from the second request, unlike the average per hour
                "seconds_between_requests": intervals(stats["times"]),
            }
        return {
            "seconds_counted": None if self._requests_start is None
            else round(now - self._requests_start),
            "apis": apis,
        }

    async def _async_request(self, name, url, method="GET", timeout=None,
                             error_payload=False, **kwargs):
        """Send a request to ecojoko.

        Return the JSON payload (None when the answer is not JSON) and the
        cookies of the response. The timeout (CONF_API_TIMEOUT by default)
        covers the whole exchange, body included, and the connection is
        always released. With error_payload, an answer HTTP 400 in JSON is
        returned: ecojoko explains in it why it has no data.
        """
        self._count_request(name)
        try:
            async with asyncio.timeout(timeout or CONF_API_TIMEOUT):
                async with self._session.request(
                    method,
                    url,
                    headers=self._headers,
                    **kwargs,
                ) as response:
                    self._last_responses[name] = {
                        "time": time.monotonic(),
                        "status": response.status,
                        "headers": {
                            key: value
                            for key, value in response.headers.items()
                            if key.lower() not in HIDDEN_HEADERS
                        },
                    }
                    if response.status in (401, 403):
                        # 71 bug fix
                        self._cookies = None
                        raise LittleMonkeyApiClientAuthenticationError(
                            f"API {name} rejected the request "
                            f"(HTTP {response.status})",
                        )
                    content_type = response.headers.get("Content-Type", "")
                    if (
                        error_payload
                        and response.status == 400
                        and "application/json" in content_type
                    ):
                        return await response.json(), response.cookies
                    if response.status >= 400:
                        raise LittleMonkeyApiClientCommunicationError(
                            f"API {name} returned HTTP {response.status}",
                            response.status,
                        )
                    payload = None
                    if "application/json" in content_type:
                        payload = await response.json()
                    return payload, response.cookies
        except asyncio.TimeoutError as exception:
            raise LittleMonkeyApiClientCommunicationError(
                f"API {name} timeout error",
            ) from exception
        except (aiohttp.ClientError, socket.gaierror, ValueError) as exception:
            raise LittleMonkeyApiClientCommunicationError(
                f"API {name} client error: {exception!r}",
            ) from exception

    def _warn_once(self, name, error) -> None:
        """Log an API failure as a warning once, then as debug until it recovers.

        A communication failure (timeout, network) is a warning only when it
        happens twice in a row: a single one is usual and the API is called
        again after the usual delay.
        """
        if name in self._warned:
            LOGGER.debug("API %s still failing: %r", name, error)
            return
        if (
            isinstance(error, LittleMonkeyApiClientCommunicationError)
            and name not in self._failed_once
        ):
            self._failed_once.add(name)
            LOGGER.debug("API %s failed once: %r", name, error)
            return
        self._warned.add(name)
        LOGGER.warning(
            "API %s failed, its sensors keep their last value "
            "(logged once until it recovers): %r", name, error)

    def _clear_warning(self, name) -> None:
        """Log that an API works again."""
        self._failed_once.discard(name)
        if name in self._warned:
            self._warned.discard(name)
            LOGGER.info("API %s is back to normal", name)

    async def async_get_data(self) -> None:
        """Get data from ecojoko APIs.

        Raise LittleMonkeyApiClientAuthenticationError when the credentials
        are rejected, and another LittleMonkeyApiClientError when the
        real-time consumption cannot be retrieved.
        """
        # A 401/403 at login means the credentials are wrong
        if self._cookies is None:
            await self.async_get_cookiesdata()
        try:
            await self._async_refresh()
        except LittleMonkeyApiClientAuthenticationError:
            # The session has expired: log in again and retry once
            LOGGER.debug("ecojoko session rejected, logging in again")
            self._cookies = None
            await self.async_get_cookiesdata()
            try:
                await self._async_refresh()
            except LittleMonkeyApiClientAuthenticationError as exception:
                raise LittleMonkeyApiClientError(
                    "ecojoko still rejects the session after a new login"
                ) from exception

    async def _async_keep_live(self) -> None:
        """Read the list of the gateways again, to keep the data live.

        ecojoko feeds its APIs, and its own web application, with live data
        during ten minutes after this list is read. Afterwards the real-time
        values freeze for minutes and the energy totals are hours late,
        without any error. Reading the list during these ten minutes starts
        them again. A failure is not an error of the poll: the reading is
        tried again shortly.
        """
        now = time.monotonic()
        self._gateways_due = now + CONF_API_KEEP_LIVE_RETRY
        read_before = self._gateways_count
        try:
            await self._gatewayapi_wrapper()
        except LittleMonkeyApiClientAuthenticationError:
            raise
        except (LittleMonkeyApiClientError, *PARSE_ERRORS) as exception:
            LOGGER.debug("The list of the gateways was not read: %r", exception)
            return
        if self._gateways_count == read_before:
            LOGGER.debug("The list of the gateways was not read: no JSON answer")
            return
        self._gateways_due = now + CONF_API_KEEP_LIVE

    def _stats_to_call(self, now) -> list:
        """Return the statistics APIs to call during this poll.

        Each statistic is refreshed after its delay of CONF_API_STAT_REFRESH,
        at the first poll that comes close to it (CONF_API_STAT_MARGIN).
        With a short poll interval only one of them is called per poll, to
        spread the load on the ecojoko servers; with a longer one, several
        are called together so that none waits more than the usual delay.
        """
        enabled = ["powerstat"]
        if self._use_temphum is True and self._temp_hum_id is not None:
            enabled += ["tempstat", "humstat"]
        poll_interval = max(float(self._poll_interval), 1)
        margin = min(CONF_API_STAT_MARGIN, poll_interval / 2)
        due = [
            name for name in enabled
            if name not in self._stat_tasks
            and (self._last_stat_refresh[name] is None
                 or now - self._last_stat_refresh[name]
                 >= CONF_API_STAT_REFRESH[name] - margin)
        ]
        # Oldest first, the ones never called before the others
        due.sort(key=lambda name: -math.inf
                 if self._last_stat_refresh[name] is None
                 else self._last_stat_refresh[name])
        per_poll = max(1, math.ceil(
            len(enabled) * poll_interval / CONF_API_STAT_SPREAD))
        return due[:per_poll]

    async def _async_refresh(self) -> None:
        """Call the ecojoko APIs and update the properties."""
        if self._gateway_id is None:
            await self.async_get_gatewaydata()
            self._gateways_due = time.monotonic() + CONF_API_KEEP_LIVE
        elif time.monotonic() >= self._gateways_due:
            await self._async_keep_live()

        # Initialization
        current_date = get_current_date(TZ)
        formatted_date = current_date.strftime('%Y-%m-%d')
        # Statistics APIs to call during this poll
        start = asyncio.get_running_loop().time()
        now = time.monotonic()
        # The day of the energy: the day before for a while after midnight
        power_day = self._powerstat_day(current_date, now)
        stats_to_call = self._stats_to_call(now)
        #   - Contract, read rarely: it changes a few times in years
        refresh_contract = (
            self._contract_due is None or now >= self._contract_due)

        powermeterurl = f"/{self._gateway_id}/device/{self._power_meter_id}"
        temphumurl = f"/{self._gateway_id}/device/{self._temp_hum_id}"
        stat_apis = {
            # Total Consumption + HC/HP + Tempo
            "powerstat": ("powerstat (w)", ECOJOKO_GATEWAY_URL + powermeterurl
                          + f"/powerstat/w/{other_day_of_week(power_day, current_date).isoformat()}"),
            "tempstat": ("tempstat (d)", ECOJOKO_GATEWAY_URL + temphumurl
                         + f"/tempstat/d4/{formatted_date}"),
            "humstat": ("humstat (d)", ECOJOKO_GATEWAY_URL + temphumurl
                        + f"/humstat/d4/{formatted_date}"),
        }
        apis = []
        apis.append({"name": "realtime_conso",
                     "url": ECOJOKO_GATEWAY_URL + powermeterurl +
                     "/realtime_conso",
                     "call": True})
        apis.append({"name": "suppliers",
                     "url": ECOJOKO_GATEWAY_URL + f"/{self._gateway_id}"
                     "/suppliers",
                     "call": refresh_contract})
        # The week before, with the contract: for the price of a kWh
        previous_week = (current_date - dt.timedelta(days=7)).strftime('%Y-%m-%d')
        apis.append({"name": "powerstat (w-1)",
                     "url": ECOJOKO_GATEWAY_URL + powermeterurl +
                     f"/powerstat/w/{previous_week}",
                     "call": refresh_contract})
        # The solar production, with the contract: the price of the surplus
        apis.append({"name": "producer",
                     "url": ECOJOKO_GATEWAY_URL + f"/{self._gateway_id}/producer",
                     "call": refresh_contract})

        # The real-time consumption first, then the statistics
        tasks = [asyncio.ensure_future(self.fetch_data(apis[0]))]
        # The statistics are read in the background with a longer timeout:
        # a slow answer does not hold the real-time consumption
        for stat in stats_to_call:
            name, url = stat_apis[stat]
            task = asyncio.create_task(self._async_request(
                name, url, cookies=self._cookies, timeout=CONF_API_STAT_TIMEOUT))
            # Its failure is read at a next poll; when there is none (the
            # poll fails meanwhile, the entry is unloaded), asyncio would log
            # it as « Task exception was never retrieved »
            task.add_done_callback(_retrieve_exception)
            self._stat_tasks[stat] = (
                task, name, power_day if stat == "powerstat" else current_date)
            # Called again after the usual delay, even when it fails
            self._last_stat_refresh[stat] = now
        tasks += [self.fetch_data(api) for api in apis[1:]]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        # An expired session concerns every API: let the caller log in again
        for result in results:
            if isinstance(result, LittleMonkeyApiClientAuthenticationError):
                raise result
        # The real-time consumption is mandatory, statistics are best effort.
        # Except an HTTP 400 for it: the assistant sends nothing any more
        # (10/12/2026, until unplugged and plugged in again). The statistics
        # are read all the same, and the integration loads: it failed to,
        # with « API realtime_conso returned HTTP 400 » and no other hint
        silent = False
        for index, result in enumerate(results):
            if isinstance(result, BaseException):
                if index == 0:
                    if (isinstance(result, LittleMonkeyApiClientCommunicationError)
                            and result.status == 404
                            and (self._gateways_read_at is None
                                 or now - self._gateways_read_at >= CONF_API_KEEP_LIVE_RETRY)):
                        # Unknown device: the assistant may have been replaced.
                        # The list of the gateways is read again at the next
                        # poll, for the ids of the new one
                        self._gateways_due = now
                    if not (isinstance(result, LittleMonkeyApiClientCommunicationError)
                            and result.status == 400):
                        raise result
                    silent = True
                    if self._realtime_missing_since is None:
                        LOGGER.warning(
                            "ecojoko gives no real-time consumption (%s): the "
                            "assistant may need to be unplugged and plugged in again",
                            result)
                        self._realtime_missing_since = now
                        # The power repeated before is no reading: the first
                        # one after the assistant is back counts as a change
                        self._last_reading = None
                        self._last_reading_change = None
                    results[index] = None
                    continue
                if apis[index]['name'] == "producer":
                    # Not every installation has solar settings: the
                    # price of the surplus is only a detail of the contract
                    LOGGER.debug("Solar production not read: %r", result)
                else:
                    self._warn_once(apis[index]['name'], result)
                results[index] = None

        # Real-time consumption, unless the assistant sends nothing
        if not silent:
            self._parse_realtime(results[0], now)

        # Contract
        if refresh_contract:
            self._parse_contract(results[1], now, apis[1]['name'])
            self._parse_previous_week(results[2], current_date, apis[2]['name'])
            self._parse_producer(results[3])

        # The statistics that answer within the usual timeout are used by
        # this poll, the slower ones by the poll after their answer
        pending = [task for task, _name, _day in self._stat_tasks.values()
                   if not task.done()]
        if pending:
            remaining = start + CONF_API_TIMEOUT - asyncio.get_running_loop().time()
            await asyncio.wait(pending, timeout=max(remaining, 0))
        self._use_statistics()

    def _parse_realtime(self, payload, now) -> None:
        """Update the real-time consumption from the realtime_conso response."""
        self._realtime_missing_since = None
        if payload is None:
            raise LittleMonkeyApiClientCommunicationError(
                "API realtime_conso did not return JSON data"
            )
        try:
            real_time = payload['real_time']
            self._realtime_conso = real_time['value']
            # Apparent power in VA, read from the Linky meter. Not every
            # installation has it, and it is negative when power is injected
            apparent_power = finite_number(real_time.get('value2'))
            # Installations without this measure get a constant 0, which
            # cannot be a real value while some power is consumed or injected
            if apparent_power == 0 and self._realtime_conso != 0:
                apparent_power = None
            self._realtime_va = apparent_power
            if apparent_power is None:
                kind = missing_kind(real_time, 'value2')
                self._va_missing[kind] = self._va_missing.get(kind, 0) + 1
                self._va_last_missing = {
                    "time": now,
                    "reason": kind,
                    # As ecojoko gave it, a text for the values JSON has not
                    "received": repr(real_time.get('value2'))[:40],
                    "active_power": self._realtime_conso,
                }
            reading = (self._realtime_conso, apparent_power)
            if reading != self._last_reading:
                self._last_reading = reading
                self._last_reading_change = now
        except PARSE_ERRORS as exception:
            raise LittleMonkeyApiClientError(
                f"Unexpected data from API realtime_conso: {exception!r}"
            ) from exception

    def cancel_statistics(self) -> None:
        """Stop reading the statistics in the background, on unload."""
        for task, _name, _day in self._stat_tasks.values():
            task.cancel()
        self._stat_tasks = {}

    def _use_statistics(self) -> None:
        """Update the properties from the statistics read in the background."""
        for stat, (task, name, day) in list(self._stat_tasks.items()):
            if not task.done():
                continue
            del self._stat_tasks[stat]
            if task.cancelled():
                continue
            error = task.exception()
            if isinstance(error, LittleMonkeyApiClientAuthenticationError):
                # The session has expired: the next poll logs in again
                LOGGER.debug("API %s rejected the session: %r", name, error)
                continue
            if error is not None:
                self._warn_once(name, error)
                continue
            payload, _cookies = task.result()
            if payload is None:
                continue
            try:
                if stat == "powerstat":
                    self._parse_powerstat(payload, day)
                else:
                    self._parse_climate_stat(stat, payload)
            except PARSE_ERRORS as exception:
                self._warn_once(name, exception)
            else:
                self._clear_warning(name)

    def _parse_climate_stat(self, stat, payload) -> None:
        """Update the temperature or humidity from its statistics of the day."""
        # 101 bug fix
        data = payload['stat']['data']
        # No measure yet just after midnight: the values are kept
        if len(data) == 0:
            return
        last = data[-1]
        if stat == "tempstat":
            self._indoor_temp = round_value(last['value'])
            self._outdoor_temp = round_value(last['ext_value'])
        else:
            self._indoor_hum = round_value(last['value'])
            self._outdoor_hum = round_value(last['ext_value'])

    def _parse_contract(self, payload, now, name) -> None:
        """Update the active contract from the suppliers response.

        The contract is not needed for the energy values: a failure is
        logged and the contract read again a bit later.
        """
        self._contract_due = now + CONF_API_CONTRACT_RETRY
        if payload is None:
            return
        try:
            contract = active_contract(payload)
        except PARSE_ERRORS as exception:
            self._warn_once(name, exception)
            return
        self._clear_warning(name)
        self._contract = contract
        self._contract_due = now + CONF_API_CONTRACT_REFRESH

    def _parse_producer(self, payload) -> None:
        """Keep the price of the solar surplus sold, from the solar settings."""
        if payload is None:
            return
        try:
            self._resale_price = parse_resale_price(payload)
        except PARSE_ERRORS as exception:
            LOGGER.debug("Solar production not understood: %r", exception)

    def _parse_previous_week(self, payload, today, name) -> None:
        """Keep the costs of the bands of the week before, for their prices."""
        if payload is None:
            return
        try:
            self._add_day_costs(payload['stat'], today)
        except PARSE_ERRORS as exception:
            self._warn_once(name, exception)
        else:
            self._clear_warning(name)

    def _add_day_costs(self, stat, today) -> None:
        """Keep the energy and cost of the bands of the days of a statistics response."""
        self._day_costs.update(day_costs(stat))
        oldest = (today - dt.timedelta(days=PRICE_DAYS)).isoformat()
        self._day_costs = {
            day: bands for day, bands in self._day_costs.items() if day > oldest}

    def _powerstat_day(self, today, now):
        """Return the day to read the energy of: today, or the day before after midnight.

        ecojoko adds the last minutes of a day to its statistics with some
        delay: read from midnight on, the new day would leave them out of
        the energy of the day before. The day before is therefore still
        read for CONF_API_DAY_END_GRACE, then the new day starts from zero.
        Not after a longer break (a day missed, a restart): the energy of
        the day before is not known then.
        """
        before = self._stat_date
        if (before is None or today - before != dt.timedelta(days=1)
                or self._day_end_over == today):
            self._day_end_since = None
            return today
        if self._day_end_since is None:
            self._day_end_since = now
        if now - self._day_end_since < CONF_API_DAY_END_GRACE:
            return before
        self._day_end_since = None
        self._day_end_over = today
        return today

    def _parse_powerstat(self, payload, day) -> None:
        """Update the energy properties from the powerstat response of a day."""
        if self._stat_date is not None and day < self._stat_date:
            # An answer for the day before that came after the new day
            return
        week_day = day.weekday()
        stat = payload['stat']
        data = stat['data']
        self._add_day_costs(stat, day)
        self._keep_ecojoko_colors(stat.get("pricing_details"))
        kwh = data[week_day]['kwh']
        self._bands.update(bands_of(stat, data[week_day]))
        if day != self._stat_date:
            # New day: a value of the previous day must not be taken for a
            # value of this one when the response does not give it yet
            self._kwh_prod = None
            self._kwh_hc_ns = None
            self._kwh_hp_ns = None
            self._band_values = {}
        self._kwh = round_value(kwh)
        self._stat_date = day
        # Surplus Production
        # 78 bug fix
        if self._use_prod is True and 'kwh_prod' in data[week_day]:
            if float(data[week_day]['kwh_prod']) != 0:
                self._kwh_prod = round_value(
                    abs(float(data[week_day]['kwh_prod'])))
            else:
                self._kwh_prod = 0
        # Tariff bands, and the HC/HP totals: every band of a category is
        # added, whatever the contract (Tempo, week-end, special day...)
        # 78 bug fix
        if 'subconsumption' not in data[week_day]:
            return
        subconsumption = data[week_day]['subconsumption']
        values, totals, unclassified = day_values(
            subconsumption, self._configured_bands)
        configured = {band["id"] for band in self._configured_bands}
        configured |= self._removed_bands
        self._unknown_bands = {
            band_id: label
            for band_id, label in bands_of({}, data[week_day]).items()
            if band_id not in configured
            # Without the HC/HP totals, Heures Pleines and Heures Creuses
            # would have no sensor: the user did not want them
            and (self._use_hchp is True or band_id not in TOTAL_BANDS)
        }
        self._band_values = {
            key: round_value(value) for key, value in values.items()}
        if self._use_hchp is True:
            self._kwh_hc_ns = round_value(totals[OFF_PEAK])
            self._kwh_hp_ns = round_value(totals[PEAK])
            for label in unclassified:
                if label not in self._unclassified_bands:
                    self._unclassified_bands.add(label)
                    LOGGER.info(
                        "Tariff band %r is counted in neither HC nor HP",
                        label)

    async def _cookiesapi_wrapper(
        self,
        data: str | None = None,
    ) -> None:
        """Log in and keep the session cookies."""
        # The credentials are sent in the body: POST is the method made for
        # it, a body in a GET request can be dropped by a proxy
        _payload, cookies = await self._async_request(
            "Cookies", ECOJOKO_LOGIN_URL, method="POST", data=data)
        self._cookies = cookies
        self._last_login = time.monotonic()
        self._login_count += 1

    async def _gatewayapi_wrapper(self) -> None:
        """Get the gateway and device ids from the API."""
        value_json, _cookies = await self._async_request(
            "Gateway", ECOJOKO_GATEWAYS_URL, cookies=self._cookies)
        if value_json is None:
            return
        self._gateways_count += 1
        self._gateways_read_at = time.monotonic()
        gateways = value_json.get('gateways')
        gateway = pick_gateway(gateways)

        # Looking for gateway Id: another one after the assistant is replaced
        gateway_id = gateway.get('gateway_id')
        if self._gateway_id is not None and gateway_id != self._gateway_id:
            LOGGER.warning(
                "The ecojoko gateway changed (assistant replaced): %s instead of %s",
                gateway_id, self._gateway_id)
            self._gateway_changes += 1
            # The answers kept are those of the old devices
            self._service_cache.clear()
        self._gateway_id = gateway_id

        # Looking for gateway firmware
        gateway_firmware_version = gateway.get(
            'gateway_firmware_version')
        self._gateway_firmware_version = gateway_firmware_version

        try:
            self._equipments = parse_equipments(value_json, gateway)
        except PARSE_ERRORS as exception:
            LOGGER.debug("Equipments not read: %r", exception)

        value_json = gateway.get('devices')
        # Prices of the contract, given with a water heater piloted by ecojoko
        # and only for some offers
        self._exact_prices = next((
            pricing.get("prices")
            for item in value_json or []
            if isinstance(pricing := (item.get("device_external_settings") or {})
                          .get("pricing_data"), dict)
            and pricing.get("prices")
        ), None)
        # Looking for humidity temperature and  power meter devices id: those
        # of the gateway read, not those of a gateway replaced
        temp_hum_id = power_meter_id = None
        for item in value_json:
            if item["device_type"] == "TEMP_HUM":
                temp_hum_id = item["device_id"]
            if item["device_type"] == "POWER_METER":
                power_meter_id = item["device_id"]
        self._temp_hum_id = temp_hum_id
        self._power_meter_id = power_meter_id
        if power_meter_id is None:
            # A new assistant is not paired yet: asking ".../device/None/..."
            # would only give HTTP 404
            raise LittleMonkeyApiClientCommunicationError(
                "No electricity sensor in the ecojoko gateway yet")
