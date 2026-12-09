# Source: Dataset.zip/sets_summary.csv

- **Origin:** Zenodo 24676946 `Dataset.zip` → `sets_summary.csv` (2.2 KB,
  UTF-8 with BOM: read with `encoding="utf-8-sig"`).
- **clio-core tag:** `jerk/Dataset.zip/sets_summary.csv`, stored as bytes
  (`cte_read.read_csv("sets_summary.csv")`).
- **Rows:** 54, one per set.
- **Columns:** `set_id`, `participant_id`, `load_kg`, `lifts_total`,
  `imu_samples`, `duration_s`, `reference_video_available`.

## Facts

- 19 participants with 2–6 sets each; sum of `lifts_total` = 246.
- `lifts_total`: 42 sets of 5 and 12 sets of 3.
- `load_kg`: 20 kg × 42, 30 kg × 7, 40 kg × 5. **No 15 kg set**
  ([concept-paper-vs-data.md](concept-paper-vs-data.md)).
- `reference_video_available` true for 28 sets.
- `imu_samples` 3,783–11,843, always equal to `duration_s` × 100 and to the
  HDF5 `/metadata` attributes ([[source-set_h5]]).
- `lifts_total` is wrong for set_0001 (4 annotated lifts) and set_0003
  (6 annotated lifts) ([concept-phase-markers.md](concept-phase-markers.md)).
