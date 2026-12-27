"""Summarize a local TremorShield motion trace without modifying it."""
import argparse
from collections import Counter
import json
import math
from pathlib import Path
from statistics import median


def summarize(path):
    with Path(path).open(encoding="utf-8") as stream:
        metadata = json.loads(next(stream))
        rows = [json.loads(line) for line in stream if line.strip()]
    workers = [r for r in rows if r.get("stage") == "worker"]
    intervals = [r["actual_dt_s"] * 1000 for r in workers if r.get("actual_dt_s") is not None]
    previous = None
    opposed = []
    for row in workers:
        output = row.get("final_injected")
        if output is None:
            continue
        if previous is not None:
            raw = [row["raw"][i] - previous[i] for i in (0, 1)]
            move = [output[i] - previous[i] for i in (0, 1)]
            if sum(a*b for a, b in zip(raw, move)) < 0:
                opposed.append({"sequence": row["sequence"], "output_step_px": round(math.hypot(*move), 2),
                                "raw_step_px": round(math.hypot(*raw), 2),
                                "dt_ms": round((row.get("actual_dt_s") or 0)*1000, 2)})
        previous = output
    return {"metadata": metadata, "stages": dict(Counter(r.get("stage", "boundary") for r in rows)),
            "decisions": dict(Counter(r.get("decision") for r in workers)),
            "worker_dt_median_ms": round(median(intervals), 3) if intervals else None,
            "subminimum_intervals": sum(0 < dt < 1 for dt in intervals),
            "opposed_steps": len(opposed),
            "largest_opposed_steps": sorted(opposed, key=lambda r: r["output_step_px"], reverse=True)[:8],
            "processing_ms_recorded": sum(r.get("processing_ms") is not None for r in workers)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("trace")
    print(json.dumps(summarize(parser.parse_args().trace), indent=2))
