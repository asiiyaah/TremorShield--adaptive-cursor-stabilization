from __future__ import annotations

import hashlib
import math
from pathlib import Path
import sys
import tempfile
from threading import Event
from time import perf_counter, sleep
import unittest
from unittest import mock

DESKTOP_SRC = Path(__file__).resolve().parents[1] / "src"
REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(DESKTOP_SRC))
sys.path.insert(0, str(REPO_ROOT / "06_ADAPTIVE_KALMAN_FILTER" / "src"))

from tremorshield_desktop.runtime_factory import DesktopFilterPipeline  # noqa: E402
from tremorshield_desktop.services.inference_service import (  # noqa: E402
    AsyncInferenceService,
    InferenceState,
)
from tremorshield_desktop.services.ml_contract import (  # noqa: E402
    CANONICAL_CLASS_LABELS,
    FEATURE_COLUMNS_V1,
    FeatureVector,
    InferencePrediction,
    ModelDeploymentConfig,
    ModelIntegrityError,
    ModelUnavailableError,
    TrustedArtifact,
)
from tremorshield_desktop.services.model_manager import (  # noqa: E402
    ModelManager,
    ModelStatus,
)
from tremorshield_desktop.services.model_config import MODEL_DEPLOYMENT_CONFIG  # noqa: E402
from tremorshield_desktop.services.prediction_adapter import PredictionAdapter  # noqa: E402
from tremorshield_filter import FilterParameters, MouseSample  # noqa: E402


MODEL_BYTES = b"test-only fake model bytes; never deserialized"
FEATURE_FILE = b'["feature-a"]'
METADATA_FILE = b'{"model_version":"fixture"}'


def make_deployment(*, version="test-1", revision="a" * 40):
    contents = {
        "bundles/test-model.bin": MODEL_BYTES,
        "metadata/feature-schema.json": FEATURE_FILE,
        "metadata/model.json": METADATA_FILE,
    }
    artifacts = tuple(
        TrustedArtifact(name, hashlib.sha256(data).hexdigest())
        for name, data in contents.items()
    )
    config = ModelDeploymentConfig(
        repository_id="test-owner/test-model",
        revision=revision,
        model_version=version,
        feature_schema_version="schema-test-1",
        artifact_filename="bundles/test-model.bin",
        trusted_artifacts=artifacts,
        supported_python="3.12",
        dependency_versions=(("fake-backend", "test-only"),),
    )
    return config, contents


class FakeDownloader:
    def __init__(self, contents, *, failure=None, wrong_file=None):
        self.contents = dict(contents)
        self.failure = failure
        self.wrong_file = wrong_file
        self.calls = []

    def download_file(self, repository_id, revision, filename, destination, *, progress=None, cancel_event=None):
        self.calls.append((repository_id, revision, filename))
        data = self.contents[filename]
        if progress is not None:
            progress(len(data), len(data))
        if self.failure is not None:
            destination.write_bytes(data[:5])
            raise self.failure
        if filename == self.wrong_file:
            data = data + b"corrupt"
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(data)


def feature(t=10.0, value=0.0):
    return FeatureVector("schema-test-1", t, tuple([value] * len(FEATURE_COLUMNS_V1)))


def wait_for(predicate, timeout=1.0):
    deadline = perf_counter() + timeout
    while perf_counter() < deadline:
        if predicate():
            return True
        sleep(0.005)
    return predicate()


