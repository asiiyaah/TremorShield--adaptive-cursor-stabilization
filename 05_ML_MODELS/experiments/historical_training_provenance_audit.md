# Historical TremorShield ML Training Provenance and Fresh Evaluation Audit

Audit date: 2026-12-13  
Evaluation environment: `05_ML_MODELS/.venv` (Python 3.12; scikit-learn 1.6.1; NumPy 2.4.6; pandas 3.1.2)

## 1. Executive summary

**Final verdict: PARTIALLY VERIFIED.** All four existing model artifacts were found, loaded, and evaluated without retraining against the requested current test table. They accept the ordered 46-feature schema and predict the four approved classes. The new metrics match the four supplied screenshots to the precision displayed. The notebook's saved console output also matches these fresh results.

Historical training provenance is not fully established. Both executed notebook code cells load `05_ML_MODELS/data/processed/...`, not the requested `data/windows/...` CSV paths. The currently present `data/processed` files are 47-column, five-class tables, while notebook output shows 56-column, four-class tables. The notebook has no input hashes, run timestamp, split manifest, or model artifact export. Thus its historical output matches the current window test and current model predictions, but does not prove which exact files were loaded at execution time or that the existing model files were exported by that notebook run.

Separate saved metric and confusion-matrix exports currently in the model result folders are from a five-class evaluation: their actual labels include `target_selection`, their metrics differ from the screenshots, and their confusion matrices are 5×5. They are not converted or treated as four-class results here.

## 2. Dataset identity, hashes and statistics

SHA-256 hashes below were calculated from the files currently in the repository.

| Dataset | Current path | SHA-256 | Rows × columns | Participants | Label distribution |
| --- | --- | --- | ---: | ---: | --- |
| Training | `05_ML_MODELS/data/windows/train_ml_features.csv` | `0cd945372e428b6c98981d8948cce13fa23890fb4f4e9e2554d7d085aea33ab2` | 103,778 × 56 | 53 | navigation 45,490; clicking 35,271; dragging 12,538; idle 10,479 |
| Testing | `05_ML_MODELS/data/windows/test_ml_features.csv` | `6f275b3774ccca1a479925dae8387587b5aec4b10c1fa28421340e602a4e30b6` | 28,404 × 56 | 13 | navigation 11,287; clicking 10,631; dragging 3,461; idle 3,025 |

Both tables have no missing labels, and each contains the complete four-class label set (stored lowercase). The 46 numeric model features appear in the same order as `models/feature_columns.json`. The test table has 2,840 missing feature cells; train has 11,980. Neither table has infinite feature values. The model pipelines' saved median imputers handled missing values during prediction; no rows were removed and no external imputation was performed. Participant intersection between these current CSVs is zero.

The currently present files at the paths used in the notebook are different:

| Notebook path as written in code | Current SHA-256 | Rows × columns | Participants | Labels |
| --- | --- | ---: | ---: | --- |
| `05_ML_MODELS/data/processed/train_ml_features.csv` | `ad59e7ae1ea103d7fbf8ee3137ceaebf21676a5ecb5e11e0aa04dd0e1006a133` | 103,778 × 47 | 53 | navigation 45,490; target_selection 21,586; clicking 13,685; dragging 12,538; idle 10,479 |
| `05_ML_MODELS/data/processed/test_ml_features.csv` | `a20837fd2bde869a23b5cefdb9c090a00f5fc39a58ef8c2d4dbc3763e56f13f7` | 28,404 × 47 | 13 | navigation 11,287; target_selection 5,989; clicking 4,642; dragging 3,461; idle 3,025 |

These present-day processed files do not match the notebook's output evidence (which reports 56 columns and four labels). No claim is made that those files had the same contents when the notebook was executed.

## 3. Notebook dataset-loading evidence, including cell numbers and code

Notebook: `05_ML_MODELS/experiments/TremorShield (1).ipynb`  
Notebook SHA-256: `02458d04b48bfe65e98bd6227f4574c7ec099ad2e4181cc666c52b73306d214e`

The notebook has four cells: two markdown cells and two executed code cells (cell 2 execution count 1; cell 3 execution count 2). Both code cells contain these input lines:

