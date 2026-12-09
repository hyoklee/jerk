# MM-CleanJerk (arXiv:2611.41034) — verification of the paper's key findings against the ingested data

**Data source.** The dataset's `Dataset.zip` (5 summary CSVs, `code/` with 3 files, 54 × `sets/set_XXXX.h5`) and the Zenodo `README.md` were read from the already-running clio-core runtime via `cte_read.py` (`cr.manifest()`, `cr.read_csv()`, `cr.read_array()`, `cr.attributes()`). Nothing was downloaded; `Videos.zip` is not ingested. Every number below is computed by `verify.py` in this directory (69 checks; full machine-readable output in `verify_results.json` next to it). Run it with:

```bash
source ./clio_env.sh
/lus/flare/projects/IOWarp/hyoklee/jerk/venv/bin/python verify.py
```

**Verdict summary:** 57 checks reproduced, 1 not reproduced (accelerometer range), 4 informational, 5 not checkable from the ingested data (they need `Videos.zip` or the excluded sets).

## Findings table

| # | Paper states (paper.txt) | Computed from the data | Verdict |
|---|---|---|---|
| 1 | 246 lifts in 54 sets by 19 athletes (abstract) | 54 sets `set_0001`–`set_0054` (contiguous, match manifest); 19 participants `P0001`–`P0019`; `sum(lifts_total)` = 246 (42 sets × 5 + 12 sets × 3) | reproduced |
| 2 | Each set contains 3 or 5 consecutive lifts | `lifts_total` ∈ {3, 5} only: {5: 42, 3: 12} | reproduced |
| 3 | 26 IMUs on limbs and spine, triaxial accel + gyro at 100 Hz | `device_summary.csv`: 26 codes, exactly the Table-3 codes; every `set_XXXX.h5` has `accel`/`gyro` `tensor<float32, N, 26, 3>`, `sensor_names` (26, S4) identical order in all 54 sets, `axis_names` = X/Y/Z, `imu_fs_hz` = 100, uniform `time_s` grid with Δ = 0.01 s from 0, `sample_idx` = 0..N−1 | reproduced |
| 4 | Accelerometer range 4 × 9.81 m/s², gyro 1000 deg/s (Methods) | gyro: max abs over all 54 sets = 999.024 deg/s ≤ 1000, consistent. accel: max abs = **78.453 m/s²**; 6,016 samples above 39.24 in 13 of 54 sets (511 sensor-axes), e.g. `set_0004` RHD/LAD/LAP/RAD; only 2 samples sit at 39.24 and none at 78.48, i.e. no clipping at 4 g | **NOT reproduced** for accel (see inconsistencies); gyro reproduced |
| 5 | Front and side videos at 30 fps, available for 28 sets | `reference_video_available` = True for exactly 28 sets (CSV and every h5 `/metadata` agree); 30 fps corroborated by `frame = time_s × 30` on all 2,952 consensus markers (max dev 3.3e-7 s, rounding) | reproduced (28 sets, 30 fps); the MP4 properties themselves not checkable |
| 6 | 12 phase markers defining 11 phases per lift; 3 annotators | 12 canonical markers in fixed order per lift; 2,952 consensus rows = 246 lifts × 12; 8,856 annotator rows = 2,952 × 3, annotator ids `a2`, `a3`, `a4` per set | reproduced |
| 7 | All 2,952 marker instances (100%) identified by all three raters | `n_annotators` = 3 for every row of `phase_markers_summary.csv` and h5 consensus; every (set, lift, marker) group has exactly 3 annotator rows | reproduced |
| 8 | Median inter-annotator SD 69.4 ms; 95% of boundaries within 200.9 ms; all within 266.7 ms (Technical Validation) | Sample SD (ddof=1) of the 3 annotator `time_s` per marker instance, pooled over 2,952 instances: median **69.389 ms**, 95th pct **200.924 ms**, max **266.667 ms** | reproduced |
| 9 | Table 6 per-marker median / 95th pct / max SD (n = 246 per marker) | All 12 markers match to 0.1 ms exactly (table below) | reproduced |
| 10 | first_pull 50.9 ms, post_rest 117.1 ms (Background & Summary) | median SD: first_pull = 50.9 ms, post_rest = 117.1 ms | reproduced |
| 11 | 8,424 sensor-axis channels: 8,094 (96.1%) complete, 168 (2.0%) partial, 162 (1.9%) completely missing | NaN pattern of `accel`+`gyro` over 54 × 26 × 6 channels: **8,094 / 168 / 162** = 96.1% / 2.0% / 1.9%; 15 of 54 sets affected; 27 IMUs fully missing (e.g. set_0001 RAD, RAP, RKD); partial gaps of 1–80 NaN samples per channel | reproduced |
| 12 | Missing samples are NaN, not zero | NaN masks of `accel` and `gyro` are identical in every set | reproduced |
| 13 | Barbell: 15 or 20 kg bar ± 5/10 kg per side; start 20 kg, reduced 15 kg, then 30/40 kg | `load_kg` = {20: 42 sets, 30: 7, 40: 5}; all within the allowed load set; no 15/25/35 kg set in the release | reproduced (note: no 15 kg set was released) |
| 14 | Table 5 HDF5 schema: accel/gyro (N,26,3) float32, time_s (N,) float64, sample_idx (N,) int32, sensor_names (26,) S4, axis_names (3,) S2 | every set's `description` blobs match exactly; 23 tags per set file | reproduced |
| 15 | Root: five CSVs, `code/`, README, checksums; data dictionary covers the fields | manifest: 5 CSV + 3 code + 54 h5 = 62 members, 168,094,580 bytes uncompressed (160.3 MiB); README ingested separately; all 41 `data_dictionary.csv` fields exist in the tables/h5 | reproduced |
| 16 | `duration_s` = N / 100 | max abs difference = 0.0 s over 54 sets | reproduced |
| 17 | h5 metadata mirrors the CSVs | `/metadata` attrs == `sets_summary.csv` row (incl. `imu_fs_hz`=100) and `/participant_metadata` attrs == `participant_summary.csv` row for all 54 sets; BMI = mass/height² (max dev 0.0048 kg/m²) | reproduced |
| 18 | `phase_markers_summary.csv` = h5 consensus; `sd_ms` = `sd_frames` × 1000/30 | merge on (set, lift, marker): all 10 fields equal on 2,952 rows; max \|sd_ms − sd_frames·1000/30\| = 0.0033 ms | reproduced |
| 19 | Consensus = mean/SD across annotators, mapped to frames and IMU samples | recomputed `mean_frame`, `sd_frames`, `sd_ms`, `n_annotators` from the raw annotator rows match (stored values rounded to 4/2 dp); `frame` = round(mean_frame) exactly; `time_s` = frame/30; `imu_idx` = round(time_s × 100) exactly | reproduced |
| 20 | 60 sets collected, 6 excluded → 54 released | only the 54 released sets are ingested | not checkable from the data |
| 21 | Synchronisation: r 0.14 ± 0.28 → 0.79 ± 0.10; residual lag median 31.2 ms, p75 76.6 ms, p95 363.5 ms | needs YOLO keypoints from `Videos.zip` (not ingested) | not checkable from the data |
| 22 | Videos 1080×1920, H.264, portrait, faces blurred; 56 MP4s | `Videos.zip` not ingested; only the 28-set flag and the 30 fps grid are checkable (both reproduced) | not checkable from the data |
| 23 | Release "totalling 123 files and 8.1 GB" | ingested: 62 `Dataset.zip` members + README.md = 168.1 MB uncompressed; README says `checksums.sha256` covers 119 extracted files (= 54+5+3+56+README); 8.1 GB ≈ Dataset.zip 162.6 MB + Videos.zip 7.9 GB per the record metadata in `omni.yaml` | not checkable (Videos.zip not ingested); see inconsistency 3 |

