# Phase 2 investigation

Read-only evidence layer between Phase 1 exploration and the Phase 3 checker.

## Run

From the repository root:

```bash
python Phase_2_Anomaly_Investigation/phase2_investigation.py --pack .
```

## Outputs

| Path | Contents |
|---|---|
| `outputs/candidates.csv` | 14 evidence-backed candidate issues with confidence, evidence, counter-evidence and proposed action |
| `outputs/s06_clock_evidence.csv` | Clock anchor, shift, unique counts and GHI correlation |
| `outputs/coverage_summary.csv` | Coverage and exact-duplicate summary |
| `outputs/duplicate_summary.csv` | Exact duplicated-day details |
| `outputs/metadata_check.csv` | GPS versus metadata coordinates |
| `outputs/temperature_evidence.csv` | Temperature flatline and sentinel records |
| `outputs/humidity_evidence.csv` | Relative humidity above 100 % |
| `outputs/pressure_evidence.csv` | Pressure step and offset residual |
| `outputs/wind_evidence.csv` | Wind-speed regime change |
| `outputs/rain_evidence.csv` | Rain-event evidence |
| `outputs/ghi_evidence.csv` | Daytime GHI ratios and isolated-spike counts |
| `outputs/nmea_checksum_summary.csv` | Checksum failures by station |
| `visualizations/*.png` | S06 clock, S02 pressure, S07 wind, S05 humidity evidence |

`outputs/` and `visualizations/` are ignored by Git because they may contain private station data.

## Important boundaries

- Only checksum-valid NMEA sentences are used. Weather observations are never dropped because of an NMEA checksum failure.
- S06 correction starts at the first backward timestamp jump, `2025-03-24 10:10`, with the first post-reboot GPS sentence at `11:00` used as the clock anchor.
- S01 GHI is retained; the candidate table records a `keep` flag.
- S07 wind speed is excluded after the anemometer replacement, not rescaled.
- S08's duplicate day is de-duplicated; the extra copy is excluded.

`candidates.csv` is **not** the final submission. Phase 3 turns these candidates into the required `flags.csv` schema.
