"""Exercise the installed HA runtime independently of version-pinned pytest fixtures."""

import asyncio
from datetime import datetime, timedelta, timezone
from pathlib import Path
import shutil
import tempfile
from unittest.mock import patch

from homeassistant.core import HomeAssistant
from homeassistant.bootstrap import async_from_config_dict
from homeassistant import loader
from homeassistant.const import __version__


async def main():
    with tempfile.TemporaryDirectory() as directory:
        shutil.copytree(
            Path(__file__).resolve().parents[1] / "custom_components", Path(directory) / "custom_components"
        )
        hass = HomeAssistant(directory)
        hass.config.time_zone = "UTC"
        loader.async_setup(hass)
        now = datetime.now(timezone.utc)
        current = {"temperature_c": 0, "humidity_pct": 80, "observed_at": now.isoformat(), "weather_code": 1003}
        bundle = {
            "current": current,
            "location": {"timezone": "Europe/Moscow"},
            "forecast": {
                "hours": [
                    {"valid_at": (now + timedelta(hours=i)).isoformat(), "temperature_c": i % 10, "precipitation_mm": 0}
                    for i in range(1, 169)
                ]
            },
        }
        try:
            assert (
                await async_from_config_dict(
                    {
                        "homeassistant": {
                            "latitude": 0,
                            "longitude": 0,
                            "elevation": 0,
                            "time_zone": "UTC",
                            "unit_system": "metric",
                        },
                        "network": {},
                    },
                    hass,
                )
                is hass
            )
            with patch("custom_components.meteotrust.api.MeteoTrustClient.weather", return_value=bundle) as fetch:
                result = await hass.config_entries.flow.async_init(
                    "meteotrust",
                    context={"source": "user"},
                    data={
                        "name": "Smoke test",
                        "api_key": "synthetic-test-key",
                        "latitude": 0,
                        "longitude": 0,
                        "scan_interval": 10,
                    },
                )
                assert result["type"] == "create_entry", result
                await hass.async_block_till_done()
                weather = hass.states.async_all("weather")
                assert len(weather) == 1 and len(hass.states.async_all("sensor")) == 11
                assert weather[0].attributes["temperature"] == 0
                assert fetch.call_count == 2
                for kind in ("hourly", "daily"):
                    response = await hass.services.async_call(
                        "weather",
                        "get_forecasts",
                        {"entity_id": weather[0].entity_id, "type": kind},
                        blocking=True,
                        return_response=True,
                    )
                    assert response[weather[0].entity_id]["forecast"]
                assert fetch.call_count == 2
                assert await hass.config_entries.async_unload(result["result"].entry_id)
            print(
                f"PASS: Home Assistant {__version__}: UI setup, 12 entities, hourly/daily forecasts, shared requests, unload"
            )
            tablet_data = {"name": "Tablet smoke", "host": "192.168.1.50", "port": 8765, "control_key": "a" * 64}
            with patch("custom_components.meteotrust.tablet.TabletClient.request",
                       return_value={"screen_on": True, "keyguard_locked": False, "meteotrust_visible": False}) as request:
                flow = await hass.config_entries.flow.async_init("meteotrust", context={"source": "user"})
                flow = await hass.config_entries.flow.async_configure(flow["flow_id"], {"next_step_id": "tablet"})
                flow = await hass.config_entries.flow.async_configure(flow["flow_id"], {"transport": "http"})
                result = await hass.config_entries.flow.async_configure(flow["flow_id"], tablet_data)
                assert result["type"] == "create_entry", result
                await hass.async_block_till_done()
                buttons = hass.states.async_all("button")
                assert len(buttons) == 4 and len(hass.states.async_all("binary_sensor")) == 3
                for entity in buttons:
                    await hass.services.async_call("button", "press", {"entity_id": entity.entity_id}, blocking=True)
                assert {c.args[0] for c in request.call_args_list} == {"status", "meteotrust", "loxone", "screen_on", "screen_off"}
                assert await hass.config_entries.async_unload(result["result"].entry_id)
            print(f"PASS: Home Assistant {__version__}: tablet menu/setup, 4 buttons, 3 state entities, all commands, unload")
        finally:
            await hass.async_stop()


asyncio.run(main())
