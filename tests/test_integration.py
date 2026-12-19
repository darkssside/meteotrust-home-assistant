from copy import deepcopy
from datetime import datetime, timedelta, timezone
from unittest.mock import patch
import pytest
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import MockConfigEntry
from custom_components.meteotrust.api import InvalidAuth, AccessDenied, MeteoTrustError, RateLimited
from custom_components.meteotrust.const import DOMAIN
from custom_components.meteotrust.weather import condition, hourly_forecast, daily_forecast


async def test_ui_setup_duplicate_and_one_shared_poll(hass, config, bundle):
    with patch("custom_components.meteotrust.api.MeteoTrustClient.weather", return_value=bundle) as fetch:
        flow = await hass.config_entries.flow.async_init(DOMAIN, context={"source": "user"})
        assert flow["type"] == "menu"
        flow = await hass.config_entries.flow.async_configure(flow["flow_id"], {"next_step_id": "weather"})
        assert flow["type"] == "form"
        result = await hass.config_entries.flow.async_configure(flow["flow_id"], config)
        assert result["type"] == "create_entry"
        await hass.async_block_till_done()
        assert fetch.call_count == 2  # validation + initial load, not one call per sensor
        entry = result["result"]
        assert entry.runtime_data.data["current"]["temperature_c"] == 0
        states = hass.states.async_all()
        assert len([s for s in states if s.domain == "weather"]) == 1
        assert len([s for s in states if s.domain == "sensor"]) == 11
        weather = next(s for s in states if s.domain == "weather")
        assert weather.attributes["temperature"] == 0
        await entry.runtime_data.async_refresh()
        assert fetch.call_count == 3
        response = await hass.services.async_call(
            "weather",
            "get_forecasts",
            {"type": "hourly", "entity_id": weather.entity_id},
            blocking=True,
            return_response=True,
        )
        assert len(response[weather.entity_id]["forecast"]) == 168
        assert fetch.call_count == 3  # consuming forecasts never charges a second request
        duplicate = await hass.config_entries.flow.async_init(DOMAIN, context={"source": "user"}, data=config)
        assert duplicate["type"] == "abort" and duplicate["reason"] == "already_configured"
        assert fetch.call_count == 3
        assert await hass.config_entries.async_unload(entry.entry_id)


@pytest.mark.parametrize(
    ("error", "key"),
    [
        (InvalidAuth("invalid"), "invalid_auth"),
        (AccessDenied("denied"), "access_denied"),
        (RateLimited(), "rate_limited"),
        (MeteoTrustError("offline"), "cannot_connect"),
    ],
)
async def test_flow_errors(hass, config, error, key):
    with patch("custom_components.meteotrust.api.MeteoTrustClient.weather", side_effect=error):
        result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": "user"}, data=config)
    assert result["type"] == "form" and result["errors"]["base"] == key


async def test_options_and_reauth(hass, config, bundle):
    entry = MockConfigEntry(domain=DOMAIN, data=config, unique_id="59.93860_30.31410")
    entry.add_to_hass(hass)
    with patch("custom_components.meteotrust.api.MeteoTrustClient.weather", return_value=bundle):
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()
        options = await hass.config_entries.options.async_init(entry.entry_id)
        result = await hass.config_entries.options.async_configure(options["flow_id"], {"scan_interval": 30})
        assert result["type"] == "create_entry"
        await hass.async_block_till_done()
        assert entry.runtime_data.update_interval.total_seconds() == 1800
        flow = await hass.config_entries.flow.async_init(
            DOMAIN, context={"source": "reauth", "entry_id": entry.entry_id}, data=entry.data
        )
        result = await hass.config_entries.flow.async_configure(flow["flow_id"], {"api_key": "replacement-test-key"})
        await hass.async_block_till_done()
        assert result["reason"] == "reauth_successful"
        assert entry.data["api_key"] == "replacement-test-key"


async def test_coordinator_failure_marks_entities_unavailable(hass, config, bundle):
    entry = MockConfigEntry(domain=DOMAIN, data=config, unique_id="59.93860_30.31410")
    entry.add_to_hass(hass)
    with patch("custom_components.meteotrust.api.MeteoTrustClient.weather", return_value=bundle):
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()
    with patch.object(entry.runtime_data.client, "weather", side_effect=MeteoTrustError("offline")):
        await entry.runtime_data.async_refresh()
        await hass.async_block_till_done()
        assert all(s.state == "unavailable" for s in hass.states.async_all() if s.domain in ("weather", "sensor"))
    with patch.object(entry.runtime_data.client, "weather", side_effect=InvalidAuth("revoked")):
        with pytest.raises(ConfigEntryAuthFailed):
            await entry.runtime_data._async_update_data()


