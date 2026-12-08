# TC-610 — Temperature logger, dry bench fixture

**Status:** Synthetic benchmark fixture; not a production specification.

## Acceptance checks

For the TC-610 on a dry workbench, check the display against the reference sensor.
The maximum permitted indication error is **0.4 °C**. Leave the logger in the
fixture for **12 minutes** before taking the reading.

## Export and recovery

Record a sample every **15 seconds** during the bench check. If the reference
sensor loses power, discard the partial run and restart from zero. Export a
**CSV file** after the check.
