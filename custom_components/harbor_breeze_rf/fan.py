"""Fan platform for the Harbor Breeze RF integration."""

import math
from typing import Any

from homeassistant.components.fan import (
    DIRECTION_FORWARD,
    FanEntity,
    FanEntityFeature,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import STATE_ON
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.restore_state import RestoreEntity
from homeassistant.util.percentage import (
    percentage_to_ranged_value,
    ranged_value_to_percentage,
)

from .const import DOMAIN, PRESET_MODE_BREEZE
from .entity import HarborBreezeEntity

_SPEED_RANGE = (1, 6)


async def async_setup_entry(
    hass: HomeAssistant,
    config_entry: ConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the Harbor Breeze RF fan platform."""
    async_add_entities([HarborBreezeFan(config_entry)])


class HarborBreezeFan(HarborBreezeEntity, FanEntity, RestoreEntity):
    """Harbor Breeze RF ceiling fan."""

    _attr_name = None
    _attr_speed_count = 6
    _kind = "fan"

    def _assumed_is_on(self) -> bool:
        """Return the assumed on/off state of the fan."""
        return self._is_on

    def __init__(self, entry: ConfigEntry) -> None:
        """Initialize the fan."""
        super().__init__(entry)
        self._attr_unique_id = entry.entry_id
        supported_features = (
            FanEntityFeature.TURN_ON
            | FanEntityFeature.TURN_OFF
            | FanEntityFeature.SET_SPEED
        )
        if self._commands.blow is not None:
            supported_features |= FanEntityFeature.DIRECTION
        if self._commands.breeze is not None:
            supported_features |= FanEntityFeature.PRESET_MODE
            self._attr_preset_modes = [PRESET_MODE_BREEZE]
        self._attr_supported_features = supported_features
        self._is_on = False
        self._percentage: int | None = None
        self._direction: str | None = DIRECTION_FORWARD
        self._preset_mode: str | None = None

    @property
    def is_on(self) -> bool:
        """Return True if fan is on."""
        return self._is_on

    @property
    def percentage(self) -> int | None:
        """Return the current speed percentage."""
        if not self._is_on:
            return 0
        if self._preset_mode is not None:
            return None
        return self._percentage

    @property
    def current_direction(self) -> str | None:
        """Return the current direction."""
        return self._direction

    @property
    def preset_mode(self) -> str | None:
        """Return the current preset mode."""
        return self._preset_mode

    async def async_added_to_hass(self) -> None:
        """Restore the last known state, then apply any power correction."""
        await super().async_added_to_hass()
        if (last_state := await self.async_get_last_state()) is not None:
            self._is_on = last_state.state == STATE_ON
            self._percentage = last_state.attributes.get("percentage")
            if self._commands.blow is not None:
                self._direction = last_state.attributes.get(
                    "direction", DIRECTION_FORWARD
                )
            preset_mode = last_state.attributes.get("preset_mode")
            if preset_mode in (self._attr_preset_modes or []):
                self._preset_mode = preset_mode
        self._restored = True
        self._async_apply_current_power_state()

    async def async_turn_on(
        self,
        percentage: int | None = None,
        preset_mode: str | None = None,
        **kwargs: Any,
    ) -> None:
        """Turn on the fan."""
        async with self._command_lock:
            if preset_mode is not None:
                await self._async_set_preset_mode(preset_mode)
                return

            if percentage is not None:
                if percentage == 0:
                    await self._async_turn_off()
                    return
                await self._async_set_speed(percentage)
                return

            if self._preset_mode is not None:
                await self._async_set_preset_mode(self._preset_mode)
                return

            await self._async_set_speed(self._percentage or 50)

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Turn the fan off."""
        async with self._command_lock:
            await self._async_turn_off()

    async def _async_turn_off(self) -> None:
        """Turn the fan off. Caller must hold ``_command_lock``."""
        # POWER is a toggle, so only send it when the fan is assumed on.
        if not self._is_on:
            return
        await self._async_transmit(self._commands.power)
        self._is_on = False
        self.async_write_ha_state()

    async def async_set_percentage(self, percentage: int) -> None:
        """Set the speed percentage of the fan."""
        async with self._command_lock:
            if percentage == 0:
                await self._async_turn_off()
                return
            await self._async_set_speed(percentage)

    async def async_set_preset_mode(self, preset_mode: str) -> None:
        """Set the preset mode of the fan."""
        async with self._command_lock:
            await self._async_set_preset_mode(preset_mode)

    async def async_set_direction(self, direction: str) -> None:
        """Set the direction of the fan."""
        async with self._command_lock:
            command = (
                self._commands.blow
                if direction == DIRECTION_FORWARD
                else self._commands.suck
            )
            if command is None:
                raise ServiceValidationError(
                    translation_domain=DOMAIN,
                    translation_key="direction_not_supported",
                    translation_placeholders={"entity_id": self.entity_id},
                )
            await self._async_transmit(command)
            self._direction = direction
            self.async_write_ha_state()

    def validate_sync_state(
        self,
        *,
        state: str,
        percentage: int | None = None,
        direction: str | None = None,
        preset_mode: str | None = None,
    ) -> None:
        """Raise if this fan variant lacks the synced direction/preset."""
        if direction is not None and self._commands.blow is None:
            raise ServiceValidationError(
                translation_domain=DOMAIN,
                translation_key="direction_not_supported",
                translation_placeholders={"entity_id": self.entity_id},
            )
        if preset_mode is not None and self._commands.breeze is None:
            raise ServiceValidationError(
                translation_domain=DOMAIN,
                translation_key="invalid_preset_mode",
                translation_placeholders={"preset_mode": preset_mode},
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
            await self._async_sync_state_locked(
                state=state,
                percentage=percentage,
                direction=direction,
                preset_mode=preset_mode,
            )

    async def _async_sync_state_locked(
        self,
        *,
        state: str,
        percentage: int | None = None,
        direction: str | None = None,
        preset_mode: str | None = None,
    ) -> None:
        """Apply a validated sync. Caller must hold ``_command_lock``."""
        self._is_on = state == STATE_ON
        if percentage is not None:
            self._percentage = percentage
            self._preset_mode = None
        if direction is not None:
            self._direction = direction
        if preset_mode is not None:
            self._preset_mode = preset_mode
        self.async_write_ha_state()

    async def _async_set_speed(self, percentage: int) -> None:
        """Send the speed button. Caller must hold ``_command_lock``."""
        level = math.ceil(percentage_to_ranged_value(_SPEED_RANGE, percentage))
        await self._async_transmit(self._commands.speeds[level - 1])
        self._percentage = ranged_value_to_percentage(_SPEED_RANGE, level)
        self._preset_mode = None
        self._is_on = True
        self.async_write_ha_state()

    async def _async_set_preset_mode(self, preset_mode: str) -> None:
        """Send preset button unless already in it. Caller holds the lock."""
        breeze = self._commands.breeze
        if breeze is None or preset_mode != PRESET_MODE_BREEZE:
            raise ServiceValidationError(
                translation_domain=DOMAIN,
                translation_key="invalid_preset_mode",
                translation_placeholders={"preset_mode": preset_mode},
            )
        # BREEZE is a toggle, so resending it while already in the preset turns it off.
        if not self._is_on or self._preset_mode != preset_mode:
            await self._async_transmit(breeze)
        self._preset_mode = preset_mode
        self._is_on = True
        self.async_write_ha_state()
