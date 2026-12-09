# MM-CleanJerk Verification Report

**Paper:** Samarasekera et al., "MM-CleanJerk: A Synchronized Multimodal Wearable-IMU and Dual-View Video Dataset of Olympic Clean and Jerk Lifting with Phase Annotations", arXiv:2611.41034, Zenodo doi:10.5281/zenodo.24676946.

**Data source:** clio-core runtime (already running), Dataset.zip ingested via omni.yaml. Videos.zip NOT ingested. No downloads performed; all data read from clio-core using `cte_read`.

**Verification script:** `verify.py` (in this directory). It reads all 5 CSV tables and all 54 per-set HDF5 files from clio-core, computes every checkable number, and compares against the paper.

**Time to read the data:** total wall-clock time for the full verification (all CSVs + all 54 HDF5 sets, including channel completeness and annotator SD recomputation) was **1.71 seconds** (breakdown: sets_summary 0.005s, phase_markers 0.005s, sensor config 0.003s, channel completeness 0.735s, annotator data 0.808s).

---

## 1. Table of findings

| # | Finding | Paper states | Computed from data | Verdict |
|---|---------|-------------|-------------------|---------|
| 1 | Number of recording sets | 54 | 54 | Reproduced |
| 2 | Number of participants | 19 | 19 (P0001–P0019) | Reproduced |
| 3 | Total clean & jerk lifts | 246 | 246 | Reproduced |
| 4 | Lifts per set | 3 or 5 per set | sets_summary: 12 sets × 3, 42 sets × 5. phase_markers_summary: 12 × 3, 1 × 4, 40 × 5, 1 × 6 | **Inconsistent** (see below) |
| 5 | Phase-marker instances | 2,952 (246 lifts × 12 markers) | 2,952 rows | Reproduced |
| 6 | Unique phase markers | 12 | 12 (start, setup, first_pull, second_pull, clean, intermediate_rest, jerk_split, jerk_recovery, overhead_hold, descend, post_rest, end) | Reproduced |
| 7 | Annotators per marker | 3 | n_annotators = 3 for all 2,952 rows | Reproduced |
| 8 | Overall median inter-annotator SD | 69.4 ms | 69.39 ms | Reproduced (within rounding) |
| 9 | Overall 95th-percentile SD | 200.9 ms | 200.92 ms | Reproduced (within rounding) |
| 10 | Overall max SD | 266.7 ms | 266.67 ms | Reproduced (within rounding) |
| 11 | Per-marker Table 6 SD statistics | 12 rows (median, p95, max per marker) | Matches Table 6 within 0.1 ms rounding for every marker | Reproduced |
| 12 | SD recomputed from raw annotator annotations (HDF5) | not restated in paper | matches phase_markers_summary.csv (max abs diff 0.0053 ms, all close at atol=0.01) | Reproduced |
| 13 | Channel completeness | 54 × 26 × 6 = 8,424 channels; 8,094 (96.1%) complete, 168 (2.0%) partial, 162 (1.9%) missing | 8,424 channels; 8,094 complete, 168 partial, 162 missing (exact match) | Reproduced (exact) |
| 14 | Number of IMU sensor sites | 26 | 26 in HDF5 sensor_names, 26 in device_summary.csv | Reproduced |
| 15 | IMU sampling rate | 100 Hz | 100.0 Hz for all 26 devices | Reproduced |
| 16 | Sensor codes / anatomical placement | Table 3 (24 bilateral + US + LS) | sensor_names match device_summary.csv in content and order | Reproduced |
| 17 | Barbell loads | 15 kg or 20 kg barbell + 5/10 kg weights; 20 → 30 → 40 kg progression | Only 20 kg (42 sets), 30 kg (7 sets), 40 kg (5 sets). **No 15 kg set in the data** | **Partial / inconsistent** |
| 18 | Sets with synchronized reference video | 28 sets | 28 of 54 sets have reference_video_available = True | Reproduced |

### Per-marker Table 6 comparison (paper vs computed from phase_markers_summary.csv)

