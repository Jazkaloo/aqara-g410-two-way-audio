"""Register the dashboard card as a dashboard resource."""

from __future__ import annotations

import asyncio
from pathlib import Path

from homeassistant.components.frontend import add_extra_js_url
from homeassistant.components.lovelace.const import LOVELACE_DATA, MODE_STORAGE
from homeassistant.core import HomeAssistant
from homeassistant.loader import async_get_integration

from .const import CARD_URL, DOMAIN

CARD_FILE = Path(__file__).parent / "frontend" / "porchcall-card.js"
# versions 0.2.2 to 0.3.2 registered a copy in the www folder
OLD_URL = "/local/porchcall/porchcall-card.js"
LOCK = f"{DOMAIN}_card_lock"


def _storage(hass: HomeAssistant):
    """Return the dashboard resources, or None if they are managed in YAML."""
    data = hass.data.get(LOVELACE_DATA)
    return data.resources if data and data.resource_mode == MODE_STORAGE else None


def _ours(resources) -> list[dict]:
    return [
        item
        for item in resources.async_items()
        if item["url"].split("?")[0] in (CARD_URL, OLD_URL)
    ]


async def async_register(hass: HomeAssistant) -> None:
    """Register the card once, with the version so that an update is noticed."""
    async with hass.data.setdefault(LOCK, asyncio.Lock()):
        version = (await async_get_integration(hass, DOMAIN)).version
        url = f"{CARD_URL}?v={version}"
        if (resources := _storage(hass)) is None:
            add_extra_js_url(hass, url)
            return
        await resources.async_get_info()  # loads the list, otherwise it looks empty
        known = _ours(resources)
        if not known:
            await resources.async_create_item({"res_type": "module", "url": url})
        elif known[0]["url"] != url:
            await resources.async_update_item(
                known[0]["id"], {"res_type": "module", "url": url}
            )
        for item in known[1:]:
            await resources.async_delete_item(item["id"])


async def async_unregister(hass: HomeAssistant) -> None:
    """Remove the card when the last doorbell is removed."""
    async with hass.data.setdefault(LOCK, asyncio.Lock()):
        if (resources := _storage(hass)) is not None:
            await resources.async_get_info()
            for item in _ours(resources):
                await resources.async_delete_item(item["id"])
