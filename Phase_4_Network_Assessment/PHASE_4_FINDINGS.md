# Phase 4 — Network assessment and operational decisions

**Status:** Phase 4 implementation complete for user review. No Phase 5 work has started. The original data pack remains read-only and outside Git.

## 1. Objective

Translate the validated Phase 2/3 evidence into:

1. a station-by-channel usability assessment for the spring climate summary; and
2. one defensible technician visit, with a practical one-hour plan.

The assessment does not assign whole-station “good” or “bad” labels. It reports the affected channel and period separately.

## 2. Phase 3 audit

### 2.1 Actual checker run

The one-command checker was run against the supplied pack with a temporary output so the committed `flags.csv` was not overwritten:

```bash
python Phase_3_Quality_Checker/main.py . --output "$TEMP/phase4_flags_check.csv"
```

Result: **14 flags written**. The temporary output is byte-equivalent in content to `flags.csv`.

### 2.2 Schema and content checks

| Check                              | Result                                                            |
| ---------------------------------- | ----------------------------------------------------------------- |
| Required columns                   | Exact: `station_id,channel,start_utc,end_utc,issue,action,note` |
| Row count                          | 14                                                                |
| Actions                            | 4 `correct`, 9 `exclude`, 1 `keep`                          |
| Timestamp format                   | All `YYYY-MM-DD HH:MM`                                          |
| Duplicate/redundant flags          | None                                                              |
| Phase 2 candidate rows represented | All 14                                                            |
| Unexpected flags                   | None                                                              |
| Full equality with `flags.csv`   | Yes                                                               |

The Phase 3 tests were also run:

```bash
python -m pytest Phase_3_Quality_Checker/tests -q -p no:cacheprovider
```

Result: **7 passed**.

### 2.3 Audit notes

No Phase 3 code change was required. Three reporting nuances were recorded:

1. **S05 humidity interval vs note count.** The flag note reports 451 values above 100 %, but the `exclude` interval contains 504 records: 451 above 100 % plus 53 readings at 99–100 % inside the bridged sensor episode. The checker intentionally bridges short gaps. Coverage uses the 504-record interval because the action is an interval exclusion. The note is not wrong about the 451 impossible values, but the interval count is larger.
2. **S06 shifted-record count.** The actual post-reboot sequence shifted by +6 h is **2,639 records**, not 2,675. A sorted timestamp window from 10:10 includes 2,675 rows because 36 pre-reboot rows share the same raw clock times. The checker shifts from the first backward jump in raw file order, which is the correct boundary. The resulting unique grid is 6,048 records.
3. **S07 descriptive ratio.** The flag note says the pre-change speed ratio is about 1.06; Phase 2 reported about 1.01. This is a method-dependent descriptive statistic. It does not change the station, channel, window or action.

## 3. Usability method

`Phase_4_Network_Assessment/build_usability.py` reads `flags.csv` and the supplied pack. It does not edit source data.

- Expected grid: 6,048 ten-minute slots per station, from 2025-03-01 00:00 to 2025-04-11 23:50 UTC.
- `exclude` flags remove records/slots from usable coverage.
- `correct` flags mark records as usable only after the documented downstream transformation.
- `keep` flags retain all records and mark the unusual signal as reviewed but not calibration-certified.
- Duplicate rows are removed for coverage but are not counted as extra observations.
- Missing slots are counted as excluded expected records; they are not treated as sensor values.
- S06 timestamp correction is applied only to the post-reboot sequence; values are unchanged.
- S05 humidity uses the full 504-record excluded interval.

### 3.1 Coverage summary

| Station                            | Channel          | Usable | Excluded | Corrected | Coverage | Status                            |
| ---------------------------------- | ---------------- | -----: | -------: | --------: | -------: | --------------------------------- |
| S01                                | `ghi_wm2`      |  6,048 |        0 |         0 | 100.00 % | usable, kept unusual signal       |
| S02                                | `pressure_hpa` |  6,048 |        0 |     3,064 | 100.00 % | usable after −6.8 hPa correction |
| S03                                | `temp_c`       |  5,563 |      485 |         0 |  91.98 % | partially usable                  |
| S04                                | `rain_mm`      |  6,045 |        3 |         0 |  99.95 % | partially usable                  |
| S05                                | `rh_pct`       |  5,544 |      504 |         0 |  91.67 % | partially usable                  |
| S05                                | metadata         |      1 |        0 |         1 | 100.00 % | metadata corrected                |
| S06                                | all channels     |  6,048 |        0 |     2,639 | 100.00 % | usable after timestamp correction |
| S07                                | `wind_kmh`     |  3,694 |    2,354 |         0 |  61.08 % | partially usable                  |
| S08                                | all channels     |  5,834 |      214 |       144 |  96.46 % | partially usable                  |
| Other station/channel combinations | —               |  6,048 |        0 |         0 | 100.00 % | usable directly                   |

