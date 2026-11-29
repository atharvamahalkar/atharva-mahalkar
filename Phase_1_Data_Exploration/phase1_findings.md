# Phase 1 — Dataset exploration and understanding

**Status:** Phase 1 reconnaissance complete for review. No Phase 2 classification, no `flags.csv`, and no source file has been modified.

## 1. Objective and data safety

The aim of Phase 1 was to establish what the pack contains, how it behaves, and which investigation leads are real enough to carry into Phase 2. It was not to label anomalies as faults.

The pack is read-only. The exploration scripts read `data/`, `gps/`, `stations.csv` and `maintenance_log.md`; they write only to:

- `Phase_1_Data_Exploration/outputs/` — derived tables and JSON, ignored by Git;
- `Phase_1_Data_Exploration/visualizations/` — plots, ignored by Git because they show raw station series.

A SHA-256 manifest of all source files was written to `Phase_1_Data_Exploration/outputs/source_manifest.csv`. It is compared before and after the run to prove the source bytes did not change.

## 2. What the pack contains

| Item | Contents |
|---|---|
| `stations.csv` | 8 stations with id, name, latitude, longitude, elevation, install date, nominal interval |
| `data/S01.csv` … `data/S08.csv` | 10-minute weather records, 8 columns each |
| `gps/S01.nmea` … `gps/S08.nmea` | Logger timestamp plus `$GPRMC` and `$GPGGA` sentences |
| `maintenance_log.md` | 12 dated volunteer notes |
| `data/README_pack.md` | Original pack README, preserved locally and ignored |

Expected global window: **2025-03-01 00:00 → 2025-04-11 23:50 UTC**, 6,048 ten-minute slots per station.

## 3. Coverage and cadence

| Station | Rows | Unique timestamps | Missing | Duplicate timestamp rows | First | Last |
|---|---:|---:|---:|---:|---|---|
| S01 | 6,048 | 6,048 | 0 | 0 | 2025-03-01 00:00 | 2025-04-11 23:50 |
| S02 | 6,048 | 6,048 | 0 | 0 | 2025-03-01 00:00 | 2025-04-11 23:50 |
| S03 | 6,048 | 6,048 | 0 | 0 | 2025-03-01 00:00 | 2025-04-11 23:50 |
| S04 | 6,048 | 6,048 | 0 | 0 | 2025-03-01 00:00 | 2025-04-11 23:50 |
| S05 | 6,048 | 6,048 | 0 | 0 | 2025-03-01 00:00 | 2025-04-11 23:50 |
| S06 | 6,048 | 6,012 | 36 | 36 | 2025-03-01 00:00 | 2025-04-11 17:50 |
| S07 | 6,048 | 6,048 | 0 | 0 | 2025-03-01 00:00 | 2025-04-11 23:50 |
| S08 | 5,978 | 5,834 | 214 | 144 | 2025-03-01 00:00 | 2025-04-11 23:50 |

Key findings:

- All eight files parse cleanly, with the expected eight columns and no null weather values.
- Six stations (S01–S05, S07) are complete on a regular 10-minute grid.
- **S06 is not actually missing 36 records.** Its logger clock becomes six hours slow after the 24 March restart. The raw file contains two overlapping sequences. Adding six hours to the post-restart sequence produces a unique 6,048-record grid ending at 23:50.
- **S08 has a real 214-slot gap**: `2025-03-16 14:00 → 2025-03-18 01:30 UTC` (35.5 h).
- **S08 also repeats 5 April exactly**: 144 duplicate timestamps / 288 rows. The repeat is in the CSV, not only on the website.
- NMEA sentences are not on the 10-minute grid: `$GPRMC` is hourly and `$GPGGA` is six-hourly. Joins need a tolerance of a few seconds.

## 4. Weather schema and behaviour

`timestamp_utc` is the end of the interval and is written by the logger clock. `rain_mm` is an interval total from a 0.2 mm tipping bucket: every non-zero value is a multiple of 0.2. `pressure_hpa` is station pressure, not sea-level pressure. `wind_dir_deg` is circular.

Descriptive ranges (full tables in `Phase_1_Data_Exploration/outputs/weather_summary.csv`):

