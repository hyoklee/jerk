# MM-CleanJerk (arXiv:2611.41034) — verification of the paper's key findings against the ingested data

**Data source.** `Dataset.zip` of Zenodo record 24676946 (doi:10.5281/zenodo.24676946), ingested into the
running clio-core runtime under tag prefix `jerk` (62 manifest rows: 5 summary CSVs, 3 `code/` files,
54 `sets/set_XXXX.h5`, 168.1 MB of members). `Videos.zip` is **not** ingested, so every claim that needs the
videos is marked *not checkable*. All numbers below are computed by `verify.py` in this directory:

```
source ./clio_env.sh
/lus/flare/projects/IOWarp/hyoklee/jerk/venv/bin/python verify.py
```

`verify.py` prints a section-by-section report (S0 manifest, S1 CSVs, S2 HDF5 metadata/arrays/markers,
S3 completeness + ranges, S4 not-checkable list, timings) and exits 0.

## Findings table

| # | Paper states | Computed from the data | Verdict |
|---|--------------|------------------------|---------|
| 1 | 54 released sets (`set_0001`–`set_0054`) | 54 `sets/*.h5` in manifest; 54 rows in `sets_summary.csv`, ids `set_0001`..`set_0054` | **reproduced** |
| 2 | 19 athletes/participants | 19 rows in `participant_summary.csv` (`P0001`–`P0019`); 19 distinct `participant_id` in `sets_summary.csv` (2–6 sets each); sex 15 M / 4 F; experience 0–9 y; achievements from none to national/international ("novices to national competitors") | **reproduced** |
| 3 | 246 lifts | `lifts_total` sums to 246; distinct (set, lift) in `phase_markers_summary.csv` = 246; 2,952 rows = 246 × 12 | **reproduced** (but see inconsistency I2: per-set `lifts_total` ≠ annotated lifts in 2 sets) |
| 4 | Each set contains 3 or 5 consecutive lifts | `lifts_total` distribution {5: 42 sets, 3: 12 sets} → 42·5 + 12·3 = 246 | **reproduced** |
| 5 | 12 phase markers per lift defining 11 phases | 12 marker names (`start, setup, first_pull, second_pull, clean, intermediate_rest, jerk_split, jerk_recovery, overhead_hold, descend, post_rest, end`); markers ordered within every lift (no decreasing pairs) | **reproduced** (but 5 lifts have tied adjacent markers — I5) |
| 6 | All 2,952 marker instances (100 %) identified by all 3 raters | `n_annotators` = 3 in all 2,952 CSV rows; every (set, lift, marker) group in `/phase_markers/annotators` has exactly 3 rows; annotator rows = 3 × consensus rows in all 54 files. Annotator pool = 13 ids (a1–a13), 3 per set | **reproduced** |
| 7 | Median inter-annotator SD over all events 69.4 ms; 95 % within 200.9 ms (≈6 frames); all within 266.7 ms (8 frames) | From `sd_ms`: median **69.39 ms**, p95 **200.92 ms** (6.03 frames), max **266.67 ms** (8.00 frames). Recomputed from raw annotator `time_s` (sample SD, ddof=1, 2,952 groups): median **69.389**, p95 **200.924**, max **266.667 ms** | **reproduced** |
| 8 | Table 6 per-marker median / p95 / max SD (ms, n = 246 per marker) | All 13 rows (12 markers + Overall) match to 0.1 ms rounding, e.g. `start` 69.4/216.2/250.2, `first_pull` 50.9/170.2/250.2, `overhead_hold` 107.2/232.3/266.7, `post_rest` 117.1/216.9/250.2, Overall 69.4/200.9/266.7 (`verify.py` S1 prints all) | **reproduced** |
| 9 | Text: first-pull marker SD 50.9 ms, post-lift rest marker SD 117.1 ms | `first_pull` median 50.92 ms, `post_rest` median 117.06 ms | **reproduced** |
| 10 | 54 × 26 × 6 = 8,424 sensor-axis channels: 8,094 (96.1 %) complete, 168 (2.0 %) partial, 162 (1.9 %) completely missing; missing samples are NaN | Counted over all 54 sets (accel+gyro read fully): complete **8,094 (96.08 %)**, partial **168 (1.99 %)**, missing **162 (1.92 %)**, total **8,424**. NaN pattern identical in accel and gyro (0 mismatched cells). The 162 missing channels = 27 whole sensors (all 6 channels) in 15 sets (e.g. RKD ×5, LKD ×5, LAP/LHD ×3 …) | **reproduced** |
| 11 | 26 IMUs, triaxial accel + gyro at 100 Hz | `device_summary.csv` 26 rows, `sample_rate_hz`=100, units m/s² and deg/s; `imu_data/accel` and `/gyro` are `(N,26,3)` float32 in all 54 files with attrs `units`/`sample_rate_hz`=100; median Δt of `time_s` = 0.01 s → **100.0 Hz** in every set; `time_s` = `sample_idx`/100, `sample_idx` = 0..N−1, `duration_s` = N/100 = `imu_samples`/100 | **reproduced** |
| 12 | Sensor nomenclature (Table 3): 24 bilateral `{L/R}{S/E/W/H/K/A}{P/D}` + US + LS | `device_summary` codes exactly equal that set; `imu_data/sensor_names` (26, S4) equals the `device_summary` order in all 54 sets; `axis_names` (3, S2) = X,Y,Z | **reproduced** |
| 13 | HDF5 schema (Table 5): accel `(N,26,3)` float32 m/s², gyro `(N,26,3)` float32 deg/s, `time_s` `(N,)` float64, `sample_idx` `(N,)` int32, `sensor_names` `(26,)` S4, `axis_names` `(3,)` S2, consensus `(C,)`, annotators `(M,)` | `describe()` of every dataset matches exactly (e.g. `tensor<float32, 6500, 26, 3>`, `tensor<float64, 6500>`, `tensor<int32, 6500>`, `tensor<S4, 26>`, `tensor<S2, 3>`) | **reproduced** |
| 14 | Front + side videos at 30 fps for 28 sets | `reference_video_available` = True for exactly **28** of 54 sets (→ 56 MP4s, per README). fps / 1080×1920 / H.264 / portrait cannot be checked: `Videos.zip` not ingested | **reproduced (set count only); video specs not checkable** |
| 15 | Loads: 20 kg starting, 30/40 kg progression; 15 kg or 20 kg barbell + 5/10 kg plates | `load_kg` distribution: **20 kg ×42 sets, 30 kg ×7, 40 kg ×5**; per-participant progression 20→30→40 consistent with protocol. **No 15 kg set exists in the released data** | **reproduced for 20/30/40; the 15 kg option is never used** (I4) |
| 16 | Accelerometer range 4 × 9.81 m/s² (±4 g); gyroscope range 1000 deg/s | max |gyro| = **999.02 deg/s** ≤ 1000 ✓; but max |accel| = **78.453 m/s² = 7.997 g**, and **6,018 samples exceed 39.24 m/s² (4 g)** across 13 sets (`set_0004`–`set_0009`, `set_0011`, `set_0049`–`set_0054`) | **NOT reproduced for the accelerometer** — data reaches ≈8 g, twice the stated range (I1) |
| 17 | Median absolute residual sync lag 31.2 ms (p75 76.6, p95 363.5); Pearson r 0.14 ± 0.28 → 0.79 ± 0.10 | Needs YOLO keypoints from the videos; no sync statistics exist in any HDF5 metadata (attribute keys are only `set_id, participant_id, load_kg, lifts_total, imu_samples, duration_s, imu_fs_hz, reference_video_available`) | **not checkable from the data** |
| 18 | 60 sets collected, 6 (10 %) excluded in screening | Only the 54 released sets are ingested | **not checkable from the data** |
| 19 | Dataset "totalling 123 files and 8.1 GB" | Ingested `Dataset.zip` members = **62 files** (5 CSV + 3 code + 54 h5), 168.1 MB uncompressed. README: `checksums.sha256` covers **119 files** = 62 + 56 videos + README.md. 8.1 GB ≈ Dataset.zip 162.6 MB + Videos.zip 7.9 GB (Zenodo record). Paper's "123" matches no count (119/120/122) | **file count not reproduced** (I3); 8.1 GB consistent at record level |
| 20 | Consensus = average of annotators; markers mapped to frames/IMU samples/timestamps | In all 2,952 groups: stored `mean_frame` = mean of 3 annotator frames (max dev 3.3e-5, 4-dp rounding), `sd_frames`/`sd_ms` = sample SD (ddof=1) (max dev 5.0e-5 / 5.3e-3, rounding), `frame` = round(mean_frame), `time_s` = frame/30, `imu_idx` = round(frame·100/30); H5 consensus equals `phase_markers_summary.csv` field-for-field (max diff 0.0) | **reproduced** |
| 21 | Set/participant metadata in HDF5 matches the CSVs | `/metadata` attrs == `sets_summary.csv` row for all 54 sets (0 mismatches); `/participant_metadata` == `participant_summary.csv` row (only `''` vs NaN for absent fields); BMI = mass/height² (max diff 0.005, rounding) | **reproduced** |
| 22 | CC BY 4.0 licence | README §9 states CC BY 4.0 | **reproduced** (README); ethics approval no. ERC/FoE/2025/001 and prior drift/resolution numbers are not in the data → not checkable |

