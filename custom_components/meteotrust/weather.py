"""Weather card with hourly and locally grouped daily forecasts, no extra polling."""

from datetime import datetime, timezone, tzinfo
from homeassistant.components.weather import WeatherEntity, WeatherEntityFeature
from homeassistant.core import callback
from homeassistant.const import UnitOfLength, UnitOfPressure, UnitOfSpeed, UnitOfTemperature
from homeassistant.util import dt as dt_util
from .api import number, timestamp
from .entity import MeteoTrustEntity


def condition(point):
    code = point.get("weather_code")
    if not isinstance(code, (str, int)):
        code = None
    groups = {
        "sunny": {1000},
        "partlycloudy": {1003},
        "cloudy": {1006, 1009},
        "fog": {1030, 1135, 1147},
        "lightning": {1087},
        "lightning-rainy": {1273, 1276, 1279, 1282},
        "snowy-rainy": {1069, 1072, 1168, 1171, 1198, 1201, 1204, 1207, 1249, 1252},
        "snowy": {1066, 1114, 1117, 1210, 1213, 1216, 1219, 1222, 1225, 1255, 1258},
        "hail": {1237, 1261, 1264},
        "rainy": {1063, 1150, 1153, 1180, 1183, 1186, 1189, 1240},
        "pouring": {1192, 1195, 1243, 1246},
    }
    result = next((name for name, codes in groups.items() if code in codes), None)
    if result is None:
        text = str(code or point.get("weather_condition") or "").lower()
        for words, label in [
            (("thunder", "гроза"), "lightning-rainy"),
            (("sleet", "мокрый снег"), "snowy-rainy"),
            (("snow", "снег"), "snowy"),
            (("rain", "drizzle", "дожд", "морось"), "rainy"),
            (("fog", "mist", "туман"), "fog"),
            (("partly", "переменн"), "partlycloudy"),
            (("cloud", "overcast", "облач", "пасмур"), "cloudy"),
            (("clear", "sunny", "ясно", "солнеч"), "sunny"),
        ]:
            if any(word in text for word in words):
                result = label
                break
    if result == "sunny":
        at = timestamp(point.get("observed_at") or point.get("valid_at"))
        sunrise, sunset = timestamp(point.get("sunrise_at")), timestamp(point.get("sunset_at"))
        if "night" in str(code).lower() or (at and sunrise and sunset and not sunrise <= at < sunset):
            return "clear-night"
    return result


def hourly_forecast(data):
    out = []
    for point in data["forecast"]["hours"]:
        if not isinstance(point, dict):
            continue
        at = timestamp(point.get("valid_at"))
        if at is None or at < datetime.now(timezone.utc) or number(point.get("temperature_c")) is None:
            continue
        row = {"datetime": at.isoformat(), "native_temperature": point["temperature_c"]}
        label = condition(point)
        if label:
            row["condition"] = label
        for source, target in {
            "feels_like_c": "native_apparent_temperature",
            "humidity_pct": "humidity",
            "pressure_hpa": "native_pressure",
            "precipitation_mm": "native_precipitation",
            "precipitation_probability": "precipitation_probability",
            "wind_speed_ms": "native_wind_speed",
            "wind_gust_ms": "native_wind_gust_speed",
            "wind_direction_deg": "wind_bearing",
        }.items():
            if number(point.get(source)) is not None:
                row[target] = point[source]
        out.append(row)
    return sorted(out, key=lambda row: row["datetime"])


def daily_forecast(data, zone: tzinfo):
    """Group hours using an already resolved zone; never load zone files here."""
    groups = {}
    for hour in hourly_forecast(data):
        date = timestamp(hour["datetime"]).astimezone(zone).date()
        groups.setdefault(date, []).append(hour)
    out = []
    for date, hours in sorted(groups.items()):
        row = {
            "datetime": datetime.combine(date, datetime.min.time(), zone).astimezone(timezone.utc).isoformat(),
            "native_temperature": max(h["native_temperature"] for h in hours),
            "native_templow": min(h["native_temperature"] for h in hours),
        }
        # Do not silently convert missing precipitation into zero.
        if all("native_precipitation" in h for h in hours):
            row["native_precipitation"] = round(sum(h["native_precipitation"] for h in hours), 2)
        probabilities = [h["precipitation_probability"] for h in hours if "precipitation_probability" in h]
        if probabilities:
            row["precipitation_probability"] = max(probabilities)
        out.append(row)
    return out[:7]


async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities([MeteoTrustWeather(entry.runtime_data)])


class MeteoTrustWeather(MeteoTrustEntity, WeatherEntity):
    _attr_name = None
    _attr_native_temperature_unit = UnitOfTemperature.CELSIUS
    _attr_native_pressure_unit = UnitOfPressure.HPA
    _attr_native_wind_speed_unit = UnitOfSpeed.METERS_PER_SECOND
    _attr_native_visibility_unit = UnitOfLength.KILOMETERS
    _attr_native_precipitation_unit = UnitOfLength.MILLIMETERS
    _attr_supported_features = WeatherEntityFeature.FORECAST_HOURLY | WeatherEntityFeature.FORECAST_DAILY

    def __init__(self, coordinator):
        super().__init__(coordinator, "weather")

    def value(self, key):
        return number(self.coordinator.data["current"].get(key))

    @property
    def condition(self):
        return condition(self.coordinator.data["current"])

    @property
    def native_temperature(self):
        return self.value("temperature_c")

    @property
    def native_apparent_temperature(self):
        return self.value("feels_like_c")

    @property
    def native_pressure(self):
        return self.value("pressure_hpa")

    @property
    def native_wind_speed(self):
        return self.value("wind_speed_ms")

    @property
    def native_wind_gust_speed(self):
        return self.value("wind_gust_ms")

    @property
    def wind_bearing(self):
        return self.value("wind_direction_deg")

    @property
    def humidity(self):
        return self.value("humidity_pct")

    @property
    def native_visibility(self):
        return self.value("visibility_km")

    @property
    def cloud_coverage(self):
        return self.value("cloud_cover_pct")

    @property
    def uv_index(self):
        return self.value("uv_index")

    async def async_forecast_hourly(self):
        return hourly_forecast(self.coordinator.data)

    async def async_forecast_daily(self):
        data = self.coordinator.data
        name = data.get("location", {}).get("timezone") or self.hass.config.time_zone
        try:
            zone = await dt_util.async_get_time_zone(name) if isinstance(name, str) else None
        except (ValueError, OSError):
            # Older supported HA versions do not catch malformed zone names.
            zone = None
        return daily_forecast(data, zone or dt_util.UTC)

    @callback
    def _handle_coordinator_update(self):
        super()._handle_coordinator_update()
        self.coordinator.entry.async_create_task(self.hass, self.async_update_listeners(None))
