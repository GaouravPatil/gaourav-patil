# DECISIONS — candidate working notes

> 

## 1. The visit

**Proposed station: S07 — Riverbend Farm.** The maintenance log records a different-brand anemometer installation on 26 March. Across adjacent six-hour windows, the wind-speed median falls from 7.2 to 2.05 km/h and remains low for the rest of the dataset. `flags.csv` excludes `wind_kmh` from 2025-03-26 15:10 UTC onward.

First check that the logger's configured pulse/output scaling matches the replacement model's specification. Then inspect cups, bearings, free rotation, cable, connector, mounting and obstructions. Compare against a portable reference instrument. Change calibration only with manufacturer evidence or a traceable reference; preserve raw data.

Explain why this multi-week shift has greater immediate value than S03's severe but shorter 80-hour temperature flatline and four extreme readings.

## 2. Least certain call

**Candidate: S04 rainfall, 2025-04-02 16:10–16:30 UTC.** Three readings are 11.0, 11.2 and 11.2 mm. The same-day note describes leaves and a bird nest blocking the funnel and says it was cleaned around 10 local time. The timing is consistent with a disturbance if local time was MDT (UTC−6); confirm this assumption.

Against exclusion: intense rain is possible, and there is no independent gauge/radar record in the pack. The single best settling evidence would be a time-aligned nearby gauge or radar observation for that 30-minute interval.

## 3. Where the AI was wrong

Use only examples you can explain from your actual AI logs. Two genuine development errors to consider:
- An early checker draft applied maintenance notes globally, falsely attributing one station's anemometer/pressure work to other stations. Matching notes to station IDs exposed it; the logic was made station-specific.
- An early change-point rule marked S07 too early because its rolling window straddled the transition. The 10-minute trace still contained normal readings at that proposed start. Requiring a sharper drop and sustained lower readings produced the later 15:10 UTC flag.

Quote the relevant short AI output and describe the test that caught it. Ensure the examples match your exported chat.

## 4. Next year: 500 unattended stations

Move sensor limits and metadata into versioned configuration; add schema tests, deterministic runs, structured logs, monitoring and alert aggregation. Use station-specific baselines that account for sensor model, elevation, season and climate. Rank alerts by confidence, duration and climate-summary impact; suppress duplicates. Keep raw data immutable and record correction provenance. Do not auto-correct offsets without calibration evidence or automate ambiguous physical interpretations, final climate-summary acceptance or technician dispatch without human review.

## 5. By hand: S04 solar noon, 20 March 2025

S04 longitude is 105.146° W. At about 4 minutes per degree, mean solar noon is 12:00 UTC + (105.146 × 4 minutes) = 19:00:35 UTC. The equation of time is about −8 minutes on this date, so apparent solar noon is about 8 minutes later: **approximately 19:09 UTC**. Use this to sanity-check the daily GHI peak and possible logger time offsets or shading. Reproduce the arithmetic and sign convention by hand before submitting.