```python
train_df = pd.read_csv("05_ML_MODELS/data/processed/train_ml_features.csv")
test_df = pd.read_csv("05_ML_MODELS/data/processed/test_ml_features.csv")
```

Neither code cell reads the requested `05_ML_MODELS/data/windows/train_ml_features.csv` or `test_ml_features.csv` paths. Neither uses `train_test_split`; the notebook assumes its input train/test tables are already split. The notebook does not record participant assignments or a split seed. It sets model-specific `random_state=42` for Logistic Regression, LinearSVC, and Random Forest; KNN has no random seed parameter.

The notebook outputs report 103,778 training rows, 28,404 test rows, 56 columns in each table, and four test supports totaling 28,404. Those counts and supports match the current `data/windows` pair, not the current 47-column/five-label `data/processed` pair. This is evidence that the saved notebook output came from a four-class, 56-column state, but without hashes it cannot identify the exact CSV bytes or prove those were the requested `data/windows` files.

The notebook has no `joblib.dump`, `pickle.dump`, or equivalent model-artifact export call. It saves metrics, predictions, plots, and a model-comparison CSV by relative output paths. No run date or input hash appears in notebook metadata.

## 4. Feature and target configuration

- Target column: `label`.
- Excluded fields include IDs, `split`, original task, tremor status, timestamps/window bounds, and target.
- The notebook selects common numeric columns in table order; the current 46-feature JSON order matches the current CSV's numeric model-feature order.
- Notebook output and current artifacts use lowercase label strings. They correspond case-insensitively to the approved display classes: `navigation` → Navigation, `clicking` → Clicking, `dragging` → Dragging, `idle` → Idle. The source CSVs and mapping were not changed.
- The notebook does not define an explicit original-task-to-four-class mapping. It consumes the `label` field already present in its input tables.
- Feature schema file: `05_ML_MODELS/models/feature_columns.json`, SHA-256 `e32473b077d5da4967593098503e23c211ee485e61369b09bf9c0ccb825eee94`.

## 5. Four model names and configurations

The active notebook configurations and artifact configurations agree on the inspected hyperparameters:

| Display name | Pipeline and classifier configuration |
| --- | --- |
| Random Forest | Median `SimpleImputer`; `RandomForestClassifier(n_estimators=300, max_depth=None, min_samples_split=2, min_samples_leaf=1, class_weight='balanced_subsample', random_state=42, n_jobs=-1)` |
| KNN | Median `SimpleImputer`; `KNeighborsClassifier(n_neighbors=5, n_jobs=-1)` |
| Logistic Regression | Median `SimpleImputer`; `LogisticRegression(max_iter=1000, random_state=42, n_jobs=-1, class_weight='balanced')` |
| SVM | Median `SimpleImputer`; `StandardScaler`; `LinearSVC(C=0.5, class_weight='balanced', random_state=42, max_iter=5000)` |

The notebook's visible title “Linear Regression (Logistic)” is a Logistic Regression classifier, not linear regression. A kernel SVC alternative is commented out and was not the active SVM configuration.

## 6. Model artifact paths and hashes

| Model | Artifact path | Bytes | SHA-256 | Expected feature count | Stored classes |
| --- | --- | ---: | --- | ---: | --- |
| Random Forest | `05_ML_MODELS/models/random_forest/random_forest.joblib` | 219,421,010 | `493efeb421e786e3c6900f6aebcf25e0c971a0ec3e12f2e5754a2a03b07ad377` | 46 | clicking, dragging, idle, navigation |
| KNN | `05_ML_MODELS/models/knn/knn.joblib` | 39,023,248 | `3f66f4e4cd978a65212959e1c76d8ebbd2f020dd8c65da98f66ff3d56407a316` | 46 | clicking, dragging, idle, navigation |
| Logistic Regression | `05_ML_MODELS/models/logistic_regression/linear_regression_(logistic).joblib` | 4,281 | `b8658d8a50b06ce79dab797e715d3e6067dee93d51140f39d4db19bb179fc06b` | 46 | clicking, dragging, idle, navigation |
| SVM | `05_ML_MODELS/models/svm/svm.joblib` | 5,621 | `30148f432d990688ee2be892ef3a7dbe2523667b53ddfe44d1afb69090e87890` | 46 | clicking, dragging, idle, navigation |

