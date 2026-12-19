# Physical tablet verification

## Owner verification — 2026-12-19

The project owner confirmed all four commands work on their physical tablet with MeteoTrust APK **1.4.1**. The HTTP commands were tested from **Loxone**. The owner also confirmed testing **MQTT** on this tablet; the MQTT controller was not specified. These are owner-reported hardware results, not a claim of a physical test from Home Assistant.

| Command | HTTP from Loxone — owner-reported effect |
| --- | --- |
| Open MeteoTrust | MeteoTrust opens on the tablet |
| Open Loxone | Loxone opens on the tablet |
| Screen on | Tablet display turns on |
| Screen off | Tablet display turns off |

MQTT command operation was also confirmed by the owner. No model-wide compatibility claim is made; behavior on other Android firmware can differ.

## Device metadata read directly over ADB on 2026-12-19

- Manufacturer reported by Android: `rockchip`.
- Model reported by Android: `rk3566_r` (firmware identifier; retail brand/model not established).
- Android: **11**, API level **30**.
- Application: `ru.meteotrust.tablet`, **1.4.1**, version code **7**.
- Android installation and last update timestamp: `2026-12-08 22:23:58`.
- MeteoTrust `ControlService` was running at inspection time.

The metadata inspection was read-only and separate from the owner's command tests. No settings or credentials were changed.

## Software validation and scope

Home Assistant HTTP and MQTT integration behavior is covered by automated tests with simulated tablet responses. The Home Assistant runtime smoke test exercises device setup, the four button actions, state entities and unload. The physical test reported above covers the Android command effects using Loxone HTTP and MQTT; it is not presented as an end-to-end physical Home Assistant test.

## Reproducing the hardware check

Use a powered, unlocked tablet on the same trusted network and grant overlay/screen-lock permissions. Open Loxone and visually check it appears, then open MeteoTrust and check the weather screen appears. Turn the screen off and confirm the display goes dark; turn it on and confirm it lights up. A configured PIN still requires manual entry. Record the device, Android/APK versions, controller and transport with the observations. Repeat separately for each transport being claimed.