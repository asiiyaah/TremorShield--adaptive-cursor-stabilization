# Data and ML Schema Contract

Documentation contract version: `1.0.0`. The ordered feature list, feature/label versions, class mapping and window settings are machine-readable in `05_ML_MODELS/models/ml_schema.json`; generated CSVs remain plain CSV and do not embed schema metadata.

This describes the data handoffs visible in the current code. Values and behavior requiring the data owner are marked as provisional or unresolved. The pipeline should reject missing required fields rather than invent values.

## Coordinate and time conventions

- Mouse `x`/`y` and target positions/sizes are in CSS viewport pixels, with origin at the top-left; `screen_width`/`screen_height` are positive viewport dimensions in pixels.
- The browser collector uses `performance.now()/1000` for its timestamp, so new browser timestamps are monotonic seconds. `elapsed_sec` and `dt` are seconds; velocity is pixels/second and acceleration is pixels/second squared.
- The current ignored local cleaned input has the previously recorded SHA-256 and was inspected as seconds-based; its raw provenance and canonical status are unverified. Both the pipeline/idle-reconstruction commands and windowing require explicit `seconds` or `milliseconds` declarations; idle reconstruction cross-checks the declaration against `timestamp`/`elapsed_sec`, and windowing does not infer units from sampling intervals. The unit is a CLI declaration, not embedded in the CSV schema yet.
- Timestamps must be finite and nondecreasing within a trial. The collector rejects backward event time. Cleaner behavior for irregular intervals remains governed by its current filtering/derived-feature rules.

## Stage contracts

| Stage | Required identity/data fields | Additional fields and rules |
| --- | --- | --- |
| Collection rows | `timestamp`, `elapsed_sec`, `dt`, `user_id`, `session_id`, `trial_id`, `task`, `action_type`, `event`, `button`, `drag`, `x`, `y`, `screen_width`, `screen_height` | Target fields may be null when not applicable. Events: `move`, `press`, `release`, `double_click`. Buttons: `none`, `left`, `right`, `middle`, `unknown`. Tasks: `normal`, `fast`, `slow`, `click`, `double_click`, `drag`, `target_selection`, `precision`, `idle`. `participant_id` is assigned by cleaning; the meaning and privacy status of submitted `user_id` still require owner policy. |
| Cleaned rows | `participant_id`, `session_id`, `trial_id`, `task`, `timestamp`, `elapsed_sec`, `x`, `y`, `screen_width`, `screen_height`, plus event/action/button/drag and target fields | The current synthetic generator requires the specific 37-column schema listed in `src/config.py` and idle reconstruction. Numeric features are derived in pixel or normalized coordinates. Exact full-row duplicates are removed; repeated coordinates at different times are retained. Raw-session validation is blocked until raw files are supplied. |
| Synthetic rows | Same 37-column generation input/output contract | `tremor_status` distinguishes generated tremor from clean condition in combined data. Idle rows are stationary and have no fabricated `event` or `action_type`. Synthetic tremor parameters are experimental values, not clinical measurements. |
| Window/event rows | Source identity and event fields, `window_id`, `window_task`, `final_label`, `window_tremor_status`, time bounds, event count | Windows are trial-local, 500 ms long with 100 ms stride by default; require 5 events and at least 200 ms observed duration. Window overlap is 400 ms. |
| ML feature rows | `window_id`, `split`, `participant_id`, `session_id`, `trial_id`, `original_task`, `label`, `tremor_status`, time bounds | Numeric inputs are window summaries from movement, event, position, path, and button features. `label` is the target. IDs, split, source task, bounds, and `tremor_status` are excluded from model inputs. |
| Prediction rows | Available window/participant/session/trial IDs and `predicted_label` | Shared local inference returns a versioned response with model/schema IDs. Estimator class probabilities are optional when supported and explicitly uncalibrated; they are not confidence or ICS. |

## Approved four-class task mapping

The project owner approved this mapping for the current ML classification task:

- `fast`, `normal`, `slow` → `Navigation`
- `click`, `double_click`, `precision`, `target_selection` → `Clicking`
- `drag` → `Dragging`
- `idle` → `Idle`

The original `task` label remains preserved. The Boolean `drag` field is a separate source attribute and does not override the task mapping. Current generated outputs use the approved display casing. Some historical four-class CSVs and existing model artifacts store the same class names in lowercase; that legacy encoding must be normalized explicitly at a validated model interface and is not a second mapping. Historical five-class results retain `target_selection` independently and must not be relabeled or compared as if they used this approved mapping.

## Null and validation behavior

- Collection requires finite time/coordinates and valid viewport bounds; malformed or oversized messages are rejected.
- Cleaning drops rows missing essential time, position, screen, or trial fields and filters invalid screen bounds/coordinates. Derived nonfinite values, impossible speeds, long gaps, and outlier thresholds do not yet have a project-approved policy.
- Window feature summaries use finite numeric values and may yield missing values where measurements are unavailable. Training median-imputes numeric inputs from the training split. Train/test numeric feature schemas must match.
- Trainer requires all four approved classes in both splits and asserts disjoint participant IDs. New runs record feature order/schema versions, input hashes, participant-set hashes, parameters, evaluation, artifact hashes, and environment versions. Their provenance status remains `UNVERIFIED` pending review.

CSV files do not carry an embedded `schema_version`; consumers must use the machine-readable schema and validate columns at the boundary. The four-class mapping is owner-approved. Original data consent/source lineage, stable cross-rerun pseudonym policy, and deployment privacy/retention remain unresolved owner/data-steward decisions.
