"""Benchmark the authorized local forest without changing its artifact."""
import argparse
from collections import Counter
import json
from pathlib import Path
from queue import Empty, Full, Queue
import sys
from threading import Event, Thread
from time import perf_counter, process_time, sleep
import warnings

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "07_DESKTOP_APPLICATION/src"))

from tremorshield_desktop.services.local_model import LocalRFManager
from tremorshield_desktop.services.ml_contract import FEATURE_COLUMNS_V1, FeatureVector
from tremorshield_desktop.services.sklearn_backend import SklearnPipelineBackend


def statistics(values):
    import numpy as np
    if not values:
        return None
    return dict(mean=float(np.mean(values)), median=float(np.median(values)),
                p95=float(np.percentile(values, 95)), max=float(max(values)))


def benchmark(backend, rows, jobs, seconds, cadence):
    forest = backend._pipeline.steps[-1][1]
    forest.set_params(n_jobs=jobs)
    queue = Queue(maxsize=1)
    done = Event()
    counts = Counter()
    latency, wait, age, errors = [], [], [], []

    def worker():
        while not done.is_set() or not queue.empty():
            try:
                index, submitted = queue.get(timeout=.05)
            except Empty:
                continue
            start = perf_counter()
            wait.append(start - submitted)
            try:
                backend.predict(FeatureVector("1.0.0", submitted, rows[index % len(rows)]))
            except Exception as exc:
                errors.append(str(exc))
                break
            end = perf_counter()
            latency.append(end - start)
            age.append(end - submitted)
            counts["completed"] += 1
            counts["expired" if end - submitted >= .5 else "fresh"] += 1

    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        start, cpu = perf_counter(), process_time()
        thread = Thread(target=worker, daemon=True)
        thread.start()
        index = 0
        while perf_counter() < start + seconds:
            due = start + index * cadence
            if due >= start + seconds:
                break
            sleep(max(0, due - perf_counter()))
            item = (index, perf_counter())
            try:
                queue.put_nowait(item)
            except Full:
                try:
                    queue.get_nowait()
                    counts["replaced"] += 1
                except Empty:
                    pass
                queue.put_nowait(item)
            counts["submitted"] += 1
            index += 1
        done.set()
        thread.join(30)
        elapsed, cpu_used = perf_counter() - start, process_time() - cpu
        warning_counts = Counter(str(w.message) for w in caught)
    if thread.is_alive() or errors:
        raise RuntimeError(f"Benchmark worker failed or did not stop: {errors}")
    return dict(jobs=jobs, elapsed_s=elapsed, cpu_seconds=cpu_used,
                cpu_percent_one_core=100 * cpu_used / elapsed,
                counts=dict(counts), replacement_rate=counts["replaced"] / max(1, counts["submitted"]),
                latency_s=statistics(latency), queue_wait_s=statistics(wait),
                prediction_age_s=statistics(age), warnings=dict(warning_counts))


def evaluate(backend, data, selected):
    import numpy as np
    import pandas as pd
    from sklearn.metrics import accuracy_score, balanced_accuracy_score, f1_score
    forest = backend._pipeline.steps[-1][1]
    original = forest.n_jobs
    labels = backend._pipeline.classes_
    predictions = []
    max_error = 0.0
    for start in range(0, len(data), 2048):
        frame = data.iloc[start:start + 2048].loc[:, list(FEATURE_COLUMNS_V1)]
        forest.set_params(n_jobs=original)
        reference = backend._pipeline.predict_proba(frame)
        forest.set_params(n_jobs=selected)
        actual = backend._pipeline.predict_proba(frame)
        max_error = max(max_error, float(np.max(np.abs(reference - actual))))
        if not np.allclose(reference, actual, rtol=1e-12, atol=1e-12):
            raise RuntimeError("Probability parity failed.")
        if not np.array_equal(reference.argmax(axis=1), actual.argmax(axis=1)):
            raise RuntimeError("Prediction parity failed.")
        predictions.extend(labels[actual.argmax(axis=1)])
    truth = data["label"].str.lower()
    predicted = [str(x).lower() for x in predictions]
    return dict(rows=len(data), max_probability_difference=max_error,
                accuracy=accuracy_score(truth, predicted),
                balanced_accuracy=balanced_accuracy_score(truth, predicted),
                macro_f1=f1_score(truth, predicted, average="macro"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seconds", type=float, default=4)
    parser.add_argument("--cadence", type=float, default=.1)
    parser.add_argument("--jobs", type=int, nargs="+", default=[-1, 1, 2, 4])
    parser.add_argument("--full-evaluation", type=int, metavar="JOBS")
    args = parser.parse_args()
    if not 0 < args.seconds < float("inf") or not 0 < args.cadence < float("inf") or any(j not in (-1, 1, 2, 4) for j in args.jobs):
        parser.error("Use a positive duration and jobs from -1, 1, 2, 4.")
    if args.full_evaluation is not None and args.full_evaluation not in (-1, 1, 2, 4):
        parser.error("Unsupported evaluation job count.")
    import pandas as pd
    data = pd.read_csv(ROOT / "05_ML_MODELS/data/windows/actual_final_windows/test_ml_features.csv")
    rows = [tuple(map(float, row)) for row in data.loc[:, list(FEATURE_COLUMNS_V1)].head(100).to_numpy()]
    manager = LocalRFManager()
    backend = SklearnPipelineBackend(manager, forest_jobs=None)
    backend.load(manager.bundle_for_verified_load(Event()))
    forest = backend._pipeline.steps[-1][1]
    original = forest.n_jobs
    try:
        results = [benchmark(backend, rows, jobs, args.seconds, args.cadence) for jobs in args.jobs]
        result = dict(original_jobs=original, cadence_s=args.cadence, results=results)
        if args.full_evaluation is not None:
            forest.set_params(n_jobs=original)
            result["evaluation"] = evaluate(backend, data, args.full_evaluation)
        print(json.dumps(result, indent=2))
    finally:
        forest.set_params(n_jobs=original)
        backend.close()


if __name__ == "__main__":
    main()
