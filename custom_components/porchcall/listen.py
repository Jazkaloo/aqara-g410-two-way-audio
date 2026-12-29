"""Listen at the door through the camera, to check that the test sound is really played."""

from __future__ import annotations

import array
import asyncio
import logging
import math
from statistics import median

from homeassistant.components.camera import DOMAIN as CAMERA_DOMAIN, async_get_stream_source
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError

_LOGGER = logging.getLogger(__name__)

RATE = 8000
WINDOW = 800  # 100 ms
TONES = (660, 520)


async def async_find_source(hass: HomeAssistant, host: str) -> str | None:
    """Return the RTSP address of the camera entity that shows this doorbell."""
    for entity_id in hass.states.async_entity_ids(CAMERA_DOMAIN):
        try:
            source = await async_get_stream_source(hass, entity_id)
        except HomeAssistantError:
            continue
        if source and source.startswith("rtsp") and (f"@{host}:" in source or f"/{host}:" in source):
            return source
    return None


class Listener:
    """Record the sound of the doorbell camera for a short time, in memory only."""

    def __init__(self, source: str) -> None:
        """Initialize the listener."""
        self._source = source
        self._process: asyncio.subprocess.Process | None = None
        self._task: asyncio.Task[None] | None = None
        self._data = bytearray()
        self._started = asyncio.Event()

    async def start(self) -> bool:
        """Start recording. Returns False if no sound arrives."""
        rtsp = ["-rtsp_transport", "tcp"] if self._source.startswith("rtsp") else ["-re"]
        try:
            self._process = await asyncio.create_subprocess_exec(
                "ffmpeg", "-hide_banner", "-loglevel", "quiet", "-nostdin", *rtsp,
                "-i", self._source, "-vn", "-ac", "1", "-ar", str(RATE), "-t", "40",
                "-f", "s16le", "pipe:1",
                stdin=asyncio.subprocess.DEVNULL,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.DEVNULL,
            )
        except OSError:
            return False
        self._task = asyncio.create_task(self._read())
        try:
            async with asyncio.timeout(15):
                await self._started.wait()
        except TimeoutError:
            return False
        await asyncio.sleep(1.5)  # the normal sound at the door, to compare with
        return True

    async def _read(self) -> None:
        while chunk := await self._process.stdout.read(4096):
            self._data += chunk
            self._started.set()

    @property
    def position(self) -> int:
        """Return the number of samples so far."""
        return len(self._data) // 2

    async def stop(self) -> array.array:
        """Stop and return the samples."""
        if self._process and self._process.returncode is None:
            self._process.kill()
            await self._process.wait()
        if self._task:
            await asyncio.wait([self._task], timeout=2)
            self._task.cancel()
        samples = array.array("h")
        samples.frombytes(bytes(self._data[: len(self._data) // 2 * 2]))
        return samples


def _tone(window: array.array, frequency: int) -> float:
    """Return the effective level of one tone (Goertzel)."""
    k = 2 * math.cos(2 * math.pi * frequency / RATE)
    a = b = 0.0
    for sample in window:
        a, b = sample + k * a - b, a
    power = max(a * a + b * b - k * a * b, 0)
    return math.sqrt(2 * power) / len(window)


def analyse(samples: array.array, begin: int) -> tuple[bool, str]:
    """Look for the two tones after sample number begin. Returns heard and a line for the log."""
    before: list[tuple[float, ...]] = []
    after: list[tuple[float, ...]] = []
    for pos in range(0, len(samples) - WINDOW + 1, WINDOW):
        window = samples[pos : pos + WINDOW]
        level = math.sqrt(sum(s * s for s in window) / WINDOW)
        row = (level, *(_tone(window, tone) for tone in TONES))
        (before if pos + WINDOW <= begin else after).append(row)
    if not before or not after:
        return False, "too little sound from the camera to compare"
    found = []
    for index in range(1, len(TONES) + 1):
        floor = max(median(row[index] for row in before), 3.0)
        found.append(
            [i for i, row in enumerate(after) if row[index] > 4 * floor and row[index] > 0.4 * row[0]]
        )
    heard = len(found[0]) >= 2 and len(found[1]) >= 2 and found[0][0] < found[1][-1]
    levels = [row[0] / 327.68 for row in after]
    return heard, (
        "level at the door before %.2f %%, during: lowest %.2f %%, highest %.2f %%; tones found %d and %d times"
        % (median(row[0] for row in before) / 327.68, min(levels), max(levels), len(found[0]), len(found[1]))
    )
