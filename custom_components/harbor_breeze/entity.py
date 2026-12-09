"""Common entity for the Harbor Breeze RF integration."""

import logging

from homeassistant.components.radio_frequency import (
    RadioFrequencyCommand,
    RadioFrequencyTransmitterConsumerEntity,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_ADDRESS
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.device_registry import DeviceInfo

from .const import CONF_TRANSMITTER, DOMAIN

_LOGGER = logging.getLogger(__name__)


class HarborBreezeEntity(RadioFrequencyTransmitterConsumerEntity):
    """Harbor Breeze base entity."""

    _attr_assumed_state = True
    _attr_has_entity_name = True

    def __init__(self, entry: ConfigEntry) -> None:
        """Initialize the entity."""
        # The transmitter is stored as a registry UUID so it survives renames.
        self._transmitter: str = entry.data[CONF_TRANSMITTER]
        self._address: int = entry.data[CONF_ADDRESS]
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            manufacturer="Harbor Breeze",
            model="A25 Fan",
        )

    async def async_added_to_hass(self) -> None:
        """Resolve the transmitter entity and track its availability."""
        entity_id = er.async_resolve_entity_id(
            er.async_get(self.hass), self._transmitter
        )
        if entity_id is None:
            _LOGGER.warning(
                "Transmitter %s used by %s is no longer in the entity registry",
                self._transmitter,
                self.entity_id,
            )
            self._attr_available = False
            return

        self._rf_transmitter_entity_id = entity_id
        await super().async_added_to_hass()

    async def _async_send(self, command: RadioFrequencyCommand) -> None:
        """Send a command through the configured radio frequency transmitter."""
        await self._send_command(command)