class ModelManagerTests(unittest.TestCase):
    def test_release_model_configuration_is_unset_until_approved(self):
        self.assertIsNone(MODEL_DEPLOYMENT_CONFIG)
        manager = ModelManager(MODEL_DEPLOYMENT_CONFIG)
        self.assertEqual(manager.snapshot.status, ModelStatus.NOT_CONFIGURED)
        with self.assertRaises(ModelUnavailableError):
            manager.prepare(allow_download=False)
        self.assertEqual(manager.snapshot.status, ModelStatus.NOT_CONFIGURED)

    def test_artifact_integrity_checks_report_verifying_lifecycle_state(self):
        deployment, contents = make_deployment()
        with tempfile.TemporaryDirectory() as directory:
            manager = ModelManager(deployment, model_directory=directory, downloader=FakeDownloader(contents))
            observed = []
            original_verify = manager._verify_artifact

            def record_verify(path, artifact):
                observed.append(manager.snapshot.status)
                return original_verify(path, artifact)

            manager._verify_artifact = record_verify
            manager.prepare()

        self.assertTrue(observed)
        self.assertTrue(all(status == ModelStatus.VERIFYING for status in observed))

    def test_deployment_requires_pinned_revision_and_safe_relative_artifacts(self):
        with self.assertRaises(ValueError):
            TrustedArtifact("../model.bin", hashlib.sha256(b"x").hexdigest())
        deployment, _contents = make_deployment()
        with self.assertRaises(ValueError):
            ModelDeploymentConfig(
                repository_id=deployment.repository_id,
                revision="main",
                model_version=deployment.model_version,
                feature_schema_version=deployment.feature_schema_version,
                artifact_filename=deployment.artifact_filename,
                trusted_artifacts=deployment.trusted_artifacts,
                supported_python=deployment.supported_python,
            )
        with self.assertRaisesRegex(ValueError, "supported_labels"):
            ModelDeploymentConfig(
                repository_id=deployment.repository_id,
                revision=deployment.revision,
                model_version=deployment.model_version,
                feature_schema_version=deployment.feature_schema_version,
                artifact_filename=deployment.artifact_filename,
                trusted_artifacts=deployment.trusted_artifacts,
                supported_python=deployment.supported_python,
                supported_labels=("navigation", "made_up"),
            )

    def test_first_download_verifies_and_caches_all_trusted_files(self):
        deployment, contents = make_deployment()
        with tempfile.TemporaryDirectory() as directory:
            downloader = FakeDownloader(contents)
            manager = ModelManager(deployment, model_directory=directory, downloader=downloader)
            progress = []
            bundle = manager.prepare(progress=lambda received, total: progress.append((received, total)))
            self.assertEqual(Path(bundle.artifact_path).read_bytes(), MODEL_BYTES)
            self.assertTrue(Path(bundle.artifact_path).is_relative_to(Path(directory)))
            self.assertEqual(manager.snapshot.status, ModelStatus.READY)
            self.assertEqual(len(downloader.calls), len(contents))
            self.assertTrue(progress)
            self.assertTrue((Path(bundle.directory) / ".tremorshield-deployment.json").is_file())

    def test_compatible_cache_is_reused_without_network(self):
        deployment, contents = make_deployment()
        with tempfile.TemporaryDirectory() as directory:
            first_downloader = FakeDownloader(contents)
            first = ModelManager(deployment, model_directory=directory, downloader=first_downloader)
            cached = first.prepare()
            second_downloader = FakeDownloader(contents, failure=AssertionError("cache should be used"))
            second = ModelManager(deployment, model_directory=directory, downloader=second_downloader)
            reused = second.prepare(allow_download=False)
            self.assertEqual(reused, cached)
            self.assertEqual(second_downloader.calls, [])
            self.assertEqual(second.snapshot.status, ModelStatus.READY)

    def test_corrupt_cache_fails_closed_and_is_not_overwritten(self):
        deployment, contents = make_deployment()
        with tempfile.TemporaryDirectory() as directory:
            manager = ModelManager(deployment, model_directory=directory, downloader=FakeDownloader(contents))
            bundle = manager.prepare()
            path = Path(bundle.artifact_path)
            path.write_bytes(b"corrupt")
            with self.assertRaises(ModelIntegrityError):
                manager.prepare()
            self.assertEqual(path.read_bytes(), b"corrupt")
            self.assertEqual(manager.snapshot.status, ModelStatus.VERIFICATION_FAILED)

    def test_download_hash_mismatch_does_not_publish_cache(self):
        deployment, contents = make_deployment()
        with tempfile.TemporaryDirectory() as directory:
            downloader = FakeDownloader(contents, wrong_file="bundles/test-model.bin")
            manager = ModelManager(deployment, model_directory=directory, downloader=downloader)
            with self.assertRaisesRegex(ModelIntegrityError, "SHA-256"):
                manager.prepare()
            self.assertFalse(manager.cache_directory.exists())
            self.assertEqual(manager.snapshot.status, ModelStatus.VERIFICATION_FAILED)
            self.assertEqual(list(Path(directory).glob(".tremorshield-staging-*")), [])

    def test_interrupted_download_leaves_no_loadable_partial_cache(self):
        deployment, contents = make_deployment()
        with tempfile.TemporaryDirectory() as directory:
            downloader = FakeDownloader(contents, failure=ConnectionError("interrupted"))
            manager = ModelManager(deployment, model_directory=directory, downloader=downloader)
            with self.assertRaisesRegex(ConnectionError, "interrupted"):
                manager.prepare()
            self.assertFalse(manager.cache_directory.exists())
            self.assertEqual(list(Path(directory).glob(".tremorshield-staging-*")), [])

    def test_download_failure_can_be_retried_without_losing_cache_state(self):
        deployment, contents = make_deployment()
        with tempfile.TemporaryDirectory() as directory:
            manager = ModelManager(
                deployment,
                model_directory=directory,
                downloader=FakeDownloader(contents, failure=ConnectionError("temporary network error")),
            )
            with self.assertRaises(ConnectionError):
                manager.prepare()
            manager.downloader = FakeDownloader(contents)
            bundle = manager.prepare()
            self.assertTrue(Path(bundle.artifact_path).is_file())
            self.assertEqual(manager.snapshot.status, ModelStatus.READY)

    def test_default_cache_directory_uses_roaming_appdata(self):
        from tremorshield_desktop.services.model_manager import default_model_directory

        with mock.patch.dict("os.environ", {"APPDATA": r"C:\Users\tester\AppData\Roaming"}):
            self.assertEqual(
                default_model_directory(),
                Path(r"C:\Users\tester\AppData\Roaming") / "TREMORSHIELD" / "models",
            )

    def test_offline_cache_reuse_and_offline_missing_model(self):
        deployment, contents = make_deployment()
        with tempfile.TemporaryDirectory() as directory:
            manager = ModelManager(deployment, model_directory=directory, downloader=FakeDownloader(contents))
            manager.prepare()
            offline = ModelManager(
                deployment,
                model_directory=directory,
                downloader=FakeDownloader(contents, failure=AssertionError("offline must not fetch")),
            )
            self.assertEqual(offline.prepare(allow_download=False).deployment, deployment)
            self.assertEqual(offline.snapshot.status, ModelStatus.READY)
            self.assertEqual(offline.snapshot.source, "offline_cache")

        with tempfile.TemporaryDirectory() as directory:
            offline = ModelManager(deployment, model_directory=directory, downloader=FakeDownloader(contents))
            with self.assertRaises(ModelUnavailableError):
                offline.prepare(allow_download=False)
            self.assertEqual(offline.snapshot.status, ModelStatus.NOT_DOWNLOADED)

    def test_explicit_model_update_keeps_previous_version(self):
        first_config, first_contents = make_deployment(version="model-1", revision="1" * 40)
        second_config, second_contents = make_deployment(version="model-2", revision="2" * 40)
        with tempfile.TemporaryDirectory() as directory:
            first = ModelManager(first_config, model_directory=directory, downloader=FakeDownloader(first_contents))
            first_bundle = first.prepare()
            second = ModelManager(second_config, model_directory=directory, downloader=FakeDownloader(second_contents))
            second.prepare()
            self.assertTrue(Path(first_bundle.directory).is_dir())
            self.assertTrue(second.cache_directory.is_dir())

    def test_missing_deployment_is_explicitly_not_configured(self):
        manager = ModelManager(None)
        self.assertEqual(manager.snapshot.status, ModelStatus.NOT_CONFIGURED)
        with self.assertRaises(ModelUnavailableError):
            manager.prepare()