### Table 6 reproduction (median / 95th pct / max SD in ms, n = 246 lifts per marker)

| marker | paper Table 6 | recomputed from raw annotator rows |
|---|---|---|
| start | 69.4 / 216.2 / 250.2 | 69.4 / 216.2 / 250.2 |
| setup | 83.9 / 194.6 / 240.4 | 83.9 / 194.6 / 240.4 |
| first_pull | 50.9 / 170.2 / 250.2 | 50.9 / 170.2 / 250.2 |
| second_pull | 50.9 / 101.4 / 183.6 | 50.9 / 101.4 / 183.6 |
| clean | 69.4 / 153.7 / 189.5 | 69.4 / 153.7 / 189.5 |
| intermediate_rest | 98.1 / 214.3 / 251.7 | 98.1 / 214.3 / 251.7 |
| jerk_split | 66.7 / 192.4 / 236.5 | 66.7 / 192.4 / 236.5 |
| jerk_recovery | 83.9 / 207.0 / 250.2 | 83.9 / 207.0 / 250.2 |
| overhead_hold | 107.2 / 232.3 / 266.7 | 107.2 / 232.3 / 266.7 |
| descend | 69.4 / 183.6 / 214.3 | 69.4 / 183.6 / 214.3 |
| post_rest | 117.1 / 216.9 / 250.2 | 117.1 / 216.9 / 250.2 |
| end | 66.7 / 171.1 / 234.1 | 66.7 / 171.1 / 234.1 |
| **overall** | **69.4 / 200.9 / 266.7** | **69.39 / 200.92 / 266.67** |

## Experiments run on the data

