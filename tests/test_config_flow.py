"""Test the Harbor Breeze RF config flow."""

from homeassistant.components.radio_frequency import DATA_COMPONENT
from homeassistant.components.radio_frequency import DOMAIN as RF_DOMAIN
from homeassistant.config_entries import SOURCE_USER
from homeassistant.const import CONF_ADDRESS
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers import entity_registry as er
from homeassistant.setup import async_setup_component
from pytest_homeassistant.common import MockConfigEntry

from custom_components.harbor_breeze_rf.const import (
    CONF_MODEL,
    CONF_POWER_SENSOR,
    CONF_POWER_THRESHOLD,
    CONF_TRANSMITTER,
    DEFAULT_MODEL,
    DOMAIN,
    MODEL_ALTERNATE,
    MODEL_STANDARD,
)

from .common import MockPowerSensorEntity, MockRadioFrequencyEntity
from .conftest import POWER_SENSOR_ENTITY_ID, TRANSMITTER_ENTITY_ID


async def test_user_flow_success(
    hass: HomeAssistant,
    mock_rf_entity: MockRadioFrequencyEntity,
    entity_registry: er.EntityRegistry,
) -> None:
    """Test successful user flow creation."""
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "user"
    assert CONF_ADDRESS in result["data_schema"].schema
    assert CONF_MODEL in result["data_schema"].schema

    entity_entry = entity_registry.async_get(TRANSMITTER_ENTITY_ID)
    assert entity_entry is not None

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        user_input={
            CONF_TRANSMITTER: TRANSMITTER_ENTITY_ID,
            CONF_ADDRESS: 123,
            CONF_MODEL: MODEL_STANDARD,
        },
    )

    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "Harbor Breeze RF Fan (123)"
    assert result["data"] == {
        CONF_TRANSMITTER: entity_entry.id,
        CONF_ADDRESS: 123,
        CONF_MODEL: MODEL_STANDARD,
    }
    assert result["result"].unique_id == f"{entity_entry.id}_123"


async def test_user_flow_model_defaults_to_standard(
    hass: HomeAssistant,
    mock_rf_entity: MockRadioFrequencyEntity,
) -> None:
    """Test the model defaults when it is omitted from the user input."""
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        user_input={
            CONF_TRANSMITTER: TRANSMITTER_ENTITY_ID,
            CONF_ADDRESS: 123,
        },
    )

    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"][CONF_MODEL] == DEFAULT_MODEL


async def test_user_flow_alternate_model(
    hass: HomeAssistant,
    mock_rf_entity: MockRadioFrequencyEntity,
) -> None:
    """Test creating an entry with the alternate code set."""
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        user_input={
            CONF_TRANSMITTER: TRANSMITTER_ENTITY_ID,
            CONF_ADDRESS: 123,
            CONF_MODEL: MODEL_ALTERNATE,
        },
    )

    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"][CONF_MODEL] == MODEL_ALTERNATE


async def test_unique_id_already_configured(
    hass: HomeAssistant,
    mock_config_entry: MockConfigEntry,
) -> None:
    """Test aborting when the same transmitter+address is already configured."""
    mock_config_entry.add_to_hass(hass)

    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        user_input={
            CONF_TRANSMITTER: TRANSMITTER_ENTITY_ID,
            CONF_ADDRESS: 123,
        },
    )

    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "already_configured"


async def test_same_transmitter_different_address_is_allowed(
    hass: HomeAssistant,
    mock_config_entry: MockConfigEntry,
    mock_rf_entity: MockRadioFrequencyEntity,
    entity_registry: er.EntityRegistry,
) -> None:
    """A second fan on the same transmitter but a different address is allowed."""
    mock_config_entry.add_to_hass(hass)

    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        user_input={
            CONF_TRANSMITTER: TRANSMITTER_ENTITY_ID,
            CONF_ADDRESS: 456,
        },
    )

    entity_entry = entity_registry.async_get(TRANSMITTER_ENTITY_ID)
    assert entity_entry is not None
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"][CONF_ADDRESS] == 456
    assert result["result"].unique_id == f"{entity_entry.id}_456"


async def test_no_transmitters(hass: HomeAssistant) -> None:
    """Test the flow aborts when no RF transmitters are registered at all."""
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )

    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "no_transmitters"


