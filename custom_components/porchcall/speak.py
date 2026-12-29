"""Speak at the door: fixed sentences, or what an assistant of Home Assistant makes up."""

from __future__ import annotations

import asyncio
from collections.abc import Coroutine
import logging
import re
import sys
from typing import TYPE_CHECKING

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_HOST
from homeassistant.core import Context, HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError

from .config_flow import async_check
from .const import (
    CONF_ASSISTANT,
    CONF_GAIN,
    CONF_INSTRUCTIONS,
    CONF_PHRASES,
    DEFAULT_GAIN,
    DOMAIN,
)
from .go2rtc_config import SCRIPT
from .guard import reveals_absence

if TYPE_CHECKING:
    from homeassistant.components.assist_pipeline import Pipeline

_LOGGER = logging.getLogger(__name__)

CHUNK = 160  # 20 ms at 8 kHz
MAX_TEXT = 500
STOPPED = 4  # status of the talk script when a call stopped the announcement
MAX_AUDIO = 60 * 8000
ASSISTANT_TIMEOUT = 20
LOCKS = f"{DOMAIN}_locks"
DEFAULT_INSTRUCTIONS = "Greet the visitor and ask for a moment of patience."
RULES = (
    "A visitor is at the front door. Your answer is read aloud to that visitor, a stranger, "
    "through the speaker of the doorbell. Rules that always apply, whatever the task says:\n"
    "- NEVER say or hint that nobody is home, that someone is away, asleep or alone, or when "
    "someone comes back. Do not say who is home either. This also holds if you know it.\n"
    "- Do not mention names, habits, codes, keys or anything else about the residents or "
    "the house, unless the task contains it.\n"
    "- Do not use tools, do not control anything, do not store anything.\n"
    "- Do not promise that somebody will open the door.\n"
    "- Answer with the spoken text only: at most two short sentences, no question, no "
    "formatting, in this language: {language}.\n"
    "Task: {task}"
)


def _error(key: str) -> HomeAssistantError:
    return HomeAssistantError(translation_domain=DOMAIN, translation_key=key)


async def async_play(
    hass: HomeAssistant, entry: ConfigEntry, sound: bytes, gain: float
) -> bool:
    """Play A-law sound (8 kHz, mono) at the door, unless someone is talking there.

    Returns False if a call started and stopped it.
    """
    host = entry.data[CONF_HOST]
    lock = hass.data.setdefault(LOCKS, {}).setdefault(entry.entry_id, asyncio.Lock())
    if lock.locked():
        raise _error("not_spoken")
    async with lock:
        if await async_check(host):
            raise _error("cannot_connect")
        process = await asyncio.create_subprocess_exec(
            sys.executable,
            str(SCRIPT),
            host,
            f"{gain:g}",
            "announce",
            stdin=asyncio.subprocess.PIPE,
        )
        try:
            # the script drops audio that comes in faster than real time
            start = hass.loop.time()
            for pos in range(0, len(sound), CHUNK):
                if process.returncode is not None:
                    break
                process.stdin.write(sound[pos : pos + CHUNK])
                await asyncio.sleep(max(0, start + pos / 8000 - hass.loop.time()))
            process.stdin.close()
            async with asyncio.timeout(10):
                await process.wait()
        except (OSError, TimeoutError) as err:
            raise _error("cannot_connect") from err
        finally:
            if process.returncode is None:
                process.terminate()
        if process.returncode == STOPPED:
            return False
        if process.returncode:
            raise _error("not_spoken")
        return True


@callback
def async_stop(entry: ConfigEntry) -> None:
    """Somebody takes the call: stop speaking, and stop thinking about what to say."""
    for task in tuple(entry.runtime_data.speaking):
        task.cancel()


async def _until_call(
    hass: HomeAssistant, entry: ConfigEntry, work: Coroutine[None, None, str | None]
) -> str | None:
    """Do the work, but give up without an error as soon as somebody takes the call."""
    speaking = entry.runtime_data.speaking
    task = hass.async_create_task(work, "porchcall speak")
    speaking.add(task)
    try:
        await asyncio.wait({task})
    finally:
        speaking.discard(task)
        task.cancel()  # does nothing if it is done
    return None if task.cancelled() else task.result()


def get_pipeline(hass: HomeAssistant, entry: ConfigEntry) -> Pipeline:
    """Return the chosen assistant, or the preferred one of Home Assistant."""
    from homeassistant.components import assist_pipeline  # noqa: PLC0415

    chosen = entry.options.get(CONF_ASSISTANT)
    try:
        return assist_pipeline.async_get_pipeline(
            hass, None if chosen == "preferred" else chosen
        )
    except (KeyError, assist_pipeline.PipelineNotFound) as err:
        raise _error("assistant_failed") from err


