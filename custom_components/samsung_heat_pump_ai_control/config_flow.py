"""Config flow integrácie Samsung Heat Pump AI Control."""
from __future__ import annotations

from collections.abc import Mapping
from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigFlow, ConfigFlowResult, OptionsFlow
from homeassistant.core import callback
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.selector import (
    BooleanSelector,
    SelectSelector,
    SelectSelectorConfig,
    TimeSelector,
    NumberSelector,
    NumberSelectorConfig,
    NumberSelectorMode,
    TextSelector,
    TextSelectorConfig,
    TextSelectorType,
)

from .api import KurenieApiError, KurenieAuthError, KurenieClient, KurenieError
from .const import CONF_API_KEY, CONF_SCAN_INTERVAL, CONF_URL, DOMAIN
from .coordinator import KurenieConfigEntry
from .model import DEFAULT_INTERVAL, MAX_INTERVAL, MIN_INTERVAL, clamp_interval, entry_title, normalize_url

KEY_SELECTOR = TextSelector(TextSelectorConfig(type=TextSelectorType.PASSWORD, autocomplete="off"))


class KurenieConfigFlow(ConfigFlow, domain=DOMAIN):
    """Pridanie, opätovné prihlásenie a voľby."""

    VERSION = 1

    async def _validate(self, url: str, key: str) -> tuple[dict[str, str], dict[str, Any] | None]:
        """Overí pripojenie GET /api/ha/v1/state. Vracia (chyby, stav)."""
        client = KurenieClient(async_get_clientsession(self.hass), url, key)
        try:
            return {}, await client.async_get_state()
        except KurenieAuthError:
            return {"base": "invalid_auth"}, None
        except KurenieError:
            return {"base": "cannot_connect"}, None

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            try:
                url = normalize_url(user_input[CONF_URL])
            except ValueError:
                errors[CONF_URL] = "invalid_url"
            else:
                key = user_input[CONF_API_KEY].strip()
                await self.async_set_unique_id(url.lower())
                self._abort_if_unique_id_configured()
                errors, state = await self._validate(url, key)
                if not errors and state is not None:
                    title = entry_title(state)
                    return self.async_create_entry(title=title, data={CONF_URL: url, CONF_API_KEY: key})
        schema = vol.Schema(
            {
                vol.Required(CONF_URL, default=(user_input or {}).get(CONF_URL, "http://")): TextSelector(
                    TextSelectorConfig(type=TextSelectorType.URL)
                ),
                vol.Required(CONF_API_KEY): KEY_SELECTOR,
            }
        )
        return self.async_show_form(step_id="user", data_schema=schema, errors=errors)

    async def async_step_reauth(self, entry_data: Mapping[str, Any]) -> ConfigFlowResult:
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        entry = self._get_reauth_entry()
        if user_input is not None:
            key = user_input[CONF_API_KEY].strip()
            errors, state = await self._validate(entry.data[CONF_URL], key)
            if not errors and state is not None:
                return self.async_update_reload_and_abort(entry, data_updates={CONF_API_KEY: key})
        return self.async_show_form(
            step_id="reauth_confirm",
            data_schema=vol.Schema({vol.Required(CONF_API_KEY): KEY_SELECTOR}),
            description_placeholders={"url": entry.data[CONF_URL]},
            errors=errors,
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: KurenieConfigEntry) -> OptionsFlow:
        return KurenieOptionsFlow()


