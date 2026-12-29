"""Diagnostics: settings and the last lines of the talk log, without addresses."""

from __future__ import annotations

from typing import Any

from homeassistant.components.diagnostics import async_redact_data
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_HOST, CONF_URL
from homeassistant.core import HomeAssistant
from homeassistant.helpers import issue_registry as ir

from .const import DOMAIN
from .talk import LOG


def _last_lines(host: str) -> list[str]:
    try:
        with open(LOG, encoding="utf-8") as file:
            return [line.rstrip().replace(host, "**host**") for line in file][-50:]
    except OSError:
        return []


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: ConfigEntry
) -> dict[str, Any]:
    """Return diagnostics for a doorbell."""
    webrtc = hass.config_entries.async_entries("webrtc")
    return {
        "entry": async_redact_data(entry.data, {CONF_HOST}),
        "webrtc_camera": bool(webrtc),
        "external_go2rtc": any(item.data.get(CONF_URL) for item in webrtc),
        "issues": [key for domain, key in ir.async_get(hass).issues if domain == DOMAIN],
        "log": await hass.async_add_executor_job(_last_lines, entry.data[CONF_HOST]),
    }