| Marker | Paper median (ms) | Computed median (ms) | Paper p95 (ms) | Computed p95 (ms) | Paper max (ms) | Computed max (ms) |
|--------|-------------------|----------------------|----------------|-------------------|----------------|-------------------|
| start | 69.4 | 69.39 | 216.2 | 216.24 | 250.2 | 250.19 |
| setup | 83.9 | 83.89 | 194.6 | 194.60 | 240.4 | 240.37 |
| first_pull | 50.9 | 50.92 | 170.2 | 170.23 | 250.2 | 250.19 |
| second_pull | 50.9 | 50.92 | 101.4 | 101.38 | 183.6 | 183.59 |
| clean | 69.4 | 69.39 | 153.7 | 153.66 | 189.5 | 189.54 |
| intermediate_rest | 98.1 | 98.12 | 214.3 | 214.30 | 251.7 | 251.66 |
| jerk_split | 66.7 | 66.67 | 192.4 | 192.45 | 236.5 | 236.49 |
| jerk_recovery | 83.9 | 83.89 | 207.0 | 207.04 | 250.2 | 250.19 |
| overhead_hold | 107.2 | 107.15 | 232.3 | 232.32 | 266.7 | 266.67 |
| descend | 69.4 | 69.39 | 183.6 | 183.59 | 214.3 | 214.30 |
| post_rest | 117.1 | 117.06 | 216.9 | 216.88 | 250.2 | 250.19 |
| end | 66.7 | 66.67 | 171.1 | 171.05 | 234.1 | 234.13 |
| Overall | 69.4 | 69.39 | 200.9 | 200.92 | 266.7 | 266.67 |

All per-marker values match Table 6 within 0.1 ms (rounding).

---

## 2. Not checkable from the ingested data

The following paper claims cannot be verified because Videos.zip is not ingested into clio-core (per the OMNI file, only Dataset.zip is available):

| Paper claim | Why not checkable |
|-------------|-------------------|
| Median absolute residual lag = 31.2 ms after synchronisation | Requires video movement-energy signals (YOLO keypoints) |
| Pearson correlation r increased from 0.14 ± 0.28 to 0.79 ± 0.10 after alignment | Requires video + IMU movement-energy cross-correlation |
| Residual lag 75th percentile = 76.6 ms, 95th percentile = 363.5 ms | Requires video data |
| 60 sets collected, 6 excluded (10%) during screening | Only the 54 released sets are present; the 6 excluded sets are not in the data |
| Video recorded at 30 fps, 1080p, H.264, portrait | Videos.zip not ingested |

