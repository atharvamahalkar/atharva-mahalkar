# Phase 1 GPS/NMEA notes

## Format

Each `.nmea` line is:

```text
<logger timestamp>,$GPRMC,... 
<logger timestamp>,$GPGGA,... 
```

`$GPRMC` is emitted hourly and is the useful clock reference. `$GPGGA` is emitted every six hours and carries fix quality, satellite count, HDOP and altitude. NMEA coordinates are in `ddmm.mmmm` / `dddmm.mmmm` form and were converted to decimal degrees.

## Sentence mix and fix quality

| Station | RMC | GGA | Bad checksums | Void RMC | HDOP max | Satellites min |
|---|---:|---:|---:|---:|---:|---:|
| S01 | 1,008 | 166 | 4 | 14 | 2.2 | 5 |
| S02 | 1,008 | 166 | 30 | 18 | 2.2 | 5 |
| S03 | 1,008 | 166 | 3 | 13 | 2.2 | 5 |
| S04 | 1,008 | 164 | 4 | 26 | 2.2 | 5 |
| S05 | 1,008 | 164 | 1 | 25 | 2.2 | 5 |
| S06 | 1,008 | 168 | 3 | 18 | 2.2 | 5 |
| S07 | 1,008 | 164 | 2 | 24 | 2.2 | 5 |
| S08 | 972 | 160 | 8 | 22 | 2.2 | 5 |

Every parsed `$GPGGA` sentence reports fix quality **1** (GPS fix). No station has a long loss-of-fix episode visible in GGA. The invalid checksums are a small minority (1–30 lines per file). S02 has the most (30/1,174 ≈ 2.6 %), which is worth checking in Phase 2 but does not prevent clock or coordinate checks.

## Coordinates

| Station | GPS latitude | Metadata latitude | Latitude difference | GPS longitude | Metadata longitude | GPS altitude | Metadata altitude |
|---|---:|---:|---:|---:|---:|---:|---:|
| S01 | 39.89455 | 39.8946 | 0.00005° | −105.56485 | −105.5649 | 2,912.9 m | 2,913 m |
| S02 | 40.03515 | 40.0352 | 0.00005° | −105.23076 | −105.2308 | 1,623.2 m | 1,623 m |
| S03 | 40.17575 | 40.1757 | 0.00005° | −105.14725 | −105.1472 | 1,522.7 m | 1,523 m |
| S04 | 39.75395 | 39.7540 | 0.00005° | −105.14604 | −105.1460 | 1,763.5 m | 1,763 m |
| S05 | 39.75395 | **39.5700** | **0.18395° (~20 km)** | −104.89569 | −104.8957 | 1,644.1 m | 1,644 m |
| S06 | 39.40246 | 39.4025 | 0.00004° | −104.91713 | −104.9171 | 1,891.0 m | 1,891 m |
| S07 | 40.59754 | 40.5975 | 0.00004° | −105.02121 | −105.0212 | 1,525.3 m | 1,525 m |
| S08 | 40.38664 | 40.3866 | 0.00004° | −104.70424 | −104.7042 | 1,437.4 m | 1,437 m |

The GPS positions are stable within each station. All metadata agrees with GPS to within about 5 m and 1 m of altitude **except S05 latitude**, which is 39.5700 in the install sheet but 39.75395 in every GPS fix. Longitude and elevation agree. This is a metadata error, not a moving station.

## Logger clock

For most stations the logger timestamp is 0–2 seconds ahead of GPS. One station is different:

| Station | Median offset | Minimum offset | Maximum offset |
|---|---:|---:|---:|
| S01–S05, S07–S08 | 0–1 s | 0 s | 2 s |
| S06 | 0 s | **−21,600 s** | 2 s |

At S06 the offset steps to **−6 hours** when the logger restarts on 24 March 2025. The first post-reboot `$GPRMC` is logged at `11:00:01` but carries GPS time `17:00:00`. The weather file shows the same overlap: a first sequence through `16:00`, then a second sequence beginning at `10:10`. Adding six hours to the second sequence restores a unique 10-minute grid ending at `23:50` and raises the S06-versus-network GHI correlation from **0.317 to 0.959**.

## Practical implications for Phase 2

- Use `$GPRMC` date/time as the clock truth, not the logger display.
- Join weather and GPS with a tolerance of a few seconds, not exact equality.
- Treat `$GPGGA` as sparse (6-hourly) fix/quality evidence; do not expect it to match every weather row.
- The S05 coordinate error affects metadata and any location-based calculation, but not the S05 weather values themselves.
- S02's higher invalid-checksum count should be inspected before using those sentences as evidence.
