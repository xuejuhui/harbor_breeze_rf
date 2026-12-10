"""Tests for the Harbor Breeze RF fan platform."""

import asyncio

import pytest
from homeassistant.components.fan import (
    ATTR_DIRECTION,
    ATTR_PERCENTAGE,
    ATTR_PRESET_MODE,
    DIRECTION_FORWARD,
    DIRECTION_REVERSE,
    SERVICE_SET_DIRECTION,
    SERVICE_SET_PERCENTAGE,
    SERVICE_SET_PRESET_MODE,
    SERVICE_TURN_OFF,
    SERVICE_TURN_ON,
    FanEntityFeature,
)
from homeassistant.components.fan import (
    DOMAIN as FAN_DOMAIN,
)
from homeassistant.const import (
    ATTR_ASSUMED_STATE,
    ATTR_ENTITY_ID,
    ATTR_SUPPORTED_FEATURES,
    STATE_OFF,
    STATE_ON,
)
from homeassistant.core import Context, HomeAssistant, State
from pytest_homeassistant.common import (
    MockConfigEntry,
    mock_restore_cache,
)
from rf_protocols import RadioFrequencyCommand
from rf_protocols.codes.harbor_breeze.a25 import HarborBreezeA25Button

from .common import MockRadioFrequencyEntity

ENTITY_ID = "fan.harbor_breeze_rf_fan_123"


async def test_initial_state(
    hass: HomeAssistant,
    init_harbor_breeze_rf: MockConfigEntry,
) -> None:
    """Test initial state of the fan."""
    state = hass.states.get(ENTITY_ID)
    assert state is not None
    assert state.state == STATE_OFF
    assert state.attributes[ATTR_ASSUMED_STATE] is True
    assert state.attributes[ATTR_PERCENTAGE] == 0
    assert state.attributes[ATTR_DIRECTION] == DIRECTION_FORWARD
    assert state.attributes[ATTR_PRESET_MODE] is None


async def test_turn_on(
    hass: HomeAssistant,
    mock_rf_entity: MockRadioFrequencyEntity,
    init_harbor_breeze_rf: MockConfigEntry,
) -> None:
    """Test turning on the fan with no options (defaults to level 3 / 50%)."""
    context = Context()
    await hass.services.async_call(
        FAN_DOMAIN,
        SERVICE_TURN_ON,
        {ATTR_ENTITY_ID: ENTITY_ID},
        context=context,
        blocking=True,
    )

    state = hass.states.get(ENTITY_ID)
    assert state is not None
    assert state.state == STATE_ON
    assert state.attributes[ATTR_PERCENTAGE] == 50
    assert len(mock_rf_entity.send_command_calls) == 1
    call = mock_rf_entity.send_command_calls[0]
    assert call.command.command == HarborBreezeA25Button.FAN_3
    assert call.command.address == 123
    assert call.context is context


async def test_turn_off(
    hass: HomeAssistant,
    mock_rf_entity: MockRadioFrequencyEntity,
    init_harbor_breeze_rf: MockConfigEntry,
) -> None:
    """Test turning off the fan (sends POWER button)."""
    # First turn on
    await hass.services.async_call(
        FAN_DOMAIN,
        SERVICE_TURN_ON,
        {ATTR_ENTITY_ID: ENTITY_ID},
        blocking=True,
    )
    mock_rf_entity.send_command_calls.clear()

    await hass.services.async_call(
        FAN_DOMAIN,
        SERVICE_TURN_OFF,
        {ATTR_ENTITY_ID: ENTITY_ID},
        blocking=True,
    )

    state = hass.states.get(ENTITY_ID)
    assert state is not None
    assert state.state == STATE_OFF
    assert len(mock_rf_entity.send_command_calls) == 1
    call = mock_rf_entity.send_command_calls[0]
    assert call.command.command == HarborBreezeA25Button.POWER


