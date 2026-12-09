# MM-CleanJerk: key findings checked against the data

Paper: Samarasekera et al., "MM-CleanJerk: A Synchronized Multimodal
Wearable-IMU and Dual-View Video Dataset of Olympic Clean and Jerk Lifting
with Phase Annotations", arXiv:2611.41034 ([jerk.pdf](jerk.pdf)).
Data: Zenodo record 24676946 (doi:10.5281/zenodo.24676946, v1, CC-BY-4.0):
Dataset.zip (162.6 MB), Videos.zip (7.9 GB), README.md, checksums.sha256.

Every number below comes from [`src/ref/jerk_verify.py`](../src/ref/jerk_verify.py).
It reads either the unzipped Dataset.zip or the clio-core copy ingested by
[`omni/mm_cleanjerk.omni.yaml`](../omni/mm_cleanjerk.omni.yaml), and both
reads print the same JSON
([`bench/jerk/results/reference_verify.json`](../bench/jerk/results/reference_verify.json)).
Videos.zip was not downloaded or ingested.

## Claims the data reproduces

| Paper claim | Data | Status |
|---|---|---|
| 54 sets, 19 athletes, 246 lifts | 54 `sets/set_XXXX.h5`; 19 participants in `participant_summary.csv` and in `sets_summary.csv`; `sum(lifts_total)` = 246 | reproduced |
| 3 or 5 lifts per set | 42 sets × 5 + 12 sets × 3 | reproduced (but see I-1) |
| 28 sets have reference video | `reference_video_available` true in 28 rows | reproduced |
| 26 IMUs, 100 Hz, accel + gyro | 26 rows in `device_summary.csv`; `imu_fs_hz` 100 and `imu_samples` = `duration_s` × 100 in all 54 files | reproduced |
| 12 phase markers per lift, 3 annotators | 2,952 marker rows = 246 × 12, all `n_annotators` = 3, no marker order violations | reproduced |
| Inter-annotator SD (Table 6): median 69.4, p95 200.9, max 266.7 ms | Same from the CSV and when recomputed from the 8,856 per-annotator rows in the HDF5 files (0 mismatches) | reproduced |
| Per-marker SD (Table 6): first_pull and second_pull lowest (median 50.9 ms), post_rest highest (117.1 ms) | Every Table 6 cell reproduces | reproduced |
| Channel completeness: 8,424 channels; 8,094 complete (96.1 %), 168 partial (2.0 %), 162 missing (1.9 %) | 8,094 / 168 / 162 | reproduced |
| Frame-to-IMU index mapping | `imu_idx` = round(frame × 100 / 30) in every row | reproduced |
| Lift duration | median 17.68 s (8.27–28.43 s) | consistent |

## Inconsistencies and findings the paper does not state

| # | Finding | Evidence |
|---|---|---|
| I-1 | **Lift counts disagree for two sets.** The phase markers hold 4 lifts for `set_0001` and 6 for `set_0003`, while `sets_summary.csv` and the HDF5 `/metadata` say 5 for both. The two errors cancel, so 246 holds in both places. | `lift_count_mismatch` in the reference JSON (first reported by the inkling-2-small and nemotron-35-super-vl agents; the reference script was extended to check it) |
| I-2 | **Accelerometer range is ±8 g, not ±4 g, in 13 sets.** The paper states 4 × 9.81 = 39.24 m/s². 6,018 accel samples exceed it, up to 78.45 m/s² (≈ 8 g). They are all in sets 0004–0009, 0011 (P0003–P0006) and 0049–0054 (P0018–P0019), mostly ankle and knee sensors. The other 41 sets clip at 39.23 m/s². | `accel_abs_max` 78.45 |
| I-3 | **No 15 kg load.** The protocol describes a 15 kg (reduced) bar option, but every set used 20, 30 or 40 kg (42 / 7 / 5 sets). P0008 and P0009 went from 20 kg straight to 40 kg. | `loads` |
| I-4 | **Gyroscope saturation.** 908 samples sit at ≥ 999 deg/s, which is the ±1000 deg/s rail (max 999.0). Peak angular velocities are clipped. | `gyro_abs_max` 999.0 |
| I-5 | **Where the gaps are.** All 168 partial channels are in `set_0008` (156) and `set_0011` (12). The 162 missing channels are whole sensors in 13 other sets (0001, 0002, 0030–0034, 0043–0048). The paper gives totals only. | channel scan |
| I-6 | **Synchronisation claims cannot be checked from Dataset.zip.** These are the r 0.14 → 0.79 correlation and the 31.2 / 76.6 / 363.5 ms residual lag. They need keypoints from Videos.zip, and no sync statistics are stored in the HDF5 files. | — |

Participants: 15 M / 4 F, ages 20–26.

## Where each finding lives in clio-core

[`omni/mm_cleanjerk.omni.yaml`](../omni/mm_cleanjerk.omni.yaml) stages
Dataset.zip from Zenodo with ranged reads. The tags it produces:

- `jerk/Dataset.zip/<name>.csv`: the five CSVs as bytes (`sets_summary`,
  `participant_summary`, `phase_markers_summary`, `device_summary`,
  `data_dictionary`). Covers counts, loads, markers and Table 6 (I-1, I-3).
- `jerk/Dataset.zip/sets/set_XXXX.h5/imu_data/{accel,gyro,time_s,...}`: one
  tag per dataset, with `chunk_N` blobs, a `description` such as
  `tensor<float32, 6960,26,3>` and the attributes as JSON. Covers completeness,
  sensor ranges and the 100 Hz check (I-2, I-4, I-5).
- `jerk/Dataset.zip/sets/set_XXXX.h5/phase_markers/{annotators,consensus}/*`:
  per-annotator frames, used to recompute the SD values (I-1).
- `jerk/Dataset.zip/sets/set_XXXX.h5/metadata`,
  `.../participant_metadata`: group attributes as JSON. These needed the
  clio-core fix described in
  [wiki/concept-cae-hdf5-strings.md](../wiki/concept-cae-hdf5-strings.md).
