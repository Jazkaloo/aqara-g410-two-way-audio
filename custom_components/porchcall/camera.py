"""Camera that passes on the stream of the doorbell with much less delay.

Home Assistant sends the stream of a Generic Camera through FFmpeg first. In our measurements
that made the sound two to three seconds late, against less than half a second without it.
This camera finds the existing camera of the doorbell by its address and hands its stream to
Home Assistant directly. The address of the stream, with the password, is never stored here.
"""

from __future__ import annotations

from typing import Any
from urllib.parse import urlsplit

from homeassistant.components.camera import (
    Camera,
    CameraEntityFeature,
    async_get_image,
    async_get_stream_source,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_HOST
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.start import async_at_started

from .const import CONF_STREAM, DOMAIN

SOURCE_PLATFORMS = ("generic", "onvif")  # others may be in the cloud, do not wake those


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add the camera."""
    async_add_entities([DirectCamera(entry)])


class DirectCamera(Camera):
    """The camera of the doorbell, without the detour."""

    _attr_has_entity_name = True
    _attr_name = None
    _attr_supported_features = CameraEntityFeature.STREAM
    _attr_should_poll = True

    def __init__(self, entry: ConfigEntry) -> None:
        """Initialize the camera."""
        super().__init__()
        self._host = entry.data[CONF_HOST]
        self._stream_name = entry.data[CONF_STREAM]
        self._source: str | None = None
        self._attr_unique_id = f"{entry.entry_id}_camera"
        self._attr_device_info = DeviceInfo(identifiers={(DOMAIN, entry.entry_id)})

    @property
    def available(self) -> bool:
        """Return whether the camera of the doorbell was found."""
        return self._source is not None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Tell the card which doorbell this is."""
        return {"porchcall_stream": self._stream_name}

    async def async_added_to_hass(self) -> None:
        """Look for the camera once all integrations are there."""
        await super().async_added_to_hass()

        async def find(_: HomeAssistant) -> None:
            await self.async_update()
            self.async_write_ha_state()

        self.async_on_remove(async_at_started(self.hass, find))

    async def async_update(self) -> None:
        """Find the camera, also when it was added or removed later."""
        old, self._source = self._source, await self._async_find()
        if old != self._source:
            await self.async_refresh_providers(write_state=False)

    async def _async_find(self) -> str | None:
        if self._source and await self._async_address(self._source):
            return self._source
        registry = er.async_get(self.hass)
        for entity_id in sorted(self.hass.states.async_entity_ids("camera")):
            entity = registry.async_get(entity_id)
            if (
                entity
                and entity.platform in SOURCE_PLATFORMS
                and await self._async_address(entity_id)
            ):
                return entity_id
        return None

    async def _async_address(self, entity_id: str) -> str | None:
        """Return the address of the stream if it belongs to this doorbell."""
        try:
            address = await async_get_stream_source(self.hass, entity_id)
            return address if address and urlsplit(address).hostname == self._host else None
        except (HomeAssistantError, ValueError):
            return None

    async def stream_source(self) -> str | None:
        """Return the current address of the stream."""
        return await self._async_address(self._source) if self._source else None

    async def async_camera_image(
        self, width: int | None = None, height: int | None = None
    ) -> bytes | None:
        """Return the still image of the original camera."""
        if not self._source:
            return None
        return (await async_get_image(self.hass, self._source, width=width, height=height)).content
