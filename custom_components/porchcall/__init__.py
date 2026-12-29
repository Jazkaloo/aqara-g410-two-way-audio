"""Two-way audio for the Aqara G410 doorbell."""

from __future__ import annotations

from pathlib import Path

from homeassistant.components.frontend import add_extra_js_url
from homeassistant.components.http import StaticPathConfig
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_HOST, CONF_URL, Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers import config_validation as cv, issue_registry as ir
from homeassistant.helpers.typing import ConfigType
from homeassistant.loader import async_get_integration

from . import go2rtc_config
from .const import CARD_URL, CONF_GAIN, CONF_STREAM, DOMAIN, ISSUES, README

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)
PLATFORMS = [Platform.BUTTON]


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Serve the dashboard card and load it in the frontend."""
    card = Path(__file__).parent / "frontend" / "porchcall-card.js"
    await hass.http.async_register_static_paths(
        [StaticPathConfig(CARD_URL, str(card), False)]
    )
    integration = await async_get_integration(hass, DOMAIN)
    add_extra_js_url(hass, f"{CARD_URL}?v={integration.version}")
    return True


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Prepare go2rtc and report what the user still has to do."""
    await _async_update_go2rtc(hass)
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload the config entry."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)


async def async_remove_entry(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Clean up the go2rtc configuration this integration made."""
    if hass.config_entries.async_entries(DOMAIN):
        await _async_update_go2rtc(hass)
        return
    await hass.async_add_executor_job(go2rtc_config.remove, _config_file(hass))
    for key in ISSUES:
        ir.async_delete_issue(hass, DOMAIN, key)


async def _async_update_go2rtc(hass: HomeAssistant) -> None:
    """Write or check the streams of all doorbells together."""
    webrtc = hass.config_entries.async_entries("webrtc")
    missing = await hass.async_add_executor_job(
        go2rtc_config.ensure,
        _config_file(hass),
        {
            entry.data[CONF_STREAM]: go2rtc_config.source(
                entry.data[CONF_HOST], entry.data[CONF_GAIN]
            )
            for entry in hass.config_entries.async_entries(DOMAIN)
        },
        any(entry.data.get(CONF_URL) for entry in webrtc),
    )
    _issue(hass, "webrtc_missing", not webrtc)
    _issue(hass, "manual_config", bool(missing), {"line": "\n".join(missing or [])})
    if missing is None:
        # not created again after the restart, so it disappears by itself
        _issue(hass, "restart_required", True)


def _config_file(hass: HomeAssistant) -> Path:
    return Path(hass.config.path("go2rtc.yaml"))


def _issue(
    hass: HomeAssistant,
    key: str,
    active: bool,
    placeholders: dict[str, str] | None = None,
) -> None:
    if not active:
        ir.async_delete_issue(hass, DOMAIN, key)
        return
    ir.async_create_issue(
        hass,
        DOMAIN,
        key,
        is_fixable=False,
        learn_more_url=README,
        severity=ir.IssueSeverity.WARNING,
        translation_key=key,
        translation_placeholders=placeholders,
    )
