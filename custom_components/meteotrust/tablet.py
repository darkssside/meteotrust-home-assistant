"""Local Android tablet protocol. Commands are never retained or retried."""

import asyncio
from datetime import timedelta
import ipaddress
import json
import logging
import re
import time

import aiohttp
from homeassistant.core import callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity, DataUpdateCoordinator, UpdateFailed

from .const import DOMAIN

COMMANDS = {
    "meteotrust": "/api/v1/apps/meteotrust",
    "loxone": "/api/v1/apps/loxone",
    "screen_on": "/api/v1/screen/on",
    "screen_off": "/api/v1/screen/off",
    "status": "/api/v1/status",
}
TABLET_PLATFORMS = ["button", "binary_sensor"]
BOOL_KEYS = ("screen_on", "keyguard_locked", "meteotrust_visible", "overlay_allowed",
             "screen_off_allowed", "loxone_installed", "battery_optimization_exempt")
ERRORS = {
    "admin_required", "overlay_required", "screen_off", "unlock_required", "loxone_missing",
    "permission_denied", "command_failed", "disabled", "busy", "ip_denied", "unauthorized",
    "rate_limited", "accepted",
}
_LOGGER = logging.getLogger(__name__)


def tablet_config(data):
    """Validate configured destinations, never accepting URLs or MQTT wildcards."""
    data = dict(data)
    if data["transport"] == "http":
        address = ipaddress.IPv4Address(data["host"].strip())
        networks = ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16")
        if not any(address in ipaddress.IPv4Network(n) for n in networks):
            raise ValueError("private_ipv4_required")
        data["host"] = str(address)
        data["port"] = int(data.get("port", 8765))
        if not 1024 <= data["port"] <= 65535:
            raise ValueError("invalid_port")
        data["control_key"] = data["control_key"].strip()
        if not re.fullmatch(r"[a-fA-F0-9]{64}", data["control_key"]):
            raise ValueError("invalid_control_key")
    elif data["transport"] == "mqtt":
        data["base_topic"] = data["base_topic"].strip().rstrip("/")
        if not re.fullmatch(r"[A-Za-z0-9_-]+(?:/[A-Za-z0-9_-]+)*", data["base_topic"]) or len(data["base_topic"]) > 200:
            raise ValueError("invalid_topic")
    else:
        raise ValueError("invalid_transport")
    return data


def clean_state(value):
    if not isinstance(value, dict) or value.get("ok") is not True:
        raise ValueError("invalid_state")
    if not all(type(value.get(k)) is bool for k in ("screen_on", "keyguard_locked", "meteotrust_visible")):
        raise ValueError("invalid_state")
    result = {k: value[k] for k in BOOL_KEYS if type(value.get(k)) is bool}
    result["last_command"] = value.get("last_command") if value.get("last_command") in COMMANDS else ""
    result["last_result"] = value.get("last_result") if value.get("last_result") in ERRORS else ""
    return result


class TabletClient:
    def __init__(self, session, data):
        self.session = session
        self.config = tablet_config(data)

    async def request(self, command):
        if command not in COMMANDS:
            raise HomeAssistantError("Unknown tablet command")
        cfg = self.config
        try:
            async with asyncio.timeout(5):
                async with self.session.request(
                    "GET" if command == "status" else "POST",
                    f"http://{cfg['host']}:{cfg['port']}{COMMANDS[command]}",
                    headers={"X-MeteoTrust-Key": cfg["control_key"]},
                    allow_redirects=False,
                ) as response:
                    raw = bytearray()
                    async for chunk in response.content.iter_chunked(4096):
                        raw.extend(chunk)
                        if len(raw) > 8192:
                            raise ValueError("response_too_large")
                    value = json.loads(raw)
                    if response.status != (200 if command == "status" else 202) or value.get("ok") is not True:
                        code = value.get("error") if value.get("error") in ERRORS else "request_rejected"
                        raise HomeAssistantError(f"Tablet: {code} (HTTP {response.status})")
                    if command == "status":
                        return clean_state(value)
                    if value.get("status") != "accepted" or value.get("command") != command:
                        raise ValueError("invalid_reply")
                    return {"command": command, "status": "accepted"}
        except (aiohttp.ClientError, TimeoutError, ValueError, AttributeError, TypeError):
            raise HomeAssistantError("Tablet unavailable or invalid response") from None


class TabletCoordinator(DataUpdateCoordinator):
    def __init__(self, hass, entry, session):
        self.entry = entry
        self.config = tablet_config({**entry.data, **entry.options})
        self.client = TabletClient(session, self.config) if self.config["transport"] == "http" else None
        self.online = False
        self.seen = 0.0
        super().__init__(hass, _LOGGER, name=entry.title, config_entry=entry,
                         update_interval=timedelta(seconds=30 if self.client else 10))

    @property
    def ready(self):
        if self.client:
            return self.last_update_success and bool(self.data)
        from homeassistant.components import mqtt
        return mqtt.is_connected(self.hass) and self.online and self.seen > 0 and time.monotonic() - self.seen < 90

    async def start_mqtt(self):
        from homeassistant.components import mqtt

        @callback
        def connection(connected):
            self.online = False
            self.seen = 0.0
            self.async_set_updated_data(self.data or {})

        @callback
        def received(message):
            if message.topic.endswith("/availability"):
                self.online = message.payload == "online"
                if not self.online:
                    self.seen = 0.0
            elif not message.retain and len(message.payload) <= 8192:
                try:
                    state = clean_state(json.loads(message.payload))
                except (ValueError, TypeError):
                    return
                self.seen = time.monotonic()
                self.async_set_updated_data(state)
                return
            self.async_set_updated_data(self.data or {})

        self.entry.async_on_unload(mqtt.async_subscribe_connection_status(self.hass, connection))
        for suffix in ("availability", "state"):
            self.entry.async_on_unload(await mqtt.async_subscribe(
                self.hass, f"{self.config['base_topic']}/{suffix}", received, qos=0
            ))
        self.async_set_updated_data({})

    async def _async_update_data(self):
        if self.client:
            try:
                return await self.client.request("status")
            except HomeAssistantError as err:
                raise UpdateFailed(str(err)) from None
        if not self.ready:
            raise UpdateFailed("Waiting for live tablet state")
        return self.data

    async def command(self, command):
        if command not in COMMANDS:
            raise HomeAssistantError("Unknown tablet command")
        if self.client:
            return await self.client.request(command)
        from homeassistant.components import mqtt
        if not self.ready:
            raise HomeAssistantError("Tablet offline; waiting for live MQTT state")
        # QoS 0 deliberately avoids replay of an old control command after reconnect.
        try:
            async with asyncio.timeout(5):
                await mqtt.async_publish(self.hass, f"{self.config['base_topic']}/command", command, qos=0, retain=False)
        except TimeoutError:
            raise HomeAssistantError("MQTT publish timed out; command was not retried") from None


class TabletEntity(CoordinatorEntity):
    _attr_has_entity_name = True

    def __init__(self, coordinator, key):
        super().__init__(coordinator)
        self.key = key
        self._attr_translation_key = key
        self._attr_unique_id = f"{coordinator.entry.unique_id}_{key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, coordinator.entry.unique_id)}, name=coordinator.entry.title,
            manufacturer="MeteoTrust", model="Android Tablet",
        )

    @property
    def available(self):
        return self.coordinator.ready

    @property
    def extra_state_attributes(self):
        return {k: v for k, v in (self.coordinator.data or {}).items()
                if k in ("last_command", "last_result", "overlay_allowed", "screen_off_allowed", "loxone_installed")}