class PredictionAdapterTests(unittest.TestCase):
    def setUp(self):
        self.adapter = PredictionAdapter(model_version="v1", feature_schema_version="schema-1")

    def prediction(self, label, sequence, observed=1.0, expiry=2.0, *, model="v1", schema="schema-1"):
        return InferencePrediction(label, sequence, observed, expiry, model, schema)

    def test_all_canonical_labels_normalize_and_publish(self):
        for sequence, label in enumerate(CANONICAL_CLASS_LABELS):
            self.adapter.reset()
            item = self.prediction(label.title(), sequence)
            self.assertTrue(self.adapter.publish(item, now_s=1.1))
            context = self.adapter.latest(1.2)
            self.assertEqual(context.label, label)
            self.assertEqual(context.prediction_sequence, sequence)

    def test_unknown_wrong_version_duplicate_and_conflicting_ids_rejected(self):
        self.assertFalse(self.adapter.publish(self.prediction("new-class", 1), now_s=1.1))
        self.assertEqual(self.adapter.status, "invalid_label")
        self.assertTrue(self.adapter.publish(self.prediction("navigation", 2), now_s=1.1))
        duplicate = self.prediction("Navigation", 2)
        self.assertFalse(self.adapter.publish(duplicate, now_s=1.2))
        self.assertEqual(self.adapter.status, "duplicate")
        conflict = self.prediction("dragging", 2)
        self.assertFalse(self.adapter.publish(conflict, now_s=1.2))
        self.assertEqual(self.adapter.status, "conflict")
        wrong_model = self.prediction("idle", 3, model="other")
        self.assertFalse(self.adapter.publish(wrong_model, now_s=1.3))
        self.assertEqual(self.adapter.status, "wrong_model")
        wrong_schema = self.prediction("idle", 3, schema="other-schema")
        self.assertFalse(self.adapter.publish(wrong_schema, now_s=1.3))
        self.assertEqual(self.adapter.status, "wrong_schema")

    def test_future_prediction_waits_until_its_observed_time(self):
        self.assertFalse(self.adapter.publish(self.prediction("idle", 1, observed=2.0, expiry=3.0), now_s=1.0))
        self.assertEqual(self.adapter.status, "future")
        self.assertIsNone(self.adapter.latest(1.5))
        self.assertEqual(self.adapter.latest(2.0).label, "idle")

    def test_stale_and_out_of_order_predictions_do_not_replace_current(self):
        self.assertTrue(self.adapter.publish(self.prediction("dragging", 5), now_s=1.1))
        self.assertIsNone(self.adapter.latest(2.0))
        self.assertEqual(self.adapter.status, "stale")
        self.assertFalse(self.adapter.publish(self.prediction("navigation", 4, 1.2, 3.0), now_s=1.3))
        self.assertEqual(self.adapter.status, "out_of_order")
        self.assertIsNone(self.adapter.latest(2.1))

    def test_invalid_monotonic_expiry_and_feature_records_reject(self):
        with self.assertRaises(ValueError):
            self.prediction("navigation", 1, 2.0, 2.0)
        with self.assertRaises(ValueError):
            FeatureVector("schema-1", 1.0, (1.0,))
        values = list([0.0] * len(FEATURE_COLUMNS_V1))
        values[0] = float("inf")
        with self.assertRaises(ValueError):
            FeatureVector("schema-1", 1.0, tuple(values))
        values[0] = float("nan")  # missing value is left to the fitted model pipeline
        self.assertTrue(math.isnan(FeatureVector("schema-1", 1.0, tuple(values)).values[0]))