| Channel | Network range | Behaviour worth investigating |
|---|---|---|
| `temp_c` | −40.0 … 85.0 °C | S03 has four impossible sentinel values and an 80-hour flatline at exactly 6.5 °C |
| `rh_pct` | 2 … 105 % | S05 reports 101–105 % for 451 records, then drops abruptly to 7 % |
| `pressure_hpa` | 683.5 … 869.8 hPa | S02 steps up by about 6.5 hPa at the 21 March board swap |
| `wind_kmh` | 0 … 61.3 km/h | S07 speed falls to about a quarter of the network after the 26 March anemometer change |
| `rain_mm` | 0 … 11.2 mm / 10 min | S04 reports 33.4 mm in three intervals on 2 April while the network is dry |
| `ghi_wm2` | 0 … 1,050 W/m² | No isolated single-sample spikes; S06's apparent night values are a clock artefact |

The flatline detector is only a screening tool. Many long constant runs are expected: rain stays at 0.0 mm for days, and GHI is 0.0 all night. The suspicious flatline is S03 temperature, because 6.5 °C persists through a strong day/night cycle while neighbouring stations vary.

## 5. GPS/NMEA evidence

Every station has a GPS fix. All `$GPGGA` records report fix quality 1, HDOP never exceeds 2.2, and at least five satellites are used. Invalid checksums are a small minority (1–30 lines per file); S02 has the most, at about 2.6 %.

GPS coordinates agree with metadata to within about 5 m and 1 m of elevation, with one exception:

- **S05 latitude is wrong in `stations.csv`:** metadata says 39.5700, GPS says 39.75395. That is about 20 km. Longitude and elevation agree, and the GPS position is stable. This is a metadata error, not a moving station.

Clock behaviour:

- For S01–S05, S07 and S08, the logger is 0–2 seconds ahead of GPS.
- For S06, the logger jumps to **−21,600 s (−6 h)** at the 24 March restart. The display apparently showed local time, not UTC.
- After adding six hours to the affected S06 rows, the GHI correlation with the network median improves from **0.317 to 0.959**, and the mean absolute GHI deviation falls from **203.3 to 45.2 W/m²**.

## 6. Maintenance notes

The notebook uses local Mountain time: UTC−7 before 9 March, UTC−6 afterwards. The data confirm this through the timing of the S02 pressure step, S06 clock change, S08 outage and S04 rain spike.

The full index is in `Phase_1_Data_Exploration/maintenance_index.md`. The strongest links are:

- **S05 humidity:** the note about “humidity says 100 all week” matches 451 records above 100 % from 7 March 12:10 to 11 March 00:00 UTC.
- **S08 outage:** the note matches the 16–18 March gap.
- **S02 pressure:** the uncalibrated board swap matches the +6.8 hPa offset and the immediate +6.5 hPa jump.
- **S06 clock:** the battery swap matches the six-hour clock step.
- **S07 wind:** the different-brand anemometer matches the drop to about 0.26× the network speed ratio.
- **S04 rain:** cleaning a blocked funnel at about 10:00 local (16:00 UTC) is followed by 33.4 mm in three tips at 16:10–16:30 UTC, while the network records 0.2–1.4 mm all day.

The notes also contain two clear misses and one clear misattribution:

- S03's 6 March “nothing to report” comes after a −40 °C sentinel on 5 March.
- S03's 9 April “all good” comes after an 85 °C sentinel on 8 April.
- S08's 5 April “probably the website” is wrong: the duplication is in the CSV.

Notes are corroboration, not proof of cause.

## 7. GHI investigation

The reported “spikes” were investigated specifically.

- **No isolated single-sample spikes were found at any station.** The largest 10-minute rise/fall at the normal stations is 156–194 W/m². S06's 763 W/m² apparent change is caused by the clock overlap, not by a sensor impulse.
- S06 reports 770 “night-time” GHI values because its post-restart clock is six hours slow. After the six-hour correction, the series tracks the network closely (correlation 0.959).
- The normal stations show 50–70 values above a simple extraterrestrial clear-sky limit. This is **not** proof of a fault: the limit is deliberately conservative, the stations are at 1,400–2,900 m, and cloud-edge enhancement can produce short real peaks. S01's daytime median is about 1.07× the network median, which is plausible for its high elevation but also worth checking as a possible calibration offset.
- S08's 112-value zero run on 5 April is an artefact of the duplicated day, not a GHI sensor flatline.

**Conclusion for Phase 1:** the reported GHI spikes are not a simple sensor-spike problem. The main GHI issue is the S06 timestamp error. S01's higher irradiance and the clear-sky exceedances remain low-confidence calibration questions for Phase 2, not exclusion decisions yet.

## 8. Candidate issues for Phase 2

These are investigation leads, not final flags. Actions are provisional.

