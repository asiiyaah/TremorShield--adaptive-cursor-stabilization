"""PyInstaller entry point that preserves the desktop package context."""

import json
from pathlib import Path
import sys
from threading import Event
import traceback


def packaging_model_check(report_path):
    """Verify the bundled model and feature contract without starting mouse I/O."""
    report = {}
    try:
        from tremorshield_desktop.services import live_features
        from tremorshield_desktop.services.local_model import LocalRFManager
        from tremorshield_desktop.services.ml_contract import FEATURE_COLUMNS_V1, FeatureVector
        from tremorshield_desktop.services.sklearn_backend import SklearnPipelineBackend
        from time import perf_counter

        manager = LocalRFManager()
        backend = SklearnPipelineBackend(manager)
        try:
            started = perf_counter()
            backend.load(manager.bundle_for_verified_load(Event()))
            prediction = backend.predict(FeatureVector("1.0.0", perf_counter(), (0.0,) * 46))
            report.update(ok=True, model_path=str(manager.path), model_sha256=manager.deployment.fingerprint,
                          feature_count=len(FEATURE_COLUMNS_V1),
                          schema_version=live_features._schema.feature_schema_version,
                          prediction=prediction.label, confidence=prediction.confidence,
                          load_and_predict_s=perf_counter() - started)
        finally:
            backend.close()
    except Exception:
        report.update(ok=False, error=traceback.format_exc())
    Path(report_path).write_text(json.dumps(report, indent=2), encoding="utf-8")
    return 0 if report.get("ok") else 1


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--packaging-model-check":
        raise SystemExit(packaging_model_check(sys.argv[2]))
    from tremorshield_desktop.application import main
    raise SystemExit(main())
