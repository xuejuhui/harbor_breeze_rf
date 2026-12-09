"""Tests for the Harbor Breeze RF integration setup and unload."""

from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import STATE_OFF, STATE_UNAVAILABLE
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant.common import MockConfigEntry

from custom_components.harbor_breeze_rf.const import DOMAIN

from .common import MockRadioFrequencyEntity
from .conftest import TRANSMITTER_ENTITY_ID

FAN_ENTITY_ID = "fan.harbor_breeze_rf_fan_123"


async def test_setup_and_unload_entry(
    hass: HomeAssistant,
    init_harbor_breeze_rf: MockConfigEntry,
) -> None:
    """Test setting up and unloading a config entry."""
    assert init_harbor_breeze_rf.state is ConfigEntryState.LOADED

    assert await hass.config_entries.async_unload(init_harbor_breeze_rf.entry_id)
    await hass.async_block_till_done()

    assert init_harbor_breeze_rf.state is ConfigEntryState.NOT_LOADED


async def test_sync_service_removed_on_unload(
    hass: HomeAssistant,
    init_harbor_breeze_rf: MockConfigEntry,
) -> None:
    """Test the sync service is removed when the last entry unloads."""
    assert hass.services.has_service(DOMAIN, "sync")

    assert await hass.config_entries.async_unload(init_harbor_breeze_rf.entry_id)
    await hass.async_block_till_done()

    assert not hass.services.has_service(DOMAIN, "sync")


async def test_entities_follow_transmitter_availability(
    hass: HomeAssistant,
    mock_rf_entity: MockRadioFrequencyEntity,
    init_harbor_breeze_rf: MockConfigEntry,
) -> None:
    """Test the entities become unavailable with the transmitter."""
    state = hass.states.get(FAN_ENTITY_ID)
    assert state is not None
    assert state.state == STATE_OFF

    mock_rf_entity._attr_available = False
    mock_rf_entity.async_write_ha_state()
    await hass.async_block_till_done()

    state = hass.states.get(FAN_ENTITY_ID)
    assert state is not None
    assert state.state == STATE_UNAVAILABLE

    mock_rf_entity._attr_available = True
    mock_rf_entity.async_write_ha_state()
    await hass.async_block_till_done()

    state = hass.states.get(FAN_ENTITY_ID)
    assert state is not None
    assert state.state == STATE_OFF


async def test_missing_transmitter_marks_entities_unavailable(
    hass: HomeAssistant,
    mock_config_entry: MockConfigEntry,
    init_harbor_breeze_rf: MockConfigEntry,
    entity_registry: er.EntityRegistry,
) -> None:
    """Test a deleted transmitter leaves the entry loaded but unavailable."""
    entity_registry.async_remove(TRANSMITTER_ENTITY_ID)

    assert await hass.config_entries.async_reload(init_harbor_breeze_rf.entry_id)
    await hass.async_block_till_done()

    assert init_harbor_breeze_rf.state is ConfigEntryState.LOADED
    state = hass.states.get(FAN_ENTITY_ID)
    assert state is not None
    assert state.state == STATE_UNAVAILABLE
