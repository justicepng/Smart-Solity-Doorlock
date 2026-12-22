"""Sensor platform for Smart Solity (battery + last access)."""
from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
import logging
import re
import time
from typing import Any

from homeassistant.components import bluetooth
from homeassistant.components.sensor import (
    RestoreSensor,
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import (
    PERCENTAGE,
    SIGNAL_STRENGTH_DECIBELS_MILLIWATT,
    EntityCategory,
)
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.event import async_track_time_change
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from homeassistant.util import dt as dt_util

from . import SolityConfigEntry
from .const import (
    CONF_BLE_MAC,
    CONF_DEVICE_ID,
    CONF_NICKNAME,
    DOMAIN,
    MANUFACTURER,
    METHOD_MAP,
    MODEL,
    OPEN_LOG_CODES,
    format_access_log,
    get_face_map,
)
from .coordinator import SolityLogCoordinator, SolityStatusCoordinator

_LOGGER = logging.getLogger(__name__)

MOTOR_SAG_SECONDS = 12.0
MAX_TODAY_ENTRIES = 100
KST = timezone(timedelta(hours=9))


def _as_int(value: Any) -> int | None:
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def _parse_log_datetime(dt_str: str | None) -> datetime | None:
    """Parse 'YYYY-MM-DD HH:MM:SS' (KST) into an aware datetime."""
    if not dt_str:
        return None
    dt_obj = dt_util.parse_datetime(dt_str)
    if dt_obj is None:
        return None
    if dt_obj.tzinfo is None:
        tz = dt_util.DEFAULT_TIME_ZONE or KST
        dt_obj = dt_obj.replace(tzinfo=tz)
    return dt_obj


@dataclass(frozen=True, kw_only=True)
class SolityDiagnosticSensorDescription(SensorEntityDescription):
    """Describes a diagnostic status sensor derived from coordinator.data."""

    value_fn: Callable[[dict[str, Any]], int | None]


DIAGNOSTIC_SENSORS: tuple[SolityDiagnosticSensorDescription, ...] = (
    SolityDiagnosticSensorDescription(
        key="count_card",
        translation_key="count_card",
        icon="mdi:card-account-details",
        state_class=SensorStateClass.MEASUREMENT,
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda d: _as_int(d.get("cardCount") if d.get("cardCount") is not None else d.get("countCard")),
    ),
    SolityDiagnosticSensorDescription(
        key="count_password",
        translation_key="count_password",
        icon="mdi:dialpad",
        state_class=SensorStateClass.MEASUREMENT,
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda d: _as_int(d.get("passwordCount") if d.get("passwordCount") is not None else d.get("pwInfo")),
    ),
    SolityDiagnosticSensorDescription(
        key="count_fingerprint",
        translation_key="count_fingerprint",
        icon="mdi:fingerprint",
        state_class=SensorStateClass.MEASUREMENT,
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda d: _as_int(d.get("fingerPrintCount") if d.get("fingerPrintCount") is not None else d.get("countFingerprint")),
    ),
    SolityDiagnosticSensorDescription(
        key="system_mode",
        translation_key="system_mode",
        icon="mdi:cog",
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda d: _as_int(d.get("systemMode")),
    ),
    SolityDiagnosticSensorDescription(
        key="sub_latch",
        translation_key="sub_latch",
        icon="mdi:gesture-tap-button",
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda d: _as_int(d.get("subLatch")),
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: SolityConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up the Solity sensors."""
    data = entry.runtime_data
    entities: list[SensorEntity] = [
        SolityBatterySensor(data.status, data.log, entry),
        SolityLastAccessSensor(data.log, entry),
        SolityLastAccessTimeSensor(data.log, entry),
        SolityTodayAccessSensor(data.log, entry),
        SolityRssiSensor(hass, data.status, entry),
    ]
    for desc in DIAGNOSTIC_SENSORS:
        entities.append(SolityDiagnosticSensor(data.status, entry, desc))
    async_add_entities(entities)


def _device_info(entry: SolityConfigEntry) -> DeviceInfo:
    device_id = entry.data[CONF_DEVICE_ID]
    return DeviceInfo(
        identifiers={(DOMAIN, device_id)},
        name=entry.data.get(CONF_NICKNAME) or "Solity Doorlock",
        manufacturer=MANUFACTURER,
        model=MODEL,
    )


class SolityBatterySensor(CoordinatorEntity[SolityStatusCoordinator], RestoreSensor):
    """Battery level reported by the door lock."""

    _attr_has_entity_name = True
    _attr_translation_key = "battery"
    _attr_device_class = SensorDeviceClass.BATTERY
    _attr_native_unit_of_measurement = PERCENTAGE
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(
        self,
        coordinator: SolityStatusCoordinator,
        log_coord: SolityLogCoordinator,
        entry: SolityConfigEntry,
    ) -> None:
        super().__init__(coordinator)
        self._log_coord = log_coord
        self._attr_unique_id = f"{entry.data[CONF_DEVICE_ID]}_battery"
        self._attr_device_info = _device_info(entry)
        self._restored_battery: int | None = None

    @property
    def available(self) -> bool:
        """Keep available as long as we have a restored value or log coordinator is ok."""
        if self._restored_battery is not None:
            return True
        return self._log_coord.last_update_success

    async def async_added_to_hass(self) -> None:
        """Handle entity which will be added."""
        await super().async_added_to_hass()
        if (last_state := await self.async_get_last_sensor_data()) is not None:
            try:
                if last_state.native_value is not None:
                    self._restored_battery = int(last_state.native_value)
            except (ValueError, TypeError):
                pass

    @property
    def native_value(self) -> int | None:
        value = (self.coordinator.data or {}).get("battery")
        if value is not None:
            try:
                parsed = int(value)
                # Motor sag compensation: ignore transient low voltage right after lock/unlock
                if (
                    self._restored_battery is not None
                    and parsed < self._restored_battery
                    and (time.monotonic() - self.coordinator.last_motor_at) < MOTOR_SAG_SECONDS
                ):
                    return self._restored_battery
                self._restored_battery = parsed
                return parsed
            except (ValueError, TypeError):
                pass
        return self._restored_battery


class SolityLastAccessSensor(CoordinatorEntity[SolityLogCoordinator], SensorEntity):
    """Most recent access-log entry (who / how / when)."""

    _attr_has_entity_name = True
    _attr_translation_key = "last_access"
    _attr_icon = "mdi:history"

    def __init__(self, coordinator: SolityLogCoordinator, entry: SolityConfigEntry) -> None:
        super().__init__(coordinator)
        self._entry = entry
        self._attr_unique_id = f"{entry.data[CONF_DEVICE_ID]}_last_access"
        self._attr_device_info = _device_info(entry)

    @property
    def _latest(self) -> dict | None:
        logs = self.coordinator.data or []
        return logs[0] if logs else None

    @property
    def _face_map(self) -> dict[str, str]:
        server_map = self._entry.runtime_data.status.face_nicknames if hasattr(self._entry, "runtime_data") and self._entry.runtime_data else None
        return get_face_map(self._entry.options, server_map)


    @property
    def native_value(self) -> str | None:
        entry = self._latest
        if not entry:
            return None
        parsed = format_access_log(entry, self._face_map)
        msg = parsed.get("message")

        # Format time suffix if datetime is available (e.g. " (19:01)")
        time_suffix = ""
        dt_str = entry.get("logDateTime")
        if dt_str and len(dt_str) >= 16 and ":" in dt_str[11:16]:
            time_suffix = f" ({dt_str[11:16]})"

        if msg:
            has_time = bool(re.search(r"\(\d{2}:\d{2}\)\s*$", msg))
            val = f"{msg}{time_suffix}" if (time_suffix and not has_time) else msg
            return val[:255]

        who = parsed.get("who") or ""
        method_name = parsed.get("method") or ""
        if who and method_name:
            val = f"{who} ({method_name}){time_suffix}"
            return val[:255]
        if who or method_name:
            base = who or method_name
            val = f"{base}{time_suffix}"
            return val[:255]
        return None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        entry = self._latest or {}
        parsed = format_access_log(entry, self._face_map)

        return {
            "datetime": entry.get("logDateTime"),
            "who": parsed["who"],
            "method": parsed["method"],
            "method_code": parsed["method_code"],
            "direction": parsed["direction"],
            "log_type": entry.get("logType"),
            "log_code": entry.get("logCode"),
            "message": parsed["message"],
        }


class SolityLastAccessTimeSensor(CoordinatorEntity[SolityLogCoordinator], RestoreSensor):
    """Timestamp of the most recent door open event."""

    _attr_has_entity_name = True
    _attr_translation_key = "last_access_time"
    _attr_device_class = SensorDeviceClass.TIMESTAMP
    _attr_icon = "mdi:door-open"

    def __init__(self, coordinator: SolityLogCoordinator, entry: SolityConfigEntry) -> None:
        super().__init__(coordinator)
        self._entry = entry
        self._attr_unique_id = f"{entry.data[CONF_DEVICE_ID]}_last_access_time"
        self._attr_device_info = _device_info(entry)
        self._attr_native_value: datetime | None = None
        self._attr_extra_state_attributes: dict[str, Any] = {}

    @property
    def _face_map(self) -> dict[str, str]:
        server_map = (
            self._entry.runtime_data.status.face_nicknames
            if hasattr(self._entry, "runtime_data") and self._entry.runtime_data
            else None
        )
        return get_face_map(self._entry.options, server_map)

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        last_data = await self.async_get_last_sensor_data()
        if last_data is not None and last_data.native_value is not None:
            val = last_data.native_value
            if isinstance(val, str):
                val = dt_util.parse_datetime(val)
            if isinstance(val, datetime):
                if val.tzinfo is None:
                    val = val.replace(tzinfo=dt_util.DEFAULT_TIME_ZONE or KST)
                self._attr_native_value = val
        last_state = await self.async_get_last_state()
        if last_state is not None:
            self._attr_extra_state_attributes = {
                k: v
                for k, v in last_state.attributes.items()
                if k in ("datetime", "who", "method", "method_code", "direction", "message")
            }
        self._sync_from_logs()

    @callback
    def _handle_coordinator_update(self) -> None:
        self._sync_from_logs()
        super()._handle_coordinator_update()

    @callback
    def _sync_from_logs(self) -> None:
        logs = self.coordinator.data or []
        for entry in logs:
            if str(entry.get("logCode")) not in OPEN_LOG_CODES:
                continue
            dt_obj = _parse_log_datetime(entry.get("logDateTime"))
            if dt_obj is None:
                continue
            if self._attr_native_value is not None and dt_util.as_utc(dt_obj) < dt_util.as_utc(self._attr_native_value):
                break
            parsed = format_access_log(entry, self._face_map)
            self._attr_native_value = dt_obj
            self._attr_extra_state_attributes = {
                "datetime": entry.get("logDateTime"),
                "who": parsed["who"],
                "method": parsed["method"],
                "method_code": parsed["method_code"],
                "direction": parsed["direction"],
                "message": parsed["message"],
            }
            break


class SolityTodayAccessSensor(CoordinatorEntity[SolityLogCoordinator], RestoreSensor):
    """Today's open count with a reverse-chronological list in ``entries``."""

    _attr_has_entity_name = True
    _attr_translation_key = "today_access"
    _attr_icon = "mdi:format-list-bulleted"
    _attr_native_unit_of_measurement = "건"

    def __init__(self, coordinator: SolityLogCoordinator, entry: SolityConfigEntry) -> None:
        super().__init__(coordinator)
        self._entry = entry
        self._attr_unique_id = f"{entry.data[CONF_DEVICE_ID]}_today_access"
        self._attr_device_info = _device_info(entry)
        self._day = dt_util.now().date()
        self._entries: list[str] = []
        self._last_attrs: dict[str, Any] = {}

    @property
    def _face_map(self) -> dict[str, str]:
        server_map = (
            self._entry.runtime_data.status.face_nicknames
            if hasattr(self._entry, "runtime_data") and self._entry.runtime_data
            else None
        )
        return get_face_map(self._entry.options, server_map)

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        last = await self.async_get_last_state()
        if last is not None:
            day = last.attributes.get("date")
            entries = last.attributes.get("entries")
            if day == self._day.isoformat() and isinstance(entries, list):
                self._entries = [str(e) for e in entries][:MAX_TODAY_ENTRIES]
            self._last_attrs = {
                k: v
                for k, v in last.attributes.items()
                if k in ("datetime", "who", "method", "method_code", "direction", "message")
            }
        self._sync_from_logs()
        self.async_on_remove(
            async_track_time_change(self.hass, self._midnight, hour=0, minute=0, second=0)
        )

    @callback
    def _midnight(self, _now: Any) -> None:
        self._day = dt_util.now().date()
        self._entries = []
        self._update_state_fields()
        self.async_write_ha_state()

    @callback
    def _handle_coordinator_update(self) -> None:
        self._sync_from_logs()
        super()._handle_coordinator_update()

    @callback
    def _sync_from_logs(self) -> None:
        today = dt_util.now().date()
        if today != self._day:
            self._day = today
            self._entries = []

        logs = self.coordinator.data or []
        face_map = self._face_map
        newest_open_attrs: dict[str, Any] | None = None

        for entry in logs:
            if entry.get("ble_fallback"):
                continue
            if str(entry.get("logCode")) not in OPEN_LOG_CODES:
                continue
            dt_obj = _parse_log_datetime(entry.get("logDateTime"))
            if dt_obj is None:
                continue
            local_dt = dt_util.as_local(dt_obj)
            if local_dt.date() != self._day:
                continue

            parsed = format_access_log(entry, face_map)
            who = parsed.get("who") or ""
            method = parsed.get("method") or ""
            if who and method and who != method:
                summary = f"{who} ({method})"
            else:
                summary = who or method or "열림"

            line = f"{local_dt.strftime('%H:%M:%S')} {summary}"
            if line not in self._entries:
                self._entries.append(line)

            if newest_open_attrs is None:
                newest_open_attrs = {
                    "datetime": entry.get("logDateTime"),
                    "who": parsed["who"],
                    "method": parsed["method"],
                    "method_code": parsed["method_code"],
                    "direction": parsed["direction"],
                    "message": parsed["message"],
                }

        self._entries.sort(reverse=True)
        del self._entries[MAX_TODAY_ENTRIES:]
        if newest_open_attrs is not None:
            self._last_attrs = newest_open_attrs
        self._update_state_fields()

    def _update_state_fields(self) -> None:
        self._attr_native_value = len(self._entries)
        self._attr_extra_state_attributes = {
            "date": self._day.isoformat(),
            "entries": list(self._entries),
            **self._last_attrs,
        }


class SolityRssiSensor(CoordinatorEntity[SolityStatusCoordinator], SensorEntity):
    """Bluetooth signal strength (RSSI) seen by HA Bluetooth proxies."""

    _attr_has_entity_name = True
    _attr_translation_key = "rssi"
    _attr_device_class = SensorDeviceClass.SIGNAL_STRENGTH
    _attr_native_unit_of_measurement = SIGNAL_STRENGTH_DECIBELS_MILLIWATT
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(
        self,
        hass: HomeAssistant,
        coordinator: SolityStatusCoordinator,
        entry: SolityConfigEntry,
    ) -> None:
        super().__init__(coordinator)
        self._hass = hass
        self._entry = entry
        self._attr_unique_id = f"{entry.data[CONF_DEVICE_ID]}_rssi"
        self._attr_device_info = _device_info(entry)
        self._last_rssi: int | None = None
        self._last_update_ts: float = 0.0

    def _get_mac(self) -> str:
        raw = self._entry.options.get(CONF_BLE_MAC) or self.coordinator.ble_mac or ""
        return raw.upper().strip()

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        mac = self._get_mac()
        if not mac:
            return

        @callback
        def _on_ble_adv(service_info: bluetooth.BluetoothServiceInfoBleak, _change: Any) -> None:
            rssi = service_info.rssi
            now = time.monotonic()
            if (
                self._last_rssi is None
                or abs(rssi - self._last_rssi) >= 2
                or (now - self._last_update_ts) >= 15.0
            ):
                self._last_rssi = rssi
                self._last_update_ts = now
                self.async_write_ha_state()

        for m in {mac.upper(), mac.lower()}:
            try:
                self.async_on_remove(
                    bluetooth.async_register_callback(
                        self._hass,
                        _on_ble_adv,
                        {"address": m, "connectable": False},
                        bluetooth.BluetoothScanningMode.ACTIVE,
                    )
                )
            except Exception as err:
                _LOGGER.debug("Could not register RSSI callback for %s: %s", m, err)

    @property
    def native_value(self) -> int | None:
        mac = self._get_mac()
        if not mac or not hasattr(bluetooth, "async_last_service_info"):
            return self._last_rssi
        info = bluetooth.async_last_service_info(self._hass, mac, connectable=False)
        if info is None:
            info = bluetooth.async_last_service_info(self._hass, mac, connectable=True)
        if info is not None:
            self._last_rssi = info.rssi
        return self._last_rssi


class SolityDiagnosticSensor(CoordinatorEntity[SolityStatusCoordinator], SensorEntity):
    """Diagnostic status sensor populated from existing status coordinator data."""

    _attr_has_entity_name = True
    entity_description: SolityDiagnosticSensorDescription

    def __init__(
        self,
        coordinator: SolityStatusCoordinator,
        entry: SolityConfigEntry,
        description: SolityDiagnosticSensorDescription,
    ) -> None:
        super().__init__(coordinator)
        self.entity_description = description
        self._attr_unique_id = f"{entry.data[CONF_DEVICE_ID]}_{description.key}"
        self._attr_device_info = _device_info(entry)

    @property
    def native_value(self) -> int | None:
        data = self.coordinator.data
        if not data:
            return None
        return self.entity_description.value_fn(data)
