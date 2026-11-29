# Phase 2 — Data-quality investigation and anomaly analysis

**Status:** investigation complete for review. This is not the final `flags.csv`; it is the evidence base for Phase 3.

The source pack remains read-only. Only checksum-valid NMEA sentences are used for GPS evidence, and no weather observation is removed because of an NMEA checksum failure.

## 1. Decisions applied

| Question | Decision |
|---|---|
| S06 correction boundary | Correct from **2025-03-24 10:10**, the first backward jump in the weather file. The first post-reboot GPS sentence at **11:00** is the clock anchor. |
| S02 pressure | Correct by a constant offset. The estimated offset is **6.8 hPa**. |
| S07 wind | Do **not** rescale. Exclude `wind_kmh` after the anemometer change. |
| S04 rain | The three tips are false. Exclude the three records. |
| S01 GHI | Retain all measurements and record a `keep` flag. |
| NMEA checksums | Drop only invalid NMEA sentences from GPS-derived analysis; keep all weather observations. |

## 2. Candidate issues

`Phase_2_Anomaly_Investigation/outputs/candidates.csv` contains 14 rows: **4 `correct`, 9 `exclude`, 1 `keep`**.

| Station | Channel | Window (UTC) | Issue | Action | Confidence |
|---|---|---|---|---|---|
| S01 | `ghi_wm2` | 2025-03-01 00:00 → 2025-04-11 23:50 | High irradiance retained as plausible high-elevation signal | `keep` | Medium |
| S02 | `pressure_hpa` | 2025-03-21 17:20 → 2025-04-11 23:50 | Pressure offset after sensor board swap | `correct` | Medium-high |
| S03 | `temp_c` | 2025-03-05 14:20 | Impossible −40.0 °C sentinel | `exclude` | High |
| S03 | `temp_c` | 2025-03-12 03:40 | Impossible 85.0 °C sentinel | `exclude` | High |
| S03 | `temp_c` | 2025-03-18 06:00 → 2025-03-21 14:00 | Stuck temperature sensor, 481 records | `exclude` | High |
| S03 | `temp_c` | 2025-04-02 22:10 | Impossible −40.0 °C sentinel | `exclude` | High |
| S03 | `temp_c` | 2025-04-08 09:50 | Impossible 85.0 °C sentinel | `exclude` | High |
| S04 | `rain_mm` | 2025-04-02 16:10 → 16:30 | False rainfall from blocked gauge | `exclude` | High |
| S05 | `metadata` | Whole record | Latitude does not match GPS | `correct` | High |
| S05 | `rh_pct` | 2025-03-07 12:10 → 2025-03-11 00:00 | Relative humidity above 100 % | `exclude` | High |
| S06 | `metadata` | 2025-03-24 10:10 → 2025-04-11 23:50 | Logger clock six hours slow after reboot | `correct` | High |
| S07 | `wind_kmh` | 2025-03-26 15:40 → 2025-04-11 23:50 | Wind speed biased low after anemometer replacement | `exclude` | High |
| S08 | `all` | 2025-03-16 14:00 → 2025-03-18 01:30 | Missing observations, 35.7 h gap | `exclude` | High |
| S08 | `all` | 2025-04-05 00:00 → 2025-04-05 23:50 | Exact duplicated day | `correct` | High |

## 3. Evidence by issue

### S06 — clock six hours slow

The first post-reboot checksum-valid `$GPRMC` is logged at **11:00** but carries GPS time **17:00**. The weather file’s first backward timestamp jump is at **10:10**, immediately after the pre-reboot sequence ends at 16:00.

Correcting from 10:10 with **+6 h** gives:

- **6,012 → 6,048** unique timestamps;
- GHI correlation with the network median **0.296 → 0.965**.

The Phase 1 exploratory correlation was slightly different (0.317 → 0.959) because that calculation included S06 in the network median. The Phase 2 value excludes the affected station from its own reference, which is the cleaner comparison.

Only timestamps change. Values are not edited.

### S02 — pressure offset

The station’s own pressure series has a **+6.5 hPa** one-step jump at **2025-03-21 17:20**, much larger than any normal 10-minute change at the other stations. Relative to the network, the median changes from **+1.5 to +8.3 hPa**, giving a **6.8 hPa** offset.

After subtracting 6.8 hPa, the post-period residual median is **1.5 hPa**, matching the pre-period baseline. The residual 5th–95th percentile range is **−2.3 to +2.5 hPa**. One late-period day is lower, so the constant offset is defensible but not perfect.

This is the least-certain correction in the candidate set. A co-located reference barometer or a calibration check would settle it.

### S03 — temperature flatline and sentinels

The `temp_c` series has **481 consecutive values of exactly 6.5 °C** from **2025-03-18 06:00 to 2025-03-21 14:00** (80.2 h). That period spans strong day/night cycles at neighbouring stations, so a real plateau is not plausible.

Four isolated sentinel values occur:

- `−40.0 °C` at 2025-03-05 14:20;
- `85.0 °C` at 2025-03-12 03:40;
- `−40.0 °C` at 2025-04-02 22:10;
- `85.0 °C` at 2025-04-08 09:50.

Each is surrounded by normal values. Only the sentinel records are excluded; neighbouring temperatures remain usable.

### S04 — false rainfall

On **2025-04-02**, S04 records **33.8 mm** for the day, while the network median is **0.8 mm** and the other stations total 0.2–1.4 mm. The three high tips are:

- 16:10 — 11.0 mm;
- 16:20 — 11.2 mm;
- 16:30 — 11.2 mm.

