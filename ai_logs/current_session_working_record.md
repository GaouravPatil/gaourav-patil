# Current-session AI working record (partial; not an official export)

**Purpose:** Preserve a transparent record of the assignment discussion available in this workspace.

**Scope limitation:** This file is a human-readable working record, not a raw platform export. It is not a complete record of every AI conversation used for the assignment. The candidate must add complete exports from ChatGPT and any other AI tools used, as required by Aeron's brief.

## User request 1

> I have attached the project PDF. Read it fully before doing anything else. Then give me:

A plain-language explanation of the project in 5-6 sentences.
A numbered list of every requirement and deliverable.
The grading criteria and the submission deadline, if stated.

Use only what is written in the PDF. If something is unclear or missing, say so instead of guessing. Do not invent features, results, or requirements.

## Assistant work recorded

- Reviewed the 8-page Aeron AI Research Engineer Intern assignment PDF.
- Identified the required checker, one-page (maximum two-page) network health report, and candidate-written `DECISIONS.md`.
- Identified repository, README, AI-log, three-minute recording and submission-form requirements.
- Inspected the supplied Ridgeline data pack and discussed candidate anomalies and technician prioritisation.
- Emphasised that anomaly findings must be supported by data and uncertainty must be documented rather than fabricated.

## User request 2

> Based on the PDF requirements, tell me what an outstanding submission looks like for this project. List the specific things that would earn top marks, and the common mistakes to avoid. I must submit today, so prioritize by impact and effort. Stay strictly within the project's purpose and don't add anything the PDF doesn't ask for.

## Assistant work recorded

- Explained that the technical project files alone do not complete the assignment.
- Listed remaining candidate actions: personal decision statement, actual AI exports, recording, public GitHub push and submission form.

## User request 3

> Here is my current repo (file tree and contents attached). Compare it against the PDF requirements and give me a checklist table with these columns: Requirement, Status (Done / Partial / Missing), and What to fix. Then tell me honestly whether the project is ready to submit

## Assistant work recorded

- Inspected the existing project directory and source data pack.
- Re-ran `checker.py` against the supplied data pack. It processed 8 stations and 48,314 input rows and generated 14 flags.
- Re-ran the unit tests: 3 tests passed.
- Rechecked the S04 rainfall readings (11.0, 11.2 and 11.2 mm at 16:10, 16:20 and 16:30 UTC) and the S07 six-hour wind-speed medians (7.2 km/h before the change and 2.05 km/h after it).
- Updated `DECISIONS.md` as a candidate draft. Section 3 remains intentionally incomplete because a genuine AI error quote must be taken from the actual AI export.
- Finalised the README with run instructions, implemented checks, current-pack findings, assumptions and limitations.
- Added this working record and instructions for adding complete, unedited AI platform exports.

## Verification commands run

```bash
python checker.py /path/to/ridgeline_data_pack
python -m unittest discover -s tests -v
```

## Key evidence discussed

- S04 rainfall: 11.0, 11.2 and 11.2 mm per 10-minute interval at 16:10–16:30 UTC on 2 April 2025. The maintenance notebook reports a blocked funnel and clean-out “around 10”; interpreting this as Mountain Daylight Time is an assumption that must be disclosed.
- S07 wind: six-hour median of 7.2 km/h before the detected transition and 2.05 km/h after it; the maintenance notebook records a different-brand anemometer installation on 26 March.
- S03 temperature: four extreme/sensor-limit values and 481 consecutive readings at 6.5°C over an 80-hour period.

---

**Candidate reminder:** Add the original complete AI conversation exports alongside this working record. This file alone does not satisfy the assignment's complete-export requirement.
