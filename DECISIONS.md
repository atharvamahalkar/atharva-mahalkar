# DECISIONS.md

## 01. The visit

From the research and conclusions I believe that the next volunteer should be sent to **Station 2 North Mesa School** being the first choice as the pressure board was replaced on 21st March and never calibrated. Approximately half of the dataset still depends upon the values after subtracted offset of 6.8hPa and should be verified with a visit. The technician should check the board’s part/serial number, then compare station pressure with a calibrated reference barometer at the same height for 10–15 minutes.

The second choice is the stuck leaves in the rainfall gauge at Station 4 from 2025-04-02 16:10 to	2025-04-02 16:30 the rainfall measurement increased to 11–11.2 mm because the trapped water was released into the gauge after cleaning the leaves it then disappeared in the following values because the stock water was disposed.

## 02. The least certain call

The flag that I am least certain about is the exclusion of data due to change of the anemometer from a different brand on Station 7 because when the anemometer brand changes, the calibration also changes for the new brand of anemometer. Evidence supporting this decision is that the actual values have dropped from 2.3 to 0.3 Another approach I could have tried is to rescale the new values to match those of the previous anemometer.

## 03. Where the AI was wrong

In the Phase 1 ( )Data Investigation Phase ) execution the AI wrote a python file which automatically flagged more records than intended as exclude due to a broken code which expanded the outlier range and included values in 99-100% also.

While the AI was going through the maintenance records it disregarded the S08 5th April record where the technicians note was "probably the website". But it reconsidered the event after reviewing the evidence again which was that the 5th April records were duplicated.

## 04. Next year: 500 stations

Next year, this runs on its own for 500 stations, and nobody reads every flag.

**So what do I change?**  I make the rules smarter — there are no hardcoded numbers in the code, but instead the setting or data around each station makes those rules more intelligent, plus better statistics, and a scoring system which means that only the more important flags are shown to a human. All the checks remain unchanged, but the tool is now executed automatically.

**What do I drop?** This manual adjustment and "let's investigate this one". The automated run shouldn't require a person to sit with it.

**What wouldn't I automate?** The actual process of fixing and/or correcting and the final decisions on what to eliminate from the climate summary. And I would never allow any of the flags that were truly ambiguous, such as the S02 pressure offset, to be decided purely by the tool.

## 05. By hand: S04 solar noon, 20 March 2025

Consult S04 longitude in `stations.csv` and show your own longitude-based UTC
adjustment plus the relevant equation-of-time reasoning. Then explain how the
estimate helps interpret irradiance timing in this assessment.

1. Solar noon time is approx. @12:00pm.
2. Formula for UTC when considering sonar time and longitude = local solar time − (longitude / 15)
3. S04 longitude = −105.146
4. -105.146 ÷ 15 =  −7.01 hours
5. UTC time for 20th March S04 = 12:00 − (−7.01) = 19:00 UTC .

So when the sun is highest it tells us when GHI should peak and then we can verify if GHI readings peak.
