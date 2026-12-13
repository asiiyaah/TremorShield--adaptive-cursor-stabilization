# Local ML Input Dataset Manifest

Manifest format version: `1.0.0`  
Manifest created: 2026-12-13  
Status: **historical local snapshot only; dataset absent from the current checkout**

This records a cleaned CSV that was present in the workspace during the first remediation audit on 2026-12-13. A second audit on 2026-12-13 found that the file and `03_SYNTHETIC_TREMOR_GENERATION/data/` directory are absent from the current checkout. The values below are historical recorded metadata, not independently re-verified current-file properties. They do not establish where the data came from, whether consent permits its use, or whether it is the approved canonical dataset.

| Property | Recorded value |
| --- | --- |
| Relative path | `03_SYNTHETIC_TREMOR_GENERATION/data/all_participants_cleaned.csv` |
| File size | 263,681,503 bytes |
| SHA-256 | `85ba3ac2ed09fa0a6d6d68fb702dbc97b55a5b1cdf9469334e5520f778923c86` |
| Rows | 555,321 |
| Participants | 66 |
| Columns | 37 |
| Timestamp representation | Seconds in this local file; observed median positive timestamp interval in the first 20,000 rows was about 0.0167 seconds. The idle reconstruction now checks the relationship with `elapsed_sec` and supports seconds or milliseconds. |
| Collection/source/version/date | Unknown; must be supplied by the data owner |
| Consent, privacy, and redistribution permissions | Not verified; must be supplied by the data owner |

## Task counts

| Task | Rows |
| --- | ---: |
| `fast` | 117,589 |
| `normal` | 105,700 |
| `slow` | 104,661 |
| `target_selection` | 83,249 |
| `drag` | 69,522 |
| `precision` | 27,947 |
| `click` | 24,069 |
| `double_click` | 20,140 |
| `idle` | 2,444 |

The 37-column schema, in file order, is:

```text
participant_id, session_id, trial_id, task, action_type, event, button, drag,
target_id, timestamp, elapsed_sec, dt, x, y, screen_width, screen_height,
dt_raw, dx_raw, dy_raw, velocity_x_raw, velocity_y_raw, velocity_raw, dv_raw,
acceleration_raw, x_normalized, y_normalized, dx, dy, velocity_x, velocity_y,
velocity, acceleration, direction_change, target_x_normalized,
target_y_normalized, target_width_normalized, target_height_normalized
```

The raw participant collection CSVs that should substantiate this cleaned file are not present in the checkout. Do not label this manifest canonical until the source, version/date, consent, cleaning history, and privacy handling are confirmed. Keep raw participant data outside Git unless an approved data policy explicitly permits otherwise. The prior successful pipeline run is evidence that the file existed in that earlier workspace state; it is not a current reproducibility guarantee.
