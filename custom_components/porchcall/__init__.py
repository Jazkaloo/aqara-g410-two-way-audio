"""Two-way audio for the Aqara G410 doorbell."""

from __future__ import annotations

import asyncio
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import voluptuous as vol

from homeassistant.components import websocket_api
from homeassistant.components.http import StaticPathConfig
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_HOST, CONF_URL, Platform
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import config_validation as cv, issue_registry as ir
from homeassistant.helpers.storage import Store
from homeassistant.helpers.typing import ConfigType

from . import go2rtc_config
from .actions import async_setup_actions
from .card import CARD_FILE, async_register, async_unregister
from .const import CARD_URL, CONF_GAIN, CONF_STREAM, DOMAIN, ISSUES, README
from .speak import async_stop
from .talk import log

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)
PLATFORMS = [Platform.BUTTON, Platform.CAMERA, Platform.SWITCH]
GO2RTC_LOCK = f"{DOMAIN}_go2rtc_lock"


@dataclass
class DoorbellState:
    """What the entities of a doorbell share."""

    store: Store[dict[str, bool]]
    assistant_on: bool
    speaking: set[asyncio.Task] = field(default_factory=set)


def _store(hass: HomeAssistant, entry: ConfigEntry) -> Store[dict[str, bool]]:
    return Store(hass, 1, f"{DOMAIN}.{entry.entry_id}")


def _go2rtc_store(hass: HomeAssistant) -> Store[dict[str, str]]:
    """Remember the hash of the go2rtc.yaml that this integration wrote."""
    return Store(hass, 1, f"{DOMAIN}.go2rtc")


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Serve the dashboard card and register the commands and actions."""
    # The address contains the version, so a browser may keep the card. That also helps a dashboard
    # that is opened right after a restart, before this integration has started.
    await hass.http.async_register_static_paths(
        [StaticPathConfig(CARD_URL, str(CARD_FILE), True)]
    )
    websocket_api.async_register_command(hass, ws_report)
    websocket_api.async_register_command(hass, ws_call)
    async_setup_actions(hass)
    return True


NUMBER = vol.All(vol.Coerce(float), vol.Range(min=0, max=1_000_000))


@websocket_api.websocket_command(
    {
        vol.Required("type"): "porchcall/report",
        vol.Required("phone"): vol.In(["ios", "android", "other"]),
        vol.Required("seconds"): NUMBER,
        vol.Required("received_kb"): NUMBER,
        vol.Required("visitor_mean"): NUMBER,
        vol.Required("visitor_peak"): NUMBER,
        vol.Required("turned_down"): NUMBER,
        vol.Required("echo_ms"): NUMBER,
        vol.Required("reconnects"): NUMBER,
        vol.Required("playing"): bool,
        vol.Required("damping"): bool,
        vol.Optional("first_sound_ms", default=0): NUMBER,
        vol.Optional("reason", default=""): vol.All(str, vol.Length(max=80)),
        vol.Optional("direct", default=False): bool,
        vol.Optional("buffer_ms", default=0): NUMBER,
    }
)
@callback
def ws_report(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
) -> None:
    """Write how the visitor sounded on the phone to the log, as numbers only."""
    hass.async_add_executor_job(
        log,
        "phone (%(phone)s): %(seconds)d s, visitor %(received_kb)d kB received, "
        "level mean %(visitor_mean).1f %%, peak %(visitor_peak).1f %%, "
        "turned down %(turned_down).0f %% of the time, echo %(echo_ms)d ms, "
        "%(reconnects)d reconnects, playing %(playing)s, damping %(damping)s, "
        "first sound after %(first_sound_ms)d ms, buffer %(buffer_ms)d ms, "
        "direct %(direct)s, last problem: %(reason)s"
        % {**msg, "reason": " ".join(msg["reason"].split()) or "none"},
    )
    connection.send_result(msg["id"])


@websocket_api.websocket_command(
    {vol.Required("type"): "porchcall/call", vol.Required("stream"): str}
)
@callback
def ws_call(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
) -> None:
    """Somebody tapped the talk button: the assistant has to be quiet right away."""
    for entry in hass.config_entries.async_loaded_entries(DOMAIN):
        if entry.data[CONF_STREAM] == msg["stream"]:
            async_stop(entry)
    connection.send_result(msg["id"])


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Prepare go2rtc and report what the user still has to do."""
    store = _store(hass, entry)
    stored = await store.async_load() or {}
    entry.runtime_data = DoorbellState(store, stored.get("assistant_on", True))
    entry.async_on_unload(lambda: async_stop(entry))
    await async_register(hass)
    await _async_update_go2rtc(hass)
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload the config entry."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)


async def async_remove_entry(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Clean up what this integration stored and the go2rtc configuration it made."""
    await _store(hass, entry).async_remove()
    if hass.config_entries.async_entries(DOMAIN):
        await _async_update_go2rtc(hass)
        return
    await async_unregister(hass)
    async with hass.data.setdefault(GO2RTC_LOCK, asyncio.Lock()):
        store = _go2rtc_store(hass)
        written = (await store.async_load() or {}).get("hash")
        await hass.async_add_executor_job(
            go2rtc_config.remove, _config_file(hass), written
        )
        await store.async_remove()
    for key in ISSUES:
        ir.async_delete_issue(hass, DOMAIN, key)


async def _async_update_go2rtc(hass: HomeAssistant) -> None:
    """Write or check the streams of all doorbells together."""
    webrtc = hass.config_entries.async_entries("webrtc")
    async with hass.data.setdefault(GO2RTC_LOCK, asyncio.Lock()):
        store = _go2rtc_store(hass)
        missing, written = await hass.async_add_executor_job(
            go2rtc_config.ensure,
            _config_file(hass),
            {
                entry.data[CONF_STREAM]: go2rtc_config.source(
                    entry.data[CONF_HOST], entry.data[CONF_GAIN]
                )
                for entry in hass.config_entries.async_entries(DOMAIN)
            },
            any(entry.data.get(CONF_URL) for entry in webrtc),
            (await store.async_load() or {}).get("hash"),
        )
        if written:
            await store.async_save({"hash": written})
    _issue(hass, "webrtc_missing", not webrtc)
    _issue(hass, "manual_config", bool(missing), {"line": "\n".join(missing)})
    if written:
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
