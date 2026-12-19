# Changelog

## 0.2.1 — 2026-12-19

- Resolve forecast time zones asynchronously through Home Assistant; daily grouping receives a resolved zone and falls back to UTC without disk access.
- Cover location/HA time zones, invalid values, daylight-saving transitions and daily forecasts without extra API calls.
- Add direct Android APK and installation links to both READMEs and tablet instructions.
- Record the project owner's physical-tablet confirmation and directly read device details (Rockchip rk3566_r, Android 11, installed APK 1.4.1); owner confirms Loxone HTTP and MQTT on APK 1.4.1. See HARDWARE_TEST.md for test scope.

## 0.2.0 — 2026-12-07

- Android tablet control over HTTP and MQTT: open MeteoTrust/Loxone, screen on/off.
- Separate tablet configuration, observed state, credential handling, offline/stale protection; no retained or replayed control commands.
- HA: separate device with four buttons and three binary sensors. Node-RED: four action nodes and a state/result node with ready-to-import example.
- Existing weather configuration and behavior preserved. No APK update needed for version 1.2.1.
- Setup and limitations documented in TABLET.md. Physical Android validation remains outstanding.

## 0.1.0 — 2026-12-06

Initial MeteoTrust integration release. See README for supported features, configuration and limitations.
