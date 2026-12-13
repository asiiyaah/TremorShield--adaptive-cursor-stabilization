# 05_ML_MODELS/models

## Purpose
Per-model artifacts and result directories for KNN, logistic regression, random forest, and SVM.

## Contents
- `feature_columns.json` — shared 46-feature input order from the supplied training bundle.
- `training_metadata.json` — labels, target, selected model, feature order, and training package versions from the supplied bundle.
- `knn/knn.joblib`, `logistic_regression/linear_regression_(logistic).joblib`, and `svm/svm.joblib` — supplied artifacts currently present in this checkout.
- `random_forest/random_forest.joblib` — owner-provided local artifact, present but ignored by the root `.gitignore` and not tracked in Git. See the second audit for its measured hash and compatibility findings.
- Folder: knn/
- Folder: logistic_regression/
- Folder: random_forest/
- Folder: svm/

## Review notes
The metadata file reports four classes (`clicking`, `dragging`, `idle`, `navigation`), 46 features, scikit-learn 1.6.1, and NumPy 2.4.6. The local RF estimator loads and matches the current feature names/classes, but its training provenance and run manifest are unverified. KNN, Logistic Regression, and SVM pickle-based artifacts have not been loaded or tested in this audit. Historical RF result tables do not establish performance of this supplied estimator.
