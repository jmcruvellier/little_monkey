"""DataUpdateCoordinator for little_monkey."""
from __future__ import annotations

import asyncio
import math
import time
from datetime import timedelta

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import (
    DataUpdateCoordinator,
    UpdateFailed,
)
from homeassistant.exceptions import (
    ConfigEntryAuthFailed, HomeAssistantError, ServiceValidationError)
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers import issue_registry as ir
from homeassistant.helpers.event import async_call_later
from homeassistant.util import dt as dt_util

from .api import (
    LittleMonkeyApiClient,
    LittleMonkeyApiClientAuthenticationError,
    LittleMonkeyApiClientCommunicationError,
    LittleMonkeyApiClientError,
    TZ,
)
from .const import (
    CONF_API_ACTIVITY_GRACE,
    CONF_API_ACTIVITY_REFRESH,
    CONF_API_COMMAND_SPACING,
    CONF_API_EQUIPMENT_POWER_REFRESH,
    CONF_API_EQUIPMENT_REFRESH,
    CONF_API_EQUIPMENT_SWITCHES_REFRESH,
    CONF_API_FAILURE_GRACE,
    CONF_API_REALTIME_BACKOFF_MAX,
    CONF_API_STAT_BACKOFF_MAX,
    CONF_API_DAILY_GRACE,
    DEFAULT_POLL_INTERVAL,
    DOMAIN,
    POLL_INTERVAL,
    LOGGER,
    CONF_TARIFF_BANDS,
    TEMPO_BAND_PERIODS,
    HCHP_PERIODS,
    TEMPO_PERIODS,
    tariff_periods,
)
from .tariff import band_key, has_sensor, off_peak_at
from .utils import DayParts, TariffPeriod, get_current_date, retry_delay

# https://developers.home-assistant.io/docs/integration_fetching_data#coordinated-single-api-poll-for-data-for-all-entities


def unknown_bands_issue_id(entry_id: str) -> str:
    """Return the id of the repair issue of the bands not configured of an entry."""
    return f"unknown_bands_{entry_id}"


