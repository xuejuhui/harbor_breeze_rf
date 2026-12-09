"""Common entity for the Harbor Breeze RF integration."""

import logging
from abc import abstractmethod

from homeassistant.components.radio_frequency import (
    RadioFrequencyCommand,
    RadioFrequencyTransmitterConsumerEntity,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_ADDRESS
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.device_registry import DeviceInfo
from rf_protocols.codes.harbor_breeze.a25 import HarborBreezeA25Command

from .codes import COMMANDS_BY_MODEL, HarborBreezeCommands
from .const import (
    CONF_MODEL,
    CONF_TRANSMITTER,
    DATA_ENTITIES,
    DEFAULT_MODEL,
    DOMAIN,
)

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
        self._commands: HarborBreezeCommands = COMMANDS_BY_MODEL.get(
            entry.data.get(CONF_MODEL, DEFAULT_MODEL),
            COMMANDS_BY_MODEL[DEFAULT_MODEL],
        )
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            manufacturer="Harbor Breeze",
            model="A25 Fan",
        )

    async def async_added_to_hass(self) -> None:
        """Resolve the transmitter entity and track its availability."""
        self.hass.data.setdefault(DATA_ENTITIES, {})[self.entity_id] = self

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

    async def async_will_remove_from_hass(self) -> None:
        """Stop tracking the entity for the sync service."""
        entities: dict[str, HarborBreezeEntity] | None = self.hass.data.get(
            DATA_ENTITIES
        )
        if entities is not None:
            entities.pop(self.entity_id, None)
        await super().async_will_remove_from_hass()

    async def _async_send(self, command: RadioFrequencyCommand) -> None:
        """Send a command through the configured radio frequency transmitter."""
        await self._send_command(command)

    async def _async_transmit(self, command: int) -> None:
        """Send a 6-bit command value to the configured receiver address."""
        await self._async_send(
            HarborBreezeA25Command(address=self._address, command=command)
        )

    @abstractmethod
    async def async_sync_state(
        self,
        *,
        state: str,
        percentage: int | None = None,
        direction: str | None = None,
        preset_mode: str | None = None,
    ) -> None:
        """Set the assumed state without sending an RF command."""
