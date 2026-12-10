"""Test helpers for the Radio Frequency integration.

The `radio_frequency` integration lives in Home Assistant Core, so its test
helpers (`tests.components.radio_frequency.common`) are not available outside
of the Core repository. This is a copy of the parts this integration needs.
"""

from typing import NamedTuple

from homeassistant.components.radio_frequency import (
    DATA_COMPONENT,
    RadioFrequencyTransmitterEntity,
)
from homeassistant.components.radio_frequency.const import DOMAIN
from homeassistant.components.sensor import DATA_COMPONENT as SENSOR_DATA_COMPONENT
from homeassistant.components.sensor import DOMAIN as SENSOR_DOMAIN
from homeassistant.components.sensor import SensorDeviceClass, SensorEntity
from homeassistant.const import UnitOfPower
from homeassistant.core import HomeAssistant
from homeassistant.setup import async_setup_component
from rf_protocols import RadioFrequencyCommand


class MockCommand(NamedTuple):
    """Data structure to store calls to async_send_command."""

    command: RadioFrequencyCommand
    context: object | None


class MockRadioFrequencyEntity(RadioFrequencyTransmitterEntity):
    """Mock radio frequency entity for testing."""

    _attr_has_entity_name = True
    _attr_name = "Test RF transmitter"

    def __init__(
        self,
        unique_id: str,
        frequency_ranges: list[tuple[int, int]] | None = None,
    ) -> None:
        """Initialize mock entity."""
        self._attr_unique_id = unique_id
        self._frequency_ranges = (
            [(433_000_000, 434_000_000)]
            if frequency_ranges is None
            else frequency_ranges
        )
        self.send_command_calls: list[MockCommand] = []

    @property
    def supported_frequency_ranges(self) -> list[tuple[int, int]]:
        """Return supported frequency ranges."""
        return self._frequency_ranges

    async def async_send_command(self, command: RadioFrequencyCommand) -> None:
        """Mock send command."""
        self.send_command_calls.append(
            MockCommand(command=command, context=self._context)
        )


async def async_setup_radio_frequency(hass: HomeAssistant) -> None:
    """Set up the Radio Frequency integration for testing."""
    assert await async_setup_component(hass, DOMAIN, {})
    await hass.async_block_till_done()


async def add_mock_transmitter(
    hass: HomeAssistant,
    frequency_ranges: list[tuple[int, int]] | None = None,
) -> MockRadioFrequencyEntity:
    """Add a mock radio frequency entity to the running integration."""
    entity = MockRadioFrequencyEntity(
        "test_rf_transmitter", frequency_ranges=frequency_ranges
    )
    component = hass.data[DATA_COMPONENT]
    await component.async_add_entities([entity])
    return entity


class MockPowerSensorEntity(SensorEntity):
    """Mock power sensor entity for testing wattage corrections."""

    _attr_has_entity_name = True
    _attr_should_poll = False
    _attr_name = "Fan power"
    _attr_device_class = SensorDeviceClass.POWER
    _attr_native_unit_of_measurement = UnitOfPower.WATT

    def __init__(self, unique_id: str) -> None:
        """Initialize mock entity."""
        self._attr_unique_id = unique_id
        self._attr_native_value: float = 0.0

    def set_power(self, watts: float) -> None:
        """Set the measured wattage and write state."""
        self._attr_native_value = watts
        self.async_write_ha_state()


async def add_mock_power_sensor(hass: HomeAssistant) -> MockPowerSensorEntity:
    """Add a mock power sensor entity (sensor.fan_power) to the running integration."""
    assert await async_setup_component(hass, SENSOR_DOMAIN, {})
    await hass.async_block_till_done()
    entity = MockPowerSensorEntity("test_power_sensor")
    component = hass.data[SENSOR_DATA_COMPONENT]
    await component.async_add_entities([entity])
    await hass.async_block_till_done()
    return entity
