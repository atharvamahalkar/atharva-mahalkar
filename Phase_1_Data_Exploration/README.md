# Phase 1 exploration

Read-only scripts that inventory and profile the weather pack. They do not classify faults and do not write `flags.csv`.

## Run

From the repository root:

```bash
python Phase_1_Data_Exploration/run_all.py --pack .
```

Or run one script at a time:

```bash
python Phase_1_Data_Exploration/01_inventory.py --pack .
python Phase_1_Data_Exploration/02_weather_profile.py --pack .
python Phase_1_Data_Exploration/03_gps_profile.py --pack .
python Phase_1_Data_Exploration/04_ghi_investigation.py --pack .
python Phase_1_Data_Exploration/05_maintenance_index.py --pack .
```

`--pack` may point at another copy of the pack with the same layout.

## Outputs

| Path | Contents |
|---|---|
| `outputs/inventory.json` | Full file, schema, coverage and NMEA inventory |
| `outputs/coverage.csv` | Station coverage and missing/duplicate counts |
| `outputs/weather_summary.csv` | Per-station/channel descriptive statistics |
| `outputs/flatlines.csv` | Constant runs of at least one hour |
| `outputs/steps.csv` | Large robust step changes |
| `outputs/gps_summary.csv` | GPS fix, coordinate and clock summary |
| `outputs/gps_clock_offsets.csv` | Daily logger-minus-GPS clock offset |
| `outputs/ghi_summary.csv` | GHI range, night values, delta and network ratio |
| `outputs/ghi_clock_diagnostics.csv` | S06 clock-shift diagnostic comparison |
| `outputs/maintenance_index.csv` | Parsed maintenance notes with local UTC offset |
| `visualizations/*.png` | Station overviews, coverage heatmap, GPS clock plot, GHI plots |
| `outputs/source_manifest.csv` | SHA-256 of every source file used |

`outputs/` and `visualizations/` are ignored by Git. They can contain private station data.

## Reading the results

- A flatline is not automatically a fault. Rain at 0.0 mm and night-time GHI at 0 W/m² are expected.
- A statistical step is not automatically a fault. Wind gusts and cloud edges create real steps.
- The GHI script treats the six-hour S06 shift as a *diagnostic*, not a correction applied to the source data.
- Maintenance notes are indexed as evidence, not as proof of cause.

The written Phase 1 interpretation is in `phase1_findings.md`.
