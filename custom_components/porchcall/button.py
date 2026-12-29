"""Button that plays a test sound on the doorbell."""

from __future__ import annotations

import hashlib
import math

from homeassistant.components.button import ButtonEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import (
    CONF_ASSISTANT,
    CONF_GAIN,
    CONF_PHRASES,
    DOMAIN,
    SIGNAL_ASSISTANT,
)
from .speak import async_ask_assistant, async_play, async_say
from .talk import LEVEL


def _chime() -> bytes:
    """Return two soft tones as A-law, with silence around them."""
    table = sorted((LEVEL[code], code) for code in range(128, 256))
    table += [(-level, code & 0x7F) for level, code in table]

    def encode(value: float) -> int:
        return min(table, key=lambda item: abs(item[0] - value))[1]

    sound = bytearray(b"\xd5" * 6400)
    for tone in (660, 520):
        for i in range(4000):
            fade = min(1, i / 200) * math.exp(-i / 1600)
            sound.append(encode(4000 * fade * math.sin(2 * math.pi * tone * i / 8000)))
    return bytes(sound + b"\xd5" * 2400)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add the test button, one button per sentence and the assistant."""
    buttons: list[PorchCallButton] = [TestSoundButton(entry)]
    buttons += [SentenceButton(entry, text) for text in entry.options.get(CONF_PHRASES, [])]
    if entry.options.get(CONF_ASSISTANT):
        buttons.append(AssistantButton(entry))
    # forget the buttons of sentences that were removed
    registry = er.async_get(hass)
    wanted = {button.unique_id for button in buttons}
    for old in er.async_entries_for_config_entry(registry, entry.entry_id):
        if old.domain == "button" and old.unique_id not in wanted:
            registry.async_remove(old.entity_id)
    async_add_entities(buttons)


class PorchCallButton(ButtonEntity):
    """Base for the buttons of a doorbell."""

    _attr_has_entity_name = True

    def __init__(self, entry: ConfigEntry, key: str) -> None:
        """Initialize the button."""
        self._entry = entry
        self._attr_unique_id = f"{entry.entry_id}_{key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name=entry.title,
            manufacturer="Aqara",
            model="G410",
        )


class TestSoundButton(PorchCallButton):
    """Play a chime through the speaker, without go2rtc or a phone."""

    _attr_translation_key = "test_sound"
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_icon = "mdi:volume-high"

    def __init__(self, entry: ConfigEntry) -> None:
        """Initialize the button."""
        super().__init__(entry, "test_sound")

    async def async_press(self) -> None:
        """Play the chime."""
        sound = await self.hass.async_add_executor_job(_chime)
        await async_play(self.hass, self._entry, sound, self._entry.data[CONF_GAIN])


class SentenceButton(PorchCallButton):
    """Speak one fixed sentence at the door."""

    _attr_icon = "mdi:message-text"

    def __init__(self, entry: ConfigEntry, text: str) -> None:
        """Initialize the button."""
        key = hashlib.sha256(text.encode()).hexdigest()[:12]
        super().__init__(entry, f"say_{key}")
        self._text = text
        self._attr_name = text if len(text) <= 60 else f"{text[:59]}…"

    async def async_press(self) -> None:
        """Speak the sentence."""
        await async_say(self.hass, self._entry, self._text)


class AssistantButton(PorchCallButton):
    """Let the assistant think of something to say at the door."""

    _attr_translation_key = "assistant"
    _attr_icon = "mdi:account-voice"

    def __init__(self, entry: ConfigEntry) -> None:
        """Initialize the button."""
        super().__init__(entry, "assistant")

    @property
    def available(self) -> bool:
        """Return whether the assistant is turned on."""
        return bool(self._entry.runtime_data.assistant_on)

    async def async_added_to_hass(self) -> None:
        """Follow the switch."""
        await super().async_added_to_hass()
        signal = SIGNAL_ASSISTANT.format(self._entry.entry_id)
        self.async_on_remove(
            async_dispatcher_connect(self.hass, signal, self.async_write_ha_state)
        )

    async def async_press(self) -> None:
        """Speak what the assistant makes up."""
        await async_ask_assistant(self.hass, self._entry, None, self._context)
