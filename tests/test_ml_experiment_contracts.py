"""Unit checks for the corrected experimental ML workflow (stdlib unittest)."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

import pandas as pd

ML_ROOT = Path(__file__).resolve().parents[1] / "05_ML_MODELS"
sys.path.insert(0, str(ML_ROOT))

from common.training import (
    APPROVED_TASK_MAPPING,
    METADATA_COLUMNS,
    model_factories,
    notebook_source_hash,
    score_predictions,
)


class TrainingContractTests(unittest.TestCase):
    def test_approved_original_task_mapping(self) -> None:
        self.assertEqual(len(APPROVED_TASK_MAPPING), 9)
        self.assertEqual(APPROVED_TASK_MAPPING["target_selection"], "Clicking")
        self.assertEqual(APPROVED_TASK_MAPPING["drag"], "Dragging")
        self.assertEqual(APPROVED_TASK_MAPPING["idle"], "Idle")

    def test_metadata_is_explicitly_outside_model_features(self) -> None:
        self.assertIn("tremor_status", METADATA_COLUMNS)
        self.assertIn("original_task", METADATA_COLUMNS)
        self.assertIn("participant_id", METADATA_COLUMNS)

    def test_existing_model_configurations_and_train_only_pipeline_order(self) -> None:
        factories = model_factories()
        self.assertEqual(set(factories), {"Random Forest", "KNN", "Logistic Regression", "SVM"})
        pipelines = {name: factory() for name, factory in factories.items()}
        for pipeline in pipelines.values():
            self.assertEqual(list(pipeline.named_steps)[0], "imputer")
            self.assertEqual(pipeline.named_steps["imputer"].strategy, "median")
        self.assertEqual(list(pipelines["SVM"].named_steps), ["imputer", "scaler", "classifier"])
        self.assertEqual(list(pipelines["KNN"].named_steps), ["imputer", "classifier"])
        self.assertEqual(list(pipelines["Logistic Regression"].named_steps), ["imputer", "classifier"])
        self.assertEqual(pipelines["Random Forest"].named_steps["classifier"].n_estimators, 300)
        self.assertEqual(pipelines["KNN"].named_steps["classifier"].n_neighbors, 5)
        self.assertEqual(pipelines["Logistic Regression"].named_steps["classifier"].max_iter, 1000)
        self.assertEqual(pipelines["SVM"].named_steps["classifier"].C, 0.5)

    def test_metric_calculation_uses_fixed_four_class_order(self) -> None:
        classes = ["Navigation", "Clicking", "Dragging", "Idle"]
        actual = pd.Series(classes * 2)
        predicted = actual.to_numpy().copy()
        result = score_predictions(actual, predicted, classes)
        self.assertEqual(result["accuracy"], 1.0)
        self.assertEqual(result["balanced_accuracy"], 1.0)
        self.assertEqual(result["macro_f1"], 1.0)
        self.assertEqual(result["confusion_matrix"], [[2, 0, 0, 0], [0, 2, 0, 0], [0, 0, 2, 0], [0, 0, 0, 2]])
        self.assertEqual(result["per_class"]["Dragging"]["support"], 2)

    def test_notebook_identity_excludes_execution_outputs(self) -> None:
        notebook = {
            "cells": [{"cell_type": "code", "source": ["print('run')"], "outputs": [], "execution_count": None}],
            "metadata": {"kernelspec": {"name": "python3"}},
            "nbformat": 4,
            "nbformat_minor": 5,
        }
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "notebook.ipynb"
            path.write_text(json.dumps(notebook), encoding="utf-8")
            initial = notebook_source_hash(path)
            notebook["cells"][0]["outputs"] = [{"output_type": "stream", "text": ["actual execution output"]}]
            notebook["cells"][0]["execution_count"] = 1
            path.write_text(json.dumps(notebook), encoding="utf-8")
            self.assertEqual(initial, notebook_source_hash(path))


if __name__ == "__main__":
    unittest.main()
