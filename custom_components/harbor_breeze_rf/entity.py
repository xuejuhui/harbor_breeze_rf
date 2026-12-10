"""Common entity for the Harbor Breeze RF integration."""

import asyncio
import logging
import math
from abc import abstractmethod
from collections.abc import Callable

from homeassistant.components.radio_frequency import (
    RadioFrequencyTransmitterConsumerEntity,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import (
    ATTR_UNIT_OF_MEASUREMENT,
    CONF_ADDRESS,
    STATE_OFF,
    STATE_ON,
    STATE_UNAVAILABLE,
    STATE_UNKNOWN,
    UnitOfPower,
)
from homeassistant.core import Event, State, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.event import (
    async_track_entity_registry_updated_event,
    async_track_state_change_event,
)
from homeassistant.util.unit_conversion import PowerConverter
from rf_protocols.codes.harbor_breeze.a25 import HarborBreezeA25Command

from .codes import COMMANDS_BY_MODEL, HarborBreezeCommands
from .const import (
    CONF_MODEL,
    CONF_POWER_SENSOR,
    CONF_POWER_THRESHOLD,
    CONF_TRANSMITTER,
    DATA_ENTITIES,
    DATA_TRANSMIT_LOCK,
    DEFAULT_MODEL,
    DEFAULT_POWER_THRESHOLD_W,
    DOMAIN,
)

_LOGGER = logging.getLogger(__name__)


class HarborBreezeEntity(RadioFrequencyTransmitterConsumerEntity):
    """Harbor Breeze RF base entity."""

    _attr_assumed_state = True
    _attr_has_entity_name = True

    # "fan" or "light", set by the platform subclasses.
    _kind: str = ""

    # Serializes this entity's commands so concurrent calls cannot both read
    # the pre-command assumed state and double-send a toggle code.
    _command_lock: asyncio.Lock
    # Replaced with a hass-wide lock in async_added_to_hass so entities that
    # share a transmitter never transmit at the same time.
    _transmit_lock: asyncio.Lock

    def __init__(self, entry: ConfigEntry) -> None:
        """Initialize the entity."""
        self._command_lock = asyncio.Lock()
        self._transmit_lock = asyncio.Lock()
        # The transmitter is stored as a registry UUID so it survives renames.
        self._transmitter: str = entry.data[CONF_TRANSMITTER]
        self._address: int = entry.data[CONF_ADDRESS]
        self._entry_id: str = entry.entry_id
        self._power_sensor_uuid: str | None = entry.data.get(CONF_POWER_SENSOR)
        self._power_threshold: float = float(
            entry.data.get(CONF_POWER_THRESHOLD, DEFAULT_POWER_THRESHOLD_W)
        )
        # Set by the platform subclasses once restore-state has been applied.
        self._restored = False
        self._commands: HarborBreezeCommands = COMMANDS_BY_MODEL.get(
            entry.data.get(CONF_MODEL, DEFAULT_MODEL),
            COMMANDS_BY_MODEL[DEFAULT_MODEL],
        )
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            manufacturer="Harbor Breeze",
            model="A25 Fan",
        )

    async def async_added_to_hass(self) -> None:
        """Resolve the transmitter entity and track its availability."""
        self._transmit_lock = self.hass.data.setdefault(
            DATA_TRANSMIT_LOCK, asyncio.Lock()
        )
        self.hass.data.setdefault(DATA_ENTITIES, {})[self.entity_id] = self
        self._async_setup_power_tracking()

        entity_id = er.async_resolve_entity_id(
            er.async_get(self.hass), self._transmitter
        )
        if entity_id is None:
            _LOGGER.warning(
                "Transmitter %s used by %s is no longer in the entity registry",
                self._transmitter,
                self.entity_id,
            )
            self._attr_available = False
            return

        self._rf_transmitter_entity_id = entity_id
        await super().async_added_to_hass()

    async def async_will_remove_from_hass(self) -> None:
        """Stop tracking the entity for the sync service."""
        entities: dict[str, HarborBreezeEntity] | None = self.hass.data.get(
            DATA_ENTITIES
        )
        if entities is not None:
            entities.pop(self.entity_id, None)
        await super().async_will_remove_from_hass()

    def _async_setup_power_tracking(self) -> None:
        """Subscribe to the configured power sensor, if any.

        The current reading is deliberately not applied here: this runs
        inside the base ``async_added_to_hass``, before the platform
        entities have restored their last state. Subclasses evaluate the
        current reading after restore via ``_async_apply_current_power_state``.
        """
        if self._power_sensor_uuid is None:
            return
        entity_id = er.async_resolve_entity_id(
            er.async_get(self.hass), self._power_sensor_uuid
        )
        if entity_id is None:
            _LOGGER.warning(
                "Power sensor %s used by %s is no longer in the entity registry",
                self._power_sensor_uuid,
                self.entity_id,
            )
            return

        remove_trackers: list[Callable[[], None]] = []

        def _subscribe(current_entity_id: str) -> None:
            for remove in remove_trackers:
                remove()
            remove_trackers.clear()

            @callback
            def _power_sensor_changed(event: Event) -> None:
                new_state: State | None = event.data["new_state"]
                if new_state is not None:
                    self._async_handle_power_state(new_state)

            @callback
            def _power_sensor_registry_changed(event: Event) -> None:
                if event.data["action"] != "update":
                    return
                new_entity_id = er.async_resolve_entity_id(
                    er.async_get(self.hass),
                    self._power_sensor_uuid,  # type: ignore[arg-type]
                )
                if new_entity_id is not None and new_entity_id != current_entity_id:
                    _subscribe(new_entity_id)

            remove_trackers.append(
                async_track_state_change_event(
                    self.hass, [current_entity_id], _power_sensor_changed
                )
            )
            remove_trackers.append(
                async_track_entity_registry_updated_event(
                    self.hass, [current_entity_id], _power_sensor_registry_changed
                )
            )

        _subscribe(entity_id)

        def _remove_trackers() -> None:
            for remove in remove_trackers:
                remove()

        self.async_on_remove(_remove_trackers)

    def _async_apply_current_power_state(self) -> None:
        """Evaluate the power sensor's current reading (called after restore)."""
        if self._power_sensor_uuid is None:
            return
        entity_id = er.async_resolve_entity_id(
            er.async_get(self.hass), self._power_sensor_uuid
        )
        if (
            entity_id is not None
            and (current_state := self.hass.states.get(entity_id)) is not None
        ):
            self._async_handle_power_state(current_state)

    def _async_handle_power_state(self, new_state: State) -> None:
        """Correct the assumed state from a power sensor reading (watts)."""
        if new_state.state in (STATE_UNAVAILABLE, STATE_UNKNOWN):
            return
        try:
            watts = float(new_state.state)
        except TypeError, ValueError:
            return
        unit = new_state.attributes.get(ATTR_UNIT_OF_MEASUREMENT)
        if unit is not None:
            try:
                watts = PowerConverter.convert(watts, unit, UnitOfPower.WATT)
            except ValueError:
                return
        if not math.isfinite(watts):
            return

        if watts < self._power_threshold:
            # No draw on the shared circuit: fan and light are both off.
            if self._assumed_is_on():
                self.hass.async_create_task(
                    self._async_apply_power_correction(watts),
                    name=f"{DOMAIN} power correction",
                )
            return

        # With draw present the fan is on only if the light is not the load.
        if (
            self._kind == "fan"
            and not self._assumed_is_on()
            and not self._light_assumed_on()
        ):
            self.hass.async_create_task(
                self._async_apply_power_correction(watts),
                name=f"{DOMAIN} power correction",
            )

    async def _async_apply_power_correction(self, watts: float) -> None:
        """Apply a power correction, rechecked under the command lock."""
        async with self._command_lock:
            if watts < self._power_threshold:
                if self._assumed_is_on():
                    await self._async_sync_state_locked(state=STATE_OFF)
            elif (
                self._kind == "fan"
                and not self._assumed_is_on()
                and not self._light_assumed_on()
            ):
                await self._async_sync_state_locked(state=STATE_ON)

    def _light_assumed_on(self) -> bool:
        """Return whether the sibling light blocks fan-on inference.

        True while the light has not finished restoring, is on, or has not
        been added yet — during startup its registry entry may not exist
        yet either, so absence cannot be taken as "off". Fan-on inference
        therefore requires a present, restored, off light; the light
        re-triggers this entity's evaluation once it has restored.
        """
        entities: dict[str, HarborBreezeEntity] = self.hass.data.get(DATA_ENTITIES, {})
        for entity in entities.values():
            if entity._kind == "light" and entity._entry_id == self._entry_id:
                return not entity._restored or entity._assumed_is_on()
        return True

    @abstractmethod
    async def _async_sync_state_locked(
        self,
        *,
        state: str,
        percentage: int | None = None,
        direction: str | None = None,
        preset_mode: str | None = None,
    ) -> None:
        """Apply a sync. Caller must hold ``_command_lock`` and have validated."""

    @abstractmethod
    def _assumed_is_on(self) -> bool:
        """Return the assumed on/off state of this entity."""

    async def _async_transmit(self, command: int) -> None:
        """Send a 6-bit command value to the configured receiver address."""
        if getattr(self, "_rf_transmitter_entity_id", None) is None:
            raise HomeAssistantError(
                translation_domain=DOMAIN,
                translation_key="transmitter_unavailable",
                translation_placeholders={"entity_id": self.entity_id},
            )
        async with self._transmit_lock:
            await self._send_command(
                HarborBreezeA25Command(address=self._address, command=command)
            )

    @abstractmethod
    def validate_sync_state(
        self,
        *,
        state: str,
        percentage: int | None = None,
        direction: str | None = None,
        preset_mode: str | None = None,
    ) -> None:
        """Raise if this entity does not support the given sync fields."""

    @abstractmethod
    async def async_sync_state(
        self,
        *,
        state: str,
        percentage: int | None = None,
        direction: str | None = None,
        preset_mode: str | None = None,
    ) -> None:
        """Set the assumed state without sending an RF command."""
