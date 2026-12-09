"""Light platform for the Harbor Breeze RF integration."""

from typing import Any

from homeassistant.components.light import ColorMode, LightEntity
from homeassistant.components.radio_frequency import async_send_command
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import STATE_ON
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.restore_state import RestoreEntity
from rf_protocols.codes.harbor_breeze.a25 import (
    HarborBreezeA25Button,
    HarborBreezeA25Command,
)

from .entity import HarborBreezeEntity

PARALLEL_UPDATES = 1


async def async_setup_entry(
    hass: HomeAssistant,
    config_entry: ConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the Harbor Breeze light platform."""
    async_add_entities([HarborBreezeLight(config_entry)])


class HarborBreezeLight(HarborBreezeEntity, LightEntity, RestoreEntity):
    """Harbor Breeze fan light toggled via a single RF press."""

    _attr_color_mode = ColorMode.ONOFF
    _attr_supported_color_modes = {ColorMode.ONOFF}
    _attr_translation_key = "light"

    def __init__(self, entry: ConfigEntry) -> None:
        """Initialize the light."""
        super().__init__(entry)
        self._attr_unique_id = entry.entry_id
        self._attr_is_on = False

    async def async_added_to_hass(self) -> None:
        """Restore the last known on/off state."""
        await super().async_added_to_hass()
        if (last_state := await self.async_get_last_state()) is not None:
            self._attr_is_on = last_state.state == STATE_ON

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Turn the light on by sending the toggle command."""
        await self._async_send_light()
        self._attr_is_on = True
        self.async_write_ha_state()

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Turn the light off by sending the toggle command."""
        await self._async_send_light()
        self._attr_is_on = False
        self.async_write_ha_state()

    async def _async_send_light(self) -> None:
        """Send the light toggle command via the configured transmitter."""
        command = HarborBreezeA25Command(
            address=self._address,
            command=HarborBreezeA25Button.LIGHT,
        )
        await async_send_command(
            self.hass,
            self._transmitter,
            command,
            context=self._context,
        )
