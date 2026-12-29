"""Switch that decides whether the assistant may speak at the door."""

from __future__ import annotations

from typing import Any

from homeassistant.components.switch import SwitchEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import STATE_OFF
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.dispatcher import async_dispatcher_send
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.restore_state import RestoreEntity

from .const import CONF_ASSISTANT, CONF_STREAM, DOMAIN, SIGNAL_ASSISTANT
from .speak import get_pipeline


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add the switch once an assistant is chosen."""
    if entry.options.get(CONF_ASSISTANT):
        async_add_entities([AssistantSwitch(entry)])
        return
    registry = er.async_get(hass)
    if old := registry.async_get_entity_id("switch", DOMAIN, f"{entry.entry_id}_assistant"):
        registry.async_remove(old)


class AssistantSwitch(SwitchEntity, RestoreEntity):
    """Turn the assistant at the door on or off."""

    _attr_has_entity_name = True
    _attr_translation_key = "assistant"
    _attr_should_poll = False

    def __init__(self, entry: ConfigEntry) -> None:
        """Initialize the switch."""
        self._entry = entry
        self._attr_unique_id = f"{entry.entry_id}_assistant"
        self._attr_device_info = DeviceInfo(identifiers={(DOMAIN, entry.entry_id)})

    @property
    def is_on(self) -> bool:
        """Return whether the assistant may speak."""
        return bool(self._entry.runtime_data.assistant_on)

    @property
    def icon(self) -> str:
        """Return the icon."""
        return "mdi:account-voice" if self.is_on else "mdi:account-voice-off"

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Tell the card which button this switch belongs to, and the name to show."""
        try:
            name = get_pipeline(self.hass, self._entry).name
        except HomeAssistantError:
            name = None
        return {"porchcall_stream": self._entry.data[CONF_STREAM], "assistant": name}

    async def async_added_to_hass(self) -> None:
        """Take the stored state, or the one of version 0.2.0 that did not store it."""
        await super().async_added_to_hass()
        if self._entry.runtime_data.assistant_on is None:
            last = await self.async_get_last_state()
            await self._async_set(last is None or last.state != STATE_OFF)

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Let the assistant speak."""
        await self._async_set(True)

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Keep the assistant quiet."""
        await self._async_set(False)

    async def _async_set(self, on: bool) -> None:
        """Store it right away, so that it also survives a power cut."""
        state = self._entry.runtime_data
        state.assistant_on = on
        self.async_write_ha_state()
        async_dispatcher_send(self.hass, SIGNAL_ASSISTANT.format(self._entry.entry_id))
        await state.store.async_save({"assistant_on": on})
