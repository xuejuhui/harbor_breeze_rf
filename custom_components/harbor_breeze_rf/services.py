"""Services for the Harbor Breeze RF integration."""

import voluptuous as vol
from homeassistant.components.fan import (
    ATTR_DIRECTION,
    ATTR_PERCENTAGE,
    ATTR_PRESET_MODE,
    DIRECTION_FORWARD,
    DIRECTION_REVERSE,
)
from homeassistant.const import (
    ATTR_ENTITY_ID,
    ATTR_STATE,
    ENTITY_MATCH_ALL,
    STATE_OFF,
    STATE_ON,
)
from homeassistant.core import HomeAssistant, ServiceCall, callback
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.service import async_extract_entity_ids

from .const import DATA_ENTITIES, DOMAIN, PRESET_MODE_BREEZE
from .entity import HarborBreezeEntity

SERVICE_SYNC = "sync"

SYNC_SCHEMA = cv.make_entity_service_schema(
    {
        vol.Required(ATTR_STATE): vol.In([STATE_ON, STATE_OFF]),
        vol.Optional(ATTR_PERCENTAGE): vol.All(
            vol.Coerce(int), vol.Range(min=1, max=100)
        ),
        vol.Optional(ATTR_DIRECTION): vol.In([DIRECTION_FORWARD, DIRECTION_REVERSE]),
        vol.Optional(ATTR_PRESET_MODE): vol.In([PRESET_MODE_BREEZE]),
    }
)


@callback
def async_setup_services(hass: HomeAssistant) -> None:
    """Register the integration services once."""
    if hass.services.has_service(DOMAIN, SERVICE_SYNC):
        return
    hass.services.async_register(DOMAIN, SERVICE_SYNC, _async_sync, SYNC_SCHEMA)


@callback
def async_unload_services(hass: HomeAssistant) -> None:
    """Remove the integration services."""
    if hass.services.has_service(DOMAIN, SERVICE_SYNC):
        hass.services.async_remove(DOMAIN, SERVICE_SYNC)


async def _async_sync(call: ServiceCall) -> None:
    """Write the assumed state of the targeted entities without transmitting."""
    entities: dict[str, HarborBreezeEntity] = call.hass.data.get(DATA_ENTITIES, {})

    if call.data.get(ATTR_ENTITY_ID) == ENTITY_MATCH_ALL:
        targets = list(entities.values())
    else:
        entity_ids = await async_extract_entity_ids(call)
        targets = []
        for entity_id in sorted(entity_ids):
            entity = entities.get(entity_id)
            if entity is None:
                raise ServiceValidationError(
                    translation_domain=DOMAIN,
                    translation_key="not_harbor_breeze_rf_entity",
                    translation_placeholders={"entity_id": entity_id},
                )
            targets.append(entity)

    if not targets:
        raise ServiceValidationError(
            translation_domain=DOMAIN,
            translation_key="no_targets",
        )

    sync_state = {
        ATTR_STATE: call.data[ATTR_STATE],
        ATTR_PERCENTAGE: call.data.get(ATTR_PERCENTAGE),
        ATTR_DIRECTION: call.data.get(ATTR_DIRECTION),
        ATTR_PRESET_MODE: call.data.get(ATTR_PRESET_MODE),
    }
    # Validate every target first so a bad target cannot leave earlier
    # targets synced after the call has already failed.
    for entity in targets:
        entity.validate_sync_state(**sync_state)
    for entity in targets:
        await entity.async_sync_state(**sync_state)