The full 64-row table is `Phase_4_Network_Assessment/station_usability.csv`: 56 weather-channel rows plus 8 metadata rows.

### 3.2 Validation

- 64 rows; no duplicate `(station_id, channel)` keys.
- For every weather-channel row: `usable_records + excluded_records = total_expected_records`.
- `coverage_pct` matches `usable_records / total_expected_records` to within 0.01 percentage points.
- Corrected records are a subset of usable records, not additional coverage.
- S08 duplicate rows are counted separately from the 214 missing slots.
- S03 sentinel and flatline counts do not overlap (0 shared records).
- S06 correction leaves 6,048 unique timestamps.
- The source pack was not modified.

## 4. Technician decision

### 4.1 Ranking

| Rank | Station                         | Main issue                     | Why                                                                                                                                                     |
| ---- | ------------------------------- | ------------------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 1    | **S02 North Mesa School** | Uncalibrated pressure board    | 3,064 pressure records (50.7 %) depend on an unconfirmed −6.8 hPa correction; a reference barometer can settle the least-certain call.                 |
| 2    | S07 Riverbend Farm              | Different-brand anemometer     | 2,354 wind-speed records (38.9 %) excluded; known physical cause, but the spring wind data are already lost and a compatible part may not be available. |
| 3    | S03 Valley Library              | Temperature sentinels/flatline | 485 temperature records (8.0 %) excluded; cause unknown; a visit is diagnostic rather than a confirmed fix.                                             |
| 4    | S05 Eastside Rec Centre         | Humidity episode               | 504 humidity records (8.3 %) excluded; sensor may have recovered; metadata needs no visit.                                                              |

S04 was already cleaned; S06 is a configuration issue; S08 is communications/CSV; S01 has no confirmed fault. None merits the one-hour visit ahead of S02.

### 4.2 Recommendation

**Send the technician to S02 first.** The visit should begin with the pressure board identity and a calibrated reference comparison, not with an adjustment. The full plan is in `technician_visit_plan.md`.

**Second choice:** S07. It becomes first if the coordinator prioritises future wind-speed coverage and a compatible anemometer/calibration is available.

## 5. Report generation

`report.html` at repository root is a static, self-contained A4-first report with embedded CSS. It uses the validated counts above, a station/channel matrix, the S02 recommendation, the S07 comparison, the one-hour plan and a limitations footer. It contains no private source records.

## 6. Reproduction

```bash
# Checker audit (temporary output; does not overwrite flags.csv)
python Phase_3_Quality_Checker/main.py . --output "$TEMP/phase4_flags_check.csv"

# Checker tests
python -m pytest Phase_3_Quality_Checker/tests -q -p no:cacheprovider

# Rebuild the usability table
python Phase_4_Network_Assessment/build_usability.py --pack . --flags flags.csv

# Validate the table
python - <<'PY'
import pandas as pd
df = pd.read_csv('Phase_4_Network_Assessment/station_usability.csv')
weather = df[df.channel != 'metadata']
assert (weather.usable_records + weather.excluded_records == weather.total_expected_records).all()
assert not df.duplicated(['station_id', 'channel']).any()
print(len(df), 'rows validated')
PY
```

## 7. Limitations and uncertainty

- Thresholds in the checker are documented heuristics, not calibration certificates.
- `correct` actions are downstream instructions; the checker does not edit the source pack.
- S02’s constant offset leaves about ±2.5 hPa residual variation; one late-period day is lower.
- S01 GHI is retained, but calibration remains unverified.
- S03’s physical cause is unknown; only the data action is clear.
- S04’s local downpour is not physically impossible; the network contrast and cleaning timing make debris release more likely.
- S08’s outage cause is consistent with the note but not proven by the weather file alone.
- A visit next week cannot recover data already lost from the spring window. It can validate S02’s correction and improve future records.

## 8. Phase 4 exit check

- [X] Phase 3 checker executed against the supplied pack.
- [X] `flags.csv` audited against Phase 2 findings.
- [X] Discrepancies/nuances explained.
- [X] All eight stations assessed.
- [X] Channel-level usability established.
- [X] Coverage calculations validated.
- [X] Corrections and exclusions distinguished.
- [X] Technician candidates compared.
- [X] First-choice station justified.
- [X] Second-choice station identified.
- [X] One-hour visit plan prepared.
- [X] `station_usability.csv` generated.
- [X] `technician_prioritization.md` generated.
- [X] `technician_visit_plan.md` generated.
- [X] `report.html` created at repository root.
- [X] No original data or private information committed.
- [X] User review and approval.