All four artifacts loaded in the pinned `05_ML_MODELS/.venv`, exposed the expected feature order, and predicted successfully. A separate attempt with the repository root `venv` (scikit-learn 1.9.1) failed because its unpickled `SimpleImputer` lacks `_fill_dtype`; evaluation was then performed with the project environment at scikit-learn 1.6.1, matching `models/training_metadata.json`. No artifacts were altered.

## 7. Historical evaluation evidence

The notebook contains console output for both executed code cells. The output reports four-class classification reports and these summary metrics. The four supplied screenshots show the same metrics and class supports (see Section 11).

The current separate `models/*/results/*_task_metrics.csv` files describe a different, five-class evaluation. Their test actuals include `target_selection` and their scores are:

| Model | Stored result accuracy | Stored result balanced accuracy | Stored result macro F1 | Stored result weighted F1 |
| --- | ---: | ---: | ---: | ---: |
| Random Forest | 0.765068 | 0.730362 | 0.730485 | 0.744115 |
| KNN | 0.664942 | 0.601807 | 0.587024 | 0.616687 |
| Logistic Regression | 0.720145 | 0.654218 | 0.622695 | 0.668173 |
| SVM | 0.735777 | 0.678114 | 0.651234 | 0.694111 |

The corresponding saved prediction CSVs contain 28,404 rows but five actual labels, including 5,989 `target_selection` rows. The associated saved confusion-matrix images are 5×5 and include `target_selection`. These files are preserved historical five-class outputs and do not match the screenshots or this fresh four-class evaluation. They were not converted.

The notebook's stream output says that it saved confusion-matrix PNG files, but it does not include numeric confusion matrices. The current result-folder PNGs are the five-class matrices just described, not the four-class matrices associated with the screenshot metrics. Therefore historical four-class confusion-matrix equality cannot be established from repository files.

## 8. Fresh evaluation results for all four models

Evaluation was performed against `05_ML_MODELS/data/windows/test_ml_features.csv`, using the artifacts as loaded pipelines and their stored preprocessing. All 28,404 rows were evaluated; no labels or rows were dropped. The four labels were present in both truth and predictions. Metrics below use the stored lowercase names corresponding to the approved four display classes.

| Model | Accuracy | Balanced accuracy | Macro precision | Macro recall | Macro F1 | Weighted precision | Weighted recall | Weighted F1 | Dragging recall | Dragging F1 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Random Forest | 0.941804 | 0.915353 | 0.954650 | 0.915353 | 0.931007 | 0.942382 | 0.941804 | 0.939962 | 0.726669 | 0.824725 |
| KNN | 0.800591 | 0.732922 | 0.763248 | 0.732922 | 0.736052 | 0.781725 | 0.800591 | 0.782182 | 0.221323 | 0.294899 |
| Logistic Regression | 0.928003 | 0.893750 | 0.942499 | 0.893750 | 0.911564 | 0.928681 | 0.928003 | 0.924873 | 0.652124 | 0.768340 |
| SVM | 0.904063 | 0.835367 | 0.933134 | 0.835367 | 0.854601 | 0.909194 | 0.904063 | 0.891251 | 0.402196 | 0.567353 |

Per-class precision / recall / F1 and support:

| Model | Class | Precision | Recall | F1 | Support |
| --- | --- | ---: | ---: | ---: | ---: |
| Random Forest | Clicking | 0.929926 | 0.954943 | 0.942268 | 10,631 |
| Random Forest | Dragging | 0.953374 | 0.726669 | 0.824725 | 3,461 |
| Random Forest | Idle | 1.000000 | 1.000000 | 1.000000 | 3,025 |
| Random Forest | Navigation | 0.935301 | 0.979800 | 0.957033 | 11,287 |
| KNN | Clicking | 0.829547 | 0.759007 | 0.792710 | 10,631 |
| KNN | Dragging | 0.441753 | 0.221323 | 0.294899 | 3,461 |
| KNN | Idle | 0.998992 | 0.982810 | 0.990835 | 3,025 |
| KNN | Navigation | 0.782702 | 0.968548 | 0.865764 | 11,287 |
| Logistic Regression | Clicking | 0.906518 | 0.955037 | 0.930145 | 10,631 |
| Logistic Regression | Dragging | 0.934963 | 0.652124 | 0.768340 | 3,461 |
| Logistic Regression | Idle | 1.000000 | 1.000000 | 1.000000 | 3,025 |
| Logistic Regression | Navigation | 0.928517 | 0.967839 | 0.947770 | 11,287 |
| SVM | Clicking | 0.874516 | 0.955131 | 0.913047 | 10,631 |
| SVM | Dragging | 0.962656 | 0.402196 | 0.567353 | 3,461 |
| SVM | Idle | 0.992129 | 1.000000 | 0.996049 | 3,025 |
| SVM | Navigation | 0.903236 | 0.984141 | 0.941955 | 11,287 |