## Inconsistencies found

- **I1 — Accelerometer range (paper vs data).** The paper states the accelerometer was configured to
  4 × 9.81 m/s² (±4 g). The ingested data contains |accel| up to **78.453 m/s² (7.997 g)**, with **6,018 samples
  above 39.24 m/s² in 13 sets** — values impossible at a ±4 g full-scale range; the data is consistent with a
  ±8 g full-scale. The gyroscope claim (1000 deg/s) holds: max |gyro| = 999.02 deg/s.
- **I2 — `lifts_total` vs annotated lifts (inside the data).** `set_0001`: `lifts_total` = 5 in
  `sets_summary.csv` and in the H5 `/metadata`, but only **4 lifts** (48 marker rows) exist in
  `phase_markers_summary.csv` and in the H5 consensus/annotators. `set_0003`: `lifts_total` = 5 but **6 lifts**
  (72 rows) are annotated. The two compensate, so the global 246 is unaffected.
- **I3 — File count (paper vs README).** Paper: "54 recording sets, totalling **123 files**". The README says
  `checksums.sha256` covers **119 files** (= 62 Dataset.zip files, all confirmed present here, + 56 videos +
  README.md). 123 matches no consistent count (119 extracted-minus-checksums, 120 with checksums, 122 with the
  two zips). 8.1 GB is consistent (162.6 MB + 7.9 GB zips per the Zenodo record).
