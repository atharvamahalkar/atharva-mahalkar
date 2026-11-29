# Phase 1 data inventory

## Files found

| Path | Contents |
|---|---|
| `stations.csv` | 8 station records: id, name, lat, lon, elevation, install date, interval |
| `data/S01.csv` … `data/S08.csv` | 10-minute weather records, 8 columns |
| `gps/S01.nmea` … `gps/S08.nmea` | Logger timestamp plus `$GPRMC` / `$GPGGA` sentences |
| `maintenance_log.md` | 12 dated volunteer entries |
| `data/README_pack.md` | Original pack README, preserved locally and ignored by Git |

## Coverage

Global expected window: **2025-03-01 00:00 → 2025-04-11 23:50 UTC**, 6,048 slots per station.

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

## NMEA inventory

| Station | Lines | RMC | GGA | Bad checksums | First logger | Last logger |
|---|---:|---:|---:|---:|---|---|
| S01 | 1,174 | 1,008 | 166 | 4 | 2025-03-01 00:00:01 | 2025-04-11 23:00:00 |
| S02 | 1,174 | 1,008 | 166 | 30 | 2025-03-01 00:00:00 | 2025-04-11 23:00:02 |
| S03 | 1,174 | 1,008 | 166 | 3 | 2025-03-01 00:00:00 | 2025-04-11 23:00:01 |
| S04 | 1,172 | 1,008 | 164 | 4 | 2025-03-01 00:00:02 | 2025-04-11 23:00:00 |
| S05 | 1,172 | 1,008 | 164 | 1 | 2025-03-01 00:00:01 | 2025-04-11 23:00:02 |
| S06 | 1,176 | 1,008 | 168 | 3 | 2025-03-01 00:00:00 | 2025-04-11 17:00:01 |
| S07 | 1,172 | 1,008 | 164 | 2 | 2025-03-01 00:00:01 | 2025-04-11 23:00:02 |
| S08 | 1,132 | 972 | 160 | 8 | 2025-03-01 00:00:01 | 2025-04-11 23:00:02 |

## What is complete, missing, or inconsistent

- Complete: all eight CSVs and NMEA files are present; no malformed CSV rows or null weather values.
- Missing: S08 has 214 absent slots (16–18 March). S06 appears to miss 36 slots at the end, but those are actually mislabelled by a 6-hour clock shift.
- Duplicated: S06 has 36 overlapping timestamps around its reboot; S08 repeats the whole of 5 April exactly (144 timestamps / 288 rows).
- Inconsistent: S05 metadata latitude; S02 pressure offset; S07 wind-speed calibration; S06 timestamps; occasional NMEA checksum failures.
