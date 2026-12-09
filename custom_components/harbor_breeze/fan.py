"""Fan platform for the Harbor Breeze RF integration."""

import math
from typing import Any

from homeassistant.components.fan import (
    DIRECTION_FORWARD,
    DIRECTION_REVERSE,
    FanEntity,
    FanEntityFeature,
)
from homeassistant.components.radio_frequency import async_send_command
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import STATE_ON
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.restore_state import RestoreEntity
from homeassistant.util.percentage import (
    percentage_to_ranged_value,
    ranged_value_to_percentage,
)
from rf_protocols.codes.harbor_breeze.a25 import (
    HarborBreezeA25Button,
    HarborBreezeA25Command,
)

from .entity import HarborBreezeEntity

PARALLEL_UPDATES = 1

_SPEED_RANGE = (1, 6)

_LEVEL_TO_BUTTON = {
    1: HarborBreezeA25Button.FAN_1,
    2: HarborBreezeA25Button.FAN_2,
    3: HarborBreezeA25Button.FAN_3,
    4: HarborBreezeA25Button.FAN_4,
    5: HarborBreezeA25Button.FAN_5,
    6: HarborBreezeA25Button.FAN_6,
}


async def async_setup_entry(
    hass: HomeAssistant,
    config_entry: ConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the Harbor Breeze fan platform."""
    async_add_entities([HarborBreezeFan(config_entry)])


class HarborBreezeFan(HarborBreezeEntity, FanEntity, RestoreEntity):
    """Harbor Breeze RF ceiling fan."""

    _attr_name = None
    _attr_speed_count = 6
    _attr_supported_features = (
        FanEntityFeature.TURN_ON
        | FanEntityFeature.TURN_OFF
        | FanEntityFeature.SET_SPEED
        | FanEntityFeature.DIRECTION
        | FanEntityFeature.PRESET_MODE
    )
    _attr_preset_modes = ["breeze"]

    def __init__(self, entry: ConfigEntry) -> None:
        """Initialize the fan."""
        super().__init__(entry)
        self._attr_unique_id = entry.entry_id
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
        """Restore the last known state."""
        await super().async_added_to_hass()
        if (last_state := await self.async_get_last_state()) is not None:
            self._is_on = last_state.state == STATE_ON
            self._percentage = last_state.attributes.get("percentage")
            self._direction = last_state.attributes.get("direction", DIRECTION_FORWARD)
            self._preset_mode = last_state.attributes.get("preset_mode")

    async def async_turn_on(
        self,
        percentage: int | None = None,
        preset_mode: str | None = None,
        **kwargs: Any,
    ) -> None:
        """Turn on the fan."""
        if preset_mode == "breeze":
            await self._async_send_button(HarborBreezeA25Button.BREEZE)
            self._preset_mode = "breeze"
            self._is_on = True
        elif percentage is not None:
            if percentage == 0:
                await self.async_turn_off()
                return
            level = math.ceil(percentage_to_ranged_value(_SPEED_RANGE, percentage))
            button = _LEVEL_TO_BUTTON[level]
            await self._async_send_button(button)
            self._percentage = ranged_value_to_percentage(_SPEED_RANGE, level)
            self._preset_mode = None
            self._is_on = True
        elif self._preset_mode == "breeze":
            await self._async_send_button(HarborBreezeA25Button.BREEZE)
            self._is_on = True
        else:
            if not self._percentage:
                self._percentage = 50
            level = math.ceil(
                percentage_to_ranged_value(_SPEED_RANGE, self._percentage)
            )
            button = _LEVEL_TO_BUTTON[level]
            await self._async_send_button(button)
            self._preset_mode = None
            self._is_on = True

        self.async_write_ha_state()

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Turn the fan off."""
        await self._async_send_button(HarborBreezeA25Button.POWER)
        self._is_on = False
        self.async_write_ha_state()

    async def async_set_percentage(self, percentage: int) -> None:
        """Set the speed percentage of the fan."""
        if percentage == 0:
            await self.async_turn_off()
            return
        level = math.ceil(percentage_to_ranged_value(_SPEED_RANGE, percentage))
        button = _LEVEL_TO_BUTTON[level]
        await self._async_send_button(button)
        self._percentage = ranged_value_to_percentage(_SPEED_RANGE, level)
        self._preset_mode = None
        self._is_on = True
        self.async_write_ha_state()

    async def async_set_preset_mode(self, preset_mode: str) -> None:
        """Set the preset mode of the fan."""
        await self._async_send_button(HarborBreezeA25Button.BREEZE)
        self._preset_mode = preset_mode
        self._is_on = True
        self.async_write_ha_state()

    async def async_set_direction(self, direction: str) -> None:
        """Set the direction of the fan."""
        if direction == DIRECTION_FORWARD:
            await self._async_send_button(HarborBreezeA25Button.BLOW)
        elif direction == DIRECTION_REVERSE:
            await self._async_send_button(HarborBreezeA25Button.SUCK)
        self._direction = direction
        self.async_write_ha_state()

    async def _async_send_button(self, button: HarborBreezeA25Button) -> None:
        """Send an RF command for the given button."""
        command = HarborBreezeA25Command(address=self._address, command=button)
        await async_send_command(
            self.hass,
            self._transmitter,
            command,
            context=self._context,
        )