class LittleMonkeyDataUpdateCoordinator(DataUpdateCoordinator):
    """Class to manage fetching data from the Ecojoko APIs."""

    config_entry: ConfigEntry

    def __init__(
        self,
        hass: HomeAssistant,
        entry: ConfigEntry,
        client: LittleMonkeyApiClient,
    ) -> None:
        """Initialize."""
        self.hass = hass
        self.config_entry = entry
        self.client = client
        # Monotonic time of the first failure of the current series, and
        # the number of failed polls in a row: each one waits longer
        self._failing_since = None
        self._failures = 0
        self._poll_interval = int(entry.data.get(POLL_INTERVAL, DEFAULT_POLL_INTERVAL))
        self._periods = tariff_periods(entry.data)
        self._tariff_period = TariffPeriod()
        # Current tariff band (Semaine, Week-end, Jour Spécial...), deduced
        # the same way from the counters of the configured bands
        self._band_names = {
            band["key"]: band.get("name") or band.get("label")
            for band in entry.data.get(CONF_TARIFF_BANDS) or []
        }
        # Id of the band of each key, for the price of a kWh now
        self._band_ids = {
            band["key"]: band["id"] for band in entry.data.get(CONF_TARIFF_BANDS) or []}
        # HC/HP category of each band: the period of the current band
        self._band_categories = {
            band["key"]: band.get("category") for band in entry.data.get(CONF_TARIFF_BANDS) or []}
        # A simple HC/HP contract, one HC band and one HP band: its period
        # and band are told by the off-peak hours of the contract
        self._hours_bands = (
            {category: key for key, category in self._band_categories.items()}
            if sorted(map(str, self._band_categories.values())) == ["hc", "hp"] else None)
        self._current_band_key = None
        self._tariff_band = TariffPeriod()
        # The HC and HP totals, and the tariff bands having a sensor, split
        # the grid consumption: their sum never exceeds it (see DayParts)
        self._day_parts = [
            DayParts(("hc_grid_consumption", "hp_grid_consumption")),
            DayParts(
                band["key"] for band in entry.data.get(CONF_TARIFF_BANDS) or []
                if has_sensor(band)),
        ]

        super().__init__(
            hass=hass,
            logger=LOGGER,
            name=DOMAIN,
            update_interval=timedelta(seconds=self._poll_interval),
        )

    def _plan_next_poll(self, failed: bool) -> None:
        """Wait the poll interval, or longer after failed polls in a row, as ecojoko asks."""
        self._failures = self._failures + 1 if failed else 0
        self.update_interval = timedelta(seconds=retry_delay(
            self._poll_interval, self._failures, CONF_API_REALTIME_BACKOFF_MAX))

    def _is_brief_failure(self) -> bool:
        """Tell whether ecojoko has been unreachable for a short time only.

        A timeout or a network error on a single poll is usual: the last
        values are kept for CONF_API_FAILURE_GRACE seconds before the
        sensors become unavailable.
        """
        if self.data is None:
            # Nothing to keep before the first successful poll
            return False
        now = time.monotonic()
        if self._failing_since is None:
            self._failing_since = now
        return now - self._failing_since < CONF_API_FAILURE_GRACE

    def day_parts(self, key):
        """Return the parts of the grid consumption a sensor belongs to, or None."""
        for parts in self._day_parts:
            if key in parts.keys:
                return parts
        return None

    @property
    def unknown_bands_issue_id(self) -> str:
        """Return the id of the repair issue of the bands not configured."""
        return unknown_bands_issue_id(self.config_entry.entry_id)

    def _check_unknown_bands(self) -> None:
        """Report the tariff bands of the contract not configured yet.

        They appear after a change of contract, or in an entry migrated from
        the HC/HP and Tempo options with another contract. The repair adds
        them; the issue disappears once every band of the day is configured.
        """
        unknown = self.client.unknown_bands
        if unknown is None:
            return
        issue_id = self.unknown_bands_issue_id
        if not unknown:
            ir.async_delete_issue(self.hass, DOMAIN, issue_id)
            return
        ir.async_create_issue(
            self.hass,
            DOMAIN,
            issue_id,
            is_fixable=True,
            severity=ir.IssueSeverity.WARNING,
            translation_key="unknown_bands",
            translation_placeholders={
                "name": str(self.config_entry.title),
                "bands": ", ".join(sorted(unknown.values())),
            },
            data={
                "entry_id": self.config_entry.entry_id,
                "bands": {str(band_id): label for band_id, label in unknown.items()},
            },
        )

    def _hours_period(self):
        """Return HC or HP from the off-peak hours of the contract, None if not told.

        Only for a simple HC/HP contract: the period is known at once, while
        the counters tell it once they gain a hundredth of kWh, hours later
        with a battery or solar panels. Tempo and the offers whose band
        depends on the day (week-end, special days) keep the counters.
        """
        if self._periods != HCHP_PERIODS or self._hours_bands is None:
            return None
        slots = (self.client.contract or {}).get("off_peak_timeslots")
        off_peak = off_peak_at(slots, paris_now())
        return None if off_peak is None else ("hc" if off_peak else "hp")

    def _current_tariff_period(self):
        """Return the current tariff period, None without HC/HP nor Tempo option."""
        if self._periods is None:
            return None
        client = self.client
        if self._periods == TEMPO_PERIODS:
            values = client.band_values
            counters = {
                period: values.get(band_key(band_id))
                for band_id, period in TEMPO_BAND_PERIODS.items()
            }
        else:
            counters = {"hc": client.kwh_hc_ns, "hp": client.kwh_hp_ns}
        period = self._tariff_period.update(client.stat_date, counters)
        hours = self._hours_period()
        if hours is not None:
            return hours
        if self._periods != TEMPO_PERIODS and self._current_band_key is not None:
            # The current band tells the period: HC, HP, or none for a band
            # in neither total (Heures Weekend...), whose counter alone
            # increases while the HC/HP period would stay the one before
            category = self._band_categories.get(self._current_band_key)
            return category if category in ("hc", "hp") else None
        return period

    def _current_tariff_band(self):
        """Return the name of the current tariff band, None if not known."""
        if not self._band_names:
            return None
        values = self.client.band_values
        key = self._tariff_band.update(self.client.stat_date, {
            key: values.get(key) for key in self._band_names})
        hours = self._hours_period()
        if hours is not None:
            # A simple HC/HP contract: the band of the period of the hour
            key = self._hours_bands[hours]
        self._current_band_key = key
        return self._band_names.get(key)

    def _current_color(self, band_colors) -> str | None:
        """Return the color of the current band, None if it is not known."""
        if self._current_band_key is None:
            return None
        band_id = self._band_ids.get(self._current_band_key)
        return (band_colors.get(band_id) or {}).get("color")

    def _current_price(self, band_prices) -> float | None:
        """Return the price of a kWh of the current tariff band, None if not known.

        The price entered in the options, else ecojoko's, else estimated.
        """
        band_id = self._band_ids.get(self._current_band_key)
        return (band_prices.get(band_id) or {}).get("price")

    async def _async_update_data(self):
        """Update data via library."""
        try:
            await self.client.async_get_data()
        except LittleMonkeyApiClientAuthenticationError as exception:
            raise ConfigEntryAuthFailed(exception) from exception
        except LittleMonkeyApiClientCommunicationError as exception:
            self._plan_next_poll(failed=True)
            if self._is_brief_failure():
                LOGGER.debug(
                    "ecojoko unreachable, the last values are kept: %s",
                    exception)
                return self.data
            raise UpdateFailed(exception) from exception
        except LittleMonkeyApiClientError as exception:
            self._plan_next_poll(failed=True)
            raise UpdateFailed(exception) from exception
        except Exception as exception:  # pylint: disable=broad-except
            self._plan_next_poll(failed=True)
            raise UpdateFailed(exception) from exception
        self._plan_next_poll(failed=False)
        self._failing_since = None
        self._check_unknown_bands()
        return {
            # Energy of the tariff bands, by key of their sensor
            **self.client.band_values,
            # The current band first: it tells the period
            "current_tariff_band": self._current_tariff_band(),
            "current_tariff_period": self._current_tariff_period(),
            "gateway_firmware_version": self.client.gateway_firmware_version,
            "contract": self.client.contract,
            # Price of a kWh of the solar surplus sold, None without a sale
            "resale_price": self.client.resale_price,
            # Equipments of the gateway by id, for their diagnostic sensors
            "equipments": {
                equipment["id"]: equipment for equipment in self.client.equipments},
            # Price of a kWh of each band, by band id, and of the current one
            "band_prices": (band_prices := self.client.band_prices),
            # Color of each band, by band id: chosen in the options or automatic
            "band_colors": (band_colors := self.client.band_colors),
            # After the current band, which it needs
            "current_tariff_band_color": self._current_color(band_colors),
            # Prices of the contract entered by the user for today, or None
            "entered_prices": self.client.entered_prices,
            # After the current band, which it needs
            "current_price": self._current_price(band_prices),
            "stat_date": self.client.stat_date,
            "realtime_consumption": self.client.realtime_conso,
            "realtime_apparent_power": self.client.realtime_va,
            "grid_consumption": self.client.kwh,
            "hc_grid_consumption": self.client.kwh_hc_ns,
            "hp_grid_consumption": self.client.kwh_hp_ns,
            "production_surplus": self.client.kwh_prod,
            "indoor_temp": self.client.indoor_temp,
            "outdoor_temp": self.client.outdoor_temp,
            "indoor_hum": self.client.indoor_hum,
            "outdoor_hum": self.client.outdoor_hum,
        }