| Station | Channel / scope | Window (UTC) | Evidence | Counter-evidence / uncertainty | Provisional action |
|---|---|---|---|---|---|
| S06 | `metadata` / timestamps | from 2025-03-24 10:10 | Clock −6 h; overlapping rows; +6 h gives unique grid and GHI correlation 0.959 | No data lost; correction is a timestamp shift, not a value change | `correct` (+6 h) |
| S08 | `metadata` / coverage | 2025-03-16 14:00 → 2025-03-18 01:30 | 214 missing slots; note reports outage and SIM top-up | Cause is remote/communications, not sensor | `exclude` (no data) |
| S08 | `all` / duplicate day | 2025-04-05 00:00 → 23:50 | 144 timestamps repeated exactly; note wrongly blames website | Which copy is original is obvious from order, but both are identical | `exclude` duplicate copy |
| S05 | `metadata` | whole record | Latitude 39.5700 vs GPS 39.75395 (~20 km); lon/elevation agree | Weather values unaffected; only location metadata wrong | `correct` (use GPS median) |
| S03 | `temp_c` flatline | 2025-03-18 06:00 → 2025-03-21 14:00 | 481 consecutive 6.5 °C values; neighbours vary through day/night | A real 6.5 °C plateau for 80 h is implausible | `exclude` |
| S03 | `temp_c` sentinels | 2025-03-05 14:20; 2025-03-12 03:40; 2025-04-02 22:10; 2025-04-08 09:50 | Single −40.0 / 85.0 °C values surrounded by normal values | Clearly impossible; isolated | `exclude` |
| S05 | `rh_pct` | 2025-03-07 12:10 → 2025-03-11 00:00 | 451 values 101–105 %; abrupt drop to 7 % at 00:10 | Could be condensation/saturation, but >100 % is not physical | `exclude` |
| S02 | `pressure_hpa` | from 2025-03-21 17:20 | +6.8 hPa network-relative offset; immediate +6.5 hPa jump; uncalibrated board swap | Offset is stable after the swap, so a correction may be defensible | `correct` (subtract offset) or `exclude` |
| S07 | `wind_kmh` | from 2025-03-26 15:00 | Speed ratio to network falls from ~1.00 to ~0.26; direction unchanged; different anemometer | A scale correction is plausible but not yet proven across wind ranges | `correct` (scale) or `exclude` |
| S04 | `rain_mm` | 2025-04-02 16:10 → 16:30 | 33.4 mm in three tips vs 0.2–1.4 mm network daily total; cleaning at 16:00 UTC | Strong timing evidence; a real local downpour cannot be fully excluded | `exclude` or `correct` to zero |
| S01 | `ghi_wm2` | whole record | Daytime median 1.07× network; 70 clear-sky exceedances; high elevation | Plausible altitude/cloud-enhancement signal; no isolated spikes | `keep` unless Phase 2 finds calibration evidence |

## 9. What is known, unknown, and open

**Known with high confidence**

- The pack has eight stations, 10-minute cadence, complete weather schema, and no null weather values.
- S06's clock is six hours slow after the March restart.
- S08 has a real outage and a duplicated day.
- S05 metadata latitude is wrong.
- S03 temperature has impossible sentinels and a long stuck period.
- S05 humidity exceeds 100 % for a sustained period.
- S02 pressure, S07 wind and S04 rain have step changes that align with maintenance work.

**Still uncertain**

- Whether S01's GHI is genuinely higher because of elevation or has a calibration offset.
- Whether the S02 pressure offset is constant enough for a defensible correction, or whether the channel should simply be excluded.
- Whether the S07 anemometer can be corrected with a single scale factor across all wind speeds.
- Whether the S04 rain tips are entirely false or include a small real component.
- Whether the S06 clock correction should apply from the first duplicated timestamp (10:10) or from the first post-reboot GPS record (11:00); both are close, but the exact boundary matters for flags.
- How much S02 NMEA checksum loss affects the GPS evidence.

## 10. Reproduction

```bash
python Phase_1_Data_Exploration/run_all.py --pack .
```

Outputs are written to `Phase_1_Data_Exploration/outputs/` and `Phase_1_Data_Exploration/visualizations/`. Both directories are ignored because they may contain private source data. The committed exploration documents contain only derived summaries.

## 11. Phase 1 exit check

- [x] Every input type inspected and described.
- [x] Coverage, cadence, duplicates and missing records quantified.
- [x] NMEA sentence types, coordinates, fix quality and clock offsets established.
- [x] Maintenance notes indexed and linked to data signatures.
- [x] Descriptive statistics and plots produced.
- [x] GHI “spikes” investigated without labelling them as faults.
- [x] Candidate issues and open questions recorded for Phase 2.
- [x] Source files unchanged.
