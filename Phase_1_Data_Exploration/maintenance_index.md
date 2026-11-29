# Phase 1 maintenance-note index

## Time convention

The notebook is written in **local Mountain time**. The data confirm the expected daylight-saving change:

- before 9 March 2025: MST = UTC−7;
- from 9 March 2025: MDT = UTC−6.

The table keeps the local date and adds the UTC offset used for comparison.

## Notes and data signatures

| Date (local) | Station | Note summary                                                                        | What the data show                                                                                                                                                     | Assessment                                                            |
| ------------ | ------- | ----------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------- |
| 2025-03-02   | S01     | Cleared snow off the solar panel; everything normal                                 | No clear step or outage around this date                                                                                                                               | Routine visit; no fault evidence                                      |
| 2025-03-06   | S03     | Routine check, “nothing to report”; brushed spider webs off the shield            | A `−40.0 °C` temperature sentinel occurs on **5 March 14:20 UTC**, before the visit                                                                          | Note missed an existing fault; visit did not catch it                 |
| 2025-03-10   | S05     | Children asked why humidity says 100 % all week                                     | `rh_pct` is **101–105 % for 451 records**, **7 March 12:10 → 11 March 00:00 UTC**; then drops abruptly from 104 % to 7 %                               | Strong corroboration of a humidity sensor problem                     |
| 2025-03-15   | S04     | Fence and shield post repainted white                                               | No distinct step in temperature at the note date                                                                                                                       | Plausible site change, but not evidence of a data fault by itself     |
| 2025-03-17   | S08     | Website data stopped since yesterday morning; SIM topped up, back in the evening    | Weather gap **16 March 14:00 → 18 March 01:30 UTC** (214 slots, 35.7 h)                                                                                         | Strong match to the outage; note explains the gap                     |
| 2025-03-21   | S02     | Pressure reading “a bit off”; swapped pressure board around 11 am, no calibration | Pressure jumps **+6.5 hPa at 17:20 UTC** (11:20 local); median offset versus the network changes from +1.5 to **+8.3 hPa** after the swap                  | Strong match; the replacement board is uncalibrated                   |
| 2025-03-24   | S06     | Flat battery; swapped battery, logger rebooted; clock showed the right time         | Logger clock becomes **6 hours slow**; overlapping records from 10:10 to 16:00; adding 6 h restores a unique grid and raises GHI correlation from 0.317 to 0.959 | Strong match; the display showed local time, not UTC                  |
| 2025-03-26   | S07     | Cracked anemometer cups; fitted a different-brand anemometer                        | Wind speed falls from a network-relative ratio of about **1.00 to 0.26** after the swap; wind direction is unchanged                                             | Strong match; new anemometer has a different calibration              |
| 2025-03-31   | S01     | Snowed in, could not visit; data still coming in                                    | No outage at S01                                                                                                                                                       | Consistent with the data                                              |
| 2025-04-02   | S04     | Rain-gauge funnel full of leaves and a bird nest; cleaned around 10 am              | **33.4 mm in three intervals** (16:10, 16:20, 16:30 UTC; 10:10–10:30 local) while the rest of the network totals 0.2–1.4 mm that day                           | Strong match; debris release or false tips immediately after cleaning |
| 2025-04-05   | S08     | Website showed the same day twice; “probably the website”                         | The **CSV itself** repeats 5 April exactly: 144 duplicate timestamps / 288 rows                                                                                  | Note is wrong about the location of the duplication                   |
| 2025-04-09   | S03     | Routine check, “all good”                                                         | An `85.0 °C` sentinel occurs on **8 April 09:50 UTC**, before the visit                                                                                       | Note missed another existing fault                                    |

## Interpretation

These notes are useful corroboration, not automatic proof of cause. The strongest links are S05 humidity, S08 outage, S02 pressure, S06 clock, S07 wind and S04 rain. The two S03 routine visits and the S08 “website” note show why notes cannot be accepted at face value: they can miss faults or misattribute them.

The keyword categories in `Phase_1_Data_Exploration/outputs/maintenance_index.csv` are only an indexing aid. For example, the 5 April S08 entry is categorised as “outage/communications” because of the word “website”, but the actual problem is duplicated rows in the CSV.
