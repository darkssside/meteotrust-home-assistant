# MeteoTrust for Home Assistant 0.2.1

Addresses the review of [HACS catalog request #15807](https://github.com/hacs/default/pull/15807).

- Daily forecasts resolve time zones with `await dt_util.async_get_time_zone()` before grouping hours. UTC fallback uses `dt_util.UTC`, with no zone-file loading in the event loop. Malformed zone names are handled on older supported Home Assistant versions too.
- Regression tests cover API and Home Assistant time zones, missing/invalid values, daylight-saving transitions and unchanged weather request counts.
- Russian and English READMEs and tablet instructions link to the official APK and installation page.
- The owner verified physical tablet commands with Loxone over HTTP and also tested MQTT on APK 1.4.1. ADB inspection confirms Rockchip rk3566_r, Android 11 and APK 1.4.1. See [HARDWARE_TEST.md](HARDWARE_TEST.md) for the distinction between owner hardware tests and automated Home Assistant checks.

Existing configuration and entity IDs are preserved. Update through the HACS custom repository or copy `custom_components/meteotrust` and restart Home Assistant. The integration's inclusion in the default HACS catalog is still subject to review.

The Android app is separate from this integration: [download APK 1.4.1](https://meteotrust.ru/downloads/android/MeteoTrust-Tablet-1.4.1.apk), [installation instructions](https://meteotrust.ru/downloads/android/).