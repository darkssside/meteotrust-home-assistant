# Physical tablet verification

## Owner report received 2026-12-19

The project owner reports testing the commands on their own physical tablet and confirms that all work. This is an owner-reported result, not an independently observed hardware test by the release author.

| Command | Owner-reported result |
| --- | --- |
| Open MeteoTrust | Works |
| Open Loxone | Works |
| Screen on | Works |
| Screen off | Works |

The following details have been requested and must be recorded before resubmitting the HACS catalog request:

- Tablet manufacturer and model: not yet supplied.
- Android version: not yet supplied.
- Installed MeteoTrust APK version: not yet supplied (the download link alone is not evidence of the tested version).
- Controller used for the test (Home Assistant, Node-RED, Loxone or other): not yet supplied.
- Tested transport(s), HTTP and/or MQTT: not yet supplied; this report does not certify both transports.
- Observed effect per command: general success confirmed; detailed observations not yet supplied.

## Reproducible check

With the tablet powered, unlocked and on the same trusted network, grant the required overlay/screen-lock permissions. From the controller being tested, open Loxone and visually check that it is foreground, then open MeteoTrust and check that its weather screen is foreground. Turn the screen off and visually confirm the display goes dark; turn it on and confirm it lights up. A configured PIN must still be entered manually. Record the model, Android/APK versions, controller and transport alongside these observations. Repeat separately for another transport before claiming coverage of it.

Automated HTTP/MQTT tests and Home Assistant smoke checks validate software behavior with simulated tablet responses; they do not establish physical Android behavior.
