Full name: Gaourav Patil
Email: gaourav073@gmail.com 
Video: [ADD YOUR UNLISTED 3-MINUTE RECORDING LINK]
Run: python checker.py /path/to/data_pack

# Ridgeline Weather Network — Data Quality Checker

A small, evidence-led Python checker for the Aeron AI Research Engineer Intern assignment. It inspects the supplied station data pack and writes `flags.csv` to the directory from which the command is run.

## What the project does

- Reads station metadata and each `data/Sxx.csv` file.
- Checks timestamp parsing, duplicate timestamps, expected 10-minute cadence, and missing leading/trailing coverage.
- Checks broad physical ranges for temperature, relative humidity, pressure, wind speed/direction, rainfall and global horizontal irradiance (GHI).
- Detects prolonged exact-value flatlines in continuously varying sensor channels.
- Correlates a pressure discontinuity, rain-gauge event and persistent wind-speed shift with the matching station's maintenance note.
- Checks hourly NMEA RMC status and long gaps in GPS sentences.
- Writes one evidence-backed row per identified issue using the assignment's required columns: `station_id, channel, start_utc, end_utc, issue, action, note`.

## Run

From the repository root:

```bash
python checker.py /absolute/path/to/ridgeline_data_pack
```

The supplied folder must contain `stations.csv`, `data/`, and optionally `gps/` and `maintenance_log.md`. `flags.csv` is written to the current working directory, not into the source data folder. The original data pack is intentionally not included in this repository.

To run the small unit-test suite:

```bash
python -m unittest discover -s tests -v
```

## How to read the actions

- `exclude`: the affected observation(s) or interval should not enter the climate summary until independently resolved.
- `correct`: a deterministic data repair is supported by the evidence. For exact duplicate rows, retain one identical copy per timestamp.
- `keep`: an observation looks unusual but there is insufficient evidence to discard it. The current pack-specific review did not require a `keep` flag.

For a range-based flag, read the `note` carefully. Some episodes contain both offending and in-range observations; the note says when to exclude only the offending readings rather than the whole interval.

## Key assumptions and limitations

- Logger timestamps are treated as UTC, as stated in the data-pack README.
- The expected cadence comes from `logger_interval_min` in `stations.csv`.
- Broad range limits are engineering sanity checks, not local climate thresholds.
- A temperature value of exactly -40 C is treated as a possible sensor lower-limit/sentinel value and flagged for review.
- The maintenance notebook's times are treated as local station time when interpreting approximate visit times. No silent time-zone conversion is used in the CSV output.
- No pressure or wind correction factor is invented. Calibration requires a traceable reference or manufacturer specification.
- GPS checks currently use RMC validity status and missing hourly RMC records. They do not fully validate NMEA checksums, satellite geometry or coordinate accuracy.
- A flag is a review recommendation, not proof of physical sensor failure. The coordinator should retain raw files and document any final manual decision.

## Current-pack findings

The generated `flags.csv` contains 14 evidence records. The principal affected channels are S02 pressure, S03 temperature, S04 rainfall, S05 humidity and S07 wind speed. S06 has conflicting duplicate timestamps and a six-hour trailing coverage gap. S08 has a 214-interval data outage, a corroborating GPS sentence gap, and one day of exact duplicate rows. S01 has no material issue detected by the implemented checks.

The recommended technician visit is S07 (Riverbend Farm): wind speed drops sharply on 26 March, on the same date as a different-brand anemometer installation, and remains depressed. First verify the logger's model-specific scaling/calibration setting.

## Submission checklist

- [ ] Replace the email and video placeholders above.
- [ ] Review `flags.csv` against the original data and be ready to defend each decision.
- [ ] Rewrite `DECISIONS.md` in your own words. The assignment explicitly requires this.
- [ ] Add complete exports of the actual AI conversations you used to `ai_logs/`. Do not fabricate or tidy them.
- [ ] Record the three-minute screen walkthrough and add its unlisted link above.
- [ ] Push the repository publicly as `gaourav-patil` and complete the submission form before the deadline.

## What remains incomplete

- The final personal wording in `DECISIONS.md` must be written and checked by the candidate.
- The AI conversation exports and screen recording must be added by the candidate.
- Email, video URL, college and phone details are not available to this project and must be supplied in the submission form.