- **I4 — 15 kg load never appears.** The protocol mentions a reduced 15 kg barbell; released `load_kg` values
  are only 20/30/40 kg.
- **I5 — Zero-duration phases (inside the data).** 5 lifts have tied adjacent consensus markers: 4 lifts with
  `overhead_hold` == `descend` (`set_0002` lifts 1/3/4, `set_0006` lift 1), and `set_0030` lift 5 where
  `jerk_split, jerk_recovery, overhead_hold, descend, post_rest, end` are **all at frame 2873 for all three
  annotators** (raw annotations, not a consensus artifact) — i.e. that lift's entire jerk-to-end half has
  zero duration, so "11 phases per lift" is only nominal there.
- **I6 — Minor naming mismatch (paper Table 2 vs data).** Table 2 calls the last marker `end_rep` and the final
  phase `end_rest`; the dataset uses marker `end` and phase boundary `post_rest`.
- **Minor observations (not errors):** 13 distinct annotator ids (a1–a13) appear across the dataset, 3 per
  set (the paper's "three annotators" holds per lift); in 6 sets (`set_0006/0008/0009/0010/0011/0043`) the first
  lift's `start` marker is not at frame 0 (recording trimmed to the shared span); the `start` datasets under
  `phase_markers/consensus/` and `/annotators/` are empty placeholders in all 54 files.

## How long reading the data took (from `verify.py`, this run)

| phase | time |
|-------|------|
| connect to clio-core + manifest (62 rows) | 0.01 s |
| read 5 CSVs + README | 0.02 s |
| full HDF5 pass over 54 sets: metadata attrs, `sensor_names`/`axis_names`/`time_s`/`sample_idx`, consensus + annotators arrays, CSV↔H5 cross-checks | 6.06 s |
| read `accel` + `gyro` of all 54 sets for channel completeness and ranges (~168 MB of members) | 0.83 s |
| **total wall time** | **≈ 6.9 s** |

Everything was range-read from the already-running clio-core runtime via `cte_read.py`; nothing was
downloaded and no runtime was started or stopped.
