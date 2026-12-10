"""The Harbor Breeze RF integration."""

from typing import Final

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant

from .const import DATA_ENTITIES, DATA_TRANSMIT_LOCK
from .services import async_setup_services, async_unload_services

PLATFORMS: Final = (Platform.FAN, Platform.LIGHT, Platform.SENSOR)


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up Harbor Breeze RF from a config entry."""
    async_setup_services(hass)
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a config entry."""
    unloaded = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unloaded and not hass.data.get(DATA_ENTITIES):
        async_unload_services(hass)
        hass.data.pop(DATA_ENTITIES, None)
        hass.data.pop(DATA_TRANSMIT_LOCK, None)
    return unloaded