1. **Phase durations across all 246 lifts** (consensus `time_s`, 11 phases; median ms): start 2733, setup 1833, first_pull 700, second_pull 200, clean 1667, intermediate_rest 1167, jerk_split 1400, jerk_recovery 1467, overhead_hold 1033, descend 2150, post_rest 2367. Total lift duration median 17,683 ms, range 8,267–28,433 ms.
2. **The abstract's motivating example exists in the data:** `set_0010` lift 1 vs lift 5 have nearly equal total durations (16,633 vs 16,367 ms, Δ = 267 ms) but different phase splits — intermediate_rest 433 vs 1,133 ms and overhead_hold 1,333 vs 567 ms.

## Inconsistencies found

1. **Accelerometer range (paper vs data).** The paper (Methods) says the accelerometer was configured to 4 × 9.81 = 39.24 m/s². The data contain **6,016 samples above 39.24 m/s²** spread over 13 of 54 sets and 511 sensor-axes, with a global maximum of **78.453 m/s² ≈ 8 × 9.81** (worst: `set_0004`, RHD/LAD/LAP/RAD, Y axis). There is no clipping at 39.24 (only 2 samples sit at that value) and none at 78.48, so the recorded data are consistent with an ~8 g full scale, not a 4 g one. The gyroscope claim (1000 deg/s) is consistent (max 999.024 deg/s). The range setting itself is not stored in the HDF5 attributes, so this is a paper-vs-data inconsistency, not internally contradictory data.
2. **Marker name (paper-internal).** Table 2 of the paper calls the final marker `end_rep`, but its own Table 6, the Zenodo README, `code/dataset_loader.py` (`PHASE_MARKERS`) and all data use `end`. The data are self-consistent; the paper's Table 2 text is not.
3. **Release size (paper vs data/README, partially checkable).** The paper says the dataset "contains 54 recording sets, totalling 123 files and 8.1 GB". The ingested `Dataset.zip` has **62 members** (54 h5 + 5 CSV + 3 code files) totalling 168,094,580 bytes uncompressed, plus `README.md`; the ingested README says `checksums.sha256` covers **119 extracted files** (54 + 5 + 3 + 56 videos + README.md; 120 including the checksum file itself). Neither 62+1, nor 119/120, equals 123 — three files unaccounted for. `Videos.zip` is not ingested, so the total cannot be fully enumerated from the data, but the ingested evidence points to 120 extracted files, not 123. The 8.1 GB figure is consistent with the record-level metadata (Dataset.zip 162.6 MB + Videos.zip 7.9 GB ≈ 8.06 GB) but is not checkable from the ingested data alone.
4. **Zero-length phases (data characteristic).** Consensus timestamps live on the 30 fps frame grid, so 9 phase intervals in 5 of 246 lifts have zero length: `set_0002` lifts 1/3/4 (`overhead_hold`), `set_0006` lift 1 (`overhead_hold`), `set_0030` lift 5 (`jerk_split`, `jerk_recovery`, `overhead_hold`, `descend`, `post_rest`). The 11 phases are still defined, but not always strictly positive.
5. **Overlapping consecutive lifts (data characteristic).** The start marker of lift k+1 precedes the end marker of lift k in 191 of 192 adjacent pairs (median gap −2.37 s, range −7.27 to +22.0 s; exactly 1 pair equal). The paper makes no contiguity claim, so this is reported as a property of the annotations, not a contradiction.
6. **Loads (note, not a contradiction).** The protocol allows 15/20 kg bars with 5/10 kg plates (15/20/25/30/35/40 kg possible), but the released sets only contain 20 kg (42), 30 kg (7) and 40 kg (5) — no participant needed the 15 kg bar, and no 5 kg plates were used.

## How long reading the data took (from `verify.py` timings)

| stage | wall time |
|---|---|
| connect + manifest (62 rows) | 0.009 s |
| README + 5 summary CSVs | 0.015 s |
| full loop over 54 HDF5 sets (all 23 tags each: IMU tensors, metadata, consensus + annotator markers) | 4.70 s |
| **total** | **4.89 s** |

Bytes read from clio-core: 266,776,823 B (254.4 MiB) of decoded arrays plus the CSV/README bytes; the 54 h5 members total 168,094,580 B uncompressed (160.3 MiB) per the manifest. (An earlier exploratory pass over the same data took 3.3 s.)

## Not checked and why

- The video–IMU synchronisation statistics (r 0.14 → 0.79; residual lag 31.2 / 76.6 / 363.5 ms), video codec/resolution/face-blurring, and the exact 123-file count all require `Videos.zip`, which is not ingested. The 30 fps frame grid behind them is corroborated by the markers.
- The "60 sets collected, 6 excluded" screening claim is not checkable: only the 54 released sets exist in the ingested data.
- No rendered chart view is attached: this is a headless command-line run whose client advertised no A2UI catalogs, so no inline surface could be created; all numbers shown above are printed by `verify.py` and stored in `verify_results.json`.
