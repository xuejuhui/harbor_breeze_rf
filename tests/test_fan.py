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
from homeassistant.components.light import DOMAIN as LIGHT_DOMAIN
from homeassistant.components.light import SERVICE_TURN_ON as LIGHT_SERVICE_TURN_ON
from homeassistant.const import (
    ATTR_ASSUMED_STATE,
    ATTR_ENTITY_ID,
    ATTR_SUPPORTED_FEATURES,
    STATE_OFF,
    STATE_ON,
    STATE_UNAVAILABLE,
)
from homeassistant.core import Context, HomeAssistant, State
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant.common import (
    MockConfigEntry,
    mock_restore_cache,
)
from rf_protocols import RadioFrequencyCommand
from rf_protocols.codes.harbor_breeze.a25 import HarborBreezeA25Button

from .common import MockPowerSensorEntity, MockRadioFrequencyEntity
from .conftest import POWER_SENSOR_ENTITY_ID

ENTITY_ID = "fan.harbor_breeze_rf_fan_123"
LIGHT_ENTITY_ID = "light.harbor_breeze_rf_fan_123_light"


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


async def test_power_sensor_corrects_fan_on_off(
    hass: HomeAssistant,
    mock_rf_entity: MockRadioFrequencyEntity,
    mock_power_sensor: MockPowerSensorEntity,
    init_with_power_sensor: MockConfigEntry,
) -> None:
    """Test measured wattage corrects the fan's assumed on/off state."""
    state = hass.states.get(ENTITY_ID)
    assert state is not None
    assert state.state == STATE_OFF

    mock_power_sensor.set_power(30.0)
    await hass.async_block_till_done()
    state = hass.states.get(ENTITY_ID)
    assert state is not None
    assert state.state == STATE_ON
    assert mock_rf_entity.send_command_calls == []

    mock_power_sensor.set_power(0.0)
    await hass.async_block_till_done()
    state = hass.states.get(ENTITY_ID)
    assert state is not None
    assert state.state == STATE_OFF
    assert mock_rf_entity.send_command_calls == []


async def test_power_sensor_no_fan_on_inference_when_light_on(
    hass: HomeAssistant,
    mock_rf_entity: MockRadioFrequencyEntity,
    mock_power_sensor: MockPowerSensorEntity,
    init_with_power_sensor: MockConfigEntry,
) -> None:
    """Test light-only wattage does not turn the assumed fan state on."""
    await hass.services.async_call(
        LIGHT_DOMAIN,
        LIGHT_SERVICE_TURN_ON,
        {ATTR_ENTITY_ID: LIGHT_ENTITY_ID},
        blocking=True,
    )
    mock_rf_entity.send_command_calls.clear()

    mock_power_sensor.set_power(12.0)
    await hass.async_block_till_done()
    fan_state = hass.states.get(ENTITY_ID)
    assert fan_state is not None
    assert fan_state.state == STATE_OFF
    light_state = hass.states.get(LIGHT_ENTITY_ID)
    assert light_state is not None
    assert light_state.state == STATE_ON

    mock_power_sensor.set_power(0.0)
    await hass.async_block_till_done()
    light_state = hass.states.get(LIGHT_ENTITY_ID)
    assert light_state is not None
    assert light_state.state == STATE_OFF
    assert mock_rf_entity.send_command_calls == []


async def test_power_sensor_unavailable_is_ignored(
    hass: HomeAssistant,
    mock_power_sensor: MockPowerSensorEntity,
    init_with_power_sensor: MockConfigEntry,
) -> None:
    """Test an unavailable power sensor leaves the assumed state unchanged."""
    await hass.services.async_call(
        FAN_DOMAIN,
        SERVICE_TURN_ON,
        {ATTR_ENTITY_ID: ENTITY_ID},
        blocking=True,
    )

    hass.states.async_set(POWER_SENSOR_ENTITY_ID, STATE_UNAVAILABLE)
    await hass.async_block_till_done()

    state = hass.states.get(ENTITY_ID)
    assert state is not None
    assert state.state == STATE_ON


async def test_power_correction_applies_over_restored_state(
    hass: HomeAssistant,
    mock_rf_entity: MockRadioFrequencyEntity,
    mock_power_sensor: MockPowerSensorEntity,
    mock_power_config_entry: MockConfigEntry,
) -> None:
    """Test a 0W reading at startup corrects restored on states to off."""
    mock_restore_cache(
        hass,
        [
            State(ENTITY_ID, STATE_ON),
            State(LIGHT_ENTITY_ID, STATE_ON),
        ],
    )
    mock_power_config_entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(mock_power_config_entry.entry_id)
    await hass.async_block_till_done()

    fan_state = hass.states.get(ENTITY_ID)
    assert fan_state is not None
    assert fan_state.state == STATE_OFF
    light_state = hass.states.get(LIGHT_ENTITY_ID)
    assert light_state is not None
    assert light_state.state == STATE_OFF
    assert mock_rf_entity.send_command_calls == []


async def test_power_correction_at_startup_respects_restored_light(
    hass: HomeAssistant,
    mock_power_sensor: MockPowerSensorEntity,
    mock_power_config_entry: MockConfigEntry,
) -> None:
    """Test light-only draw at startup does not turn the restored fan on."""
    mock_power_sensor.set_power(12.0)
    mock_restore_cache(
        hass,
        [
            State(ENTITY_ID, STATE_OFF),
            State(LIGHT_ENTITY_ID, STATE_ON),
        ],
    )
    mock_power_config_entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(mock_power_config_entry.entry_id)
    await hass.async_block_till_done()

    fan_state = hass.states.get(ENTITY_ID)
    assert fan_state is not None
    assert fan_state.state == STATE_OFF
    light_state = hass.states.get(LIGHT_ENTITY_ID)
    assert light_state is not None
    assert light_state.state == STATE_ON


async def test_power_sensor_non_finite_is_ignored(
    hass: HomeAssistant,
    mock_power_sensor: MockPowerSensorEntity,
    init_with_power_sensor: MockConfigEntry,
) -> None:
    """Test nan/inf power readings do not turn the fan on."""
    hass.states.async_set(POWER_SENSOR_ENTITY_ID, "nan")
    await hass.async_block_till_done()
    hass.states.async_set(POWER_SENSOR_ENTITY_ID, "inf")
    await hass.async_block_till_done()

    state = hass.states.get(ENTITY_ID)
    assert state is not None
    assert state.state == STATE_OFF


async def test_power_sensor_rename_keeps_tracking(
    hass: HomeAssistant,
    mock_power_sensor: MockPowerSensorEntity,
    init_with_power_sensor: MockConfigEntry,
    entity_registry: er.EntityRegistry,
) -> None:
    """Test corrections keep working after the sensor entity is renamed."""
    entity_registry.async_update_entity(
        POWER_SENSOR_ENTITY_ID, new_entity_id="sensor.renamed_fan_power"
    )
    await hass.async_block_till_done()

    mock_power_sensor.set_power(30.0)
    await hass.async_block_till_done()

    state = hass.states.get(ENTITY_ID)
    assert state is not None
    assert state.state == STATE_ON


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
