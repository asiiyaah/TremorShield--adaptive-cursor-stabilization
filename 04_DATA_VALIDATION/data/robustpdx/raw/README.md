# RobustPDX raw inputs

- 01_raw_dataset (1).csv: raw session-level reference records. The configured validator requires Session_ID, status, r1points, r2points, and r3points; all are present.
- 02_raw_dataset_field_dictionary.xlsx: field definitions. Its 38 field names match the raw CSV's 38 headers.

The validation code parses the three encoded point-sequence columns and computes spatial summaries from them.
