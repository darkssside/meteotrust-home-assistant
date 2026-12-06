from datetime import datetime, timedelta, timezone
import pytest

pytest_plugins = ["pytest_homeassistant_custom_component"]


@pytest.fixture(autouse=True)
def custom_integrations(enable_custom_integrations):
    yield


@pytest.fixture
def bundle():
    now = datetime.now(timezone.utc)
    current = {
        "temperature_c": 0,
        "humidity_pct": 80,
        "pressure_hpa": 1013,
        "wind_speed_ms": 2,
        "wind_gust_ms": 0,
        "weather_code": 1003,
        "precipitation_probability": 0,
        "precipitation_mm": 0,
        "observed_at": now.isoformat(),
    }
    hours = [
        {**current, "valid_at": (now + timedelta(hours=i)).isoformat(), "temperature_c": i % 10 - 3}
        for i in range(1, 169)
    ]
    return {
        "current": current,
        "forecast": {"hours": hours},
        "location": {"name": "Test location", "timezone": "Europe/Moscow"},
    }


@pytest.fixture
def config():
    return {
        "name": "MeteoTrust test",
        "api_key": "test-key-not-a-real-credential",
        "latitude": 59.9386,
        "longitude": 30.3141,
        "scan_interval": 10,
    }
