# MeteoTrust for Home Assistant 0.2.1

Release candidate addressing the HACS review of [catalog request #15807](https://github.com/hacs/default/pull/15807).

- Daily forecasts resolve time zones with `await dt_util.async_get_time_zone()` before grouping hours. UTC fallback uses `dt_util.UTC`, without loading zone files in the event loop.
- Added regression tests for API and Home Assistant time zones, missing/invalid zones, daylight-saving transitions and unchanged weather request counts.
- Russian and English READMEs link to the official APK and installation page.
- Physical tablet commands are confirmed working by the project owner; the hardware report still needs the device/version/transport details requested by the reviewer.

Existing configuration and entity IDs are preserved. Install through the HACS custom repository or copy `custom_components/meteotrust` and restart Home Assistant.

## Release gates

- Run Tests, current-runtime, Hassfest and HACS validation on the final release commit.
- Complete HARDWARE_TEST.md with the owner's device and test details.
- Date the changelog and create the v0.2.1 GitHub Release after validation.
- Update the existing HACS request's release/validation links and mark it ready for review after both review findings are addressed. Do not create a duplicate catalog request.