class KurenieOptionsFlow(OptionsFlow):
    """Configure heating and polling through the integration settings menu."""

    async def async_step_init(self, user_input=None):
        return self.async_show_menu(
            step_id="init",
            menu_options=["night", "away", "agent", "target", "connection"],
            description_placeholders={"url": self.config_entry.data[CONF_URL]},
        )

    def _client(self):
        entry = self.config_entry
        return KurenieClient(async_get_clientsession(self.hass), entry.data[CONF_URL], entry.data[CONF_API_KEY])

    async def _remote_step(self, step, user_input, path, schema_for, encode=None):
        client = self._client()
        errors = {}
        placeholders = {"detail": ""}
        try:
            state = await client.async_get_state()
        except KurenieAuthError:
            return self.async_abort(reason="invalid_auth")
        except KurenieError:
            return self.async_abort(reason="cannot_connect")
        schema = schema_for(state)
        if schema is None:
            return self.async_abort(reason="server_upgrade")
        if user_input is not None:
            updates = encode(user_input, state) if encode else user_input
            try:
                await client.async_post(path, updates)
            except KurenieAuthError:
                return self.async_abort(reason="invalid_auth")
            except KurenieApiError as err:
                errors["base"] = "rejected"
                placeholders["detail"] = str(err)
            except KurenieError:
                errors["base"] = "cannot_connect"
            else:
                return self.async_create_entry(data=dict(self.config_entry.options))
            schema = self.add_suggested_values_to_schema(schema, user_input)
        return self.async_show_form(step_id=step, data_schema=schema, errors=errors,
                                    description_placeholders=placeholders)

    @staticmethod
    def _mode():
        return SelectSelector(SelectSelectorConfig(options=["off", "advise", "control"],
                                                   translation_key="control_mode"))

    @staticmethod
    def _number(low, high, step=.5, unit="°C"):
        return NumberSelector(NumberSelectorConfig(min=low, max=high, step=step,
                                                     mode=NumberSelectorMode.BOX, unit_of_measurement=unit))

    async def async_step_night(self, user_input=None):
        def schema(state):
            current = state.get("night_schedule")
            if not isinstance(current, dict):
                return None
            fields = {
                vol.Required("mode", default=current["mode"]): self._mode(),
                vol.Required("sleep_auto", default=current["sleep_auto"]): BooleanSelector(),
                vol.Required("delta", default=abs(current["delta"])): self._number(0, 2),
                vol.Required("bedroom", default=current["bedroom"]): self._number(15, 30),
                vol.Required("kids", default=current["kids"]): self._number(15, 30),
            }
            if "night_scope" in current:
                fields[vol.Required("night_scope", default=current["night_scope"])] = SelectSelector(
                    SelectSelectorConfig(options=["combined", "valves", "house"], translation_key="night_scope"))
            for key in ("bedroom_min", "kids_min"):
                if key in current:
                    hint = {"suggested_value": current[key]} if current[key] is not None else {}
                    fields[vol.Optional(key, description=hint)] = self._number(15, 30)
            for key in ("start", "start_we", "wake", "wake_we"):
                fields[vol.Required(key, default=current[key] + ":00")] = TimeSelector()
            return vol.Schema(fields)

        def encode(values, state):
            values = dict(values)
            for key in ("bedroom_min", "kids_min"):
                if key in state["night_schedule"]:
                    values.setdefault(key, None)
            return {key: value[:5] if key in ("start", "start_we", "wake", "wake_we")
                    else -abs(value) if key == "delta" else value
                    for key, value in values.items()}

        return await self._remote_step("night", user_input, "/api/ha/v1/night_schedule", schema, encode)

    async def async_step_away(self, user_input=None):
        def schema(state):
            current = state.get("night_schedule")
            if not isinstance(current, dict):
                return None
            return vol.Schema({
                vol.Required("prec_mode", default=current["prec_mode"]): self._mode(),
                vol.Required("away_value", default=current["away_value"]): self._number(15, 30),
            })
        return await self._remote_step("away", user_input, "/api/ha/v1/night_schedule", schema)

    async def async_step_agent(self, user_input=None):
        def schema(state):
            mode = (state.get("agent") or {}).get("rezim")
            return vol.Schema({vol.Required("mode", default=mode or "advise"): self._mode()})
        return await self._remote_step("agent", user_input, "/api/ha/v1/mode", schema)

    async def async_step_target(self, user_input=None):
        from .model import room_target, room_target_range

        def schema(state):
            low, high = room_target_range(state)
            current = room_target(state)
            field = vol.Required("value", default=current) if current is not None else vol.Required("value")
            return vol.Schema({field: self._number(low, high)})
        return await self._remote_step("target", user_input, "/api/ha/v1/room_target", schema)

    async def async_step_connection(self, user_input=None):
        options = dict(self.config_entry.options)
        if user_input is not None:
            options[CONF_SCAN_INTERVAL] = clamp_interval(user_input[CONF_SCAN_INTERVAL])
            return self.async_create_entry(data=options)
        current = clamp_interval(options.get(CONF_SCAN_INTERVAL, DEFAULT_INTERVAL))
        return self.async_show_form(step_id="connection", data_schema=vol.Schema({
            vol.Required(CONF_SCAN_INTERVAL, default=current): self._number(MIN_INTERVAL, MAX_INTERVAL, 1, "s"),
        }))