class LittleMonkeySlowCoordinator(DataUpdateCoordinator):
    """Fetch data of the account that ecojoko is slow to compute.

    It is apart from the polls, and its values change slowly. A failure
    never makes the real-time sensors unavailable, and the last values are
    kept for GRACE seconds.
    """

    config_entry: ConfigEntry
    # Name of the data, in the logs, and seconds between two readings
    KIND = ""
    REFRESH = CONF_API_ACTIVITY_REFRESH
    GRACE = CONF_API_ACTIVITY_GRACE
    # Kind of a daily reading (DAILY_WINDOWS in api.py): read at startup,
    # then once a day. None to read every REFRESH seconds
    DAILY = None

    def __init__(
        self,
        hass: HomeAssistant,
        entry: ConfigEntry,
        client: LittleMonkeyApiClient,
    ) -> None:
        """Initialize."""
        self.config_entry = entry
        self.client = client
        # Monotonic time of the last successful reading, and its wall time
        # (seconds since the epoch), kept over a restart
        self._last_success = None
        self._read_at = None
        # Called when a reading worth keeping over a restart succeeded
        self.on_change = None
        # Failed readings in a row: each one waits longer
        self._failures = 0
        super().__init__(
            hass=hass,
            logger=LOGGER,
            name=f"{DOMAIN} {self.KIND}",
            update_interval=timedelta(seconds=self.REFRESH),
        )

    async def _async_fetch(self) -> dict:
        """Read the data from ecojoko."""
        raise NotImplementedError

    async def _async_update_data(self):
        """Read the data, or keep the last values during a short failure.

        A daily reading plans the next one, after a failure too: ecojoko
        asks to wait at least the usual delay. Another one waits longer
        after failures in a row.
        """
        try:
            return await self._async_read()
        finally:
            if self.DAILY is not None:
                self.update_interval = timedelta(
                    seconds=self.client.seconds_until_daily(self.DAILY))
            else:
                self.update_interval = timedelta(seconds=retry_delay(
                    self.REFRESH, self._failures, CONF_API_STAT_BACKOFF_MAX))

    async def _async_read(self):
        """Read the data, or keep the last values during a short failure."""
        try:
            data = await self._async_fetch()
        except LittleMonkeyApiClientError as exception:
            self._failures += 1
            if (
                self.data is not None
                and self._last_success is not None
                and time.monotonic() - self._last_success < self.GRACE
            ):
                LOGGER.debug(
                    "ecojoko %s not read, the last values are kept: %s",
                    self.KIND, exception)
                return self.data
            raise UpdateFailed(exception) from exception
        self._failures = 0
        self._last_success = time.monotonic()
        self._read_at = dt_util.utcnow().timestamp()
        if self.on_change is not None:
            self.on_change()
        return data

    def export_state(self) -> dict | None:
        """Return the last daily reading, kept over a restart, None for none."""
        if self.DAILY is None or self.data is None or self._read_at is None:
            return None
        return {"read_at": self._read_at, "data": self.data}

    def restore(self, state) -> bool:
        """Take back the daily reading kept over a restart, when it is still the latest.

        As ecojoko asks, what was read in the current day, since the last
        daily time, is not read again: its values come back and the next
        reading waits for the daily time. Returns whether it was taken back.
        """
        if self.DAILY is None or not isinstance(state, dict):
            return False
        try:
            read_at = float(state["read_at"])
            data = state["data"]
        except (KeyError, TypeError, ValueError):
            return False
        now = dt_util.utcnow().timestamp()
        seconds = self.client.seconds_until_daily(self.DAILY)
        if data is None or not now + seconds - 24 * 3600 <= read_at <= now:
            return False
        self._read_at = read_at
        self._last_success = time.monotonic() - (now - read_at)
        self.update_interval = timedelta(seconds=seconds)
        self.async_set_updated_data(data)
        return True


