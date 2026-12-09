"""Tests for the Harbor Breeze RF light platform."""

from homeassistant.components.light import DOMAIN as LIGHT_DOMAIN
from homeassistant.const import (
    ATTR_ASSUMED_STATE,
    ATTR_ENTITY_ID,
    SERVICE_TURN_OFF,
    SERVICE_TURN_ON,
    STATE_OFF,
    STATE_ON,
)
from homeassistant.core import Context, HomeAssistant, State
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant.common import (
    MockConfigEntry,
    mock_restore_cache,
)
from rf_protocols.codes.harbor_breeze.a25 import HarborBreezeA25Button

from .common import MockRadioFrequencyEntity


async def test_light_control(
    hass: HomeAssistant,
    mock_rf_entity: MockRadioFrequencyEntity,
    init_harbor_breeze_rf: MockConfigEntry,
) -> None:
    """Test turning the light on and off."""
    registry = er.async_get(hass)
    entity_entries = er.async_entries_for_config_entry(
        registry, init_harbor_breeze_rf.entry_id
    )
    light_entry = next(e for e in entity_entries if e.domain == "light")
    entity_id = light_entry.entity_id

    # Initial state
    state = hass.states.get(entity_id)
    assert state is not None
    assert state.state == STATE_OFF
    assert state.attributes[ATTR_ASSUMED_STATE] is True

    # Turn on
    context = Context()
    await hass.services.async_call(
        LIGHT_DOMAIN,
        SERVICE_TURN_ON,
        {ATTR_ENTITY_ID: entity_id},
        context=context,
        blocking=True,
    )

    state = hass.states.get(entity_id)
    assert state is not None
    assert state.state == STATE_ON
    assert len(mock_rf_entity.send_command_calls) == 1
    call = mock_rf_entity.send_command_calls[0]
    assert call.command.command == HarborBreezeA25Button.LIGHT
    assert call.command.address == 123
    assert call.context is context

    # Turn off
    await hass.services.async_call(
        LIGHT_DOMAIN,
        SERVICE_TURN_OFF,
        {ATTR_ENTITY_ID: entity_id},
        blocking=True,
    )

    state = hass.states.get(entity_id)
    assert state is not None
    assert state.state == STATE_OFF
    assert len(mock_rf_entity.send_command_calls) == 2
    call = mock_rf_entity.send_command_calls[1]
    assert call.command.command == HarborBreezeA25Button.LIGHT


async def test_repeated_calls_do_not_toggle(
    hass: HomeAssistant,
    mock_rf_entity: MockRadioFrequencyEntity,
    init_harbor_breeze_rf: MockConfigEntry,
) -> None:
    """Test repeated turn_on and turn_off calls only send once each."""
    registry = er.async_get(hass)
    entity_entries = er.async_entries_for_config_entry(
        registry, init_harbor_breeze_rf.entry_id
    )
    entity_id = next(e for e in entity_entries if e.domain == "light").entity_id

    for _ in range(2):
        await hass.services.async_call(
            LIGHT_DOMAIN,
            SERVICE_TURN_ON,
            {ATTR_ENTITY_ID: entity_id},
            blocking=True,
        )

    state = hass.states.get(entity_id)
    assert state is not None
    assert state.state == STATE_ON
    assert len(mock_rf_entity.send_command_calls) == 1

    for _ in range(2):
        await hass.services.async_call(
            LIGHT_DOMAIN,
            SERVICE_TURN_OFF,
            {ATTR_ENTITY_ID: entity_id},
            blocking=True,
        )

    state = hass.states.get(entity_id)
    assert state is not None
    assert state.state == STATE_OFF
    assert len(mock_rf_entity.send_command_calls) == 2


async def test_restore_state(
    hass: HomeAssistant,
    mock_rf_entity: MockRadioFrequencyEntity,
    mock_config_entry: MockConfigEntry,
) -> None:
    """Test restoring light state on startup."""
    entity_id_with_suffix = "light.harbor_breeze_rf_fan_123_light"
    entity_id_without_suffix = "light.harbor_breeze_rf_fan_123"
    mock_restore_cache(
        hass,
        [
            State(entity_id_with_suffix, STATE_ON),
            State(entity_id_without_suffix, STATE_ON),
        ],
    )
    mock_config_entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(mock_config_entry.entry_id)
    await hass.async_block_till_done()

    registry = er.async_get(hass)
    entity_entries = er.async_entries_for_config_entry(
        registry, mock_config_entry.entry_id
    )
    light_entry = next(e for e in entity_entries if e.domain == "light")
    resolved_entity_id = light_entry.entity_id

    state = hass.states.get(resolved_entity_id)
    assert state is not None
    assert state.state == STATE_ON
