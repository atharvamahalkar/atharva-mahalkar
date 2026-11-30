# One-hour technician visit plan — S02 North Mesa School

**Selected station:** S02, North Mesa School  
**Location:** use the coordinator’s station record for the exact site coordinates  
**Main suspected issue:** pressure board replaced on 21 March 2025 and not calibrated  
**Why this station:** 3,064 pressure records (50.7 % of the pressure series) depend on a −6.8 hPa correction that has not been independently confirmed. This is the least-certain correction in the spring summary.

## 1. First inspection priority

**Do not adjust anything until the pressure board and the reference comparison are documented.**

1. Confirm the pressure board is the replacement described in the maintenance note: record its part number, serial number if present, and physical condition.
2. Compare station pressure with a calibrated reference barometer at the same height for 10–15 minutes.
3. Only then decide whether to calibrate, record an offset, or request replacement.

This order prevents the technician from “fixing” a board that is already correct, or from hiding a real sensor drift by adjusting to the first reading.

## 2. Minute-by-minute plan

| Time | Activity | Evidence to record |
|---|---|---|
| 0–10 min | Site safety check. Locate the pressure board, logger enclosure, and cable route. Photograph the installation before touching it. | Board part/serial, enclosure condition, cable/connector condition, photo set |
| 10–25 min | Set up a calibrated reference barometer at the same height as the station intake. Allow equilibration. Record simultaneous station and reference readings every minute for 10–15 minutes. | Time-stamped pairs of station pressure and reference pressure; reference calibration date |
| 25–35 min | Inspect the board seating, tubing/ports, connector pins, desiccant, and enclosure for contamination or water ingress. Check that the board is the correct spare and is fully seated. | Photo of board and connector; notes on corrosion, loose fit, blockage or moisture |
| 35–45 min | If the offset is stable, calibrate the board per manufacturer instructions. If no adjustment is available, record the measured offset and leave the downstream correction unchanged. If the offset is unstable, stop and mark the board for replacement. | Before/after pressure readings; calibration method or reason for no adjustment |
| 45–55 min | Check logger UTC time, battery condition, GPS fix/HDOP, and recent data download. S02 has a higher NMEA checksum failure rate than most stations (about 2.6 %), so inspect the GPS antenna/cable while the enclosure is open. | Logger time, battery voltage, GPS fix/HDOP, checksum observation, data download timestamp |
| 55–60 min | Photograph the final installation. Label or note the board status. Record what was changed and what remains uncertain. Leave a follow-up note for the coordinator. | Final photo, visit note, follow-up action |

## 3. Tools and reference equipment

- Calibrated reference barometer with a current calibration certificate (preferred), or a known-good handheld barometer with documented uncertainty.
- Laptop and logger cable for data download and configuration check.
- Multimeter for battery and connector checks.
- Screwdrivers and small hand tools for the enclosure and board.
- Spare pressure board only if it is known to be calibrated; otherwise do not swap blindly.
- Camera/phone for photographs and a notebook or field form.
- Manufacturer calibration instructions for the installed board.

## 4. Measurements to collect

- Station pressure and reference pressure at the same height, at least 10 simultaneous pairs.
- Board part/serial number and the logger’s pressure-calibration setting, if accessible.
- Enclosure temperature and general weather conditions during the comparison.
- Logger UTC time versus actual UTC; battery voltage.
- GPS fix quality/HDOP and any checksum or antenna issue observed.
- Before/after data download timestamps.

## 5. Confirmation criteria

The suspected offset is **confirmed** if:

- the station-reference difference is stable at approximately **6.8 hPa** across the comparison period;
- the difference does not change materially with pressure or enclosure temperature;
- after calibration, the station’s network-relative pressure median returns near the pre-swap baseline of about **+1.5 hPa**.

## 6. Refutation criteria

The constant correction is **not supported** if:

- the reference barometer agrees with the station within the reference uncertainty;
- the station-reference difference changes substantially during the visit;
- the board shows physical damage or contamination that makes the reading unstable;
- the apparent offset can be explained by a height or exposure difference rather than sensor calibration.

In that case, do not force a correction. Record the evidence, request a calibrated replacement if needed, and consider excluding the affected pressure period from the summary.

## 7. If the problem cannot be resolved during the visit

- Leave the existing `correct` flag in place with its residual uncertainty; do not edit the source data.
- Record the exact reference readings and the reason the issue remains open.
- Request a calibrated replacement board or a follow-up comparison.
- Compare the next 24–48 hours of S02 pressure with the network and update the assessment if the relationship changes.
- Tell the coordinator whether the pressure series should remain usable after correction or be excluded until verified.

## 8. What would make S07 the better visit

If a compatible anemometer or calibration kit for S07 is already available, and the coordinator’s priority is future wind-speed coverage rather than validating the current pressure correction, S07 is a defensible alternative. The S07 visit would focus on the anemometer model, cable/connector, handheld comparison at several wind speeds, and replacement or calibration. It would not recover the already-excluded spring wind data.
