# Physical tablet verification

## Owner report received 2026-12-19

The project owner reports testing the commands on their own physical tablet and confirms that all work. This is an owner-reported result, not an independently observed hardware test by the release author.

| Command | Owner-reported result |
| --- | --- |
| Open MeteoTrust | Works |
| Open Loxone | Works |
| Screen on | Works |
| Screen off | Works |

## Device metadata read directly over ADB on 2026-12-19

- Manufacturer reported by Android (`ro.product.manufacturer`): `rockchip`.
- Model reported by Android (`ro.product.model`): `rk3566_r`. This is the firmware model identifier; the retail brand/model is not established.
- Android version: `11`, API level `30`.
- Installed MeteoTrust package: `ru.meteotrust.tablet`, version `1.4.1`, version code `7`.
- Android reports installation and last update at `2026-12-08 22:23:58`.
- The MeteoTrust `ControlService` was running at inspection time.

These are read-only observations of the owner's tablet, separate from the owner's command-test report. No command was issued to launch apps or change the screen during this inspection. Installed version is verified; the owner has not separately confirmed which version was present at the original command test.

The remaining test-scope details must be recorded before resubmitting the HACS catalog request:

- Controller used for the test (Home Assistant, Node-RED, Loxone or other): not yet supplied.
- Tested transport(s), HTTP and/or MQTT: not yet supplied; this report does not certify both transports.
- Observed effect per command: general success confirmed; detailed observations not yet supplied.

The production APK is not debuggable, so ADB `run-as` cannot read its private settings. No private settings, credentials or access restrictions were changed to obtain this report.

## Reproducible check

With the tablet powered, unlocked and on the same trusted network, grant the required overlay/screen-lock permissions. From the controller being tested, open Loxone and visually check that it is foreground, then open MeteoTrust and check that its weather screen is foreground. Turn the screen off and visually confirm the display goes dark; turn it on and confirm it lights up. A configured PIN must still be entered manually. Record the model, Android/APK versions, controller and transport alongside these observations. Repeat separately for another transport before claiming coverage of it.

Automated HTTP/MQTT tests and Home Assistant smoke checks validate software behavior with simulated tablet responses; they do not establish physical Android behavior.