async def test_set_percentage(
    hass: HomeAssistant,
    mock_rf_entity: MockRadioFrequencyEntity,
    init_harbor_breeze_rf: MockConfigEntry,
) -> None:
    """Test setting speed percentages."""
    # Speed 1
    await hass.services.async_call(
        FAN_DOMAIN,
        SERVICE_SET_PERCENTAGE,
        {ATTR_ENTITY_ID: ENTITY_ID, ATTR_PERCENTAGE: 16},
        blocking=True,
    )
    state = hass.states.get(ENTITY_ID)
    assert (
        state.attributes[ATTR_PERCENTAGE] == 16
    )  # ranged_value_to_percentage((1,6), 1) -> 16
    assert (
        mock_rf_entity.send_command_calls[-1].command.command
        == HarborBreezeA25Button.FAN_1
    )

    # Speed 6
    await hass.services.async_call(
        FAN_DOMAIN,
        SERVICE_SET_PERCENTAGE,
        {ATTR_ENTITY_ID: ENTITY_ID, ATTR_PERCENTAGE: 100},
        blocking=True,
    )
    state = hass.states.get(ENTITY_ID)
    assert state.attributes[ATTR_PERCENTAGE] == 100
    assert (
        mock_rf_entity.send_command_calls[-1].command.command
        == HarborBreezeA25Button.FAN_6
    )

    # 0% turns off
    await hass.services.async_call(
        FAN_DOMAIN,
        SERVICE_SET_PERCENTAGE,
        {ATTR_ENTITY_ID: ENTITY_ID, ATTR_PERCENTAGE: 0},
        blocking=True,
    )
    state = hass.states.get(ENTITY_ID)
    assert state.state == STATE_OFF
    assert (
        mock_rf_entity.send_command_calls[-1].command.command
        == HarborBreezeA25Button.POWER
    )


async def test_turn_off_when_already_off_does_not_send(
    hass: HomeAssistant,
    mock_rf_entity: MockRadioFrequencyEntity,
    init_harbor_breeze_rf: MockConfigEntry,
) -> None:
    """Test turning off an already-off fan does not toggle it back on."""
    await hass.services.async_call(
        FAN_DOMAIN,
        SERVICE_TURN_OFF,
        {ATTR_ENTITY_ID: ENTITY_ID},
        blocking=True,
    )

    state = hass.states.get(ENTITY_ID)
    assert state is not None
    assert state.state == STATE_OFF
    assert mock_rf_entity.send_command_calls == []


async def test_set_percentage_zero_when_already_off_does_not_send(
    hass: HomeAssistant,
    mock_rf_entity: MockRadioFrequencyEntity,
    init_harbor_breeze_rf: MockConfigEntry,
) -> None:
    """Test setting 0% on an already-off fan does not send POWER."""
    await hass.services.async_call(
        FAN_DOMAIN,
        SERVICE_SET_PERCENTAGE,
        {ATTR_ENTITY_ID: ENTITY_ID, ATTR_PERCENTAGE: 0},
        blocking=True,
    )

    state = hass.states.get(ENTITY_ID)
    assert state is not None
    assert state.state == STATE_OFF
    assert mock_rf_entity.send_command_calls == []


async def test_set_preset_mode_twice_sends_once(
    hass: HomeAssistant,
    mock_rf_entity: MockRadioFrequencyEntity,
    init_harbor_breeze_rf: MockConfigEntry,
) -> None:
    """Test selecting the active preset again does not toggle it off."""
    for _ in range(2):
        await hass.services.async_call(
            FAN_DOMAIN,
            SERVICE_SET_PRESET_MODE,
            {ATTR_ENTITY_ID: ENTITY_ID, ATTR_PRESET_MODE: "breeze"},
            blocking=True,
        )

    state = hass.states.get(ENTITY_ID)
    assert state is not None
    assert state.attributes[ATTR_PRESET_MODE] == "breeze"
    assert len(mock_rf_entity.send_command_calls) == 1


async def test_set_direction(
    hass: HomeAssistant,
    mock_rf_entity: MockRadioFrequencyEntity,
    init_harbor_breeze_rf: MockConfigEntry,
) -> None:
    """Test setting fan direction."""
    # Reverse
    await hass.services.async_call(
        FAN_DOMAIN,
        SERVICE_SET_DIRECTION,
        {ATTR_ENTITY_ID: ENTITY_ID, ATTR_DIRECTION: DIRECTION_REVERSE},
        blocking=True,
    )
    state = hass.states.get(ENTITY_ID)
    assert state.attributes[ATTR_DIRECTION] == DIRECTION_REVERSE
    assert (
        mock_rf_entity.send_command_calls[-1].command.command
        == HarborBreezeA25Button.SUCK
    )

    # Forward
    await hass.services.async_call(
        FAN_DOMAIN,
        SERVICE_SET_DIRECTION,
        {ATTR_ENTITY_ID: ENTITY_ID, ATTR_DIRECTION: DIRECTION_FORWARD},
        blocking=True,
    )
    state = hass.states.get(ENTITY_ID)
    assert state.attributes[ATTR_DIRECTION] == DIRECTION_FORWARD
    assert (
        mock_rf_entity.send_command_calls[-1].command.command
        == HarborBreezeA25Button.BLOW
    )


