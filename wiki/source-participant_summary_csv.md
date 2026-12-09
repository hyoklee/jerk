# Source: Dataset.zip/participant_summary.csv

- **Origin:** `Dataset.zip` → `participant_summary.csv` (1.5 KB, UTF-8 BOM).
- **clio-core tag:** `jerk/Dataset.zip/participant_summary.csv`.
- **Rows:** 19 (`P0001`–`P0019`).
- **Columns:** `participant_id`, `age_years`, `sex`, `height_m`,
  `body_mass_kg`, `bmi_kg_m2`, `experience_years`, `achievement`,
  `best_weight_kg`, `other_sports`.

## Facts

- 15 M / 4 F; age 20–26 (mean 22.5); height 1.53–1.80 m; mass 49–86 kg.
- Experience 0–9 years (mean 1.75); best lift 30–130 kg.
- The same values are repeated as attributes of `/participant_metadata` in
  each set file ([[source-set_h5]]). Those attributes are UTF-8 strings, which
  CAE could not ingest before the fix in
  [concept-cae-hdf5-strings.md](concept-cae-hdf5-strings.md).
