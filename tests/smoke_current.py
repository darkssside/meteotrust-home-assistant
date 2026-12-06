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
        finally:
            await hass.async_stop()


asyncio.run(main())