async def test_set_preset_mode(
    hass: HomeAssistant,
    mock_rf_entity: MockRadioFrequencyEntity,
    init_harbor_breeze_rf: MockConfigEntry,
) -> None:
    """Test setting preset mode."""
    await hass.services.async_call(
        FAN_DOMAIN,
        SERVICE_SET_PRESET_MODE,
        {ATTR_ENTITY_ID: ENTITY_ID, ATTR_PRESET_MODE: "breeze"},
        blocking=True,
    )
    state = hass.states.get(ENTITY_ID)
    assert state.state == STATE_ON
    assert state.attributes[ATTR_PRESET_MODE] == "breeze"
    assert state.attributes[ATTR_PERCENTAGE] is None
    assert (
        mock_rf_entity.send_command_calls[-1].command.command
        == HarborBreezeA25Button.BREEZE
    )


async def test_restore_state(
    hass: HomeAssistant,
    mock_rf_entity: MockRadioFrequencyEntity,
    mock_config_entry: MockConfigEntry,
) -> None:
    """Test restoring speed, direction and preset mode on startup."""
    mock_restore_cache(
        hass,
        [
            State(
                ENTITY_ID,
                STATE_ON,
                attributes={
                    "percentage": 83,
                    "direction": DIRECTION_REVERSE,
                    "preset_mode": "breeze",
                },
            )
        ],
    )
    mock_config_entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(mock_config_entry.entry_id)
    await hass.async_block_till_done()

    state = hass.states.get(ENTITY_ID)
    assert state is not None
    assert state.state == STATE_ON
    assert state.attributes[ATTR_PERCENTAGE] is None
    assert state.attributes[ATTR_DIRECTION] == DIRECTION_REVERSE
    assert state.attributes[ATTR_PRESET_MODE] == "breeze"
    assert len(mock_rf_entity.send_command_calls) == 0


async def test_alternate_model_hides_breeze_and_direction(
    hass: HomeAssistant,
    init_alternate_harbor_breeze_rf: MockConfigEntry,
) -> None:
    """Test the alternate code set only exposes on/off and speed."""
    state = hass.states.get(ENTITY_ID)
    assert state is not None
    features = state.attributes[ATTR_SUPPORTED_FEATURES]
    assert features & FanEntityFeature.SET_SPEED
    assert features & FanEntityFeature.TURN_ON
    assert features & FanEntityFeature.TURN_OFF
    assert not features & FanEntityFeature.PRESET_MODE
    assert not features & FanEntityFeature.DIRECTION
    assert state.attributes[ATTR_PRESET_MODE] is None


async def test_alternate_model_commands(
    hass: HomeAssistant,
    mock_rf_entity: MockRadioFrequencyEntity,
    init_alternate_harbor_breeze_rf: MockConfigEntry,
) -> None:
    """Test the alternate code set uses its own power and speed values."""
    await hass.services.async_call(
        FAN_DOMAIN,
        SERVICE_TURN_ON,
        {ATTR_ENTITY_ID: ENTITY_ID},
        blocking=True,
    )
    assert mock_rf_entity.send_command_calls[-1].command.command == 0b001100

    await hass.services.async_call(
        FAN_DOMAIN,
        SERVICE_TURN_OFF,
        {ATTR_ENTITY_ID: ENTITY_ID},
        blocking=True,
    )
    assert mock_rf_entity.send_command_calls[-1].command.command == 0b111100

    state = hass.states.get(ENTITY_ID)
    assert state is not None
    assert state.state == STATE_OFF


async def test_concurrent_turn_off_sends_power_once(
    hass: HomeAssistant,
    mock_rf_entity: MockRadioFrequencyEntity,
    init_harbor_breeze_rf: MockConfigEntry,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Test concurrent turn-off calls cannot toggle the fan back on."""
    await hass.services.async_call(
        FAN_DOMAIN,
        SERVICE_TURN_ON,
        {ATTR_ENTITY_ID: ENTITY_ID},
        blocking=True,
    )
    mock_rf_entity.send_command_calls.clear()

    original_send = MockRadioFrequencyEntity.async_send_command

    async def slow_send(
        entity: MockRadioFrequencyEntity,
        command: RadioFrequencyCommand,
    ) -> None:
        await asyncio.sleep(0.05)
        await original_send(entity, command)

    monkeypatch.setattr(MockRadioFrequencyEntity, "async_send_command", slow_send)

    await asyncio.gather(
        hass.services.async_call(
            FAN_DOMAIN,
            SERVICE_TURN_OFF,
            {ATTR_ENTITY_ID: ENTITY_ID},
            blocking=True,
        ),
        hass.services.async_call(
            FAN_DOMAIN,
            SERVICE_TURN_OFF,
            {ATTR_ENTITY_ID: ENTITY_ID},
            blocking=True,
        ),
    )

    assert len(mock_rf_entity.send_command_calls) == 1
    assert (
        mock_rf_entity.send_command_calls[0].command.command
        == HarborBreezeA25Button.POWER
    )
    state = hass.states.get(ENTITY_ID)
    assert state is not None
    assert state.state == STATE_OFF