## 9. Fresh confusion matrices

Rows are actual classes and columns are predicted classes, in this fixed order: **Clicking, Dragging, Idle, Navigation**.

**Random Forest**

```text
             Clicking  Dragging  Idle  Navigation
Clicking        10152        35     0         444
Dragging          625      2515     0         321
Idle                0         0  3025           0
Navigation         140        88     0       11059
```

**KNN**

```text
             Clicking  Dragging  Idle  Navigation
Clicking         8069       875     1        1686
Dragging         1353       766     1        1341
Idle               32        12  2973           8
Navigation         273        81     1       10932
```

**Logistic Regression**

```text
             Clicking  Dragging  Idle  Navigation
Clicking        10153        55     0         423
Dragging          786      2257     0         418
Idle                0         0  3025           0
Navigation         261       102     0       10924
```

**SVM**

```text
             Clicking  Dragging  Idle  Navigation
Clicking        10154        35     0         442
Dragging         1297      1392    24         748
Idle                0         0  3025           0
Navigation         160        19     0       11108
```

## 10. Historical versus fresh results comparison

- **Notebook console versus fresh metrics:** match to all four decimal places displayed in the notebook for accuracy, balanced accuracy, macro precision/recall/F1, weighted precision/recall/F1, MCC, and Cohen's kappa. Notebook class supports also match the current test CSV exactly. This is strong output consistency, but not proof of the exact input file bytes because the notebook reads `data/processed` and saved no input hash.
- **Supplied screenshots versus fresh metrics:** all four screenshots match fresh metrics at their displayed precision, and all per-class supports agree. See Section 11.
- **Saved `models/*/results` metrics and predictions versus fresh metrics:** mismatch. The saved result exports contain a fifth `target_selection` class and different scores; they correspond to a distinct historical evaluation, not the current screenshots/four-class prediction run.
- **Historical confusion matrices versus fresh matrices:** no four-class numeric matrix is embedded in notebook output or screenshots. The repository's saved matrix PNGs are 5×5 and include `target_selection`; they cannot match the fresh 4×4 matrices. Four-class matrix equality for the screenshot/notebook run remains unverified.
- Equal row counts and supports alone do not establish exact dataset identity. The missing historical hashes and the current path/content discrepancy prevent definitive linkage.

## 11. Screenshot comparison

The four provided screenshots were examined. Their SHA-256 hashes are recorded for identification:

| Screenshot | Model shown | Bytes | SHA-256 | Comparison with fresh evaluation |
| --- | --- | ---: | --- | --- |
| `Screenshot 2026-12-13 004509.png` | SVM | 50,858 | `b1472b1988545b2c33532c2095f0779ffd31e10bd2260b030a2640a6b3c9f616` | Match: accuracy 0.9041; balanced accuracy 0.8354; macro precision 0.9331; macro recall 0.8354; macro F1 0.8546; weighted F1 0.8913; supports 10,631 / 3,461 / 3,025 / 11,287 (28,404 total). |
| `Screenshot 2026-12-13 004537.png` | Random Forest | 50,802 | `b3da4de7942d8567dfb98a6b861ed2699a31acec2ddc4ff43175a1ca6fd2dcb0` | Match: accuracy 0.9418; balanced accuracy 0.9154; macro precision 0.9547; macro recall 0.9154; macro F1 0.9310; weighted F1 0.9400; same supports and total. |
| `Screenshot 2026-12-13 004557.png` | KNN | 48,561 | `3204e9bc5354cfcfe5463b1e00042e298c325991a7ed3e3b94854086b97eb5bd` | Match: accuracy 0.8006; balanced accuracy 0.7329; macro precision 0.7632; macro recall 0.7329; macro F1 0.7361; weighted F1 0.7822; same supports and total. |
| `Screenshot 2026-12-13 004617.png` | “Linear Regression (Logistic)” / Logistic Regression | 48,934 | `c69892788dfb03012732be7557aa9e9dc65ff8e8b8b5f46e7996cd02fb7d95d0` | Match: accuracy 0.9280; balanced accuracy 0.8937; macro precision 0.9425; macro recall 0.8937; macro F1 0.9116; weighted F1 0.9249; same supports and total. |

