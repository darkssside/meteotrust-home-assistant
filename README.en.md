#Android app: [download MeteoTrust 1.4.1 APK](https://meteotrust.ru/downloads/android/MeteoTrust-Tablet-1.4.1.apk) · [installation and latest version](https://meteotrust.ru/downloads/android/). Tablet control requires APK 1.2.1+ and Android 8.0+. Install updates over the existing app to preserve settings.

 MeteoTrust for Home Assistant

Version 0.2.0 adds Android tablet control via HTTP or MQTT: open MeteoTrust/Loxone and turn the screen on/off. HA exposes a separate device; Node-RED provides dedicated nodes. **[Tablet setup and command semantics](TABLET.md#english-quick-setup)**. Weather API credentials are only required for weather features.

[Русский](README.md) · [API documentation](https://meteotrust.ru/docs.html)

Current weather, hourly forecasts up to 168 hours, daily forecasts and 11 sensors from the MeteoTrust API. Requires Home Assistant 2026.10.4+, a MeteoTrust API key and an active API subscription.

Add `https://github.com/darkssside/meteotrust-home-assistant` as an **Integration** custom repository in Marketplace/HACS, install it, restart if requested, then open Settings → Devices & services → Add integration → MeteoTrust. Enter your API key and coordinates. Alternatively copy `custom_components/meteotrust` into `/config/custom_components` and restart. GitHub availability does not imply acceptance into the default catalog.

All entities share one `/v1/weather` request per refresh. The default 10-minute interval costs about 4,464 successful requests per location in 31 days, plus setup/manual refreshes. Weather screens and other integrations share your allowance. Change the interval in integration options. Reauthentication updates a revoked key without changing entity IDs.

Use the standard weather card or `weather.get_forecasts` with `hourly` / `daily`. Daily values are grouped from available hourly data using the location timezone (Home Assistant timezone/UTC fallback); the first and last day may be partial. This does not make additional API calls. Missing values are unknown, not zero. Failed updates and observations older than two hours are unavailable. API 429 responses enforce Retry-After (10 minutes if absent).

The integration creates sensors for temperature, feels-like temperature, humidity, pressure, wind speed, gusts, precipitation probability, precipitation, cloud cover, UV index and observation time. No equipment is controlled. Keys are entered through Home Assistant configuration and never shipped in the source.

Tests: Linux, Python 3.14.2+, `pip install -r requirements-test.txt`, `pytest -q`, `ruff check .`. See [publishing instructions](PUBLISHING.md) and [MIT license](LICENSE).
