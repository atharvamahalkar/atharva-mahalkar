# Phase 3 — Reusable quality checker

This folder contains the one-command checker required by the assignment. It
reads a data pack without modifying it and writes `flags.csv` to the current
working directory.

## Run

From the repository root:

```bash
python Phase_3_Quality_Checker/main.py /path/to/data-pack
```

The data-pack path may also be supplied with `--pack`. The default output is
`flags.csv` in the current working directory; `--output` is available for
tests or controlled runs.

```bash
python Phase_3_Quality_Checker/main.py .              # supplied pack, local
python -m pytest Phase_3_Quality_Checker/tests -q    # checker tests
```

## Output

`flags.csv` has exactly these columns:

```text
station_id,channel,start_utc,end_utc,issue,action,note
```

Timestamps are UTC in `YYYY-MM-DD HH:MM` form. Actions are only `exclude`,
`correct`, or `keep`. `correct` notes state the correction method; the checker
never edits the source pack.

## Checks and thresholds

| Check | Evidence used | Why the threshold is reasonable |
|---|---|---|
| Logger clock offset | Checksum-valid `$GPRMC` GPS time vs logger time; first backward jump in the raw weather file | A multiple-of-an-hour offset repeated on several GPS fixes is a clock setting, not weather; the first backward jump identifies the reboot boundary without a station-specific date. |
| Missing observations | Expected cadence from `logger_interval_min`; gaps of at least 12 slots (2 h at 10-minute cadence) | Shorter gaps are common telemetry interruptions; a multi-hour gap materially affects summary coverage. |
| Missing sensor values | A channel has at least three consecutive missing (NaN) values | A short isolated gap is not enough to justify a flag; a sustained missing-value run is unusable and should be visible. |
| Duplicate timestamps | Repeated timestamps in a station file; exact duplicate rows separated from ambiguous duplicates | Exact repeats carry no new information and can be de-duplicated transparently; ambiguous repeats are excluded instead. |
| Metadata vs GPS | Median of checksum-valid RMC/GGA coordinates; difference greater than 0.01° (about 1.1 km) | GPS fixes at one site should cluster; a larger offset is a metadata problem, not station movement. Weather values remain untouched. |
| Temperature sentinel | Exactly `-40.0` or `85.0` °C, isolated from neighbours and from the network | These are common fixed logger sentinel outputs, not ordinary weather; surrounding normal values distinguish them from a real extreme. |
| Stuck temperature | At least 36 consecutive equal values (6 h at 10-minute cadence) while the network range exceeds 5 °C | A real 6-hour plateau at one decimal place is implausible against a varying network; the network test protects quiet stable periods. |
| Relative humidity | Values above 100 %; clusters separated by at most 90 minutes are treated as one saturation episode | 100 % is the physical ceiling; short `100 %` gaps inside a saturated episode should not fragment the flag. |
| Pressure offset | Own 10-minute step above 4 hPa plus a sustained network-relative median shift of at least 3 hPa | Weather pressure does not jump by several hPa in 10 minutes; the network-relative shift estimates the sensor offset. |
| Wind speed bias | Sustained network-relative speed ratio below 0.5 after a period above 0.7, with at least 48 h of low data | A persistent drop relative to neighbouring stations indicates a sensor/installation change; wind direction is checked separately so a real direction shift is not hidden. Speed is excluded, never rescaled, because a replacement anemometer needs calibration. |
| False rainfall | Daily total at least 20 mm and at least 10× the network median, with individual tips at least 2 mm | A single station reporting tens of millimetres while the network is nearly dry is a strong gauge-fault signal; the per-tip check avoids flagging trace rain. |
| High irradiance retained | Daytime GHI median at least 1.05× the network median and no isolated >250 W/m² spikes | Altitude and cloud-edge enhancement can produce genuinely high irradiance; this check records the unusual signal as `keep` rather than treating it as a fault. |

Checksum-invalid NMEA sentences are ignored only for GPS-derived evidence.
Weather observations are never removed because of an NMEA checksum failure.

Maintenance notes are loaded when present and, for nearby events, referenced in
the flag note as supporting context. A note is evidence, not automatic proof of
causation; raw note text is not copied into the public output.

## Tests and synthetic fixture

`tests/fixtures/synthetic_pack/` is deliberately synthetic and is labelled as
such in its maintenance log. It contains a clean station, a station with a
pressure step, a temperature sentinel, humidity above 100 %, a metadata error,
a short gap, missing sensor values, and exact duplicate rows. It is not real
station evidence.

The tests cover:

- schema, timestamp format, and valid actions;
- expected detections on the synthetic pack;
- writing to the current working directory;
- actionable input errors;
- interval grouping and gap bridging;
- NMEA checksum and coordinate conversion;
- clock correction at the reboot boundary.

## Limitations

- Thresholds are documented heuristics, not a substitute for a human review.
- The checker does not prove a maintenance note caused an anomaly.
- A `keep` flag means the unusual signal was investigated and retained; it is
  not a calibration certificate.
- The checker assumes the documented pack layout (`stations.csv`, `data/`,
  optional `gps/`, optional `maintenance_log.md`) and the eight weather columns.
- It does not silently correct the source; correction notes describe what a
  downstream analyst may do.
