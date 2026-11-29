# Schema and units summary

## Weather files (`data/Sxx.csv`)

One row per 10-minute interval. `timestamp_utc` is the **end** of the interval and is written by the logger clock. The README states that the clock is *meant* to be UTC; Phase 1 found one station where that assumption fails after a reboot.

| Column | Unit | Meaning | Phase 1 notes |
|---|---|---|---|
| `timestamp_utc` | `YYYY-MM-DD HH:MM` | Logger timestamp, nominally UTC | 10-minute grid; S06 is 6 h slow after 24 Mar |
| `temp_c` | °C | Air temperature in a passive radiation shield | Isolated sentinel values and one long flatline at S03 |
| `rh_pct` | % | Relative humidity | Values slightly above 100 % at S05 |
| `pressure_hpa` | hPa | Station pressure, not sea-level reduced | +6.8 hPa offset at S02 after board swap |
| `wind_kmh` | km/h | 10-minute mean wind speed | S07 speed collapses after anemometer replacement |
| `wind_dir_deg` | degrees | Direction the wind blows **from** | Circular data; 0° and 360° are equivalent |
| `rain_mm` | mm | Rain in the interval, 0.2 mm tipping bucket | All non-zero values are multiples of 0.2 mm |
| `ghi_wm2` | W/m² | Global horizontal irradiance | No isolated sensor spikes found; see GHI section |

## Station metadata (`stations.csv`)

| Column | Meaning |
|---|---|
| `station_id` | `S01` … `S08` |
| `name` | Station name |
| `lat`, `lon` | Decimal degrees from the install sheet |
| `elevation_m` | Metres above sea level |
| `installed` | Installation date |
| `logger_interval_min` | Nominal logging interval (10 minutes) |

All station metadata agrees with the GPS medians except **S05 latitude**, which is 39.5700 in `stations.csv` but 39.7540 in every GPS fix (about 20 km discrepancy).

## Maintenance notes (`maintenance_log.md`)

Format: one line per event, `YYYY-MM-DD  Sxx  free text`. Notes are written in **local Mountain time**:

- before 9 March 2025: MST, UTC−7;
- from 9 March 2025: MDT, UTC−6.

This is not an assumption: the S02 pressure step, S04 rain spike, S06 clock change, and S08 outage all align only after local-to-UTC conversion.

## GPS/NMEA files (`gps/Sxx.nmea`)

Each line is `logger_timestamp,$GPRMC,...` or `logger_timestamp,$GPGGA,...`.

- `$GPRMC` carries date, time, status, latitude, longitude, speed and course. It is the primary clock reference.
- `$GPGGA` carries fix quality, satellite count, HDOP, altitude and the same position.
- NMEA coordinates are `ddmm.mmmm` / `dddmm.mmmm`; they were converted to decimal degrees for comparison.
- Checksums are validated; invalid sentences are counted but not silently discarded.
