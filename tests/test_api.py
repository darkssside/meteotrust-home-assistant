from datetime import datetime, timedelta, timezone
import json
from unittest.mock import AsyncMock, MagicMock
import pytest
from custom_components.meteotrust.api import (
    MeteoTrustClient,
    MeteoTrustError,
    InvalidAuth,
    AccessDenied,
    RateLimited,
    number,
    validate,
    retry_seconds,
)


class Content:
    def __init__(self, data):
        self.data = data

    async def iter_chunked(self, size):
        for i in range(0, len(self.data), size):
            yield self.data[i : i + size]


def session_for(status, body, headers=None):
    response = MagicMock(status=status, headers=headers or {})
    response.content = Content(body)
    ctx = MagicMock()
    ctx.__aenter__ = AsyncMock(return_value=response)
    ctx.__aexit__ = AsyncMock(return_value=False)
    session = MagicMock()
    session.get.return_value = ctx
    return session


async def test_request_url_auth_and_redirects(bundle):
    session = session_for(200, json.dumps({"data": bundle}).encode())
    client = MeteoTrustClient(session, "secret-test", 0, 0)
    result = await client.weather()
    assert result["current"]["temperature_c"] == 0
    args, kwargs = session.get.call_args
    assert args[0] == "https://meteotrust.ru/v1/weather"
    assert kwargs["params"] == {"lat": 0, "lon": 0, "forecast_hours": 168}
    assert kwargs["headers"]["Authorization"] == "Bearer secret-test"
    assert kwargs["allow_redirects"] is False


@pytest.mark.parametrize(
    ("status", "kind"),
    [(401, InvalidAuth), (403, AccessDenied), (429, RateLimited), (500, MeteoTrustError), (302, MeteoTrustError)],
)
async def test_http_errors_never_expose_response(status, kind):
    session = session_for(status, b"secret-test private upstream error")
    with pytest.raises(kind) as error:
        await MeteoTrustClient(session, "secret-test", 0, 0).weather()
    assert "secret-test" not in str(error.value)


async def test_retry_after_prevents_extra_network_call():
    session = session_for(429, b"", {"Retry-After": "1200"})
    client = MeteoTrustClient(session, "test", 0, 0)
    for _ in range(2):
        with pytest.raises(RateLimited):
            await client.weather()
    assert session.get.call_count == 1


@pytest.mark.parametrize("body", [b"not-json", b"{}", b"x" * 2_000_001])
async def test_bad_or_large_body(body):
    with pytest.raises(MeteoTrustError):
        await MeteoTrustClient(session_for(200, body), "test", 0, 0).weather()


@pytest.mark.parametrize("value", [None, True, "0", float("nan"), float("inf")])
def test_invalid_numbers(value):
    assert number(value) is None


def test_zero_is_valid():
    assert number(0) == 0


def test_stale_data_rejected(bundle):
    bundle["current"]["observed_at"] = (datetime.now(timezone.utc) - timedelta(hours=3)).isoformat()
    with pytest.raises(MeteoTrustError):
        validate({"data": bundle})


@pytest.mark.parametrize(("value", "seconds"), [("0", 60), ("120", 120), ("bad", 600), ("999999999", 86400)])
def test_retry_delay(value, seconds):
    assert retry_seconds(value) == seconds
