# Technician prioritization — Phase 4

**Question:** one volunteer technician, one station, one hour, next week.

This note compares the stations with unresolved physical or measurement issues. It is deliberately not a flag-count ranking. A station with five flags is not automatically a better visit than a station with one flag: the decision depends on how much useful data is affected, how certain the diagnosis is, and whether a one-hour visit can plausibly resolve or confirm the problem.

## 1. Judgement framework

I used five dimensions. They are engineering judgements, not measured physical constants.

| Dimension | Why it matters |
|---|---|
| Data impact | A visit should protect or recover data that matters to the spring summary or future records. |
| Severity | A biased but usable series is different from a failed sensor or a recurring sentinel. |
| Confidence | A clear diagnosis is more actionable than a speculative one. |
| Visit leverage | Can one hour with ordinary tools confirm or fix the issue? |
| Network value | Pressure, temperature and wind speed feed network summaries; a biased station can distort them. |

The weighting is qualitative. No single score is allowed to override the evidence. The comparison below gives the reasoning explicitly.

## 2. Candidate comparison

| Station | Suspected issue | Evidence | Affected data | One-hour intervention | Expected benefit | Main uncertainty | Priority |
|---|---|---|---|---|---|---|---|
| **S02 North Mesa School** | Pressure board swapped on 21 March and not calibrated | Network-relative median moves from +1.5 to +8.3 hPa; own step is +6.5 hPa. The stored correction is −6.8 hPa. | `pressure_hpa`: 3,064 of 6,048 records (50.7 %) require the correction; residual 5th–95th percentile about −2.3 to +2.5 hPa. | Compare station pressure with a calibrated reference barometer at the same height; check board part number, seating, tubing and connector; calibrate or record the offset. | Confirms or refutes the correction that underpins half the pressure series. Directly reduces the largest uncertainty in the spring summary. | The offset may drift; one late-period day is lower. A reference barometer and calibration certificate are needed. | **1** |
| **S07 Riverbend Farm** | Different-brand anemometer fitted on 26 March; speed biased low | Speed relative to the network falls from about 1.06 to 0.26 and stays low; direction is essentially unchanged (circular-mean difference about 4°). | `wind_kmh`: 2,354 of 6,048 records (38.9 %) excluded. `wind_dir_deg` remains usable. | Inspect anemometer model/serial and cable; compare with a handheld reference at several wind speeds; if a compatible spare or calibration factor exists, correct it; otherwise document and order the right part. | Restores future wind-speed coverage at a station with a large, known bias. | A compatible anemometer may not be available; the visit cannot recover the already-excluded spring wind data. | **2** |
| **S03 Valley Library** | Recurring temperature sentinels and an 80.2-hour flatline | Four isolated −40/85 °C sentinels plus 481 consecutive 6.5 °C values; neighbouring stations vary strongly through the same period. | `temp_c`: 485 of 6,048 records (8.0 %) excluded. Other channels are complete. | Inspect temperature sensor, cable, connector, radiation shield and logger port; compare with a handheld thermometer; replace the sensor if a spare is available. | Could restore future temperature reliability and explain why two routine notes missed the problem. | The physical cause is unknown; the visit may be diagnostic rather than a confirmed fix. The past flatline cannot be recovered. | **3** |
| **S05 Eastside Rec Centre** | Humidity sensor episode above 100 %; metadata latitude error | 451 values are 101–105 % inside a 504-record episode, then humidity drops abruptly. Metadata latitude is 39.57000 versus GPS median 39.75395. | `rh_pct`: 504 of 6,048 records (8.3 %) excluded. Metadata is corrected remotely; weather values are unaffected. | Inspect/replace the humidity sensor if a spare is available; verify the radiation shield and connector. | Could restore future humidity reliability. | The episode ended; the sensor may already have recovered. The metadata error needs no visit. | **4** |
| S04 Foothills Community Garden | Rain gauge debris | Three tips of 11.0–11.2 mm on 2 April after the gauge was cleaned; daily total 33.8 mm versus a 0.8 mm network median. | `rain_mm`: 3 records excluded (99.95 % usable). | The documented cleaning already addressed the likely cause. A visit could inspect the funnel, but there is little unresolved work. | Low; the obvious mitigation has already happened. | A very local downpour is unlikely but not physically impossible. | 5 |
| S06 South Hills Fire Station | Logger clock six hours slow after reboot | First post-reboot valid GPRMC is logged 11:00 but carries GPS 17:00; +6 h restores a unique 6,048-record grid. | All timestamps after 10:10 on 24 March; 2,639 records shifted. Values are unchanged. | Configuration fix, not a sensor visit. Check logger UTC setting and battery; the clock can be corrected remotely or during a routine visit. | Important for alignment, but not a reason to spend the one-hour visit. | The exact reboot boundary is 10:10; the GPS anchor is 11:00. | 6 |
| S08 Plains Grange Hall | Communications outage and duplicated CSV day | 214 missing 10-minute slots (16–18 March); 144 exact duplicate rows on 5 April. | All channels: 5,834 of 6,048 usable (96.5 %); duplicates removed. | Communications/SIM and data-export issue; not a sensor replacement. | Moderate, but remote troubleshooting is more appropriate. | The weather file alone does not prove the outage cause. | 7 |
| S01 Saddle Ridge Hut | High GHI retained as plausible high-elevation signal | Daytime median 1.08× network; station at 2,913 m; no isolated spikes; largest 10-minute rise 156 W/m². | `ghi_wm2`: all 6,048 records retained. | Calibration would require a reference pyranometer and access to a snowed-in site. | Low; no confirmed fault. | A calibration offset remains possible. | 8 |

