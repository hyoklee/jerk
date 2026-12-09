# Source: Dataset.zip/phase_markers_summary.csv

- **Origin:** `Dataset.zip` → `phase_markers_summary.csv` (182 KB).
- **clio-core tag:** `jerk/Dataset.zip/phase_markers_summary.csv`.
- **Rows:** 2,952 = 246 lifts × 12 markers.
- **Columns:** `set_id`, `lift_id`, `marker_name`, `n_annotators`,
  `mean_frame`, `sd_frames`, `sd_ms`, `frame`, `imu_idx`, `time_s`.

## Facts

- `n_annotators` = 3 in every row. `imu_idx` = round(`frame` × 100 / 30),
  because video is 30 fps and the IMU 100 Hz.
- `sd_ms` gives Table 6 exactly
  ([concept-inter-annotator-agreement.md](concept-inter-annotator-agreement.md)).
- Lifts per set: 4 in set_0001 and 6 in set_0003, against 5 in
  [[source-sets_summary_csv]]
  ([concept-phase-markers.md](concept-phase-markers.md)).
- This is the consensus view. The per-annotator frames are in the HDF5
  files under `/phase_markers/annotators` ([[source-set_h5]]).
