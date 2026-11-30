#!/usr/bin/env python3
"""Evidence-led quality checker for the Aeron/Ridgeline station data pack.

Usage: python checker.py /path/to/data_pack
Writes flags.csv to the current working directory.
Only Python's standard library is required.
"""
from __future__ import annotations
import argparse
import csv
import math
import re
import sys
from collections import defaultdict
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional, Tuple

TIME_FORMAT = "%Y-%m-%d %H:%M"
EXPECTED_COLUMNS = {
    "temp_c", "rh_pct", "pressure_hpa", "wind_kmh",
    "wind_dir_deg", "rain_mm", "ghi_wm2"
}
BOUNDS = {
    # Deliberately broad engineering bounds; not climatological cut-offs.
    "temp_c": (-40.0, 60.0),
    "rh_pct": (0.0, 100.0),
    "pressure_hpa": (300.0, 1100.0),
    "wind_kmh": (0.0, 200.0),
    "wind_dir_deg": (0.0, 360.0),
    "rain_mm": (0.0, 500.0),
    "ghi_wm2": (0.0, 1600.0),
}


def parse_time(value: str) -> Optional[datetime]:
    value = (value or "").strip()
    for fmt in (TIME_FORMAT, "%Y-%m-%d %H:%M:%S"):
        try:
            return datetime.strptime(value, fmt)
        except ValueError:
            pass
    return None


def stamp(value: Optional[datetime]) -> str:
    return value.strftime(TIME_FORMAT) if value else ""


def read_csv(path: Path) -> Tuple[List[str], List[dict]]:
    with path.open("r", newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle)
        if not reader.fieldnames:
            raise ValueError(f"No CSV header found: {path}")
        return list(reader.fieldnames), list(reader)


def as_float(value: object) -> Optional[float]:
    try:
        if value is None or str(value).strip() == "":
            return None
        number = float(value)
        return number if math.isfinite(number) else None
    except (TypeError, ValueError):
        return None


def add_flag(flags: list, station: str, channel: str,
             start: Optional[datetime], end: Optional[datetime],
             issue: str, action: str, note: str) -> None:
    flags.append({
        "station_id": station,
        "channel": channel,
        "start_utc": stamp(start),
        "end_utc": stamp(end),
        "issue": issue,
        "action": action,
        "note": note,
    })


def contiguous_ranges(times: List[datetime], interval: timedelta, max_gap: Optional[timedelta] = None) -> List[Tuple[datetime, datetime]]:
    if not times:
        return []
    ordered = sorted(set(times))
    allowed_gap = max_gap or interval
    ranges = []
    start = previous = ordered[0]
    for current in ordered[1:]:
        if current - previous > allowed_gap:
            ranges.append((start, previous))
            start = current
        previous = current
    ranges.append((start, previous))
    return ranges


def longest_constant_runs(rows: List[dict], channel: str, interval_min: int,
                          min_hours: float = 12.0) -> List[Tuple[datetime, datetime, str, int]]:
    """Find long exact-value runs; rain and night-time GHI are not passed here."""
    valid = []
    for row in rows:
        t = row.get("_time")
        v = row.get(channel)
        if t is not None and v is not None:
            valid.append((t, str(v).strip()))
    valid.sort(key=lambda x: x[0])
    if not valid:
        return []
    out = []
    start_t, previous_t = valid[0][0], valid[0][0]
    value = valid[0][1]
    count = 1
    for t, current_value in valid[1:]:
        if current_value == value and t - previous_t == timedelta(minutes=interval_min):
            count += 1
            previous_t = t
        else:
            duration_hours = (previous_t - start_t).total_seconds() / 3600
            if duration_hours >= min_hours:
                out.append((start_t, previous_t, value, count))
            start_t = previous_t = t
            value = current_value
            count = 1
    duration_hours = (previous_t - start_t).total_seconds() / 3600
    if duration_hours >= min_hours:
        out.append((start_t, previous_t, value, count))
    return out

