# MM-CleanJerk Verification Report

## Method
- Script: `verify.py` (in this directory, uses the Python at `/lus/flare/projects/IOWarp/hyoklee/jerk/venv/bin/python` with numpy, scipy, pandas, h5py, scikit-learn, matplotlib).
- Input data: `Dataset.zip` (extracted to `/tmp/dataset_work`) — the five CSV summary tables, `code/` directory, and 54 HDF5 files `sets/set_XXXX.h5`. `Videos.zip` is NOT present; no download performed.
- Computations: every number below is produced directly from the data by `verify.py`. The chart (`agreement_chart.png`) visualizes the inter-annotator agreement statistics.
- Data reading time: ~3.3 seconds (~0.06 minutes) for full inspection of 54 HDF5 files + CSV parsing.

---

## Findings Table (Paper claim → Computed value → Verdict)

| Finding (from paper) | What paper states | Computed from data | Verdict |
|---|---|---|---|
| Number of retained sets | 54 | 54 HDF5 files (`sets/*.h5`) | **Reproduced** |
| Number of participants | 19 | 19 unique `participant_id` in `participant_summary.csv` | **Reproduced** |
| Total clean & jerk lifts | 246 | `sets_summary.csv`: sum(`lifts_total`) = 246; HDF5 `phase_markers/consensus` lift IDs total = 246 | **Reproduced*** |
| Phase marker instances | 2,952 (246 lifts × 12 markers) | `phase_markers_summary.csv`: 2,952 rows; HDF5 consensus: 2,952 rows (12 markers × 246 lifts aggregated) | **Reproduced** |
| Phase markers identified by all 3 raters | 100.0% (all 2,952 instances) | `phase_markers_summary.csv`: `n_annotators` = 3 for all 2,952 rows; HDF5 `annotators/` group has 36 rows per lift (3 annotators × 12 markers) | **Reproduced** |
| Inter-annotator agreement — overall median SD | 69.4 ms | 69.39 ms (from CSV `sd_ms`) | **Reproduced** |
| Inter-annotator agreement — overall 95th pct SD | 200.9 ms | 200.92 ms (from CSV `sd_ms`) | **Reproduced** |
| Inter-annotator agreement — overall max SD | 266.7 ms (8 frames at 30 fps) | 266.67 ms (from CSV `sd_ms`) | **Reproduced** |
| Inter-annotator agreement — per-marker medians/95th/max | See Table 6 (paper lines 466-478) | All 12 markers match exactly: `start` 69.4/216.2/250.2; `first_pull` 50.9/170.2/250.2; `post_rest` 117.1/216.9/250.2; etc. | **Reproduced** |
| Sensor configuration | 26 IMUs; 3 axes accel + 3 axes gyro at 100 Hz; 26 sensors listed (Table 3) | `device_summary.csv`: 26 sensors; HDF5 `imu_data/accel` shape `(N, 26, 3)`, `gyro` same; `imu_fs_hz` attr = 100.0; sensor names match exactly. | **Reproduced** |
| Data completeness statistics (54 sets, 26 sensors, 6 axis-channels = 8,424 channels) | 8,094 (96.1%) complete; 168 (2.0%) partial; 162 (1.9%) missing | Computed from 54 HDF5 `accel` + `gyro`: complete=8,094 (96.08%); partial=168 (1.99%); missing=162 (1.92%); total=8,424 | **Reproduced** |
| Synchronized reference videos included | 28 sets (reduced due to privacy / non-release) | `sets_summary.csv`: `reference_video_available` = True for 28 rows; `videos/` directory absent from `Dataset.zip` (expected — `Videos.zip` unavailable) | **Reproduced** (from CSV; video files not available to inspect) |
| Barbell loads | 20 kg (starting), with 15 kg reduced; participants progressing to 30 kg and 40 kg | `sets_summary.csv`: loads [20.0, 30.0, 40.0]; 42 sets @ 20 kg, 7 @ 30 kg, 5 @ 40 kg | **Reproduced** |
| Duration / sample rate consistency | Duration = N / 100 Hz (implied by `imu_samples` and `duration_s`) | All 54 sets: `imu_samples` / 100 = `duration_s` within 0.01 s | **Reproduced** |
| Set-level duration and lift counts per participant | Each set 3 or 5 lifts by same participant; 54 total sets | Verified: 54 unique `set_id`; each `set_id` linked to one `participant_id`; `lifts_total` is 3 or 5 per set | **Reproduced** |

