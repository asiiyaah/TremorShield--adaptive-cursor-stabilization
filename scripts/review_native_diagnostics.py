"""Summarize passive diagnostic logs without printing raw mouse coordinates."""
import argparse
from collections import Counter
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def read_records(path):
    data = Path(path).read_bytes()
    encoding = "utf-16" if data.startswith((b"\xff\xfe", b"\xfe\xff")) else "utf-8-sig"
    return [json.loads(line) for line in data.decode(encoding).splitlines() if line.strip()]


def summarize(path, schema):
    records = read_records(path)
    events = [r for r in records if "event" in r]
    vectors = [r for r in records if "values" in r]
    summaries = [r for r in records if "elapsed_s" in r]
    geometry = next((r["geometry"] for r in records if "geometry" in r), None)
    errors = []
    active = geometry
    for r in records:
        if "geometry" in r:
            active = r["geometry"]
        if "event" in r and r.get("frame") == "virtual" and r.get("experimental_fraction") and active:
            rect = active["topology"]["virtual"]
            x, y = r["experimental_fraction"]
            errors.append(max(abs(x-(r["x"]-rect["left"])/rect["width"]),
                              abs(y-(r["y"]-rect["top"])/rect["height"])))
    durations, doubles = [], []
    nonfinite = 0
    for r in vectors:
        names, values = r["names"], r["values"]
        nonfinite += sum(v is None or not math.isfinite(v) for v in values)
        if "window_duration_sec" in names and len(values) == len(names):
            durations.append(values[names.index("window_duration_sec")])
        if "n_double_click_events" in names and len(values) == len(names):
            doubles.append(values[names.index("n_double_click_events")])
    ages = [r["seconds_since_last_event"] for r in summaries
            if r.get("seconds_since_last_event") is not None]
    return {
        "file": Path(path).name, "geometry": geometry,
        "hook_pm_v2": next((r.get("hook_pm_v2") for r in records if "geometry" in r), None),
        "event_records": len(events), "event_kinds": dict(Counter(r["event"] for r in events)),
        "held_moves": sum(r["event"] == "move" and bool(r.get("buttons")) for r in events),
        "candidate_double_clicks": sum(bool(r.get("candidate_double")) for r in events),
        "timestamp_order_violations": sum(b["timestamp_s"] <= a["timestamp_s"]
                                          for a, b in zip(events, events[1:])),
        "virtual_fraction_checks": len(errors), "max_fraction_error": max(errors, default=None),
        "summaries": len(summaries), "last_summary": summaries[-1] if summaries else None,
        "negative_age_summaries": sum(x < 0 for x in ages), "minimum_age_s": min(ages, default=None),
        "max_dropped": max((r["dropped"] for r in summaries), default=None),
        "vectors": len(vectors), "lengths": dict(Counter(len(r["values"]) for r in vectors)),
        "canonical_order": all(r["names"] == schema for r in vectors) if vectors else None,
        "nonfinite_values": nonfinite, "double_click_feature_values": dict(Counter(doubles)),
        "duration_range_s": [min(durations), max(durations)] if durations else None,
        "max_vector_end_gap_s": max((b["end_s"]-a["end_s"] for a, b in zip(vectors, vectors[1:])),
                                    default=None),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("files", nargs="*", type=Path,
                        default=[ROOT / n for n in ("geometry.txt", "events.txt", "vectors.txt")])
    args = parser.parse_args()
    schema = json.loads((ROOT / "05_ML_MODELS/models/feature_columns.json").read_text(encoding="utf-8"))
    print(json.dumps([summarize(p, schema) for p in args.files], indent=2))


if __name__ == "__main__":
    main()
