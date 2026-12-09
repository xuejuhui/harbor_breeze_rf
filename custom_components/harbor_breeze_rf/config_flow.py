"""Config flow for the Harbor Breeze RF integration."""

from typing import Any

import voluptuous as vol
from homeassistant.components.radio_frequency import async_get_transmitters
from homeassistant.config_entries import ConfigEntry, ConfigFlow, ConfigFlowResult
from homeassistant.const import CONF_ADDRESS
from homeassistant.data_entry_flow import AbortFlow
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers import selector

from .const import (
    ADDRESS_MAX,
    ADDRESS_MIN,
    CONF_MODEL,
    CONF_TRANSMITTER,
    DEFAULT_ADDRESS,
    DEFAULT_MODEL,
    DOMAIN,
    FREQUENCY,
    MODELS,
    MODULATION,
)


def _build_schema(transmitters: list[str]) -> vol.Schema:
    """Build the form schema for the transmitter, address and model selection."""
    return vol.Schema(
        {
            vol.Required(CONF_TRANSMITTER): selector.EntitySelector(
                selector.EntitySelectorConfig(include_entities=transmitters),
            ),
            vol.Required(CONF_ADDRESS, default=DEFAULT_ADDRESS): vol.All(
                selector.NumberSelector(
                    selector.NumberSelectorConfig(
                        min=ADDRESS_MIN,
                        max=ADDRESS_MAX,
                        mode=selector.NumberSelectorMode.BOX,
                    )
                ),
                vol.Coerce(int),
            ),
            vol.Required(CONF_MODEL, default=DEFAULT_MODEL): selector.SelectSelector(
                selector.SelectSelectorConfig(
                    options=MODELS,
                    translation_key=CONF_MODEL,
                    mode=selector.SelectSelectorMode.LIST,
                )
            ),
        }
    )


class HarborBreezeConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle a config flow for Harbor Breeze RF."""

    VERSION = 1

    def _get_transmitters_or_abort(self) -> list[str]:
        """Return compatible transmitters or abort with the appropriate reason."""
        try:
            transmitters = async_get_transmitters(self.hass, FREQUENCY, MODULATION)
        except HomeAssistantError as err:
            raise AbortFlow("no_transmitters") from err

        if not transmitters:
            raise AbortFlow(
                "no_compatible_transmitters",
                description_placeholders={
                    "frequency": f"{FREQUENCY // 1_000_000} MHz",
                    "modulation": MODULATION.name,
                },
            )

        return transmitters

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Handle the initial step."""
        return await self._async_handle_step("user", user_input)

    async def async_step_reconfigure(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Handle a reconfiguration flow."""
        return await self._async_handle_step(
            "reconfigure", user_input, self._get_reconfigure_entry()
        )

    async def _async_handle_step(
        self,
        step_id: str,
        user_input: dict[str, Any] | None,
        entry: ConfigEntry | None = None,
    ) -> ConfigFlowResult:
        """Handle both steps; ``entry`` is set only when reconfiguring."""
        transmitters = self._get_transmitters_or_abort()
        registry = er.async_get(self.hass)

        if user_input is not None:
            entity_entry = registry.async_get(user_input[CONF_TRANSMITTER])
            if entity_entry is None:
                suggested = {
                    key: user_input[key]
                    for key in (CONF_ADDRESS, CONF_MODEL)
                    if key in user_input
                }
                return self.async_show_form(
                    step_id=step_id,
                    data_schema=self.add_suggested_values_to_schema(
                        _build_schema(transmitters), suggested
                    ),
                    errors={"base": "transmitter_not_found"},
                )

            address = int(user_input[CONF_ADDRESS])
            unique_id = f"{entity_entry.id}_{address}"
            data = {
                CONF_TRANSMITTER: entity_entry.id,
                CONF_ADDRESS: address,
                CONF_MODEL: user_input.get(CONF_MODEL, DEFAULT_MODEL),
            }
            title = f"Harbor Breeze RF Fan ({address})"

            if entry is None:
                await self.async_set_unique_id(unique_id)
                self._abort_if_unique_id_configured()
                return self.async_create_entry(title=title, data=data)

            existing_entry = self.hass.config_entries.async_entry_for_domain_unique_id(
                DOMAIN, unique_id
            )
            if existing_entry and existing_entry is not entry:
                return self.async_abort(reason="already_configured")
            return self.async_update_reload_and_abort(
                entry, unique_id=unique_id, title=title, data=data
            )

        suggested_values: dict[str, Any] | None = None
        if entry is not None:
            entity_entry = registry.async_get(entry.data[CONF_TRANSMITTER])
            suggested_values = {
                CONF_TRANSMITTER: entity_entry.entity_id if entity_entry else None,
                CONF_ADDRESS: entry.data[CONF_ADDRESS],
                CONF_MODEL: entry.data.get(CONF_MODEL, DEFAULT_MODEL),
            }

        data_schema = _build_schema(transmitters)
        if suggested_values is not None:
            data_schema = self.add_suggested_values_to_schema(
                data_schema, suggested_values
            )
        return self.async_show_form(step_id=step_id, data_schema=data_schema)
