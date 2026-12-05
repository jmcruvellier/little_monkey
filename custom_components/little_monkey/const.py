"""Constants for little_monkey."""
from logging import Logger, getLogger

LOGGER: Logger = getLogger(__package__)

DOMAIN = "little_monkey"
MANUFACTURER = "Jean-Marc Cruvellier"
MODEL = "Ecojoko"
VERSION = "2.0.2"
ATTRIBUTION = "Data provided by https://service.ecojoko.com/"
POLL_INTERVAL = "poll_interval"
# ecojoko refreshes the realtime of the integration every 30 s: a shorter
# interval reads the same value again and loads its servers
DEFAULT_POLL_INTERVAL = 30
# Shortest interval allowed in the options: ecojoko changes the realtime
# value every 5 to 10 s at best, a third of the readings at 5 s are the same
MIN_POLL_INTERVAL = 5

PLATFORMS = ['sensor', 'select', 'binary_sensor']
CONF_USE_HCHP_FEATURE = "use_hchp_feature"
# Replaced by the tariff bands in version 3 of the config entries
CONF_USE_TEMPO_FEATURE = "use_tempo_feature"
CONF_USE_TEMPHUM_FEATURE = "use_temphum_feature"
CONF_USE_PROD_FEATURE = "use_prod_feature"
# Groups of sensors added in 2.0.0, off by default: their sensors are
# created, and their data read from ecojoko, only when they are on
CONF_USE_ACTIVITY_FEATURE = "use_activity_feature"
CONF_USE_SAVINGS_FEATURE = "use_savings_feature"
CONF_USE_CONTRACT_FEATURE = "use_contract_feature"
CONF_USE_EQUIPMENT_FEATURE = "use_equipment_feature"
# Cards without sensors, read on demand with services: their services
# answer only when their option is on, as the other groups
CONF_USE_ANALYSIS_FEATURE = "use_analysis_feature"
CONF_USE_MEASURES_FEATURE = "use_measures_feature"
SENSOR_GROUP_OPTIONS = (
    CONF_USE_ACTIVITY_FEATURE,
    CONF_USE_SAVINGS_FEATURE,
    CONF_USE_CONTRACT_FEATURE,
    CONF_USE_EQUIPMENT_FEATURE,
    CONF_USE_ANALYSIS_FEATURE,
    CONF_USE_MEASURES_FEATURE,
)


def option_enabled(entry, option) -> bool:
    """Tell whether an option of a config entry is on."""
    return entry.data.get(option) is True


# Tariff bands of the contract and their settings (see tariff.py)
CONF_TARIFF_BANDS = "tariff_bands"
# Ids of the bands removed by the user while ecojoko still gives them: they
# are neither proposed again nor reported as missing (previous contract...)
CONF_REMOVED_BANDS = "removed_bands"
# Colors of the bands chosen by the user: whether they are chosen. Each
# chosen color is kept in its band, "color": "#rrggbb" (see tariff.py)
CONF_USE_BAND_COLORS = "use_band_colors"
# Prices of the contract entered by the user, when ecojoko does not know them
# (a discount for new customers, for instance): whether they are entered,
# and {"prices": {band id as text: euros per kWh}, "subscription": euros per
# month or None, "start": ISO date or None, "end": ISO date or None}
CONF_USE_CONTRACT_PRICES = "use_contract_prices"
CONF_CONTRACT_PRICES = "contract_prices"
CONF_SUBSCRIPTION_PRICE = "subscription_price"
CONF_PRICES_START = "prices_start"
CONF_PRICES_END = "prices_end"
# Reference consumption of the savings: the one chosen in the ecojoko
# application, or the same period of the year before
CONF_REFERENCE = "reference"
REFERENCE_ECOJOKO = "ecojoko"
REFERENCE_LAST_YEAR = "last_year"
REFERENCE_LAST_YEAR_PAID = "last_year_paid"

# Values of the current tariff period sensor, by tariff option
HCHP_PERIODS = ["hc", "hp"]
TEMPO_PERIODS = ["hc_blue", "hp_blue", "hc_white", "hp_white", "hc_red", "hp_red"]


# Tempo tariff bands, by id, and their period (see tariff.py)
TEMPO_BAND_PERIODS = {
    18: "hp_blue", 19: "hc_blue",
    20: "hp_white", 21: "hc_white",
    22: "hp_red", 23: "hc_red",
}