@pytest.mark.parametrize(
    ("point", "expected"),
    [
        ({"weather_code": 1000}, "sunny"),
        ({"weather_code": 1003}, "partlycloudy"),
        ({"weather_code": 1195}, "pouring"),
        ({"weather_code": 1213}, "snowy"),
        ({"weather_code": 1276}, "lightning-rainy"),
        ({"weather_code": "clear-night"}, "clear-night"),
        ({"weather_condition": "Туман"}, "fog"),
        ({"weather_condition": "no known condition"}, None),
    ],
)
def test_conditions(point, expected):
    assert condition(point) == expected


def test_forecast_missing_zero_and_stale_points(bundle):
    bundle = deepcopy(bundle)
    bundle["forecast"]["hours"][0]["precipitation_mm"] = None
    bundle["forecast"]["hours"].append({"valid_at": "invalid", "temperature_c": 1})
    bundle["forecast"]["hours"].append(
        {"valid_at": (datetime.now(timezone.utc) - timedelta(days=1)).isoformat(), "temperature_c": 1}
    )
    hourly = hourly_forecast(bundle)
    assert len(hourly) == 168 and hourly[0]["precipitation_probability"] == 0
    assert "native_precipitation" not in hourly[0]
    days = daily_forecast(bundle, dt_util.UTC)
    assert 1 <= len(days) <= 7 and "native_precipitation" not in days[0]
    assert all(d["native_templow"] <= d["native_temperature"] for d in days)


async def test_daily_uses_resolved_timezone(bundle):
    base = datetime.now(timezone.utc).replace(hour=21, minute=30, second=0, microsecond=0) + timedelta(days=1)
    bundle["forecast"]["hours"] = [
        {"valid_at": base.isoformat(), "temperature_c": 2},
        {"valid_at": (base + timedelta(hours=1)).isoformat(), "temperature_c": 4},
    ]
    result = daily_forecast(bundle, await dt_util.async_get_time_zone("Europe/Moscow"))
    assert result[0]["datetime"].endswith("21:00:00+00:00")


@pytest.mark.parametrize(
    ("api_zone", "ha_zone", "expected_midnight"),
    [
        ("Europe/Moscow", "America/New_York", "21:00:00+00:00"),
        (None, "Europe/Moscow", "21:00:00+00:00"),
        ("", "Europe/Moscow", "21:00:00+00:00"),
        ("Invalid/Zone", "Europe/Moscow", "00:00:00+00:00"),
        ("../invalid", "Europe/Moscow", "00:00:00+00:00"),
        (123, "Europe/Moscow", "00:00:00+00:00"),
    ],
)
async def test_daily_service_timezone_and_no_extra_poll(hass, config, bundle, api_zone, ha_zone, expected_midnight):
    """Exercise the HA service, including invalid/missing upstream zones."""
    hass.config.time_zone = ha_zone
    bundle["location"]["timezone"] = api_zone
    entry = MockConfigEntry(domain=DOMAIN, data=config, unique_id="daily-zone")
    entry.add_to_hass(hass)
    with patch("custom_components.meteotrust.api.MeteoTrustClient.weather", return_value=bundle) as fetch:
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()
        calls_before = fetch.call_count
        entity = hass.states.async_all("weather")[0]
        with patch(
            "custom_components.meteotrust.weather.dt_util.async_get_time_zone",
            wraps=dt_util.async_get_time_zone,
        ) as resolve:
            response = await hass.services.async_call(
                "weather", "get_forecasts", {"type": "daily", "entity_id": entity.entity_id},
                blocking=True, return_response=True,
            )
            if isinstance(api_zone or ha_zone, str):
                resolve.assert_awaited_once_with(api_zone or ha_zone)
            else:
                resolve.assert_not_called()
        days = response[entity.entity_id]["forecast"]
        assert days and days[0]["datetime"].endswith(expected_midnight)
        assert fetch.call_count == calls_before
        assert await hass.config_entries.async_unload(entry.entry_id)


async def test_daily_grouping_across_dst(bundle):
    """A 25-hour local day stays one day, with its own UTC midnight."""
    start = datetime(2030, 10, 27, 0, tzinfo=timezone.utc)
    bundle["forecast"]["hours"] = [
        {"valid_at": (start + timedelta(hours=i)).isoformat(), "temperature_c": i}
        for i in range(27)
    ]
    zone = await dt_util.async_get_time_zone("Europe/Berlin")
    with patch("custom_components.meteotrust.weather.datetime", wraps=datetime) as clock:
        clock.now.return_value = start - timedelta(hours=1)
        days = daily_forecast(bundle, zone)
    assert [day["datetime"] for day in days] == ["2030-10-26T22:00:00+00:00", "2030-10-27T23:00:00+00:00"]
    assert (days[0]["native_templow"], days[0]["native_temperature"]) == (0, 22)
    assert (days[1]["native_templow"], days[1]["native_temperature"]) == (23, 26)
