"""Tablet protocol, real HA entities/flows, liveness and lifecycle tests."""
import json
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock, patch

import pytest
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import device_registry as dr, entity_registry as er
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.meteotrust.tablet import COMMANDS, TabletClient, clean_state, tablet_config

HTTP = {"kind": "tablet", "name": "Hall", "transport": "http", "host": "192.168.1.50", "port": 8765,
        "control_key": "a" * 64}
MQTT = {"kind": "tablet", "name": "Hall MQTT", "transport": "mqtt", "base_topic": "meteotrust/test/hall"}
STATE = {"ok": True, "screen_on": True, "keyguard_locked": False, "meteotrust_visible": True,
         "overlay_allowed": True, "screen_off_allowed": True, "last_command": "meteotrust", "last_result": "accepted"}


@pytest.mark.parametrize("changes", [
    {"host": "127.0.0.1"}, {"host": "8.8.8.8"}, {"host": "http://192.168.1.50"},
    {"host": "192.168.1.50/x"}, {"host": "192.168.01.50"}, {"port": 0}, {"port": 65536},
    {"control_key": "weather-api-key"}, {"transport": "unknown"},
])
def test_invalid_destinations(changes):
    with pytest.raises(ValueError):
        tablet_config({**HTTP, **changes})


@pytest.mark.parametrize("topic", ["#", "tablet/+", "tablet//hall", "$SYS/tablet", "a\n/b", "a" * 201])
def test_invalid_mqtt_topics(topic):
    with pytest.raises(ValueError):
        tablet_config({**MQTT, "base_topic": topic})


class Response:
    def __init__(self, status, data):
        self.status = status
        self.raw = json.dumps(data).encode()
        self.content = self

    async def iter_chunked(self, size):
        for offset in range(0, len(self.raw), 3):
            yield self.raw[offset:offset + 3]

    async def __aenter__(self):
        return self

    async def __aexit__(self, *args):
        pass


@pytest.mark.parametrize("command", COMMANDS)
async def test_http_wire_protocol(command):
    response = Response(200 if command == "status" else 202,
                        STATE if command == "status" else {"ok": True, "status": "accepted", "command": command})
    session = SimpleNamespace(request=Mock(return_value=response))
    result = await TabletClient(session, HTTP).request(command)
    args, kwargs = session.request.call_args
    assert args == ("GET" if command == "status" else "POST", f"http://192.168.1.50:8765{COMMANDS[command]}")
    assert kwargs == {"headers": {"X-MeteoTrust-Key": "a" * 64}, "allow_redirects": False}
    assert "a" * 64 not in json.dumps(result)


@pytest.mark.parametrize(("status", "body"), [
    (302, {"ok": True}), (409, {"ok": False, "error": "overlay_required", "message": "private-secret"}),
    (200, {"ok": True, "screen_on": "false"}), (200, []), (200, {"ok": True, "data": "x" * 9000}),
])
async def test_http_rejected_safely(status, body):
    client = TabletClient(SimpleNamespace(request=Mock(return_value=Response(status, body))), HTTP)
    with pytest.raises(HomeAssistantError) as error:
        await client.request("status")
    assert "private-secret" not in str(error.value)


async def test_tablet_http_device_buttons_state_and_unload(hass):
    entry = MockConfigEntry(domain="meteotrust", data=HTTP, unique_id="tablet_http_192.168.1.50:8765", title="Hall")
    entry.add_to_hass(hass)
    with patch("custom_components.meteotrust.tablet.TabletClient.request", return_value=clean_state(STATE)) as request:
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()
        buttons = hass.states.async_all("button")
        assert len(buttons) == 4
        assert len(hass.states.async_all("binary_sensor")) == 3
        assert not hass.states.async_all("weather")
        registry = er.async_get(hass)
        devices = {registry.async_get(s.entity_id).device_id for s in buttons}
        assert len(devices) == 1
        assert dr.async_get(hass).async_get(next(iter(devices))).model == "Android Tablet"
        for button in buttons:
            key = registry.async_get(button.entity_id).unique_id.removeprefix(entry.unique_id + "_")
            await hass.services.async_call("button", "press", {"entity_id": button.entity_id}, blocking=True)
            assert request.call_args.args == (key,)
        with patch.object(entry.runtime_data.client, "request", side_effect=HomeAssistantError("offline")):
            await entry.runtime_data.async_refresh()
        assert all(s.state == "unavailable" for s in hass.states.async_all("button"))
        assert await hass.config_entries.async_unload(entry.entry_id)


