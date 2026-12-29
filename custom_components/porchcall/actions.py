"""Actions for automations: speak a text, or let the assistant speak."""

from __future__ import annotations

import voluptuous as vol

from homeassistant.config_entries import ConfigEntry, ConfigEntryState
from homeassistant.core import (
    HomeAssistant,
    ServiceCall,
    ServiceResponse,
    SupportsResponse,
    callback,
)
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import config_validation as cv

from .const import CONF_INSTRUCTIONS, DOMAIN
from .speak import MAX_TEXT, async_ask_assistant, async_say

ENTRY = "config_entry_id"
MESSAGE = "message"


def _doorbell(hass: HomeAssistant, call: ServiceCall) -> ConfigEntry:
    """Return the chosen doorbell, or the only one there is."""
    entries = [
        entry
        for entry in hass.config_entries.async_entries(DOMAIN)
        if entry.state is ConfigEntryState.LOADED
        and call.data.get(ENTRY) in (None, entry.entry_id)
    ]
    if len(entries) != 1:
        raise ServiceValidationError(
            translation_domain=DOMAIN, translation_key="choose_doorbell"
        )
    return entries[0]


@callback
def async_setup_actions(hass: HomeAssistant) -> None:
    """Register the actions."""

    async def say(call: ServiceCall) -> ServiceResponse:
        entry = _doorbell(hass, call)
        return {MESSAGE: await async_say(hass, entry, call.data[MESSAGE])}

    async def ask_assistant(call: ServiceCall) -> ServiceResponse:
        entry = _doorbell(hass, call)
        text = call.data.get(CONF_INSTRUCTIONS)
        return {MESSAGE: await async_ask_assistant(hass, entry, text, call.context)}

    hass.services.async_register(
        DOMAIN,
        "say",
        say,
        vol.Schema(
            {
                vol.Optional(ENTRY): cv.string,
                vol.Required(MESSAGE): vol.All(
                    cv.string, vol.Strip, vol.Length(min=1, max=MAX_TEXT)
                ),
            }
        ),
        supports_response=SupportsResponse.OPTIONAL,
    )
    hass.services.async_register(
        DOMAIN,
        "ask_assistant",
        ask_assistant,
        vol.Schema(
            {
                vol.Optional(ENTRY): cv.string,
                vol.Optional(CONF_INSTRUCTIONS): cv.string,
            }
        ),
        supports_response=SupportsResponse.OPTIONAL,
    )
