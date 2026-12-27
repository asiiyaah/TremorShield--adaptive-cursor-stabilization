# Recorded trajectory use and provenance

Recorded-data evaluation is currently **BLOCKED** because no approved, consented dataset is included in this repository. The sample below is a schema template, not evidence of consent or a real participant/session. Do not add identifiable recordings, mapping tables, or participant identifiers to Git.

## Required CSV

UTF-8 CSV columns:

```text
timestamp_s,x_px,y_px,sequence
```

`timestamp_s` must be seconds from one monotonic clock in the capture session. Coordinates must use the coordinate frame named in the sidecar; browser viewport coordinates must not be described as global desktop coordinates. `sequence` increases strictly except at rows with an explicit `reset_reason` from the supported `DiscontinuityReason` values. Optional columns are `buttons`, `injected`, `reset_reason`, and the paired `intended_x_px,intended_y_px`. Intended coordinates must be independently established and documented; ordinary observed mouse coordinates are not intended-path ground truth. If intent is unavailable, omit both intended columns and error/lag/overshoot/settling metrics remain unavailable.

## Provenance sidecar

```json
{
  "dataset_id": "approved-dataset-name-or-study-code",
  "source_description": "Describe the recording source and collection protocol",
  "source_reference": "Study/document reference or internal approval record",
  "participant_pseudonym": "participant-001",
  "session_pseudonym": "session-001",
  "consent_confirmed": false,
  "permitted_use": "Specify the consented analysis purpose",
  "coordinate_space": "Specify coordinate origin, units, scaling and frame",
  "timestamp_clock": "monotonic seconds and clock source",
  "expected_sha256": null
}
```

Only set consent true after confirming the dataset's documented permission covers this replay and derived metrics. Pseudonyms must be non-identifying and distinct. Do not store the re-identification key with the dataset or in this repository. `expected_sha256`, when provided, binds the sidecar to exact CSV bytes. Retain the source/license/permission reference and restrictions. Avoid personal notes or unrelated columns; the loader ignores extra CSV columns but the source file must follow approved minimization and retention rules.

## Reproducible command

```powershell
python 06_ADAPTIVE_KALMAN_FILTER/experiments/run_recorded_comparison.py `
  --csv path/to/approved-trajectory.csv `
  --provenance path/to/provenance.json `
  --max-gap-s 0.20 `
  --output path/to/recorded-comparison.json
```

An optional `--context-script` JSON list can provide explicitly simulated/manual `InteractionContext` records. This input is not an ML prediction. Record the code revision and preserve the emitted configuration, content digest and report with the approved dataset under its access/retention policy. Do not commit private CSVs or reports unless their use and disclosure are approved.