The screenshots show classification reports but no confusion matrices, feature count, input paths, model hashes, or split manifest. Screenshot metric matches therefore do not independently prove training provenance or historical matrix identity.

## 12. Model compatibility and integrity findings

- All four artifacts were found at the paths listed in Section 6 and loaded using scikit-learn 1.6.1.
- Each pipeline expects 46 features, and each stored `feature_names_in_` order matches the feature JSON exactly.
- Each artifact's classes are `clicking`, `dragging`, `idle`, `navigation`; case-normalized they match the approved four classes. No class was removed.
- Preprocessing was applied by each stored artifact: median imputation for all models, plus `StandardScaler` for SVM. Prediction completed without warnings in the pinned environment.
- Fresh evaluation succeeded for all four artifacts. Successful load/prediction and matching configurations do not prove when, where, or with which rows the artifact was fitted.
- Notebook has no model artifact export call. Its training outputs cannot be tied to the four artifact hashes from notebook evidence alone.

## 13. Leakage and evaluation limitations

The current test file contains 13 participants; current train/test CSV participant sets are disjoint. The notebook excludes participant/session/trial IDs and other provenance fields from the numeric model features, and the persisted 46-feature list contains only model features. This is consistent with participant-level evaluation. The notebook does not save a split manifest, so historical membership cannot be reconstructed from notebook metadata. Window-level metrics use overlapping windows and should not be interpreted as independent participant-level observations. This evaluation assesses the existing fitted artifacts on the current test table; it does not retrain or establish independent external validation.

## 14. Unresolved questions

1. Which exact training and test file hashes were present when notebook cells 2 and 3 ran?
2. Were the notebook outputs generated from the current `data/windows` files while the `data/processed` paths contained an earlier 56-column four-class version, or are the saved code/output states out of sync?
3. Which run created each existing `.joblib` artifact, and do artifact hashes correspond to the notebook's fitted pipelines?
4. What are the historical four-class confusion matrices? The screenshots omit them; notebook output only names saved PNGs, and current repository result PNGs are five-class.
5. What exact participant assignments, environment lock, and run date were used for the notebook run? No timestamp or split manifest is present.

## 15. Final verdict

**PARTIALLY VERIFIED.** Fresh four-class evaluation succeeded for all four existing artifacts on the specified current test CSV. Model compatibility, ordered schema, four classes, screenshot metrics, notebook console metrics, and supports are verified by direct reproduction. Historical artifact-to-training-run provenance and exact notebook input identity remain unverified because the notebook loads different paths, present-day files at those paths are five-class/47-column, no hashes or split manifest are stored, and the notebook does not export the inspected artifacts. Historical four-class confusion-matrix equality is also unverified. The separate saved result exports are explicitly five-class historical records and remain unaltered.

### Files inspected

- `05_ML_MODELS/data/windows/train_ml_features.csv`
- `05_ML_MODELS/data/windows/test_ml_features.csv`
- `05_ML_MODELS/data/processed/train_ml_features.csv`
- `05_ML_MODELS/data/processed/test_ml_features.csv`
- `05_ML_MODELS/experiments/TremorShield (1).ipynb` (all four cells, including both executed outputs)
- `05_ML_MODELS/experiments/train_fast_4_models.py`
- `05_ML_MODELS/models/feature_columns.json`
- `05_ML_MODELS/models/training_metadata.json`
- Four `.joblib` artifacts listed in Section 6
- Four model `*_task_metrics.csv` files and four `*_task_predictions.csv` files under the model result folders
- Four saved `*_confusion_matrix.png` files under the model result folders
- The four supplied screenshot files listed in Section 11

Only this new audit report was created. No existing source, notebook, CSV, model artifact, or historical evaluation file was modified; no model was retrained.
