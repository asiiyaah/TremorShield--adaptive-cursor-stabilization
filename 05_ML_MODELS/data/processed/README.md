# 05_ML_MODELS/data/processed

## Purpose
Current train/test ML feature CSVs used as the processed dataset pair.

## Contents
- test_ml_features.csv
- train_ml_features.csv

## Review notes
Reviewed CSV shapes: train 103,778 × 47; test 28,404 × 47. Both have the same columns. Observed labels: clicking, dragging, idle, navigation, target_selection. The expected held/button features are missing, so do not treat this pair as the expected 56-column, four-label dataset.
