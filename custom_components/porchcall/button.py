"""Button that plays a test sound on the doorbell."""

from __future__ import annotations

import asyncio
import math
import sys
from typing import Any

from homeassistant.components.button import ButtonEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_HOST, EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .config_flow import async_check
from .const import CONF_GAIN, DOMAIN
from .go2rtc_config import SCRIPT
from .listen import Listener, analyse, async_find_source
from .talk import LEVEL, log

CHUNK = 160  # 20 ms at 8 kHz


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
    """Add the test button."""
    async_add_entities([TestSoundButton(entry)])


class TestSoundButton(ButtonEntity):
    """Play a chime through the speaker, without go2rtc or a phone.

    If the doorbell has a camera entity, the button listens along and tells
    whether the chime was really heard at the door.
    """

    _attr_has_entity_name = True
    _attr_translation_key = "test_sound"
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_icon = "mdi:volume-high"

    def __init__(self, entry: ConfigEntry) -> None:
        """Initialize the button."""
        self._host = entry.data[CONF_HOST]
        self._gain = entry.data[CONF_GAIN]
        self._lock = asyncio.Lock()
        self._attr_extra_state_attributes: dict[str, Any] = {"heard_at_the_door": None}
        self._attr_unique_id = f"{entry.entry_id}_test_sound"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name=entry.title,
            manufacturer="Aqara",
            model="G410",
        )

    async def async_press(self) -> None:
        """Play the chime."""
        if self._lock.locked():
            return
        async with self._lock:
            if await async_check(self._host):
                raise HomeAssistantError(
                    translation_domain=DOMAIN, translation_key="cannot_connect"
                )
            sound = await self.hass.async_add_executor_job(_chime)
            source = await async_find_source(self.hass, self._host)
            listener = Listener(source) if source else None
            listening = False
            begin = 0
            try:
                if listener:
                    listening = await listener.start()
                    begin = listener.position
                await self._play(sound)
                if listening:
                    await asyncio.sleep(4)  # the camera runs behind
            finally:
                samples = await listener.stop() if listener else None
            heard: bool | None = None
            if not listening:
                text = "could not listen along: " + (
                    "no sound from the camera" if source else "no camera entity for this doorbell"
                )
            else:
                heard, text = await self.hass.async_add_executor_job(analyse, samples, begin)
                text = ("HEARD at the door" if heard else "NOT heard at the door") + ", " + text
            await self.hass.async_add_executor_job(log, "test sound: " + text)
            self._attr_extra_state_attributes = {"heard_at_the_door": heard}
            self.async_write_ha_state()

    async def _play(self, sound: bytes) -> None:
        """Send the chime to the doorbell in real time."""
        process = await asyncio.create_subprocess_exec(
            sys.executable,
            str(SCRIPT),
            self._host,
            f"{self._gain:g}",
            stdin=asyncio.subprocess.PIPE,
        )
        try:
            # the script drops audio that comes in faster than real time
            start = self.hass.loop.time()
            for pos in range(0, len(sound), CHUNK):
                process.stdin.write(sound[pos : pos + CHUNK])
                wait = start + pos / 8000 - self.hass.loop.time()
                await asyncio.sleep(max(0, wait))
            process.stdin.close()
            async with asyncio.timeout(10):
                await process.wait()
        except (OSError, TimeoutError) as err:
            raise HomeAssistantError(
                translation_domain=DOMAIN, translation_key="cannot_connect"
            ) from err
        finally:
            if process.returncode is None:
                process.terminate()
