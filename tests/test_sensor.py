"""Tests for the Harbor Breeze RF power sensor platform."""

from homeassistant.const import STATE_UNAVAILABLE
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant.common import MockConfigEntry

from .common import MockPowerSensorEntity
from .conftest import POWER_SENSOR_ENTITY_ID


def _power_sensor_entity_id(hass: HomeAssistant, entry_id: str) -> str | None:
    """Return the entity_id of this entry's diagnostic power sensor, if any."""
    registry = er.async_get(hass)
    for entry in er.async_entries_for_config_entry(registry, entry_id):
        if entry.domain == "sensor":
            return entry.entity_id
    return None


async def test_power_sensor_entity_mirrors_source(
    hass: HomeAssistant,
    mock_power_sensor: MockPowerSensorEntity,
    init_with_power_sensor: MockConfigEntry,
) -> None:
    """Test the diagnostic sensor mirrors the selected power sensor."""
    entity_id = _power_sensor_entity_id(hass, init_with_power_sensor.entry_id)
    assert entity_id is not None

    state = hass.states.get(entity_id)
    assert state is not None
    assert state.state == "0.0"
    assert state.attributes["power_sensor"] == POWER_SENSOR_ENTITY_ID

    mock_power_sensor.set_power(42.5)
    await hass.async_block_till_done()

    state = hass.states.get(entity_id)
    assert state is not None
    assert state.state == "42.5"


async def test_no_power_sensor_entity_without_config(
    hass: HomeAssistant,
    init_harbor_breeze_rf: MockConfigEntry,
) -> None:
    """Test no power sensor entity is created without a configured sensor."""
    assert _power_sensor_entity_id(hass, init_harbor_breeze_rf.entry_id) is None


async def test_power_sensor_entity_follows_source_rename(
    hass: HomeAssistant,
    mock_power_sensor: MockPowerSensorEntity,
    init_with_power_sensor: MockConfigEntry,
    entity_registry: er.EntityRegistry,
) -> None:
    """Test mirroring keeps working after the source sensor is renamed."""
    entity_id = _power_sensor_entity_id(hass, init_with_power_sensor.entry_id)
    assert entity_id is not None

    entity_registry.async_update_entity(
        POWER_SENSOR_ENTITY_ID, new_entity_id="sensor.renamed_fan_power"
    )
    await hass.async_block_till_done()

    mock_power_sensor.set_power(30.0)
    await hass.async_block_till_done()

    state = hass.states.get(entity_id)
    assert state is not None
    assert state.state == "30.0"
    assert state.attributes["power_sensor"] == "sensor.renamed_fan_power"


async def test_power_sensor_entity_unavailable_when_source_unavailable(
    hass: HomeAssistant,
    mock_power_sensor: MockPowerSensorEntity,
    init_with_power_sensor: MockConfigEntry,
) -> None:
    """Test the diagnostic sensor is unavailable when its source is."""
    entity_id = _power_sensor_entity_id(hass, init_with_power_sensor.entry_id)
    assert entity_id is not None

    hass.states.async_set(POWER_SENSOR_ENTITY_ID, STATE_UNAVAILABLE)
    await hass.async_block_till_done()

    state = hass.states.get(entity_id)
    assert state is not None
    assert state.state == STATE_UNAVAILABLE
