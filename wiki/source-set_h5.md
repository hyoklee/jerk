# Source: Dataset.zip/sets/set_XXXX.h5 (54 files)

- **Origin:** `Dataset.zip` → `sets/set_0001.h5` … `set_0054.h5` (161 MB in
  total), written by h5py.
- **clio-core tags:** `jerk/Dataset.zip/sets/set_XXXX.h5/<path>`, one tag per
  dataset. Each tag has blobs `chunk_N`, `description` (for example
  `tensor<float32, 6960,26,3>`) and `attributes` (JSON). Groups that carry
  attributes get a tag with only `attributes`. Read with
  `cte_read.read_array(cte_read.set_tag("set_0004", "imu_data/accel"))`.

## Layout (set_0004)

| Path | Shape / type | Attributes |
|---|---|---|
| `/imu_data/accel` | (6960, 26, 3) float32 | `units` m/s^2, `sample_rate_hz` 100 |
| `/imu_data/gyro` | (6960, 26, 3) float32 | `units` deg/s, `sample_rate_hz` 100 |
| `/imu_data/time_s`, `sample_idx` | (6960,) float64 / int32 | `units` s |
| `/imu_data/sensor_names` | (26,) `S4` | — |
| `/imu_data/axis_names` | (3,) `S2` | — |
| `/metadata` (group) | — | `set_id`, `participant_id`, `load_kg`, `lifts_total`, `imu_samples`, `imu_fs_hz`, `duration_s`, `reference_video_available` (bool) |
| `/participant_metadata` (group) | — | the [[source-participant_summary_csv]] row, UTF-8 strings |
| `/phase_markers/consensus/*` | (lifts × 12,) | `frame`, `imu_idx`, `lift_id`, `marker_name` (vlen str), `mean_frame`, `n_annotators`, `sd_frames`, `sd_ms`, `time_s` |
| `/phase_markers/annotators/*` | (lifts × 12 × 3,) | `annotator_id`, `marker_name` (vlen str), `frame`, `imu_idx`, `lift_id`, `time_s` |

Missing sensors are NaN-filled
([concept-channel-completeness.md](concept-channel-completeness.md)). The
vlen strings, `S<n>` fixed strings, UTF-8 attributes, bool enums and group
attributes are why CAE needed
[concept-cae-hdf5-strings.md](concept-cae-hdf5-strings.md).
