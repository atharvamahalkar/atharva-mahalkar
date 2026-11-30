1. Full name: Atharva Abhijeet Mahalkar
2. Email: atharvamahalkar775@gmail.com
3. Video: https://drive.google.com/file/d/1og2Rk0d9dsvk6viZhAHGlhpEhykspzhv/view?usp=sharing
4. Run: python Phase_3_Quality_Checker/main.py <path-to-data-pack>
5. ChatGPT Conversation - https://chatgpt.com/share/6b0d82b9-f4d4-83e8-8a8a-dd13d0942268
6. Codex Conversation - https://chatgpt.com/s/cx_6b0dc1389c2c8191a64bc884f042b592

# Aeron Systems weather-network assessment

This repository contains an evidence-driven quality assessment for eight
community weather stations. It supports two operational decisions: what to
include in the Spring 2025 climate summary, and where to send one technician.
The assessment is channel- and time-window-specific; it does not classify an
entire station as good or bad.

## Submission Format :

1. A Checker
   1.  ```bash
        python -m pip install -r requirements.txt
        python Phase_3_Quality_Checker/main.py <path-to-data-pack>
        ```
2. A ONE-PAGE NETWORK HEALTH REPORT - atharva-mahalkar/Aeron Systems Assignment Report.pdf
3. DECISIONS.md - atharva-mahalkar/DECISIONS.md
4. Screen Recording - https://drive.google.com/file/d/1og2Rk0d9dsvk6viZhAHGlhpEhykspzhv/view?usp=sharing

## What is included

- `Phase_1_Data_Exploration/` - read-only pack inventory, schema, cadence,
  GPS/NMEA, maintenance-note, and GHI exploration.
- `Phase_2_Anomaly_Investigation/` - evidence and uncertainty behind the
  candidate issues.
- `Phase_3_Quality_Checker/` - reusable command-line checker and tests.
- `Phase_4_Network_Assessment/` - coverage table, technician rationale, and
  visit plan.
- `flags.csv` - validated flags for the supplied private pack.

## Install and run

Python 3.10+ is recommended.

```bash
python -m pip install -r requirements.txt
python Phase_3_Quality_Checker/main.py <path-to-data-pack>
```

Run the second command from the directory where `flags.csv` should be written.
For example, when the private pack is the current directory:

```bash
python Phase_3_Quality_Checker/main.py .
```

The checker reads the pack; it does not alter source files. Use `--output <path>` to write a separately named result during validation.

## Input format and output

The pack must contain `stations.csv`, `data/<station_id>.csv`, and may include
`gps/<station_id>.nmea` and `maintenance_log.md`. Weather CSVs use
`timestamp_utc`, `temp_c`, `rh_pct`, `pressure_hpa`, `wind_kmh`,
`wind_dir_deg`, `rain_mm`, and `ghi_wm2`.

`flags.csv` has exactly these columns:

```text
station_id,channel,start_utc,end_utc,issue,action,note
```

- `exclude`: do not use the affected observations.
- `correct`: apply the stated downstream correction; raw source data remain
  unchanged.
- `keep`: unusual evidence was reviewed and the observations are retained.

## Checks

The checker uses interpretable, channel-aware checks for logger clock offsets
from valid GPS evidence, coverage gaps, exact duplicate rows, GPS/metadata
disagreement, temperature sentinels and flatlines, humidity above physical
saturation, pressure steps after maintenance, wind-speed changes with circular
wind-direction comparison, suspicious rain tips, and reviewed high GHI.
Maintenance notes corroborate evidence but do not prove causation by themselves.

## Tests

```bash
python -m pytest Phase_3_Quality_Checker/tests -q -p no:cacheprovider
```

The tests include a separate synthetic same-format pack. It is not evidence
from the supplied private pack.