async def test_http_tablet_flow_and_duplicate(hass):
    with patch("custom_components.meteotrust.tablet.TabletClient.request", return_value=clean_state(STATE)):
        flow = await hass.config_entries.flow.async_init("meteotrust", context={"source": "user"})
        flow = await hass.config_entries.flow.async_configure(flow["flow_id"], {"next_step_id": "tablet"})
        flow = await hass.config_entries.flow.async_configure(flow["flow_id"], {"transport": "http"})
        result = await hass.config_entries.flow.async_configure(flow["flow_id"], {k: HTTP[k] for k in ("name", "host", "port", "control_key")})
        assert result["type"] == "create_entry"
        await hass.async_block_till_done()
        entry = result["result"]
        options = await hass.config_entries.options.async_init(entry.entry_id)
        result = await hass.config_entries.options.async_configure(options["flow_id"], {"control_key": "b" * 64})
        assert result["type"] == "create_entry"
        await hass.async_block_till_done()
        assert entry.runtime_data.client.config["control_key"] == "b" * 64
        flow = await hass.config_entries.flow.async_init("meteotrust", context={"source": "user"})
        flow = await hass.config_entries.flow.async_configure(flow["flow_id"], {"next_step_id": "tablet"})
        flow = await hass.config_entries.flow.async_configure(flow["flow_id"], {"transport": "http"})
        result = await hass.config_entries.flow.async_configure(flow["flow_id"], {k: HTTP[k] for k in ("name", "host", "port", "control_key")})
        assert result["reason"] == "already_configured"
        await hass.config_entries.async_unload(entry.entry_id)


async def test_mqtt_liveness_nonretained_commands_and_cleanup(hass):
    from homeassistant.components import mqtt
    entry = MockConfigEntry(domain="meteotrust", data=MQTT, unique_id="tablet_mqtt_test", title="Hall MQTT")
    entry.add_to_hass(hass)
    callbacks = {}
    unsub = Mock()
    async def subscribe(hass, topic, callback, qos):
        callbacks[topic] = callback
        return unsub
    connected = True
    with patch.object(mqtt, "async_wait_for_mqtt_client", return_value=True), \
         patch.object(mqtt, "is_connected", side_effect=lambda hass: connected), \
         patch.object(mqtt, "async_subscribe", side_effect=subscribe), \
         patch.object(mqtt, "async_subscribe_connection_status", return_value=unsub) as connection, \
         patch.object(mqtt, "async_publish", new_callable=AsyncMock) as publish:
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()
        c = entry.runtime_data
        base = MQTT["base_topic"]
        def message(suffix, payload, retain=False):
            callbacks[base + "/" + suffix](SimpleNamespace(topic=base + "/" + suffix, payload=payload, retain=retain))
        message("availability", "online", True)
        message("state", json.dumps(STATE), True)
        assert not c.ready
        with pytest.raises(HomeAssistantError):
            await c.command("screen_off")
        assert not publish.called
        message("state", json.dumps(STATE))
        assert c.ready
        for command in list(COMMANDS)[:4]:
            await c.command(command)
            publish.assert_awaited_with(hass, base + "/command", command, qos=0, retain=False)
        message("state", '{"ok":true,"screen_on":"false"}')
        assert c.data["screen_on"] is True
        c.seen -= 91
        assert not c.ready
        message("state", json.dumps(STATE))
        message("availability", "offline")
        assert not c.ready
        message("availability", "online")
        assert not c.ready
        message("state", json.dumps(STATE))
        connection.call_args.args[1](False)
        assert not c.ready
        before = publish.call_count
        connected = False
        with pytest.raises(HomeAssistantError):
            await c.command("screen_off")
        assert publish.call_count == before
        assert await hass.config_entries.async_unload(entry.entry_id)
        assert unsub.call_count == 3
