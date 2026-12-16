# 05_ML_MODELS/experiments

## Purpose
Contains exploratory work, preserved historical notebooks, and the local canonical four-model experiment notebook.

## Canonical experimental workflow
- `canonical_four_model_training.ipynb` validates and trains on `data/windows/window_generation_corrected_20261215T161742Z/`.
- Shared implementation: `../common/training.py`.
- Commands: see `../README.md`; all outputs are written to a new `data/training_runs/<run_id>/` directory and existing runs are never overwritten.
- Executed local run: `../data/training_runs/local_corrected_20261215T175528Z/`, including metrics JSON/CSV, per-class report, 15 plots, model files, per-model manifests, and artifact hashes.

For this run, generated dataset integrity is `VERIFIED`; upstream raw-to-clean provenance, model provenance, and model approval are `UNVERIFIED`. The notebook and run are experimental; they do not authorize production inference.

## Preserved historical experiments
- `TremorShield (1).ipynb` retains its original outputs and uses the older `data/processed/` data. Its scores are historical diagnostics, not corrected-generation metrics.
- `colab_reproducible_four_model_training.ipynb` is an earlier Colab workflow and is inactive/superseded for current experiments; the canonical local notebook and run above are the active references. It is preserved unchanged.
- `test_temporal_context.py`, `train_fast_4_models.py`, and `try.py` remain exploratory/historical. Their paths and assumptions are not the canonical workflow.

Historical five-class and mixed-condition results are preserved. Do not convert them to current four-class robustness results.