def tariff_periods(data):
    """Return the periods of the tariff option of a config entry, or None.

    The Tempo periods come with the bands of a Tempo contract, the HC/HP
    periods with the HC/HP totals.
    """
    bands = data.get(CONF_TARIFF_BANDS) or []
    if data.get(CONF_USE_TEMPO_FEATURE) is True or any(
        band.get("id") in TEMPO_BAND_PERIODS for band in bands
    ):
        return TEMPO_PERIODS
    if data.get(CONF_USE_HCHP_FEATURE) is True:
        return HCHP_PERIODS
    return None


# APIs
CONF_API_TIMEOUT = 3
# Seconds between two readings of each statistic, apart from the poll
# interval, as ecojoko asks (12/2026): five minutes for each. It updates
# the energies of the day about every minute, but its powerstat API
# computes the whole week; it measures the temperature and the humidity
# every two minutes
CONF_API_STAT_REFRESH = {"powerstat": 300, "tempstat": 300, "humstat": 300}
# After midnight, the energy of the day before is still read for this many
# seconds before the new day: ecojoko adds its last minutes with some delay
# (0.14 to 0.30 kWh missing at the end of a day, December 2026)
CONF_API_DAY_END_GRACE = 45 * 60
# A statistic is read at the first poll that comes this close to its delay,
# at most half the poll interval: the polls do not fall exactly on it
CONF_API_STAT_MARGIN = 5
# With a short poll interval, the statistics due together are spread over
# this many seconds, one per poll; with a longer one, they are read together
CONF_API_STAT_SPREAD = 30
# Timeout of the statistics APIs, read in the background: ecojoko often
# takes more than CONF_API_TIMEOUT to answer them with a short poll
# interval. Shorter than CONF_API_STAT_REFRESH, so that a statistic is not
# asked for again while it is read
CONF_API_STAT_TIMEOUT = 15
# A communication failure shorter than this many seconds keeps the last
# values instead of making the sensors unavailable
CONF_API_FAILURE_GRACE = 120
# After an error, the next reading waits at least its usual delay, and twice
# longer at each new error in a row, as ecojoko asks (12/2026), up to so
# many seconds: the real-time consumption; the statistics of the day and the
# piloted equipments; the contract and the week before
CONF_API_REALTIME_BACKOFF_MAX = 120
CONF_API_STAT_BACKOFF_MAX = 1800
CONF_API_CONTRACT_BACKOFF_MAX = 3600
# The contract of the installation is read once, at startup, as ecojoko
# asks: it changes a few times in years, and a new one is seen at the next
# startup or reload. While its reading fails, it is tried again after this
# many seconds, as the week before (for the price of a kWh)
CONF_API_CONTRACT_RETRY = 600
# The solar settings (price of the surplus sold) are read again after this
# many seconds
CONF_API_PRODUCER_REFRESH = 6 * 3600

# Data of the account that ecojoko computes slowly: its web application
# waits 30 seconds for it. Read apart from the polls, every so many seconds
# by default, and its last values kept during so many seconds of failures
CONF_API_ACTIVITY_TIMEOUT = 30
CONF_API_ACTIVITY_REFRESH = 1800
CONF_API_ACTIVITY_GRACE = 3600
# Activity of the account (savings over 7 days...) and savings (12 months,
# current week, month and year): ecojoko computes them once a day. They are
# read at startup, then once a day at a time drawn for each installation,
# as ecojoko asks (see DAILY_WINDOWS in api.py); their last values are kept
# two days of failures
CONF_API_DAILY_GRACE = 2 * 24 * 3600
# Piloted equipments (water heater...), as ecojoko asks (12/2026): their
# state is read every ten minutes, with the timeout and grace of the
# activity, and again just after a command and at the end of a forced mode
# or of an absence. Their changes of state of the day are read with their
# state. Their power curve, energy and cost of the day, costly for ecojoko,
# are read once an hour at most, and only while a sensor of the day of the
# equipment is enabled or the card of the equipments was shown in the hour
CONF_API_EQUIPMENT_REFRESH = 600
CONF_API_EQUIPMENT_POWER_REFRESH = 3600
CONF_API_EQUIPMENT_SWITCHES_REFRESH = 600
# Seconds at least between two commands to the same equipment, as ecojoko
# asks, from an automation too
CONF_API_COMMAND_SPACING = 60

# URLs
ECOJOKO_LOGIN_URL = "https://service.ecojoko.com/login"
ECOJOKO_GATEWAYS_URL = "https://service.ecojoko.com/gateways"
ECOJOKO_GATEWAY_URL = "https://service.ecojoko.com/gateway"
ECOJOKO_ACTIVITY_URL = "https://service.ecojoko.com/user/activity"