#quality assessment for each weather station. [MAIN]
def analyse_station(station: str, rows: List[dict], columns: List[str],
                    interval_min: int, network_start: datetime,
                    network_end: datetime, flags: list, maintenance_text: str) -> dict:
    interval = timedelta(minutes=interval_min)
    parsed = []
    bad_timestamp_rows = 0
    for source in rows:
        row = dict(source)
        row["_time"] = parse_time(row.get("timestamp_utc", ""))
        if row["_time"] is None:
            bad_timestamp_rows += 1
        parsed.append(row)
    good = [r for r in parsed if r["_time"] is not None]
    good.sort(key=lambda r: r["_time"])
    times = [r["_time"] for r in good]
    if not good:
        add_flag(flags, station, "metadata", None, None, "unreadable timestamps", "exclude",
                 "No parseable timestamp_utc values were found; station cannot be placed on the network timeline.")
        return {"rows": len(rows), "unique": 0, "coverage": 0.0, "issues": 1}

    if bad_timestamp_rows:
        add_flag(flags, station, "metadata", None, None, "invalid timestamps", "exclude",
                 f"{bad_timestamp_rows} row(s) have timestamps outside the supported YYYY-MM-DD HH:MM format.")

    missing_columns = sorted(EXPECTED_COLUMNS - set(columns))
    if missing_columns:
        add_flag(flags, station, "metadata", good[0]["_time"],
                 good[-1]["_time"], "missing required channel columns", "exclude",
                 "Required channel column(s) absent: " + ", ".join(missing_columns) + ".")
    for channel in EXPECTED_COLUMNS.intersection(columns):
        missing_times = [r["_time"] for r in good if as_float(r.get(channel)) is None]
        if missing_times:
            for start, end in contiguous_ranges(missing_times, interval, max_gap=timedelta(hours=1)):
                add_flag(flags, station, channel, start, end, "missing or non-numeric channel values", "exclude",
                         f"{len([t for t in missing_times if start <= t <= end])} reading(s) are blank or non-numeric; exclude affected records for this channel.")

    # Duplicate timestamps: exact duplicate payloads can be safely deduplicated;
    # conflicting payloads cannot be ordered or reconciled from the pack alone.
    by_time = defaultdict(list)
    for row in good:
        by_time[row["_time"]].append(row)
    duplicate_times = [t for t, group in by_time.items() if len(group) > 1]
    if duplicate_times:
        exact_times, conflicting_times = [], []
        for t in duplicate_times:
            group = by_time[t]
            payloads = [{k: v for k, v in r.items() if k not in ("_time", "timestamp_utc")} for r in group]
            if all(p == payloads[0] for p in payloads[1:]):
                exact_times.append(t)
            else:
                conflicting_times.append(t)
        for start, end in contiguous_ranges(exact_times, interval):
            add_flag(flags, station, "all", start, end, "exact duplicate records", "correct",
                     "Rows share timestamps and identical channel values; retain one copy per timestamp and preserve the originals separately.")
        for start, end in contiguous_ranges(conflicting_times, interval):
            add_flag(flags, station, "all", start, end, "conflicting duplicate timestamps", "exclude",
                     "Multiple rows share each timestamp but contain different measurements; the correct ordering/time assignment cannot be established from this pack.")

    unique_times = sorted(set(times))
    # Internal missing intervals.
    for previous, current in zip(unique_times, unique_times[1:]):
        delta = current - previous
        if delta > interval:
            missing_count = int(delta.total_seconds() // interval.total_seconds()) - 1
            if missing_count > 0:
                add_flag(flags, station, "all", previous + interval, current - interval,
                         "missing observations", "exclude",
                         f"Expected {interval_min}-minute cadence; {missing_count} timestamp(s) are absent between adjacent records.")
    # Leading/trailing coverage relative to the network's observed span.
    if unique_times[0] > network_start:
        count = int((unique_times[0] - network_start).total_seconds() // interval.total_seconds())
        if count > 0:
            add_flag(flags, station, "all", network_start, unique_times[0] - interval,
                     "missing leading coverage", "exclude",
                     f"Station starts {count} expected interval(s) after the earliest timestamp in the network.")
    if unique_times[-1] < network_end:
        count = int((network_end - unique_times[-1]).total_seconds() // interval.total_seconds())
        if count > 0:
            add_flag(flags, station, "all", unique_times[-1] + interval, network_end,
                     "missing trailing coverage", "exclude",
                     f"Station ends {count} expected interval(s) before the latest timestamp in the network.")

    # Broad physical/range checks. Exact boundary values are treated as suspicious
    # for temperature because -40 C is a common sensor lower-limit/sentinel value.
    for channel in EXPECTED_COLUMNS.intersection(columns):
        low, high = BOUNDS[channel]
        invalid = []
        for row in good:
            value = as_float(row.get(channel))
            if value is None:
                continue
            is_bad = value < low or value > high
            if channel == "temp_c" and value == -40.0:
                is_bad = True
            if is_bad:
                invalid.append(row["_time"])
        if invalid:
            for start, end in contiguous_ranges(invalid, interval, max_gap=timedelta(hours=2)):
                if channel == "temp_c":
                    evidence = f"Observed temperature outside the broad accepted range {low:g} to {high:g} C, or at the -40 C lower-limit/sentinel value."
                elif channel == "rh_pct":
                    evidence = f"Observed relative humidity outside the physical range {low:g} to {high:g}%; values above 100% cannot represent physical relative humidity."
                else:
                    evidence = f"Observed value(s) outside the broad accepted range {low:g} to {high:g}."
                count_bad = sum(1 for t in invalid if start <= t <= end)
                add_flag(flags, station, channel, start, end, "out-of-range or sensor-limit value", "exclude", evidence + f" {count_bad} offending reading(s) in this episode; exclude only those readings and retain in-range observations between them.")

    # Long exact flatlines in continuously varying channels.
    for channel in ("temp_c", "rh_pct", "pressure_hpa", "wind_kmh"):
        if channel not in columns:
            continue
        for start, end, value, count in longest_constant_runs(good, channel, interval_min, min_hours=12):
            add_flag(flags, station, channel, start, end, "prolonged sensor flatline", "exclude",
                     f"{count} consecutive readings remain exactly {value}; a {((end-start).total_seconds()/3600):.1f}-hour flatline is inconsistent with a responsive outdoor sensor.")

    # A large pressure step is only escalated when a pressure-board replacement is
    # explicitly documented. We do not invent a correction without a reference.
    pressure_note = re.search(r"(\d{4}-\d{2}-\d{2}).*" + re.escape(station) + r".*pressure.*(?:board|sensor)|" + r"(\d{4}-\d{2}-\d{2}).*" + re.escape(station) + r".*(?:board|sensor).*pressure", maintenance_text, re.I)
    if "pressure_hpa" in columns and pressure_note:
        note_date_text = pressure_note.group(1) or pressure_note.group(2)
        note_date = datetime.strptime(note_date_text, "%Y-%m-%d")
        pressure = [(r["_time"], as_float(r.get("pressure_hpa"))) for r in good]
        pressure = [(t, v) for t, v in pressure if v is not None]
        step = None
        for (t0, v0), (t1, v1) in zip(pressure, pressure[1:]):
            if note_date <= t1 <= note_date + timedelta(days=2) and t1 - t0 == interval and abs(v1 - v0) >= 5.0:
                step = (t1, v0, v1)
                break
        if step:
            t, before, after = step
            add_flag(flags, station, "pressure_hpa", t, unique_times[-1], "pressure discontinuity after uncalibrated board swap", "exclude",
                     f"Pressure changes from {before:.1f} to {after:.1f} hPa in one 10-minute step; the maintenance log records an uncalibrated pressure-board replacement. No defensible correction offset is available.")

    # Rain spikes coincident with a documented clean-out are treated as disturbed
    # measurements, not as evidence of real precipitation.
    rain_note = re.search(r"\d{4}-\d{2}-\d{2}\s+" + re.escape(station) + r".*rain gauge.*(?:clean|clear)|\d{4}-\d{2}-\d{2}\s+" + re.escape(station) + r".*(?:clean|clear).*rain gauge", maintenance_text, re.I)
    if "rain_mm" in columns and rain_note:
        rain_events = []
        for row in good:
            value = as_float(row.get("rain_mm"))
            if value is not None and value >= 10.0:
                rain_events.append(row["_time"])
        if rain_events:
            for start, end in contiguous_ranges(rain_events, interval):
                add_flag(flags, station, "rain_mm", start, end, "extreme rain-gauge reading during documented obstruction clean-out", "exclude",
                         "A 10+ mm/10-minute reading coincides with a maintenance note describing a blocked funnel and clean-out; treat this short event as disturbed until checked against an independent rain record.")

    # Persistent wind-speed collapse after a documented anemometer replacement.
    wind_note = re.search(r"(\d{4}-\d{2}-\d{2})\s+" + re.escape(station) + r".*anemometer.*(?:fit|replac)|" + r"(\d{4}-\d{2}-\d{2})\s+" + re.escape(station) + r".*(?:fit|replac).*anemometer", maintenance_text, re.I)
    if "wind_kmh" in columns and wind_note:
        wind_date_text = wind_note.group(1) or wind_note.group(2)
        wind_date = datetime.strptime(wind_date_text, "%Y-%m-%d")
        values = [(r["_time"], as_float(r.get("wind_kmh"))) for r in good]
        values = [(t, v) for t, v in values if v is not None]
        shift_time = None
        # Compare six-hour windows around candidate change points. A sharp drop
        # must persist for three days; the maintenance date constrains the search.
        for idx in range(36, max(36, len(values) - 468)):
            t, current_speed = values[idx]
            if t < wind_date or t > wind_date + timedelta(days=2):
                continue
            before = [v for _, v in values[idx-36:idx]]
            after = [v for _, v in values[idx:idx+36]]
            later = [v for _, v in values[idx+36:idx+468]]
            if len(before) >= 30 and len(after) >= 30 and len(later) >= 300:
                before_sorted, after_sorted, later_sorted = sorted(before), sorted(after), sorted(later)
                med_before = before_sorted[len(before_sorted)//2]
                med_after = after_sorted[len(after_sorted)//2]
                med_later = later_sorted[len(later_sorted)//2]
                sustained_low = all(v < med_before * 0.5 for _, v in values[idx:idx+18])
                if (med_before >= 5.0 and current_speed < med_before * 0.4 and sustained_low
                        and med_after < med_before * 0.5 and med_later < med_before * 0.5):
                    shift_time = t
                    break
        if shift_time:
            add_flag(flags, station, "wind_kmh", shift_time, unique_times[-1], "persistent wind-speed level shift after anemometer replacement", "exclude",
                     "A six-hour median falls by more than 50% versus the preceding six hours and remains depressed for three days; the maintenance log records a different-brand anemometer installation. Verify model-specific calibration before using these speeds.")

    coverage = len(unique_times) / max(1, int((network_end-network_start).total_seconds() // interval.total_seconds()) + 1)
    return {"rows": len(rows), "unique": len(unique_times), "coverage": min(1.0, coverage), "issues": 0}


def main() -> int:
    parser = argparse.ArgumentParser(description="Check a Ridgeline/Aeron weather-station data pack and write flags.csv.")
    parser.add_argument("data_pack", help="Folder containing stations.csv, data/, gps/ and maintenance_log.md")
    args = parser.parse_args()
    root = Path(args.data_pack).expanduser().resolve()
    station_file = root / "stations.csv"
    data_dir = root / "data"
    if not station_file.is_file() or not data_dir.is_dir():
        print("ERROR: expected stations.csv and data/ inside the supplied folder.", file=sys.stderr)
        return 2

    station_fields, stations = read_csv(station_file)
    if "station_id" not in station_fields:
        print("ERROR: stations.csv must contain station_id.", file=sys.stderr)
        return 2
    maintenance_path = root / "maintenance_log.md"
    maintenance_text = maintenance_path.read_text(encoding="utf-8", errors="replace") if maintenance_path.exists() else ""

    loaded = {}
    all_times = []
    for meta in stations:
        sid = (meta.get("station_id") or "").strip()
        if not sid:
            continue
        path = data_dir / f"{sid}.csv"
        if not path.is_file():
            print(f"WARNING: missing data file for {sid}: {path}", file=sys.stderr)
            continue
        columns, rows = read_csv(path)
        if "timestamp_utc" not in columns:
            print(f"WARNING: {sid} has no timestamp_utc column; skipping.", file=sys.stderr)
            continue
        interval = int(float(meta.get("logger_interval_min") or 10))
        loaded[sid] = (rows, columns, interval)
        for row in rows:
            t = parse_time(row.get("timestamp_utc", ""))
            if t:
                all_times.append(t)
    if not all_times:
        print("ERROR: no parseable station timestamps found.", file=sys.stderr)
        return 2

    network_start, network_end = min(all_times), max(all_times)
    flags = []
    summary = {}
    for sid, (rows, columns, interval) in loaded.items():
        summary[sid] = analyse_station(sid, rows, columns, interval,
                                       network_start, network_end, flags,
                                       maintenance_text)

    # GPS integrity: flag only multi-hour invalid-fix runs or large gaps. Isolated
    # V fixes are retained as transient receiver conditions, not discarded.
    gps_dir = root / "gps"
    if gps_dir.is_dir():
        for sid in loaded:
            path = gps_dir / f"{sid}.nmea"
            if not path.exists():
                continue
            gps_rows = []
            for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
                parts = line.split(",")
                outer = parse_time(parts[0]) if parts else None
                if not outer or len(parts) < 4:
                    continue
                sentence = parts[1].strip() if len(parts) > 1 else ""
                if sentence.endswith("GPRMC"):
                    status = parts[3].strip() if len(parts) > 3 else ""
                    gps_rows.append((outer, status))
            gps_times = sorted(t for t, _ in gps_rows)
            for previous, current in zip(gps_times, gps_times[1:]):
                if current - previous > timedelta(hours=3):
                    add_flag(flags, sid, "metadata", previous + timedelta(hours=1), current - timedelta(hours=1),
                             "GPS sentence gap", "exclude",
                             "Hourly RMC records are absent for more than three hours; GPS cannot corroborate logger time/position during this interval.")
            invalid_times = [t for t, status in gps_rows if status == "V"]
            # Only consecutive invalid hourly fixes lasting >= 3 hours.
            for start, end in contiguous_ranges(invalid_times, timedelta(hours=1)):
                duration = (end-start).total_seconds()/3600
                if duration >= 2:
                    add_flag(flags, sid, "metadata", start, end, "GPS receiver invalid-fix run", "exclude",
                             "RMC status is V for consecutive hourly fixes; do not rely on GPS position/time during this interval.")

    # Stable sort makes output deterministic and easy to review.
    flags.sort(key=lambda f: (f["station_id"], f["start_utc"], f["channel"], f["issue"]))
    output = Path.cwd() / "flags.csv"
    fieldnames = ["station_id", "channel", "start_utc", "end_utc", "issue", "action", "note"]
    with output.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(flags)

    print(f"Checked {len(loaded)} station(s), {sum(v['rows'] for v in summary.values())} input rows.")
    print(f"Observed network window: {stamp(network_start)} to {stamp(network_end)} UTC")
    print(f"Wrote {len(flags)} evidence-led flag(s) to {output}")
    for sid, info in summary.items():
        print(f"  {sid}: {info['rows']} rows, {info['unique']} unique timestamps, {info['coverage']:.1%} observed coverage")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