The accelerometer range setting (4 × 9.81 m/s²) and gyroscope range (1000 deg/s) are stated in the paper but are not stored as HDF5 attributes. We can only check whether the recorded data stays within those bounds (see inconsistency #2 below).

---

## 3. Inconsistencies found

### Inconsistency 1: Lift-count mismatch between sets_summary.csv and phase_markers_summary.csv (and HDF5 annotator data)

sets_summary.csv reports `lifts_total` of either 3 or 5 per set (12 sets with 3, 42 sets with 5). However, phase_markers_summary.csv reports a different per-set lift distribution: 12 sets with 3 lifts, 1 set with 4, 40 sets with 5, and 1 set with 6. Both sum to 246 total lifts, but two individual sets disagree:

| set_id | sets_summary lifts_total | phase_markers unique lift_ids | HDF5 annotator lift_ids |
|--------|-------------------------|-------------------------------|-------------------------|
| set_0001 | 5 | [1, 2, 3, 4] | [1, 2, 3, 4] (4 lifts × 12 markers × 3 annotators = 144 entries) |
| set_0003 | 5 | [1, 2, 3, 4, 5, 6] | [1, 2, 3, 4, 5, 6] (6 lifts × 12 markers × 3 annotators = 216 entries) |

The phase_markers_summary.csv and the HDF5 annotator data agree with each other, but both contradict sets_summary.csv for these two sets. This is an internal data inconsistency.

### Inconsistency 2: Accelerometer data exceeds the stated sensor range

The paper states the accelerometer was configured to a 4 × 9.81 m/s² (= 39.24 m/s²) range. However, the recorded accel data exceeds this in 12 of 54 sets:

| set_id | max \|accel\| (m/s²) | exceeds 39.24? |
|--------|----------------------|----------------|
| set_0004 | 78.453 | yes |
| set_0005 | 78.453 | yes |
| set_0006 | 75.468 | yes |
| set_0007 | 78.451 | yes |
| set_0008 | 78.453 | yes |
| set_0009 | 78.453 | yes |
| set_0011 | 75.994 | yes |
| set_0049 | 78.453 | yes |
| set_0050 | 78.453 | yes |
| set_0051 | 78.453 | yes |
| set_0052 | 78.453 | yes |
| set_0053 | 78.453 | yes |
| set_0054 | 78.453 | yes |

The maximum observed \|accel\| is 78.453 m/s² (≈ 8 g), about double the stated 4 g range. The gyroscope data stays within its stated range (max \|gyro\| = 999.024 deg/s < 1000 deg/s). This means either the accelerometer range was not actually 4 × 9.81 m/s² during those recordings, or the data contains values beyond the configured range (clipping or saturation).

### Inconsistency 3: No 15 kg barbell load in the released data

The paper states: "The acquisition setup used either a 15kg barbell or a 20kg barbell..." and "The starting load was 20 kg, with a reduced load of 15 kg used when a participant was uncomfortable lifting 20 kg." However, sets_summary.csv contains only loads of 20 kg (42 sets), 30 kg (7 sets), and 40 kg (5 sets). No set uses a 15 kg load. The paper's mention of a 15 kg reduced load is not reflected in the released data.

### Inconsistency 4: 13 unique annotator IDs across the dataset, but the paper says "three annotators"

The paper states "Three annotators independently marked 12 events defining 11 phases in each lift." Across all 54 sets, the HDF5 annotator data contains 13 unique annotator IDs (a1 through a13). Each individual set uses exactly 3 annotators, but the specific trio differs per set (e.g., set_0001 uses a2/a3/a4, set_0002 uses a5/a6/a7, set_0003 uses a9/a10/a13, etc.). If the paper means the same three annotators annotated every lift, this is inconsistent with the data. If it means three annotators per set (with different annotators across sets), the data is consistent but the paper's wording is ambiguous.

### Not an inconsistency: sensor code type difference

The HDF5 `sensor_names` are stored as fixed-length byte strings (e.g., `b'RKP'`) while `device_summary.csv` uses plain strings (`'RKP'`). After decoding bytes to str, the 26 sensor codes match device_summary.csv in both content and order. This is a storage type difference, not a data inconsistency.

---

## 4. Summary of verdicts

| Category | Count |
|----------|-------|
| Reproduced | 13 findings (sets, participants, lifts, markers, annotators, overall SD, per-marker Table 6, SD recomputation, channel completeness (exact), 26 IMUs, 100 Hz, sensor codes, 28 video sets) |
| Inconsistent | 4 findings (lift-count mismatch for set_0001/set_0003, accel exceeds range in 12 sets, no 15 kg load, 13 annotator IDs) |
| Partial | barbell loads (20/30/40 kg present, 15 kg absent) |
| Not checkable | 5 claims (residual lag 31.2 ms, sync correlation, 60/60 excluded sets, video specs, accelerometer range setting) |

---

## 5. Methodology

`verify.py` performs the following computations directly on the clio-core data:

1. **sets_summary.csv**: counts sets, participants, total lifts; lift distribution; loads; video availability.
2. **phase_markers_summary.csv**: total marker rows, unique markers, n_annotators distribution, overall and per-marker median/p95/max SD; lift counts per set (compared against sets_summary).
3. **Channel completeness**: reads `/imu_data/accel` (N, 26, 3) and `/imu_data/gyro` (N, 26, 3) from all 54 HDF5 sets; classifies each sensor-axis channel as complete (no NaN), partial gaps (some NaN), or completely missing (all NaN); totals across all sets.
4. **Sensor configuration**: reads `sensor_names` and compares to `device_summary.csv`; checks sample rate; computes max |accel| and max |gyro| across all sets.
5. **Annotator SD recomputation**: reads `/phase_markers/annotators/{lift_id,marker_name,annotator_id,time_s}` from all 54 sets; groups by (lift, marker); computes sample SD (ddof=1) of the 3 annotator timestamps where all 3 are present; merges against `phase_markers_summary.csv` `sd_ms` and reports agreement.

All data was read from the running clio-core runtime via `cte_read`; no data was downloaded or read from any external source. Total verification time: 1.71 seconds.