async def test_recover_after_no_transmitters(
    hass: HomeAssistant,
) -> None:
    """User can re-init the flow after the radio_frequency integration loads."""
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "no_transmitters"

    assert await async_setup_component(hass, RF_DOMAIN, {})
    await hass.async_block_till_done()
    transmitter = MockRadioFrequencyEntity(
        "test_rf_transmitter",
        frequency_ranges=[(315_000_000, 315_000_000)],
    )
    await hass.data[DATA_COMPONENT].async_add_entities([transmitter])

    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "user"


async def test_no_compatible_transmitters(
    hass: HomeAssistant,
    mock_rf_entity: MockRadioFrequencyEntity,
) -> None:
    """Test aborting when transmitters exist but none support 315 MHz OOK."""
    # Configure mock RF entity to support 433 MHz instead of 315 MHz
    mock_rf_entity._frequency_ranges = [(433_000_000, 434_000_000)]

    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )

    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "no_compatible_transmitters"


async def test_reconfigure_flow_success(
    hass: HomeAssistant,
    mock_config_entry: MockConfigEntry,
    mock_rf_entity: MockRadioFrequencyEntity,
    entity_registry: er.EntityRegistry,
) -> None:
    """Test successful reconfiguration of transmitter or address."""
    mock_config_entry.add_to_hass(hass)

    result = await mock_config_entry.start_reconfigure_flow(hass)
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "reconfigure"

    # Reconfigure the address from 123 to 456 and switch to the alternate model
    entity_entry = entity_registry.async_get(TRANSMITTER_ENTITY_ID)
    assert entity_entry is not None

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        user_input={
            CONF_TRANSMITTER: TRANSMITTER_ENTITY_ID,
            CONF_ADDRESS: 456,
            CONF_MODEL: MODEL_ALTERNATE,
        },
    )

    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "reconfigure_successful"
    assert mock_config_entry.data[CONF_ADDRESS] == 456
    assert mock_config_entry.data[CONF_MODEL] == MODEL_ALTERNATE
    assert mock_config_entry.unique_id == f"{entity_entry.id}_456"


async def test_reconfigure_defaults_model_for_existing_entries(
    hass: HomeAssistant,
    mock_config_entry: MockConfigEntry,
    mock_rf_entity: MockRadioFrequencyEntity,
) -> None:
    """Test a reconfiguration adds the default model to an entry that has none."""
    mock_config_entry.add_to_hass(hass)

    result = await mock_config_entry.start_reconfigure_flow(hass)
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        user_input={
            CONF_TRANSMITTER: TRANSMITTER_ENTITY_ID,
            CONF_ADDRESS: 456,
        },
    )

    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "reconfigure_successful"
    assert mock_config_entry.data[CONF_MODEL] == DEFAULT_MODEL


async def test_reconfigure_flow_already_configured(
    hass: HomeAssistant,
    mock_config_entry: MockConfigEntry,
    mock_rf_entity: MockRadioFrequencyEntity,
    entity_registry: er.EntityRegistry,
) -> None:
    """Test reconfiguration aborts when the target unique ID is taken."""
    mock_config_entry.add_to_hass(hass)

    entity_entry = entity_registry.async_get(TRANSMITTER_ENTITY_ID)
    assert entity_entry is not None

    # Set up a second entry at address 456
    config_entry_two = MockConfigEntry(
        domain=DOMAIN,
        title="Harbor Breeze RF Fan (456)",
        data={
            CONF_TRANSMITTER: entity_entry.id,
            CONF_ADDRESS: 456,
        },
        unique_id=f"{entity_entry.id}_456",
    )
    config_entry_two.add_to_hass(hass)

    # Reconfigure the first entry (currently at 123) to 456
    result = await mock_config_entry.start_reconfigure_flow(hass)
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "reconfigure"

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        user_input={
            CONF_TRANSMITTER: TRANSMITTER_ENTITY_ID,
            CONF_ADDRESS: 456,
        },
    )

    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "already_configured"


async def test_user_flow_with_power_sensor(
    hass: HomeAssistant,
    mock_rf_entity: MockRadioFrequencyEntity,
    mock_power_sensor: MockPowerSensorEntity,
    entity_registry: er.EntityRegistry,
) -> None:
    """Test selecting a power sensor stores its registry UUID and threshold."""
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        user_input={
            CONF_TRANSMITTER: TRANSMITTER_ENTITY_ID,
            CONF_ADDRESS: 123,
            CONF_POWER_SENSOR: POWER_SENSOR_ENTITY_ID,
            CONF_POWER_THRESHOLD: 7.5,
            CONF_MODEL: MODEL_STANDARD,
        },
    )

    assert result["type"] is FlowResultType.CREATE_ENTRY
    sensor_entry = entity_registry.async_get(POWER_SENSOR_ENTITY_ID)
    assert sensor_entry is not None
    assert result["data"][CONF_POWER_SENSOR] == sensor_entry.id
    assert result["data"][CONF_POWER_THRESHOLD] == 7.5


