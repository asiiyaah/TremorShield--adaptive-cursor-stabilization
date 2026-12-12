# 04_DATA_VALIDATION/data/results

Default destination for validation output. The runner writes synthetic-data checks, RobustPDX standardized points and spatial summaries, comparison tables, plots, and a report here.

The current run completed with 440 trials evaluated, 54 frequency checks skipped for insufficient samples, and 436 trials with spatial features. RobustPDX supplied 718 trace summaries and 12 feature-by-group comparisons. The report and CSVs in this folder are generated outputs; rerunning the validation replaces files with matching output names.

The run emitted a pandas DtypeWarning because the synthetic input's drag column contains mixed types. The validation completed, but review that field before using it in downstream numeric or boolean analyses.

See validation_report.md for the summary and limitations. Plot files are in validation_plots/.
