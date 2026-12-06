# Validation — 0.2.0

Verified 2026-12-07:

- Home Assistant 2026.10.4 / Python 3.14 / Linux: 66 tests passed, including 4 tablet buttons on one separate device, 3 state entities, HTTP/MQTT setup and lifecycle, key replacement, duplicate guard, retained/offline/stale state handling, and all previous weather tests.
- Ruff passed. HA 2026.12.0 runtime smoke covers weather plus tablet configuration, all four commands and unload.
- HTTP protocol tests verify exact methods/paths/header, empty request bodies, bounded responses, redirect refusal and sanitized errors.
- MQTT integration callbacks are tested with mocked HA MQTT transport. A real isolated MQTT broker test also runs in the companion Node-RED project.
- No production Home Assistant instance or physical Android tablet was controlled. Android OEM wake/background behavior remains a device acceptance check.

Previous release evidence follows.

# Validation — 0.1.0

Verified 2026-12-06:

- Home Assistant 2026.10.4, Python 3.14, Linux: **38 pytest tests passed**. Includes real HA config flows, 12 entities, shared polling, options, reauthentication, unavailable states and `weather.get_forecasts`.
- Home Assistant 2026.12.0, Python 3.14, Linux: **runtime smoke test passed**. Starts a temporary HA configuration, creates the integration through its config flow, verifies 11 sensors and one weather entity, hourly/daily forecasts, two setup requests shared by all entities, and unload.
- Ruff checks passed.
- The live MeteoTrust API returned current weather and a 168-hour forecast using a temporary technical-account key. The key was revoked after verification; no key or account configuration is included here.

`requirements-test.txt` pins the test fixture package to HA 2026.10.4. That fixture package is not compatible with HA 2026.12 internals; do not upgrade HA underneath it and interpret fixture import errors as integration failures. The separate `tests/smoke_current.py` runs with HA 2026.12 directly and no pytest fixtures.

For the current-runtime check, use a separate Linux environment:

```sh
pip install homeassistant==2026.12.0
python tests/smoke_current.py
```

The runtime check uses synthetic weather and a temporary configuration. No production Home Assistant instance or physical equipment is used. Catalog validation and publication status are visible in GitHub Actions and PUBLISHING.md; passing local tests does not imply catalog acceptance.