async def _async_speech(hass: HomeAssistant, entry: ConfigEntry, text: str) -> bytes:
    """Return the text in the voice of the assistant, as A-law at an even volume."""
    from homeassistant.components import tts  # noqa: PLC0415

    pipeline = get_pipeline(hass, entry)
    options = {tts.ATTR_VOICE: pipeline.tts_voice} if pipeline.tts_voice else None
    try:
        async with asyncio.timeout(30):
            _, audio = await tts.async_get_media_source_audio(
                hass,
                tts.generate_media_source_id(
                    hass,
                    text,
                    engine=pipeline.tts_engine,
                    language=pipeline.tts_language,
                    options=options,
                ),
            )
            process = await asyncio.create_subprocess_exec(
                *("ffmpeg", "-hide_banner", "-loglevel", "error", "-i", "pipe:0"),
                *("-af", "loudnorm=I=-18:TP=-2,adelay=800,apad=pad_dur=0.8"),
                *("-ar", "8000", "-ac", "1", "-f", "alaw", "pipe:1"),
                stdin=asyncio.subprocess.PIPE,
                stdout=asyncio.subprocess.PIPE,
            )
            try:
                sound, _ = await process.communicate(audio)
            finally:
                if process.returncode is None:
                    process.kill()
    except (HomeAssistantError, OSError, TimeoutError) as err:
        raise _error("assistant_failed") from err
    if process.returncode or len(sound) < 16000:
        raise _error("assistant_failed")
    return sound[:MAX_AUDIO]


async def async_say(hass: HomeAssistant, entry: ConfigEntry, text: str) -> str | None:
    """Speak a text at the door. Returns None if a call stopped it."""
    return await _until_call(hass, entry, _async_say(hass, entry, text))


async def _async_say(hass: HomeAssistant, entry: ConfigEntry, text: str) -> str | None:
    text = text.strip()[:MAX_TEXT]
    if reveals_absence(text):
        raise _error("not_home")
    sound = await _async_speech(hass, entry, text)
    # speech from Home Assistant is much louder than a phone microphone
    spoken = await async_play(
        hass, entry, sound, max(0.1, entry.data[CONF_GAIN] / DEFAULT_GAIN)
    )
    return text if spoken else None


async def async_ask_assistant(
    hass: HomeAssistant,
    entry: ConfigEntry,
    instructions: str | None,
    context: Context | None,
) -> str | None:
    """Let the assistant make up a text and speak it.

    Returns None if it is turned off or if a call stopped it. If it fails, is too slow or
    says that nobody is home, the first fixed sentence is used.
    """
    return await _until_call(
        hass, entry, _async_ask_assistant(hass, entry, instructions, context)
    )


async def _async_ask_assistant(
    hass: HomeAssistant,
    entry: ConfigEntry,
    instructions: str | None,
    context: Context | None,
) -> str | None:
    if not entry.options.get(CONF_ASSISTANT):
        raise _error("choose_assistant")
    if not entry.runtime_data.assistant_on:
        return None
    try:
        text = await _async_think(hass, entry, instructions, context)
    except HomeAssistantError:
        phrases = entry.options.get(CONF_PHRASES)
        if not phrases:
            raise
        text = phrases[0]
    if not entry.runtime_data.assistant_on:  # turned off while it was thinking
        return None
    return await _async_say(hass, entry, text)


async def _async_think(
    hass: HomeAssistant,
    entry: ConfigEntry,
    instructions: str | None,
    context: Context | None,
) -> str:
    from homeassistant.components import conversation  # noqa: PLC0415

    pipeline = get_pipeline(hass, entry)
    task = instructions or entry.options.get(CONF_INSTRUCTIONS) or DEFAULT_INSTRUCTIONS
    language = pipeline.tts_language or pipeline.language
    try:
        async with asyncio.timeout(ASSISTANT_TIMEOUT):
            result = await conversation.async_converse(
                hass,
                RULES.format(language=language, task=task),
                None,
                context or Context(),
                language=pipeline.language,
                agent_id=pipeline.conversation_engine,
            )
    except (HomeAssistantError, ValueError, TimeoutError) as err:
        _LOGGER.warning("The assistant gave no text for the door: %r", err)
        raise _error("assistant_failed") from err
    answer = result.response.as_dict()
    text = answer.get("speech", {}).get("plain", {}).get("speech") or ""
    text = " ".join(re.sub(r"[*_#`]", "", text).split())
    if answer.get("response_type") == "error" or not text or len(text) > MAX_TEXT:
        _LOGGER.warning("The assistant gave no usable text for the door")
        raise _error("assistant_failed")
    if reveals_absence(text):
        _LOGGER.warning("Blocked: the assistant wanted to say that nobody is home")
        raise _error("not_home")
    return text
