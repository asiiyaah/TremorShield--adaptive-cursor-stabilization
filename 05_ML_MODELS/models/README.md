# 05_ML_MODELS/models

## Purpose
Per-model artifacts and result directories for KNN, logistic regression, random forest, and SVM.

## Contents
- `feature_columns.json` — shared 46-feature input order from the supplied training bundle.
- `training_metadata.json` — labels, target, selected model, feature order, and training package versions from the supplied bundle.
- `knn/knn.joblib`, `logistic_regression/linear_regression_(logistic).joblib`, `random_forest/random_forest.joblib`, and `svm/svm.joblib` — copied supplied artifacts.
- `random_forest/random_forest.joblib` was supplied separately after the metadata bundle.
- Folder: knn/
- Folder: logistic_regression/
- Folder: random_forest/
- Folder: svm/

## Review notes
The supplied metadata reports four classes (`clicking`, `dragging`, `idle`, `navigation`), 46 features, scikit-learn 1.6.1, and NumPy 2.4.6. The current local environment has different versions. The copied pickle-based artifacts have not been loaded or tested; verify them in a compatible, isolated environment before inference. Their presence does not validate their reported performance or provenance.
