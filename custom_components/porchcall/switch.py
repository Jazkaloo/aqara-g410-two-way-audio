"""Switch that decides whether the assistant may speak at the door."""

from __future__ import annotations

from typing import Any

from homeassistant.components.switch import SwitchEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.dispatcher import async_dispatcher_send
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import CONF_ASSISTANT, CONF_STREAM, DOMAIN, SIGNAL_ASSISTANT
from .entity import PorchCallEntity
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


class AssistantSwitch(PorchCallEntity, SwitchEntity):
    """Turn the assistant at the door on or off."""

    _attr_translation_key = "assistant"
    _attr_should_poll = False

    def __init__(self, entry: ConfigEntry) -> None:
        """Initialize the switch."""
        super().__init__(entry, "assistant")

    @property
    def is_on(self) -> bool:
        """Return whether the assistant may speak."""
        return self._entry.runtime_data.assistant_on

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