## 3. First choice — S02 North Mesa School

**Recommendation:** send the technician to **S02** first.

S02 has only one flag, but that flag covers **3,064 pressure records — just over half the pressure series**. The station’s pressure board was replaced on 21 March and was not calibrated. The data show a real step: the station’s own pressure jumps by about 6.5 hPa, and its network-relative median moves from +1.5 to +8.3 hPa. The correction of −6.8 hPa is defensible, but it has not been independently checked. It is the least-certain correction in the whole investigation.

A one-hour visit can do something no amount of desk analysis can do: compare the station against a calibrated reference barometer at the same height. That single comparison can confirm the correction, reveal drift, or show that the offset is not stable enough to use. Because pressure is spatially coherent across the network, a biased S02 can distort the network pressure summary; fixing or confirming it has high value.

**First check:** identify the pressure board and its part/serial number before touching anything. Then compare simultaneous station and reference readings for 10–15 minutes. If the difference is stable at about 6.8 hPa, calibrate the board or record the offset. If the difference is near zero or changes with conditions, do not force the correction; request a calibrated replacement.

## 4. Second choice — S07 Riverbend Farm

S07 is a strong second. Its wind speed loss is larger in percentage terms: **2,354 records (38.9 %) are excluded** after a different-brand anemometer was fitted. The cause is known and the physical fix is clear. If a compatible anemometer or calibration factor is available, a one-hour visit could restore future wind-speed coverage.

It ranks below S02 because the spring wind-speed data are already excluded and a visit next week cannot recover them. The visit would mainly improve future records. S02’s visit, by contrast, tests a correction that is being used for half the pressure record in the current summary. If the coordinator’s priority is future wind coverage rather than validating the current pressure correction, **S07 becomes a defensible first choice** — but that should be an explicit operational choice, not a reflex based on the larger percentage.

## 5. Why not S03?

S03 has the most flags and the most dramatic-looking temperature failure: four sentinels and an 80.2-hour flatline. But the affected temperature record is **485 records (8.0 %)**, and the physical cause is unknown. A one-hour visit is more likely to diagnose than to fix it, and the past flatline cannot be recovered. The remaining 5,563 temperature values are usable. S03 is therefore third, not first: it is a real problem, but the expected one-hour benefit is lower than S02 or S07.

## 6. Operational note

The visit happens next week, after the six-week data window. It cannot recover observations already excluded from the spring summary. Its value is to:

- validate or correct the S02 pressure offset used in the summary;
- restore future data where a physical fix is possible;
- leave a documented diagnosis for the next maintenance cycle.

No visit should be described as a guaranteed repair. The technician should record what was found, what was changed, and what remains uncertain.
