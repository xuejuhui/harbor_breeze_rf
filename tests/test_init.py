"""Tests for the Harbor Breeze integration setup and unload."""

from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant
from pytest_homeassistant_custom_component.common import MockConfigEntry


async def test_setup_and_unload_entry(
    hass: HomeAssistant,
    init_harbor_breeze: MockConfigEntry,
) -> None:
    """Test setting up and unloading a config entry."""
    assert init_harbor_breeze.state is ConfigEntryState.LOADED

    assert await hass.config_entries.async_unload(init_harbor_breeze.entry_id)
    await hass.async_block_till_done()

    assert init_harbor_breeze.state is ConfigEntryState.NOT_LOADED
