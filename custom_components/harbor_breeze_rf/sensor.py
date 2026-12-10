"""Sensor platform for the Harbor Breeze RF integration."""

import logging
import math

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorStateClass,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import (
    ATTR_UNIT_OF_MEASUREMENT,
    STATE_UNAVAILABLE,
    STATE_UNKNOWN,
    EntityCategory,
    UnitOfPower,
)
from homeassistant.core import HomeAssistant, State, callback
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.util.unit_conversion import PowerConverter

from .const import CONF_POWER_SENSOR, DOMAIN
from .entity import async_track_power_sensor

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(
    hass: HomeAssistant,
    config_entry: ConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the Harbor Breeze RF power sensor platform."""
    if CONF_POWER_SENSOR not in config_entry.data:
        return
    async_add_entities([HarborBreezePowerSensor(config_entry)])


class HarborBreezePowerSensor(SensorEntity):
    """Diagnostic sensor mirroring the selected fan power sensor's wattage.

    Shown in the Diagnostics section of the fan's device page so users can
    see at a glance which sensor is wired up and what it currently reads.
    """

    _attr_has_entity_name = True
    _attr_should_poll = False
    _attr_translation_key = "power"
    _attr_device_class = SensorDeviceClass.POWER
    _attr_native_unit_of_measurement = UnitOfPower.WATT
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(self, entry: ConfigEntry) -> None:
        """Initialize the power sensor."""
        self._power_sensor_uuid: str = entry.data[CONF_POWER_SENSOR]
        self._source_entity_id: str | None = None
        self._attr_unique_id = f"{entry.entry_id}_power"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            manufacturer="Harbor Breeze",
            model="A25 Fan",
        )

    @property
    def extra_state_attributes(self) -> dict[str, str | None]:
        """Return the source sensor entity for the device page."""
        return {"power_sensor": self._source_entity_id}

    async def async_added_to_hass(self) -> None:
        """Track the source power sensor and mirror its current reading."""
        self._source_entity_id = er.async_resolve_entity_id(
            er.async_get(self.hass), self._power_sensor_uuid
        )
        if self._source_entity_id is None:
            _LOGGER.warning(
                "Power sensor %s used by %s is no longer in the entity registry",
                self._power_sensor_uuid,
                self.entity_id,
            )
            self._attr_available = False
            return

        self.async_on_remove(
            async_track_power_sensor(
                self.hass, self._power_sensor_uuid, self._async_sync_from_source
            )
        )
        self._async_sync_from_source(self.hass.states.get(self._source_entity_id))

    @callback
    def _async_sync_from_source(self, source_state: State | None) -> None:
        """Mirror a reading from the source power sensor."""
        # The tracked entity_id can change on rename; refresh for attributes.
        self._source_entity_id = er.async_resolve_entity_id(
            er.async_get(self.hass), self._power_sensor_uuid
        )
        if source_state is None or source_state.state in (
            STATE_UNAVAILABLE,
            STATE_UNKNOWN,
        ):
            self._attr_available = False
            self.async_write_ha_state()
            return
        try:
            watts = float(source_state.state)
        except TypeError, ValueError:
            self._attr_available = False
            self.async_write_ha_state()
            return
        unit = source_state.attributes.get(ATTR_UNIT_OF_MEASUREMENT)
        if unit is not None:
            try:
                watts = PowerConverter.convert(watts, unit, UnitOfPower.WATT)
            except ValueError:
                self._attr_available = False
                self.async_write_ha_state()
                return
        if not math.isfinite(watts):
            self._attr_available = False
            self.async_write_ha_state()
            return
        self._attr_native_value = watts
        self._attr_available = True
        # Attributes (source entity_id) may have changed after a rename.
        self.async_write_ha_state()
