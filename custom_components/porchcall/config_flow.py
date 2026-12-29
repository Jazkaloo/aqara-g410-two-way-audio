"""Config flow for the PorchCall integration."""

from __future__ import annotations

import asyncio
from ipaddress import AddressValueError, IPv4Address
from typing import Any

import voluptuous as vol

from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlowWithReload,
)
from homeassistant.const import CONF_HOST
from homeassistant.core import callback
from homeassistant.helpers.selector import (
    AssistPipelineSelector,
    NumberSelector,
    NumberSelectorConfig,
    NumberSelectorMode,
    TextSelector,
    TextSelectorConfig,
)

from .const import (
    CONF_ASSISTANT,
    CONF_GAIN,
    CONF_INSTRUCTIONS,
    CONF_PHRASES,
    CONF_STREAM,
    DEFAULT_GAIN,
    DOMAIN,
    STREAM,
)
from .guard import reveals_absence
from .talk import CONTROL_PORT


async def async_check(host: str) -> str | None:
    """Return an error key, or None if the doorbell answers on its voice port."""
    try:
        if not IPv4Address(host).is_private:
            return "invalid_host"
    except AddressValueError:
        return "invalid_host"
    try:
        async with asyncio.timeout(5):
            _, writer = await asyncio.open_connection(host, CONTROL_PORT)
    except (OSError, TimeoutError):
        return "cannot_connect"
    writer.close()
    return None


class PorchCallConfigFlow(ConfigFlow, domain=DOMAIN):
    """Ask for the address of the doorbell and the gain."""

    VERSION = 1

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> PorchCallOptionsFlow:
        """Return the form for the voice of the assistant."""
        return PorchCallOptionsFlow()

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Set up the doorbell."""
        return await self._form("user", user_input)

    async def async_step_reconfigure(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Change the address or the gain."""
        return await self._form("reconfigure", user_input)

    async def _form(
        self, step_id: str, user_input: dict[str, Any] | None
    ) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        defaults: dict[str, Any] = {}
        if step_id == "reconfigure":
            defaults = dict(self._get_reconfigure_entry().data)
        if user_input is not None:
            defaults = {**user_input, CONF_HOST: user_input[CONF_HOST].strip()}
            entry = (
                self._get_reconfigure_entry() if step_id == "reconfigure" else None
            )
            others = [
                other.data
                for other in self._async_current_entries()
                if not entry or other.entry_id != entry.entry_id
            ]
            if any(data[CONF_HOST] == defaults[CONF_HOST] for data in others):
                return self.async_abort(reason="already_configured")
            if error := await async_check(defaults[CONF_HOST]):
                errors["base"] = error
            elif entry:
                return self.async_update_reload_and_abort(
                    entry, data_updates=defaults
                )
            else:
                used = {data[CONF_STREAM] for data in others}
                number = 1
                stream = STREAM
                while stream in used:
                    number += 1
                    stream = f"{STREAM}_{number}"
                return self.async_create_entry(
                    title="PorchCall" + (f" {number}" if number > 1 else ""),
                    data={**defaults, CONF_STREAM: stream},
                )
        host = (
            vol.Required(CONF_HOST, default=defaults[CONF_HOST])
            if CONF_HOST in defaults
            else vol.Required(CONF_HOST)
        )
        return self.async_show_form(
            step_id=step_id,
            data_schema=vol.Schema(
                {
                    host: str,
                    vol.Required(
                        CONF_GAIN, default=defaults.get(CONF_GAIN, DEFAULT_GAIN)
                    ): NumberSelector(
                        NumberSelectorConfig(
                            min=0.5, max=10, step=0.5, mode=NumberSelectorMode.SLIDER
                        )
                    ),
                }
            ),
            errors=errors,
        )


class PorchCallOptionsFlow(OptionsFlowWithReload):
    """Choose the assistant that speaks at the door, and what it says."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Show the form."""
        errors: dict[str, str] = {}
        if user_input is not None:
            phrases = [text.strip() for text in user_input.get(CONF_PHRASES, [])]
            user_input[CONF_PHRASES] = list(dict.fromkeys(filter(None, phrases)))
            if any(reveals_absence(text) for text in user_input[CONF_PHRASES]):
                errors["base"] = "not_home"
            else:
                return self.async_create_entry(data=user_input)
        schema = vol.Schema(
            {
                vol.Optional(CONF_ASSISTANT): AssistPipelineSelector(),
                vol.Optional(CONF_PHRASES): TextSelector(
                    TextSelectorConfig(multiple=True)
                ),
                vol.Optional(CONF_INSTRUCTIONS): TextSelector(
                    TextSelectorConfig(multiline=True)
                ),
            }
        )
        return self.async_show_form(
            step_id="init",
            data_schema=self.add_suggested_values_to_schema(
                schema, user_input or self.config_entry.options
            ),
            errors=errors,
        )
