"""Make the dashboard card available, also right after a restart of Home Assistant.

The card is copied to the www folder and registered as a dashboard resource, like the cards
from the Marketplace. Home Assistant serves that folder from the first moment, long before
this integration starts, so that a dashboard that is opened early finds the card too.
"""

from __future__ import annotations

import asyncio
import logging
from pathlib import Path
import shutil

from homeassistant.components.frontend import add_extra_js_url
from homeassistant.components.lovelace.const import LOVELACE_DATA, MODE_STORAGE
from homeassistant.core import HomeAssistant
from homeassistant.loader import async_get_integration

from .const import CARD_URL, DOMAIN

_LOGGER = logging.getLogger(__name__)

CARD_FILE = Path(__file__).parent / "frontend" / "porchcall-card.js"
LOCAL_URL = "/local/porchcall/porchcall-card.js"
LOCK = f"{DOMAIN}_card_lock"
SERVED = f"{DOMAIN}_www_served"


def _copy(www: Path) -> bool:
    """Copy the card. Returns whether the www folder existed before."""
    existed = www.is_dir()
    target = www / DOMAIN / CARD_FILE.name
    content = CARD_FILE.read_bytes()
    if not target.is_file() or target.read_bytes() != content:
        target.parent.mkdir(parents=True, exist_ok=True)
        temporary = target.with_suffix(".tmp")
        temporary.write_bytes(content)
        temporary.replace(target)
    return existed


def _storage(hass: HomeAssistant):
    """Return the dashboard resources, or None if they are managed in YAML."""
    data = hass.data.get(LOVELACE_DATA)
    return data.resources if data and data.resource_mode == MODE_STORAGE else None


def _ours(resources) -> list[dict]:
    return [
        item
        for item in resources.async_items()
        if item["url"].split("?")[0] in (LOCAL_URL, CARD_URL)
    ]


async def async_register(hass: HomeAssistant) -> None:
    """Register the card once, with the version so that an update is noticed."""
    async with hass.data.setdefault(LOCK, asyncio.Lock()):
        version = (await async_get_integration(hass, DOMAIN)).version
        url = CARD_URL
        try:
            exists = await hass.async_add_executor_job(
                _copy, Path(hass.config.path("www"))
            )
            # a www folder that is made now is only served after the next restart
            if hass.data.setdefault(SERVED, exists):
                url = LOCAL_URL
        except OSError as err:
            _LOGGER.warning("Could not copy the card to the www folder: %s", err)
        url = f"{url}?v={version}"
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
        await hass.async_add_executor_job(
            shutil.rmtree, hass.config.path("www", DOMAIN), True
        )
