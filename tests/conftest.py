"""Common fixtures for the Harbor Breeze RF tests."""

import pytest
from homeassistant.const import CONF_ADDRESS
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant.common import MockConfigEntry

from custom_components.harbor_breeze_rf.const import (
    CONF_MODEL,
    CONF_POWER_SENSOR,
    CONF_POWER_THRESHOLD,
    CONF_TRANSMITTER,
    DEFAULT_POWER_THRESHOLD_W,
    DOMAIN,
    MODEL_ALTERNATE,
)

from .common import (
    MockPowerSensorEntity,
    MockRadioFrequencyEntity,
    add_mock_power_sensor,
    add_mock_transmitter,
    async_setup_radio_frequency,
)

TRANSMITTER_ENTITY_ID = "radio_frequency.test_rf_transmitter"
POWER_SENSOR_ENTITY_ID = "sensor.fan_power"


@pytest.fixture(name="init_radio_frequency")
async def init_radio_frequency_fixture(hass: HomeAssistant) -> None:
    """Set up the Radio Frequency integration."""
    await async_setup_radio_frequency(hass)


@pytest.fixture(name="mock_rf_entity")
async def mock_rf_entity_fixture(
    hass: HomeAssistant,
    init_radio_frequency: None,
) -> MockRadioFrequencyEntity:
    """Return a mock radio frequency entity configured for 315 MHz."""
    return await add_mock_transmitter(hass, [(315_000_000, 315_000_000)])


@pytest.fixture(name="mock_power_sensor")
async def mock_power_sensor_fixture(hass: HomeAssistant) -> MockPowerSensorEntity:
    """Return a mock power sensor entity (sensor.fan_power)."""
    return await add_mock_power_sensor(hass)


@pytest.fixture(name="mock_config_entry")
def mock_config_entry_fixture(
    hass: HomeAssistant,
    mock_rf_entity: MockRadioFrequencyEntity,
) -> MockConfigEntry:
    """Return a mock config entry for Harbor Breeze RF."""
    entity_registry = er.async_get(hass)
    entity_entry = entity_registry.async_get(TRANSMITTER_ENTITY_ID)
    assert entity_entry is not None
    return MockConfigEntry(
        domain=DOMAIN,
        title="Harbor Breeze RF Fan (123)",
        data={
            CONF_TRANSMITTER: entity_entry.id,
            CONF_ADDRESS: 123,
        },
        unique_id=f"{entity_entry.id}_123",
    )


@pytest.fixture(name="init_harbor_breeze_rf")
async def init_harbor_breeze_rf_fixture(
    hass: HomeAssistant, mock_config_entry: MockConfigEntry
) -> MockConfigEntry:
    """Set up the Harbor Breeze RF integration."""
    mock_config_entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(mock_config_entry.entry_id)
    await hass.async_block_till_done()
    return mock_config_entry


@pytest.fixture(name="mock_alternate_config_entry")
def mock_alternate_config_entry_fixture(
    hass: HomeAssistant,
    mock_rf_entity: MockRadioFrequencyEntity,
) -> MockConfigEntry:
    """Return a mock config entry for the alternate code set."""
    entity_registry = er.async_get(hass)
    entity_entry = entity_registry.async_get(TRANSMITTER_ENTITY_ID)
    assert entity_entry is not None
    return MockConfigEntry(
        domain=DOMAIN,
        title="Harbor Breeze RF Fan (123)",
        data={
            CONF_TRANSMITTER: entity_entry.id,
            CONF_ADDRESS: 123,
            CONF_MODEL: MODEL_ALTERNATE,
        },
        unique_id=f"{entity_entry.id}_123",
    )


@pytest.fixture(name="init_alternate_harbor_breeze_rf")
async def init_alternate_harbor_breeze_rf_fixture(
    hass: HomeAssistant, mock_alternate_config_entry: MockConfigEntry
) -> MockConfigEntry:
    """Set up the Harbor Breeze RF integration with the alternate code set."""
    mock_alternate_config_entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(mock_alternate_config_entry.entry_id)
    await hass.async_block_till_done()
    return mock_alternate_config_entry


@pytest.fixture(name="mock_power_config_entry")
def mock_power_config_entry_fixture(
    hass: HomeAssistant,
    mock_rf_entity: MockRadioFrequencyEntity,
    mock_power_sensor: MockPowerSensorEntity,
) -> MockConfigEntry:
    """Return a mock config entry with a power sensor configured."""
    entity_registry = er.async_get(hass)
    entity_entry = entity_registry.async_get(TRANSMITTER_ENTITY_ID)
    sensor_entry = entity_registry.async_get(POWER_SENSOR_ENTITY_ID)
    assert entity_entry is not None
    assert sensor_entry is not None
    return MockConfigEntry(
        domain=DOMAIN,
        title="Harbor Breeze RF Fan (123)",
        data={
            CONF_TRANSMITTER: entity_entry.id,
            CONF_ADDRESS: 123,
            CONF_POWER_SENSOR: sensor_entry.id,
            CONF_POWER_THRESHOLD: DEFAULT_POWER_THRESHOLD_W,
        },
        unique_id=f"{entity_entry.id}_123",
    )


@pytest.fixture(name="init_with_power_sensor")
async def init_with_power_sensor_fixture(
    hass: HomeAssistant, mock_power_config_entry: MockConfigEntry
) -> MockConfigEntry:
    """Set up the Harbor Breeze RF integration with a power sensor."""
    mock_power_config_entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(mock_power_config_entry.entry_id)
    await hass.async_block_till_done()
    return mock_power_config_entry
