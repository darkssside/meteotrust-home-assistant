"""Bounded HTTPS client for the existing combined MeteoTrust weather API."""

import asyncio
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
import json
import math
import time

import aiohttp

from .const import BASE_URL, MAX_AGE_SECONDS, VERSION


class MeteoTrustError(Exception):
    """A safe error message that never contains request credentials."""


class InvalidAuth(MeteoTrustError):
    """The API key is invalid or revoked."""


class AccessDenied(MeteoTrustError):
    """Subscription or location access was denied."""


class RateLimited(MeteoTrustError):
    """The server asked us to wait."""

    def __init__(self, retry_after=600):
        super().__init__("API request limit reached")
        self.retry_after = retry_after


def number(value):
    """Preserve zero; do not turn nulls, strings or booleans into readings."""
    return value if isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value) else None


def timestamp(value):
    if not isinstance(value, str):
        return None
    try:
        date = datetime.fromisoformat(value.replace("Z", "+00:00"))
        return date.astimezone(timezone.utc) if date.tzinfo else None
    except ValueError:
        return None


def retry_seconds(value):
    try:
        seconds = float(value)
    except (TypeError, ValueError):
        try:
            seconds = (parsedate_to_datetime(value) - datetime.now(timezone.utc)).total_seconds()
        except (TypeError, ValueError, OverflowError):
            seconds = 600
    return min(86400, max(60, seconds)) if math.isfinite(seconds) else 600


def validate(payload):
    """Reject broken/stale bundles instead of presenting them as fresh weather."""
    if not isinstance(payload, dict) or not isinstance(payload.get("data"), dict):
        raise MeteoTrustError("Invalid API response")
    data = payload["data"]
    current, forecast = data.get("current"), data.get("forecast")
    if not isinstance(current, dict) or number(current.get("temperature_c")) is None:
        raise MeteoTrustError("Current weather is incomplete")
    observed = timestamp(current.get("observed_at"))
    if observed is None or not -300 <= (datetime.now(timezone.utc) - observed).total_seconds() <= MAX_AGE_SECONDS:
        raise MeteoTrustError("Current weather is stale or has an invalid timestamp")
    if not isinstance(forecast, dict) or not isinstance(forecast.get("hours"), list):
        raise MeteoTrustError("Forecast is missing")
    if not isinstance(data.get("location"), dict):
        raise MeteoTrustError("Location is missing")
    return data


class MeteoTrustClient:
    def __init__(self, session, api_key, latitude, longitude):
        self.session = session
        self._api_key = api_key
        self.latitude, self.longitude = float(latitude), float(longitude)
        if not (-90 <= self.latitude <= 90 and -180 <= self.longitude <= 180):
            raise ValueError("Invalid coordinates")
        self._retry_at = 0.0

    async def weather(self):
        if time.monotonic() < self._retry_at:
            raise RateLimited(math.ceil(self._retry_at - time.monotonic()))
        try:
            async with self.session.get(
                BASE_URL + "/v1/weather",
                params={"lat": self.latitude, "lon": self.longitude, "forecast_hours": 168},
                headers={
                    "Authorization": "Bearer " + self._api_key,
                    "Accept": "application/json",
                    "User-Agent": "MeteoTrustHomeAssistant/" + VERSION,
                },
                timeout=aiohttp.ClientTimeout(total=25),
                allow_redirects=False,
            ) as response:
                if response.status == 401:
                    raise InvalidAuth("Invalid API key")
                if response.status in (402, 403):
                    raise AccessDenied("Subscription or location access denied")
                if response.status == 429:
                    delay = retry_seconds(response.headers.get("Retry-After"))
                    self._retry_at = time.monotonic() + delay
                    raise RateLimited(delay)
                if response.status != 200:
                    raise MeteoTrustError(f"API HTTP {response.status}")
                content = bytearray()
                async for chunk in response.content.iter_chunked(65536):
                    content.extend(chunk)
                    if len(content) > 2_000_000:
                        raise MeteoTrustError("API response is too large")
                return validate(json.loads(content))
        except (aiohttp.ClientError, asyncio.TimeoutError) as err:
            raise MeteoTrustError("Cannot connect to MeteoTrust") from err
        except (ValueError, UnicodeDecodeError) as err:
            raise MeteoTrustError("Invalid API response") from err
