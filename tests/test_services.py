"""Tests for the Harbor Breeze RF services."""

import pytest
from homeassistant.components.fan import (
    ATTR_DIRECTION,
    ATTR_PERCENTAGE,
    ATTR_PRESET_MODE,
    DIRECTION_REVERSE,
)
from homeassistant.components.light import DOMAIN as LIGHT_DOMAIN
from homeassistant.const import (
    ATTR_ENTITY_ID,
    ATTR_STATE,
    SERVICE_TURN_ON,
    STATE_OFF,
    STATE_ON,
)
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ServiceValidationError
from pytest_homeassistant.common import MockConfigEntry

from custom_components.harbor_breeze_rf.const import DOMAIN, PRESET_MODE_BREEZE

from .common import MockRadioFrequencyEntity

FAN_ENTITY_ID = "fan.harbor_breeze_rf_fan_123"
LIGHT_ENTITY_ID = "light.harbor_breeze_rf_fan_123_light"


async def test_sync_light_state(
    hass: HomeAssistant,
    mock_rf_entity: MockRadioFrequencyEntity,
    init_harbor_breeze_rf: MockConfigEntry,
) -> None:
    """Test syncing the light state sends nothing."""
    await hass.services.async_call(
        DOMAIN,
        "sync",
        {ATTR_ENTITY_ID: LIGHT_ENTITY_ID, ATTR_STATE: STATE_ON},
        blocking=True,
    )
    state = hass.states.get(LIGHT_ENTITY_ID)
    assert state is not None
    assert state.state == STATE_ON

    await hass.services.async_call(
        DOMAIN,
        "sync",
        {ATTR_ENTITY_ID: LIGHT_ENTITY_ID, ATTR_STATE: STATE_OFF},
        blocking=True,
    )
    state = hass.states.get(LIGHT_ENTITY_ID)
    assert state is not None
    assert state.state == STATE_OFF
    assert mock_rf_entity.send_command_calls == []


async def test_sync_light_then_turn_on_sends_one_toggle(
    hass: HomeAssistant,
    mock_rf_entity: MockRadioFrequencyEntity,
    init_harbor_breeze_rf: MockConfigEntry,
) -> None:
    """Test a synced light responds correctly to the next toggle."""
    await hass.services.async_call(
        DOMAIN,
        "sync",
        {ATTR_ENTITY_ID: LIGHT_ENTITY_ID, ATTR_STATE: STATE_OFF},
        blocking=True,
    )

    await hass.services.async_call(
        LIGHT_DOMAIN,
        SERVICE_TURN_ON,
        {ATTR_ENTITY_ID: LIGHT_ENTITY_ID},
        blocking=True,
    )

    state = hass.states.get(LIGHT_ENTITY_ID)
    assert state is not None
    assert state.state == STATE_ON
    assert len(mock_rf_entity.send_command_calls) == 1


async def test_sync_fan_state(
    hass: HomeAssistant,
    mock_rf_entity: MockRadioFrequencyEntity,
    init_harbor_breeze_rf: MockConfigEntry,
) -> None:
    """Test syncing the fan state, speed and direction sends nothing."""
    await hass.services.async_call(
        DOMAIN,
        "sync",
        {
            ATTR_ENTITY_ID: FAN_ENTITY_ID,
            ATTR_STATE: STATE_ON,
            ATTR_PERCENTAGE: 33,
            ATTR_DIRECTION: DIRECTION_REVERSE,
        },
        blocking=True,
    )

    state = hass.states.get(FAN_ENTITY_ID)
    assert state is not None
    assert state.state == STATE_ON
    assert state.attributes[ATTR_PERCENTAGE] == 33
    assert state.attributes[ATTR_DIRECTION] == DIRECTION_REVERSE

    await hass.services.async_call(
        DOMAIN,
        "sync",
        {ATTR_ENTITY_ID: FAN_ENTITY_ID, ATTR_STATE: STATE_OFF},
        blocking=True,
    )
    state = hass.states.get(FAN_ENTITY_ID)
    assert state is not None
    assert state.state == STATE_OFF
    assert state.attributes[ATTR_PERCENTAGE] == 0
    assert mock_rf_entity.send_command_calls == []