def paris_now():
    """Return the time in Paris: the off-peak hours of ecojoko are French times."""
    return dt_util.now(dt_util.get_time_zone("Europe/Paris"))


class LittleMonkeyActivityCoordinator(LittleMonkeySlowCoordinator):
    """Fetch the activity of the account (savings over 7 days...)."""

    KIND = "activity"
    # Replaced after each reading by the time until the next daily one
    REFRESH = 24 * 3600
    GRACE = CONF_API_DAILY_GRACE
    DAILY = "activity"

    async def _async_fetch(self) -> dict:
        """Read the activity of the account."""
        return await self.client.async_get_activity()


class LittleMonkeySavingsCoordinator(LittleMonkeySlowCoordinator):
    """Fetch the savings: over 12 months, this week, month and year."""

    KIND = "savings"
    # Replaced after each reading by the time until the next daily one
    REFRESH = 24 * 3600
    GRACE = CONF_API_DAILY_GRACE
    DAILY = "savings"

    async def _async_fetch(self) -> dict:
        """Read the savings of the account."""
        return await self.client.async_get_savings()


class LittleMonkeyEquipmentCoordinator(LittleMonkeySlowCoordinator):
    """Fetch the piloted equipments: their state and their measures of the day.

    The list of the equipments comes with the list of the gateways, read
    at startup; the state of a piloted one is read every ten minutes, and
    right after a command. Its changes of state of the day are read with
    its state; its power curve of the day once an hour at most, and only
    while it is used (see CONF_API_EQUIPMENT_REFRESH).
    """

    KIND = "equipment"
    REFRESH = CONF_API_EQUIPMENT_REFRESH
    # Seconds between two readings of each part of the measures of the day
    DAY_REFRESH = {
        "power": CONF_API_EQUIPMENT_POWER_REFRESH,
        "switches": CONF_API_EQUIPMENT_SWITCHES_REFRESH,
    }
    # A part is read at the first reading of the state that comes this close
    # to its delay: the readings do not fall exactly on it
    DAY_MARGIN = 5
    # Seconds after the end of a forced mode or of an absence before the
    # equipment is read again: ecojoko takes a few seconds to apply it
    END_DELAY = 10

    def __init__(self, *args, **kwargs) -> None:
        """Initialize, without a reading planned at the end of a mode."""
        super().__init__(*args, **kwargs)
        self._end_unsub = None
        # Monotonic time of the last reading of each part of the measures of
        # the day, by equipment, and whether all of them are read next time
        self._day_reads = {}
        self._read_whole_day = False
        # Monotonic time the card of the equipments was last shown, and of
        # the last command sent to each equipment
        self._card_seen = None
        self._last_commands = {}

    def card_shown(self) -> None:
        """Note that the card of the equipments asked for them."""
        self._card_seen = time.monotonic()

    def day_pending(self, equipment_id) -> bool:
        """Tell whether the power curve of the day of an equipment waits for a reading.

        It was not read in the last hour, since nothing used it: the card,
        just shown, gets it at the next reading of the state.
        """
        last = self._day_reads.get(str(equipment_id), {}).get("power")
        return last is None or (
            time.monotonic() - last >= CONF_API_EQUIPMENT_POWER_REFRESH + self.REFRESH)

    def _power_used(self, equipment_id, now) -> bool:
        """Tell whether the power curve of the day of an equipment is used.

        By the card of the equipments, shown in the last hour, or by an
        enabled sensor of the energy or the cost of its day. A sensor not
        created yet will be, enabled.
        """
        if self._card_seen is not None and now - self._card_seen < CONF_API_EQUIPMENT_POWER_REFRESH:
            return True
        registry = er.async_get(self.hass)
        for key in ("equipment_energy", "equipment_cost"):
            entity_id = registry.async_get_entity_id(
                "sensor", DOMAIN, f"{self.config_entry.entry_id}_{equipment_id}_{key}")
            if entity_id is None or not registry.async_get(entity_id).disabled:
                return True
        return False

    def _day_parts(self, equipment_id, day, now, whole) -> list:
        """Return the parts of the measures of the day to read now.

        The changes of state are read again after a command, at the end of
        a mode and on a new day; the power curve only after its delay, and
        while it is used.
        """
        last = ((self.data or {}).get(equipment_id) or {}).get("day") or {}
        reads = self._day_reads.get(equipment_id, {})
        new_day = last.get("date") != day.isoformat()
        parts = []
        for part, refresh in self.DAY_REFRESH.items():
            due = part not in reads or now - reads[part] >= refresh - self.DAY_MARGIN
            if part == "power":
                if due and self._power_used(equipment_id, now):
                    parts.append(part)
            elif due or whole or new_day:
                parts.append(part)
        return parts

    def piloted(self) -> list:
        """Return the equipments of the gateway that can be piloted."""
        return [equipment for equipment in self.client.equipments if equipment["controls"]]

    async def _async_fetch(self) -> dict:
        """Read each piloted equipment and its measures of today."""
        today = get_current_date(TZ)
        now = time.monotonic()
        whole, self._read_whole_day = self._read_whole_day, False

        async def read(equipment):
            equipment_id = equipment["id"]
            parts = self._day_parts(equipment_id, today, now, whole)
            last = ((self.data or {}).get(equipment_id) or {}).get("day") or {}

            async def read_day():
                if not parts:
                    return {}
                return await self.client.async_get_equipment_day(equipment, today, parts)

            fresh, day = await asyncio.gather(
                self.client.async_get_equipment(equipment_id), read_day())
            if day.get("date", today.isoformat()) == last.get("date"):
                # The parts not read now keep their last values of the day
                day = {**last, **day}
            elif last.get("date") is not None and "power" not in parts:
                # A new day whose power curve is not read yet: its energy
                # and cost start again from zero, as the other energies
                day = {"date": today.isoformat(), **day}
                if equipment.get("measures"):
                    day = {"energy": 0.0, "cost": 0.0, "power": [], **day}
            return {**fresh, "day": day}, parts

        equipments = await asyncio.gather(*(read(equipment) for equipment in self.piloted()))
        data = {equipment["id"]: equipment for equipment, _parts in equipments}
        # Once every equipment is read: a failure reads all of them again
        for equipment, parts in equipments:
            self._day_reads.setdefault(equipment["id"], {}).update(dict.fromkeys(parts, now))
        self._plan_end_reading(data)
        return data

    def _plan_end_reading(self, equipments: dict) -> None:
        """Read the equipments again just after the end of a forced mode.

        Without it, the end of a forced mode or of an absence would be seen
        up to two minutes late, at the next reading. A mode that should have
        ended in the last minute, still forced in ecojoko, is read again
        shortly as well.
        """
        self.async_cancel_end_reading()
        now = dt_util.utcnow()
        delays = []
        for equipment in equipments.values():
            until = dt_util.parse_datetime(equipment["state"].get("until") or "")
            if until is not None:
                delays.append((until - now).total_seconds())
        delays = [delay for delay in delays if -60 < delay < self.REFRESH]
        if delays:
            self._end_unsub = async_call_later(
                self.hass, max(min(delays), 0) + self.END_DELAY, self._async_end_reading)

    async def _async_end_reading(self, _now) -> None:
        """Read the equipments at the end of a mode, with their measures of the day."""
        self._end_unsub = None
        self._read_whole_day = True
        await self.async_refresh()

    def async_cancel_end_reading(self) -> None:
        """Cancel the reading planned at the end of a mode."""
        if self._end_unsub is not None:
            self._end_unsub()
            self._end_unsub = None

    async def async_command(self, equipment_id, mode, seconds=None) -> None:
        """Pilot an equipment, then read it again to show its new state.

        As ecojoko asks, a command is sent only when it changes the mode (no
        new forced mode while forced), a minute at least after the last one
        to the same equipment, and never sent again by itself after a
        failure. It is read again even when the command failed: ecojoko may
        have applied it without answering in time.
        """
        equipment_id = str(equipment_id)
        now = time.monotonic()
        last = self._last_commands.get(equipment_id)
        if last is not None and now - last < CONF_API_COMMAND_SPACING:
            raise ServiceValidationError(
                translation_domain=DOMAIN,
                translation_key="command_too_soon",
                translation_placeholders={
                    "seconds": str(math.ceil(CONF_API_COMMAND_SPACING - (now - last)))},
            )
        state = ((self.data or {}).get(equipment_id) or {}).get("state") or {}
        if state.get("mode") is not None and state["mode"] == mode:
            raise ServiceValidationError(
                translation_domain=DOMAIN, translation_key="command_no_change")
        self._last_commands[equipment_id] = now
        try:
            await self.client.async_send_equipment_command(equipment_id, mode, seconds)
        except LittleMonkeyApiClientError as exception:
            raise HomeAssistantError(
                translation_domain=DOMAIN,
                translation_key="command_failed",
                translation_placeholders={"error": str(exception)},
            ) from exception
        finally:
            self._read_whole_day = True
            await self.async_refresh()
