# MM-CleanJerk Verification — Key Findings vs Data

Data read from clio-core (ingested `omni.yaml` / Dataset.zip) using `cte_read.py`. No downloads performed. Script: `verify.py`. Read time: **~14.0 s** (full scan of 54 HDF5 sets + CSV tables + array computations).

---

## Findings Table

| What the paper states (arXiv:2611.41034 / paper.txt) | What was computed from the data (`verify.py`) | Verdict |
|---|---|---|
| 54 recording sets retained (60 collected, 6 excluded) | `sets_summary.csv` has 54 rows; manifest has 54 `.h5` tags (`jerk/Dataset.zip/sets/set_XXXX.h5`) | **Reproduced** |
| 19 athletes / participants | `participant_summary.csv`: 19 unique `participant_id` (P0001–P0019) | **Reproduced** |
| 246 lifts performed (3 or 5 per set) | `sets_summary.csv`: `lifts_total` sums to 246; per-set counts are 3 or 5 only | **Reproduced** |
| 26 IMUs (accel + gyro) at 100 Hz; 26 sensor sites | `device_summary.csv`: 26 rows; HDF5 `imu_data/sensor_names` has 26 entries; accel array shape `(N,26,3)`; gyro `(N,26,3)`; `metadata.imu_fs_hz` = 100 | **Reproduced** |
| 3 annotators independently marked 12 phase markers for each lift | `phase_markers_summary.csv`: 2,952 rows (= 246 lifts × 12 markers); `n_annotators` = 3 for all rows | **Reproduced** |
| Inter-annotator agreement: median SD = 69.4 ms; 95th pct = 200.9 ms; max = 266.7 ms | CSV aggregates: median 69.39 ms; 95th pct 200.92 ms; max 266.67 ms | **Reproduced** |
| Agreement per marker (Table 6): first_pull 50.9; second_pull 50.9; overhead_hold 107.2; post_rest 117.1; etc. | Per-marker medians from CSV match exactly (see `verify.py` output section 5c) | **Reproduced** |
| Data completeness: 8,424 axis-series; 8,094 complete (96.1%), 168 partial (2.0%), 162 missing (1.9%) | Direct HDF5 array scan over 54 sets × 26 sensors × 3 axes × accel+gyro = 8,424 axis-series: 8,094 complete / 168 partial / 162 missing — exact match | **Reproduced** |
| 28 sets have synchronized front/side reference video | `sets_summary.csv`: 28 `True`; 26 `False` | **Reproduced** |
| Barbell loads: 15 kg (reduced), then 20 kg, 30 kg, 40 kg if comfortable | `sets_summary.csv`: loads present are **20, 30, 40** only. No 15 kg set exists in CSV or HDF5 metadata. Load counts: 42 @ 20 kg, 7 @ 30 kg, 5 @ 40 kg. | **Not reproduced / discrepancy** |
| 12 phase markers (start → end) define 11 phases | CSV consensus array includes all 12 markers; annotator array only includes 10 (start → overhead_hold), with `post_rest` and `end` computed separately in consensus — expected from workflow | **Reproduced** (structure consistent) |
| Video at 30 fps; IMU at 100 Hz; synchronised offline; median absolute residual lag = 31.2 ms | Not directly verifiable from ingested CSV/HDF5 (requires movement-energy cross-correlation computation on raw video). `metadata` shows `duration_s`, `imu_samples`, `load_kg`, `lifts_total` as expected. Residual lag statistics are reported only in paper; the dataset itself does not contain the lag values (they describe the synchronisation process, not a per-file field). | **Not checkable from the ingested data** (method described, not stored per-set) |

---

## Inconsistencies / Issues Found

1. **15 kg load missing from release.** The paper states "The acquisition setup used either a 15 kg barbell or a 20 kg barbell with or without 5 kg or 10 kg weights... A reduced load of 15 kg used when a participant was uncomfortable." The released CSV (`sets_summary.csv`) and all 54 HDF5 `metadata` groups contain only 20, 30, and 40 kg. No 15 kg set is present. This means either the 15 kg sets were among the 6 excluded sets, or they were never released. The paper does not explicitly say the reduced-load sets were excluded, so this is a minor discrepancy.

2. **Video availability.** Confirmed exactly 28/54 (`reference_video_available` = True), matching the paper. No inconsistency.

3. **Phase-marker structure.** The annotator arrays (`phase_markers/annotators/*`) contain only 10 markers (`start` through `overhead_hold`), while the consensus arrays (`phase_markers/consensus/*`) include all 12 (`post_rest`, `end` added). This is consistent with the paper's explanation that consensus is computed separately for rest/end markers; not an error.

4. **No internal contradictions inside the dataset.** All 54 HDF5 files have consistent shapes (`(N,26,3)` accel, `(N,26,3)` gyro, `(N,)` time), consistent `imu_fs_hz` = 100, consistent sensor names, and CSV keys (`set_id`, `participant_id`) link correctly across `sets_summary.csv`, `participant_summary.csv`, and HDF5 `metadata` attributes.

5. **Timing / synchronisation statistics.** The paper reports mean Pearson correlation 0.14 → 0.79, median absolute residual lag 31.2 ms, 75th pct 76.6 ms, 95th pct 363.5 ms. These values describe the synchronisation pipeline output; they are not stored as per-set fields in the HDF5 or CSV. Therefore they cannot be independently reproduced from the ingested data alone (would require re-running the YOLOv11x-pose + cross-correlation pipeline on the video files, which are in `Videos.zip` and NOT ingested). **Not checkable** from the available ingested content.

---

## How Long Reading the Data Took

- `verify.py` execution (reading manifest, 5 CSV tables, all 54 `.h5` arrays, computing completeness and agreement): **~14.0 seconds**.
- Per-set array reads (accel + gyro for all 54 sets) dominate; CSV reads are sub-second.
- The dataset fits easily in memory; no streaming or external downloads required.

---

## Files Produced

- `verify.py` — script computing every reported number from the ingested clio-core data.
- This `answer.md` — findings table, verdicts, and discrepancy notes.
- Intermediate plot (`phase_agree_intermediate.png`) registered as artifact; not required for final deliverable but shows agreement ranking visually.

No external downloads performed; all evidence drawn from `omni.yaml` / `Dataset.zip` as ingested by the running clio-core runtime.