The total from these three tips is **33.4 mm**. The remaining 0.4 mm on that day is separate. The gauge was documented as full of leaves and a bird nest, and was cleaned at about 16:00 UTC. The timing and network contrast make a debris release much more likely than a local downpour. The three tip records are excluded.

### S05 — humidity and metadata

`rh_pct` has **451 values between 101 and 105 %** from **2025-03-07 12:10 to 2025-03-11 00:00**, then drops abruptly from 104 % to 7 % at 00:10. Values above 100 % cannot be used as measured relative humidity. The abrupt reset supports a sensor problem rather than a real saturated-air event. The period is excluded; the values are not capped.

The metadata latitude is **39.5700**, while the checksum-valid GPS median is **39.75395** — a difference of **0.18395°**, about **20.4 km**. Longitude and elevation agree. The weather values are unaffected; the correction is to replace the latitude metadata with the GPS median.

### S07 — wind-speed bias

After the anemometer replacement, S07 wind speed falls from a network-relative ratio of **1.011** to **0.259**. The post-period 5th–95th percentile ratio is **0.081–0.667**. The step begins at **2025-03-26 15:40**: at 15:00 the ratio is about 0.97, and by 15:40 it is 0.15 while the network is still around 3.4 km/h. Wind direction is unchanged.

A single scale factor is plausible, but the replacement is a different model and has not been calibrated across wind speeds. Per the decision, `wind_kmh` is excluded rather than rescaled. `wind_dir_deg` remains usable.

### S08 — gap and duplicate day

The weather file has **214 missing 10-minute slots** from **2025-03-16 14:00 to 2025-03-18 01:30** (35.7 h). The maintenance note reports a communications outage and SIM top-up, which is consistent, but the weather file alone cannot prove the cause. The period is excluded because no observations exist.

On **2025-04-05**, **144 timestamps occur twice** and **144 extra rows are exact repeats**. Both copies are identical. The second copy is marked for exclusion; the first copy is retained. This is recorded as a `correct` de-duplication, not an exclusion of the whole day.

### S01 — GHI retained

S01’s daytime GHI median is **1.08×** the network median. The station is at **2,913 m**; the largest 10-minute rise is **156 W/m²**, and there are **no isolated single-sample spikes**. A simple clear-sky comparison has exceedances, but it does not account for altitude, cloud enhancement or sensor calibration.

The measurements are retained. The `keep` flag records that this unusual pattern was investigated and is considered plausible rather than erroneous.

## 4. NMEA checksum filtering

Checksum-invalid sentences were removed only from GPS-derived analysis:

| Station | Sentences | Failures | Failure rate |
|---|---:|---:|---:|
| S01 | 1,174 | 4 | 0.34 % |
| S02 | 1,174 | 30 | 2.56 % |
| S03 | 1,174 | 3 | 0.26 % |
| S04 | 1,172 | 4 | 0.34 % |
| S05 | 1,172 | 1 | 0.09 % |
| S06 | 1,176 | 3 | 0.26 % |
| S07 | 1,172 | 2 | 0.17 % |
| S08 | 1,132 | 8 | 0.71 % |

No weather rows were excluded because of these failures. S02 has the highest failure rate, but the valid sentences are sufficient for the clock and coordinate checks.

## 5. Confirmed, plausible, and unresolved

**Confirmed problems**

- S06 clock offset.
- S08 gap and duplicated day.
- S05 latitude metadata error.
- S03 temperature flatline and four sentinels.
- S05 humidity above saturation.
- S02 pressure step.
- S07 wind-speed regime change.
- S04 false rainfall tips.

**Plausible but not proven**

- S01’s high GHI is treated as real high-elevation/cloud behaviour; a calibration offset is still possible.
- S08’s gap cause is consistent with the note but not proven by the weather file.
- S04’s tips are treated as debris release; a very local downpour is unlikely but not physically impossible.

**Remaining uncertainty**

- The S02 constant offset leaves a residual range of about ±2.5 hPa and one late-period day is lower. A co-located reference would settle whether the offset is stable enough for the whole post-swap period.
- The S01 GHI decision is a judgement call. It is retained, but its `keep` confidence is only medium.
- The exact physical cause of the S03 sentinels and flatline is not known; only the data action is clear.

## 6. Reproduction and validation

```bash
python Phase_2_Anomaly_Investigation/phase2_investigation.py --pack .
```

Outputs are in `Phase_2_Anomaly_Investigation/outputs/`; plots are in `Phase_2_Anomaly_Investigation/visualizations/`; both are ignored by Git. The committed evidence is this document plus `Phase_2_Anomaly_Investigation/README.md`.

Validation checks performed:

- script compiles;
- run completes and writes 14 candidate rows;
- every candidate has a valid action (`correct`, `exclude`, or `keep`), UTC timestamps in `YYYY-MM-DD HH:MM`, confidence, evidence and counter-evidence;
- source hashes are rechecked after the run;
- no `flags.csv` is written in Phase 2.

## 7. Phase 2 exit check

- [x] Every proposed issue has evidence, counter-evidence and confidence.
- [x] Actions are limited to `correct`, `exclude`, `keep`.
- [x] Channel/period scope is explicit; no whole-station label is used.
- [x] NMEA checksum failures are filtered from GPS analysis only.
- [x] Maintenance notes are used as corroboration, not proof.
- [x] S06 correction starts at 10:10 per the decision.
- [x] S07 is excluded, not rescaled.
- [x] S04's three tips are excluded.
- [x] S01 GHI is retained with a `keep` flag.
- [ ] User review of the candidate set before Phase 3.
