"""Light platform for the Harbor Breeze RF integration."""

from typing import Any

from homeassistant.components.light import ColorMode, LightEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import STATE_ON
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.restore_state import RestoreEntity

from .const import DATA_ENTITIES, DOMAIN
from .entity import HarborBreezeEntity


async def async_setup_entry(
    hass: HomeAssistant,
    config_entry: ConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the Harbor Breeze RF light platform."""
    async_add_entities([HarborBreezeLight(config_entry)])


class HarborBreezeLight(HarborBreezeEntity, LightEntity, RestoreEntity):
    """Harbor Breeze RF fan light toggled via a single RF press."""

    _attr_color_mode = ColorMode.ONOFF
    _attr_supported_color_modes = {ColorMode.ONOFF}
    _attr_translation_key = "light"
    _kind = "light"

    def _assumed_is_on(self) -> bool:
        """Return the assumed on/off state of the light."""
        return bool(self._attr_is_on)

    def __init__(self, entry: ConfigEntry) -> None:
        """Initialize the light."""
        super().__init__(entry)
        self._attr_unique_id = entry.entry_id
        self._attr_is_on = False

    async def async_added_to_hass(self) -> None:
        """Restore the last known on/off state, then apply power corrections."""
        await super().async_added_to_hass()
        if (last_state := await self.async_get_last_state()) is not None:
            self._attr_is_on = last_state.state == STATE_ON
        self._restored = True
        self._async_apply_current_power_state()
        # The fan may have been added first and blocked its fan-on
        # inference on this light not being restored yet; re-evaluate it now.
        for entity in list(self.hass.data.get(DATA_ENTITIES, {}).values()):
            if entity is not self and entity._entry_id == self._entry_id:
                entity._async_apply_current_power_state()

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Turn the light on by sending the toggle command."""
        async with self._command_lock:
            await self._async_set_is_on(True)

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Turn the light off by sending the toggle command."""
        async with self._command_lock:
            await self._async_set_is_on(False)

    async def _async_set_is_on(self, is_on: bool) -> None:
        """Toggle the light to ``is_on``. Caller must hold ``_command_lock``."""
        # The remote only has a toggle, so repeated calls must not flip it back.
        if self._attr_is_on == is_on:
            return
        await self._async_transmit(self._commands.light)
        self._attr_is_on = is_on
        self.async_write_ha_state()

    def validate_sync_state(
        self,
        *,
        state: str,
        percentage: int | None = None,
        direction: str | None = None,
        preset_mode: str | None = None,
    ) -> None:
        """Raise if any fan-only sync field is given."""
        if percentage is not None or direction is not None or preset_mode is not None:
            raise ServiceValidationError(
                translation_domain=DOMAIN,
                translation_key="light_only_supports_state",
                translation_placeholders={"entity_id": self.entity_id},
            )

    async def async_sync_state(
        self,
        *,
        state: str,
        percentage: int | None = None,
        direction: str | None = None,
        preset_mode: str | None = None,
    ) -> None:
        """Set the assumed state without sending an RF command."""
        self.validate_sync_state(
            state=state,
            percentage=percentage,
            direction=direction,
            preset_mode=preset_mode,
        )
        async with self._command_lock:
            await self._async_sync_state_locked(state=state)

    async def _async_sync_state_locked(
        self,
        *,
        state: str,
        percentage: int | None = None,
        direction: str | None = None,
        preset_mode: str | None = None,
    ) -> None:
        """Apply a validated sync. Caller must hold ``_command_lock``."""
        self._attr_is_on = state == STATE_ON
        self.async_write_ha_state()
