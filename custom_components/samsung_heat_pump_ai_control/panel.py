"""Home Assistant sidebar panel and admin-only commands."""
from asyncio import Lock
from pathlib import Path

import voluptuous as vol
from homeassistant.components import frontend, panel_custom, websocket_api
from homeassistant.components.http import StaticPathConfig
from homeassistant.config_entries import ConfigEntryState
from homeassistant.exceptions import HomeAssistantError

from .api import KurenieError
from .const import CONF_URL, DOMAIN

PANEL_PATH = "samsung-heat-pump"
JS_URL = "/samsung_heat_pump_ai_control_panel.js"
INIT_KEY = DOMAIN + "_panel_initialized"
ACTIONS = {
    "night": "/api/ha/v1/night_schedule",
    "away": "/api/ha/v1/night_schedule",
    "mode": "/api/ha/v1/mode",
    "target": "/api/ha/v1/room_target",
    "boost": "/api/ha/v1/tuv_boost",
    "run": "/api/ha/v1/run_now",
}


def _entry(hass, entry_id):
    return next((entry for entry in hass.config_entries.async_entries(DOMAIN)
                 if entry.entry_id == entry_id and entry.state is ConfigEntryState.LOADED), None)


@websocket_api.websocket_command({vol.Required("type"): DOMAIN + "/panel"})
@websocket_api.require_admin
@websocket_api.async_response
async def ws_panel(hass, connection, msg):
    connection.send_result(msg["id"], [
        {"id": entry.entry_id, "title": entry.title, "url": entry.data[CONF_URL],
         "state": entry.runtime_data.data, "online": entry.runtime_data.last_update_success}
        for entry in hass.config_entries.async_entries(DOMAIN)
        if entry.state is ConfigEntryState.LOADED
    ])


@websocket_api.websocket_command({
    vol.Required("type"): DOMAIN + "/history",
    vol.Required("entry_id"): str,
    vol.Optional("hours", default=24): vol.In((24, 168)),
})
@websocket_api.require_admin
@websocket_api.async_response
async def ws_history(hass, connection, msg):
    entry = _entry(hass, msg["entry_id"])
    if entry is None:
        connection.send_error(msg["id"], "not_found", "Heating installation unavailable.")
        return
    try:
        data = await entry.runtime_data.client.async_get_history(msg["hours"])
    except KurenieError:
        connection.send_result(msg["id"], [])
        return
    connection.send_result(msg["id"], data)


@websocket_api.websocket_command({
    vol.Required("type"): DOMAIN + "/action",
    vol.Required("entry_id"): str,
    vol.Required("action"): vol.In(ACTIONS),
    vol.Required("values"): dict,
})
@websocket_api.require_admin
@websocket_api.async_response
async def ws_action(hass, connection, msg):
    entry = _entry(hass, msg["entry_id"])
    if entry is None:
        connection.send_error(msg["id"], "not_found", "Heating installation unavailable.")
        return
    try:
        await entry.runtime_data.async_action((ACTIONS[msg["action"]], msg["values"]))
    except HomeAssistantError as error:
        connection.send_error(msg["id"], "action_failed", str(error))
        return
    connection.send_result(msg["id"])


@websocket_api.websocket_command({
    vol.Required("type"): DOMAIN + "/valves",
    vol.Required("entry_id"): str,
    vol.Required("values"): dict,
})
@websocket_api.require_admin
@websocket_api.async_response
async def ws_valves(hass, connection, msg):
    entry = _entry(hass, msg["entry_id"])
    if entry is None:
        connection.send_error(msg["id"], "not_found", "Heating installation unavailable.")
        return
    try:
        data = await entry.runtime_data.client.async_valves(msg["values"])
        if data.get("ok"):
            await entry.runtime_data.async_request_refresh()
    except KurenieError as error:
        connection.send_result(msg["id"], {"error": str(error)})
        return
    connection.send_result(msg["id"], data)


@websocket_api.websocket_command({
    vol.Required("type"): DOMAIN + "/sensor_setup",
    vol.Required("entry_id"): str,
    vol.Required("values"): dict,
})
@websocket_api.require_admin
@websocket_api.async_response
async def ws_sensor_setup(hass, connection, msg):
    entry = _entry(hass, msg["entry_id"])
    if entry is None:
        connection.send_error(msg["id"], "not_found", "Heating installation unavailable.")
        return
    try:
        data = await entry.runtime_data.client.async_sensor_setup(msg["values"])
    except KurenieError as error:
        connection.send_result(msg["id"], {"error": str(error)})
        return
    connection.send_result(msg["id"], data)


@websocket_api.websocket_command({
    vol.Required("type"): DOMAIN + "/vacation",
    vol.Required("entry_id"): str,
    vol.Required("values"): dict,
})
@websocket_api.require_admin
@websocket_api.async_response
async def ws_vacation(hass, connection, msg):
    entry = _entry(hass, msg["entry_id"])
    if entry is None:
        connection.send_error(msg["id"], "not_found", "Heating installation unavailable.")
        return
    try:
        client = entry.runtime_data.client
        values = msg["values"]
        data = await (client.async_post("/api/ha/v1/vacation", values) if values else client.async_vacation())
    except KurenieError as error:
        connection.send_result(msg["id"], {"error": str(error)})
        return
    if values.get("action") in ("start", "cancel"):
        await entry.runtime_data.async_request_refresh()
    connection.send_result(msg["id"], data)


async def async_setup_panel(hass):
    lock = hass.data.setdefault(INIT_KEY + "_lock", Lock())
    async with lock:
        if INIT_KEY not in hass.data:
            await hass.http.async_register_static_paths([
                StaticPathConfig("/samsung_heat_pump_ai_control_vacation.js",
                                 str(Path(__file__).with_name("vacation-panel.js")), False),
                StaticPathConfig("/samsung_heat_pump_ai_control_valves.js",
                                 str(Path(__file__).with_name("valves.js")), False),
                StaticPathConfig(JS_URL, str(Path(__file__).with_name("panel.js")), False),
                StaticPathConfig("/samsung_heat_pump_ai_control_sensor_setup.js",
                                 str(Path(__file__).with_name("sensor-setup.js")), False),
            ])
            for handler in (ws_panel, ws_history, ws_action, ws_sensor_setup, ws_valves, ws_vacation):
                websocket_api.async_register_command(hass, handler)
            hass.data[INIT_KEY] = True
        if PANEL_PATH not in hass.data.get(frontend.DATA_PANELS, {}):
            await panel_custom.async_register_panel(
                hass, PANEL_PATH, "samsung-heating-panel",
                sidebar_title="Samsung Heating", sidebar_icon="mdi:heat-pump",
                module_url=JS_URL + "?v=2.16.0", require_admin=True,
            )


def async_remove_panel_if_last(hass, entry_id):
    if any(entry.entry_id != entry_id and entry.state is ConfigEntryState.LOADED
           for entry in hass.config_entries.async_entries(DOMAIN)):
        return
    frontend.async_remove_panel(hass, PANEL_PATH)