class FakeBackend:
    def __init__(self, *, load_error=None, prediction_error=None, blocked=False):
        self.load_error = load_error
        self.prediction_error = prediction_error
        self.blocked = blocked
        self.loaded = Event()
        self.entered_predict = Event()
        self.release_predict = Event()
        self.closed = Event()
        self.load_thread_id = None
        self.predicted = []
        self.sequence = 0

    def load(self, bundle):
        self.load_thread_id = __import__("threading").get_ident()
        if self.load_error:
            raise self.load_error
        self.loaded.set()

    def predict(self, features):
        self.entered_predict.set()
        if self.blocked:
            self.release_predict.wait(2.0)
        if self.prediction_error:
            raise self.prediction_error
        self.predicted.append(features)
        self.sequence += 1
        return InferencePrediction(
            "Navigation", self.sequence, features.window_end_s,
            features.window_end_s + 1.0, "test-1", "schema-test-1",
        )

    def close(self):
        self.closed.set()


class AsyncInferenceTests(unittest.TestCase):
    def setup_service(self, directory, *, backend=None, model_available=True, clock=lambda: 10.1):
        deployment, contents = make_deployment()
        if model_available:
            manager = ModelManager(deployment, model_directory=directory, downloader=FakeDownloader(contents))
            manager.prepare()
        else:
            manager = ModelManager(None, model_directory=directory)
        adapter = PredictionAdapter(model_version="test-1", feature_schema_version="schema-test-1")
        backend = backend or FakeBackend()
        service = AsyncInferenceService(manager, lambda: backend, adapter, clock=clock)
        return service, adapter, backend

    def test_async_load_runs_off_caller_thread_and_prediction_is_delivered(self):
        with tempfile.TemporaryDirectory() as directory:
            service, adapter, backend = self.setup_service(directory)
            caller_thread = __import__("threading").get_ident()
            service.start()
            self.assertTrue(service.wait_until_ready(1.0))
            self.assertNotEqual(backend.load_thread_id, caller_thread)
            self.assertTrue(service.submit(feature()))
            self.assertTrue(wait_for(lambda: adapter.latest(10.1) is not None))
            self.assertEqual(adapter.latest(10.1).label, "navigation")
            self.assertTrue(service.stop())
            self.assertTrue(backend.closed.is_set())

    def test_slow_inference_uses_bounded_latest_pending_window(self):
        with tempfile.TemporaryDirectory() as directory:
            backend = FakeBackend(blocked=True)
            service, _adapter, backend = self.setup_service(directory, backend=backend)
            service.start()
            self.assertTrue(service.wait_until_ready(1.0))
            service.submit(feature(10.0, 1.0))
            self.assertTrue(backend.entered_predict.wait(0.5))
            service.submit(feature(10.1, 2.0))
            service.submit(feature(10.2, 3.0))
            self.assertEqual(service.snapshot.dropped_feature_count, 1)
            backend.release_predict.set()
            self.assertTrue(wait_for(lambda: len(backend.predicted) == 2))
            self.assertEqual(backend.predicted[-1].values[0], 3.0)
            self.assertTrue(service.stop())

    def test_shutdown_during_inference_discards_late_result(self):
        with tempfile.TemporaryDirectory() as directory:
            backend = FakeBackend(blocked=True)
            service, adapter, backend = self.setup_service(directory, backend=backend)
            service.start()
            self.assertTrue(service.wait_until_ready(1.0))
            service.submit(feature())
            self.assertTrue(backend.entered_predict.wait(0.5))
            self.assertFalse(service.stop(timeout_s=0.01))
            backend.release_predict.set()
            self.assertTrue(wait_for(lambda: not service.snapshot.worker_alive))
            self.assertEqual(service.snapshot.state, InferenceState.STOPPED)
            self.assertIsNone(adapter.latest(10.1))

    def test_model_unavailable_and_model_load_failure_are_observable(self):
        with tempfile.TemporaryDirectory() as directory:
            unavailable, _adapter, _backend = self.setup_service(directory, model_available=False)
            unavailable.start()
            self.assertTrue(wait_for(lambda: unavailable.snapshot.state == InferenceState.ERROR))
            self.assertIn("Model unavailable", unavailable.snapshot.error)

        with tempfile.TemporaryDirectory() as directory:
            backend = FakeBackend(load_error=OSError("fake load failure"))
            service, _adapter, _backend = self.setup_service(directory, backend=backend)
            service.start()
            self.assertTrue(wait_for(lambda: service.snapshot.state == InferenceState.ERROR))
            self.assertIn("fake load failure", service.snapshot.error)
            self.assertTrue(backend.closed.is_set())

    def test_model_inference_failure_is_reported_without_cursor_reference(self):
        with tempfile.TemporaryDirectory() as directory:
            backend = FakeBackend(prediction_error=RuntimeError("fake inference failure"))
            service, adapter, _backend = self.setup_service(directory, backend=backend)
            service.start()
            self.assertTrue(service.wait_until_ready(1.0))
            service.submit(feature())
            self.assertTrue(wait_for(lambda: service.snapshot.state == InferenceState.ERROR))
            self.assertIn("fake inference failure", service.snapshot.error)
            self.assertIsNone(adapter.latest(10.1))

    def test_bundle_is_reverified_immediately_before_backend_load(self):
        deployment, contents = make_deployment()
        with tempfile.TemporaryDirectory() as directory:
            manager = ModelManager(deployment, model_directory=directory, downloader=FakeDownloader(contents))
            bundle = manager.prepare()
            Path(bundle.artifact_path).write_bytes(b"modified after cache verification")
            backend = FakeBackend()
            adapter = PredictionAdapter(model_version="test-1", feature_schema_version="schema-test-1")
            service = AsyncInferenceService(manager, lambda: backend, adapter)
            service.start(allow_download=False)
            self.assertTrue(wait_for(lambda: service.snapshot.state == InferenceState.VERIFICATION_FAILED))
            self.assertIn("SHA-256", service.snapshot.error)
            self.assertFalse(backend.loaded.is_set())

    def test_feature_schema_mismatch_never_reaches_backend(self):
        with tempfile.TemporaryDirectory() as directory:
            backend = FakeBackend()
            service, adapter, _backend = self.setup_service(directory, backend=backend)
            service.start()
            self.assertTrue(service.wait_until_ready(1.0))
            wrong_schema = FeatureVector("different-schema", 10.0, tuple([0.0] * len(FEATURE_COLUMNS_V1)))
            self.assertTrue(service.submit(wrong_schema))
            self.assertTrue(wait_for(lambda: service.snapshot.state == InferenceState.ERROR))
            self.assertIn("schema version", service.snapshot.error)
            self.assertEqual(backend.predicted, [])
            self.assertIsNone(adapter.latest(10.1))

    def test_filter_pipeline_operates_without_any_model_or_adapter(self):
        manager = ModelManager(None)
        with self.assertRaises(ModelUnavailableError):
            manager.prepare(allow_download=False)
        pipeline = DesktopFilterPipeline("context_aware")
        parameters = FilterParameters(600.0, 4.0, 0.3, 0.001, 0.2)
        results = [
            pipeline.update(MouseSample(index * 0.01, index, index * 2, index), parameters)
            for index in range(5)
        ]
        self.assertTrue(all(result.interaction_label is None for result in results))
        self.assertTrue(all(result.interaction_source == "fallback" for result in results))


if __name__ == "__main__":
    unittest.main()