async def test_sync_fan_preset_mode(
    hass: HomeAssistant,
    mock_rf_entity: MockRadioFrequencyEntity,
    init_harbor_breeze_rf: MockConfigEntry,
) -> None:
    """Test syncing the fan into the breeze preset."""
    await hass.services.async_call(
        DOMAIN,
        "sync",
        {
            ATTR_ENTITY_ID: FAN_ENTITY_ID,
            ATTR_STATE: STATE_ON,
            ATTR_PRESET_MODE: PRESET_MODE_BREEZE,
        },
        blocking=True,
    )

    state = hass.states.get(FAN_ENTITY_ID)
    assert state is not None
    assert state.state == STATE_ON
    assert state.attributes[ATTR_PRESET_MODE] == PRESET_MODE_BREEZE
    assert state.attributes[ATTR_PERCENTAGE] is None
    assert mock_rf_entity.send_command_calls == []


async def test_sync_all_entities(
    hass: HomeAssistant,
    mock_rf_entity: MockRadioFrequencyEntity,
    init_harbor_breeze_rf: MockConfigEntry,
) -> None:
    """Test syncing every Harbor Breeze RF entity at once."""
    await hass.services.async_call(
        DOMAIN,
        "sync",
        {ATTR_ENTITY_ID: "all", ATTR_STATE: STATE_ON},
        blocking=True,
    )

    for entity_id in (FAN_ENTITY_ID, LIGHT_ENTITY_ID):
        state = hass.states.get(entity_id)
        assert state is not None
        assert state.state == STATE_ON
    assert mock_rf_entity.send_command_calls == []


async def test_sync_rejects_other_entities(
    hass: HomeAssistant,
    init_harbor_breeze_rf: MockConfigEntry,
) -> None:
    """Test the service rejects entities this integration does not provide."""
    hass.states.async_set("light.other", STATE_OFF)

    with pytest.raises(ServiceValidationError):
        await hass.services.async_call(
            DOMAIN,
            "sync",
            {ATTR_ENTITY_ID: "light.other", ATTR_STATE: STATE_ON},
            blocking=True,
        )


async def test_sync_light_rejects_fan_fields(
    hass: HomeAssistant,
    init_harbor_breeze_rf: MockConfigEntry,
) -> None:
    """Test a light target rejects fan-only fields."""
    with pytest.raises(ServiceValidationError):
        await hass.services.async_call(
            DOMAIN,
            "sync",
            {
                ATTR_ENTITY_ID: LIGHT_ENTITY_ID,
                ATTR_STATE: STATE_ON,
                ATTR_PERCENTAGE: 50,
            },
            blocking=True,
        )


async def test_sync_alternate_model_rejects_direction(
    hass: HomeAssistant,
    init_alternate_harbor_breeze_rf: MockConfigEntry,
) -> None:
    """Test the alternate code set rejects a direction change."""
    with pytest.raises(ServiceValidationError):
        await hass.services.async_call(
            DOMAIN,
            "sync",
            {
                ATTR_ENTITY_ID: FAN_ENTITY_ID,
                ATTR_STATE: STATE_ON,
                ATTR_DIRECTION: DIRECTION_REVERSE,
            },
            blocking=True,
        )


async def test_sync_multiple_targets_is_atomic(
    hass: HomeAssistant,
    init_harbor_breeze_rf: MockConfigEntry,
) -> None:
    """Test a sync rejected by one target leaves the other targets unchanged."""
    with pytest.raises(ServiceValidationError):
        await hass.services.async_call(
            DOMAIN,
            "sync",
            {
                ATTR_ENTITY_ID: [FAN_ENTITY_ID, LIGHT_ENTITY_ID],
                ATTR_STATE: STATE_ON,
                ATTR_PERCENTAGE: 50,
            },
            blocking=True,
        )

    fan_state = hass.states.get(FAN_ENTITY_ID)
    assert fan_state is not None
    assert fan_state.state == STATE_OFF
    light_state = hass.states.get(LIGHT_ENTITY_ID)
    assert light_state is not None
    assert light_state.state == STATE_OFF