async def test_reconfigure_with_power_sensor(
    hass: HomeAssistant,
    mock_config_entry: MockConfigEntry,
    mock_power_sensor: MockPowerSensorEntity,
    entity_registry: er.EntityRegistry,
) -> None:
    """Test reconfiguring can add a power sensor and threshold."""
    mock_config_entry.add_to_hass(hass)

    result = await mock_config_entry.start_reconfigure_flow(hass)
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        user_input={
            CONF_TRANSMITTER: TRANSMITTER_ENTITY_ID,
            CONF_ADDRESS: 123,
            CONF_POWER_SENSOR: POWER_SENSOR_ENTITY_ID,
            CONF_POWER_THRESHOLD: 3.0,
        },
    )

    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "reconfigure_successful"
    sensor_entry = entity_registry.async_get(POWER_SENSOR_ENTITY_ID)
    assert sensor_entry is not None
    assert mock_config_entry.data[CONF_POWER_SENSOR] == sensor_entry.id
    assert mock_config_entry.data[CONF_POWER_THRESHOLD] == 3.0


async def test_user_flow_power_sensor_already_configured(
    hass: HomeAssistant,
    mock_rf_entity: MockRadioFrequencyEntity,
    mock_power_sensor: MockPowerSensorEntity,
    mock_power_config_entry: MockConfigEntry,
) -> None:
    """Test a power sensor already used by another fan aborts the flow."""
    mock_power_config_entry.add_to_hass(hass)

    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        user_input={
            CONF_TRANSMITTER: TRANSMITTER_ENTITY_ID,
            CONF_ADDRESS: 456,
            CONF_POWER_SENSOR: POWER_SENSOR_ENTITY_ID,
            CONF_MODEL: MODEL_STANDARD,
        },
    )

    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "power_sensor_already_configured"


async def test_user_flow_invalid_power_sensor_device_class(
    hass: HomeAssistant,
    mock_rf_entity: MockRadioFrequencyEntity,
    entity_registry: er.EntityRegistry,
) -> None:
    """Test a non-power sensor is rejected server-side."""
    entity_registry.async_get_or_create(
        "sensor",
        "test",
        "temp_unique_id",
        suggested_object_id="temp_sensor",
        original_device_class="temperature",
    )
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        user_input={
            CONF_TRANSMITTER: TRANSMITTER_ENTITY_ID,
            CONF_ADDRESS: 123,
            CONF_POWER_SENSOR: "sensor.temp_sensor",
            CONF_MODEL: MODEL_STANDARD,
        },
    )

    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {CONF_POWER_SENSOR: "invalid_power_sensor"}


async def test_reconfigure_preserves_missing_power_sensor(
    hass: HomeAssistant,
    mock_rf_entity: MockRadioFrequencyEntity,
    entity_registry: er.EntityRegistry,
) -> None:
    """Test reconfiguring keeps a stored sensor whose registry entry is gone."""
    transmitter_entry = entity_registry.async_get(TRANSMITTER_ENTITY_ID)
    assert transmitter_entry is not None
    config_entry = MockConfigEntry(
        domain=DOMAIN,
        title="Harbor Breeze RF Fan (123)",
        data={
            CONF_TRANSMITTER: transmitter_entry.id,
            CONF_ADDRESS: 123,
            CONF_POWER_SENSOR: "missing-sensor-uuid",
            CONF_POWER_THRESHOLD: 5.0,
        },
        unique_id=f"{transmitter_entry.id}_123",
    )
    config_entry.add_to_hass(hass)

    result = await config_entry.start_reconfigure_flow(hass)
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        user_input={
            CONF_TRANSMITTER: TRANSMITTER_ENTITY_ID,
            CONF_ADDRESS: 456,
        },
    )

    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "reconfigure_successful"
    assert config_entry.data[CONF_ADDRESS] == 456
    assert config_entry.data[CONF_POWER_SENSOR] == "missing-sensor-uuid"