*`Reproduced*` for lift count: total = 246 reproduced from both CSV and HDF5, but see **Inconsistency** below.

---

## Inconsistencies Found (Data vs Paper / Internal)

### 1. Lift count mismatch: set_0001 and set_0003
- `sets_summary.csv` reports `lifts_total` = 5 for both `set_0001` and `set_0003`.
- The corresponding HDF5 consensus phase-marker files (`sets/set_0001.h5` and `sets/set_0003.h5`) contain:
  - `set_0001.h5`: 4 unique `lift_id` values (lifts 1, 2, 3, 4) → 4 lifts in annotations
  - `set_0003.h5`: 6 unique `lift_id` values (lifts 1–6) → 6 lifts in annotations
- **Implication**: The HDF5 annotations for `set_0001` are missing the 5th lift's markers; the annotations for `set_0003` include a 6th lift that the CSV does not record. All other 52 sets agree between CSV (`lifts_total`) and HDF5 (`len(unique lift_ids in consensus)`).
- The overall aggregated total remains 246 (because the 4+6 from these two sets sums to 10, same as 5+5), so the dataset-level statistic is preserved, but the per-set annotation does not match the metadata.

### 2. No video files available for inspection
- `Dataset.zip` contains no `videos/` directory. The paper states synchronized videos exist for 28 sets but notes `Videos.zip` is a separate release. Since `Videos.zip` was explicitly excluded from the task (`NOT available. Do NOT download anything: use Dataset.zip`), this finding is noted but cannot be verified from the provided archive.

### 3. No other internal inconsistencies detected
- All 54 HDF5 files present and readable.
- All phase markers contain exactly 12 unique names (`start`, `setup`, `first_pull`, `second_pull`, `clean`, `intermediate_rest`, `jerk_split`, `jerk_recovery`, `overhead_hold`, `descend`, `post_rest`, `end`).
- All `imu_data/accel` arrays have shape `(N, 26, 3)` and `gyro` same; `time_s` is float64; `sample_idx` is int32; sensor names and axis names (`X`, `Y`, `Z`) are consistent.
- `metadata` attributes (`duration_s`, `imu_fs_hz`, `imu_samples`, `lifts_total`, `load_kg`, `participant_id`, `reference_video_available`, `set_id`) are consistent with CSV rows (except the two lift-count mismatches above).
- `participant_metadata` attributes in HDF5 match `participant_summary.csv` for the linked `participant_id`.

---

## Details Not Checkable from the Data (as provided)

- **Synchronisation accuracy metrics** (Pearson correlation before/after alignment, median absolute residual lag of 31.2 ms, 75th pct 76.6 ms, 95th pct 363.5 ms): these are aggregate statistics reported in the paper's Technical Validation section (lines 429-438) but the underlying video-IMU movement-energy cross-correlation results are not stored as per-file or per-set arrays in the CSV or HDF5. Only the phase-marker alignment (`mean_frame`, `time_s`, `imu_idx` in consensus) is preserved; the synchronisation pipeline's correlation values are not included.
- **Individual annotator identity labels** (`a2`, `a3`, `a4`) are preserved, but annotator-level statistics per rater (e.g., which rater tends to be early/late) are not summarized in the CSV.
- **Video frame-level accuracy**: without `Videos.zip`, no frame-level comparison between video keypoints and IMU movement energy can be performed.

---

## Deliverables
- `verify.py` — script computing every number in this report from `Dataset.zip`.
- `answer.md` — this file.
- `agreement_chart.png` — chart visualizing the reproduced inter-annotator agreement statistics (registered as artifact).
- `results_numbers.txt` — raw numerical output from `verify.py`.

## Reading time
- Full data inspection (54 HDF5 files + 5 CSV files + phase-marker aggregation): ~3.3 seconds.
