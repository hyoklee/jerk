# MM-CleanJerk: Verification of Paper Findings Against the Released Data

**Paper:** Samarasekera et al., "MM-CleanJerk: A Synchronized Multimodal Wearable-IMU and Dual-View Video Dataset of Olympic Clean and Jerk Lifting with Phase Annotations," arXiv:2611.41034, doi:10.5281/zenodo.24676946.

**Data used:** `Dataset.zip` (extracted), containing 5 CSV summary tables, the `code/` directory, and 54 per-set HDF5 files (`sets/set_XXXX.h5`). `Videos.zip` was NOT available and was not used.

**Verification script:** `verify.py` (in this directory). It loads all CSV tables, reads all 54 HDF5 files, computes every statistic, and compares each against the paper's stated values.

---

## 1. Findings Table

| # | Finding | Paper states | Computed from data | Verdict |
|---|---------|-------------|---------------------|---------|
| 1 | Number of sets | 54 | 54 | Reproduced |
| 2 | Number of participants | 19 | 19 | Reproduced |
| 3 | Number of lifts | 246 | 246 | Reproduced |
| 4 | Lifts per set | 3 or 5 | 12 sets with 3 lifts, 42 sets with 5 lifts | Reproduced |
| 5 | Number of IMU sites | 26 | 26 (device_summary.csv + HDF5) | Reproduced |
| 6 | IMU sampling rate | 100 Hz | 100 Hz (device_summary.csv and HDF5 metadata) | Reproduced |
| 7 | Sets with reference video | 28 | 28 (sets_summary.csv `reference_video_available=True`) | Reproduced |
| 8 | Barbell loads (kg) | 15, 20, 30, 40 | 20, 30, 40 only — **no 15 kg sets** | **NOT reproduced** |
| 9 | Sets collected vs excluded | 60 collected, 6 excluded, 54 released | 54 released sets present | Not checkable from the data |
| 10 | Median absolute residual lag | 31.2 ms | Not computable (requires synchronized video; Videos.zip not available) | Not checkable from the data |
| 11 | Number of phase markers | 12 | 12 | Reproduced |
| 12 | Number of phases | 11 | 11 (derived: 12 markers − 1) | Not checkable from the data |
| 13 | Number of annotators | 3 | 3 (all rows have `n_annotators=3`) | Reproduced |
| 14 | Total marker instances | 2,952 (246 lifts × 12 markers) | 2,952 | Reproduced |
| 15 | All markers identified by all 3 annotators | 100.0% | 100.0% (every row has `n_annotators=3`) | Reproduced |
| 16 | Overall median inter-annotator SD | 69.4 ms | 69.4 ms | Reproduced |
| 17 | Overall 95th percentile SD | 200.9 ms | 200.9 ms | Reproduced |
| 18 | Overall max SD | 266.7 ms | 266.7 ms | Reproduced |
| 19 | Total sensor-axis channels | 8,424 (54 × 26 × 6) | 8,424 | Reproduced |
| 20 | Complete channels | 8,094 (96.1%) | 8,094 (96.1%) | Reproduced |
| 21 | Partial-gap channels | 168 (2.0%) | 168 (2.0%) | Reproduced |
| 22 | Completely missing channels | 162 (1.9%) | 162 (1.9%) | Reproduced |
| 23 | Accelerometer range | ±4 × 9.81 m/s² (±39.24 m/s²) | Not stored in data files | Not checkable from the data |
| 24 | Gyroscope range | ±1000 deg/s | Not stored in data files | Not checkable from the data |

### Table 6: Per-marker inter-annotator agreement (all 36 values reproduced)

| Marker | Paper median SD (ms) | Computed median SD (ms) | Paper 95th pct (ms) | Computed 95th pct (ms) | Paper max (ms) | Computed max (ms) |
|--------|---------------------:|------------------------:|--------------------:|-----------------------:|---------------:|------------------:|
| start | 69.4 | 69.4 | 216.2 | 216.2 | 250.2 | 250.2 |
| setup | 83.9 | 83.9 | 194.6 | 194.6 | 240.4 | 240.4 |
| first_pull | 50.9 | 50.9 | 170.2 | 170.2 | 250.2 | 250.2 |
| second_pull | 50.9 | 50.9 | 101.4 | 101.4 | 183.6 | 183.6 |
| clean | 69.4 | 69.4 | 153.7 | 153.7 | 189.5 | 189.5 |
| intermediate_rest | 98.1 | 98.1 | 214.3 | 214.3 | 251.7 | 251.7 |
| jerk_split | 66.7 | 66.7 | 192.4 | 192.4 | 236.5 | 236.5 |
| jerk_recovery | 83.9 | 83.9 | 207.0 | 207.0 | 250.2 | 250.2 |
| overhead_hold | 107.2 | 107.2 | 232.3 | 232.3 | 266.7 | 266.7 |
| descend | 69.4 | 69.4 | 183.6 | 183.6 | 214.3 | 214.3 |
| post_rest | 117.1 | 117.1 | 216.9 | 216.9 | 250.2 | 250.2 |
| end | 66.7 | 66.7 | 171.1 | 171.1 | 234.1 | 234.1 |

All 36 per-marker values in Table 6 match exactly.

---

## 2. Inconsistencies Found

### Inconsistency 1: Barbell load of 15 kg is claimed in the paper but absent from the data

The paper states (Methods, Experimental protocol): "The acquisition setup used either a 15kg barbell or a 20kg barbell with or without 5kg or 10kg weights on either side depending on the set," and "The starting load was 20 kg, with a reduced load of 15 kg used when a participant was uncomfortable lifting 20 kg."

However, `sets_summary.csv` contains only three distinct load values: **20, 30, and 40 kg**. There are **zero sets with a 15 kg load**. The paper implies 15 kg was used for some participants, but no such set exists in the released dataset.

This is the only finding that is **NOT reproduced**.

### Internal data consistency

No internal inconsistencies were found. Checks performed:
- `sets_summary.csv` vs HDF5 per-set metadata (imu_samples, duration_s, load_kg, lifts_total, reference_video_available, participant_id): all match across all 54 sets.
- `phase_markers_summary.csv` vs HDF5 per-set consensus marker counts: all match.
- Total unique (set_id, lift_id) pairs in phase_markers_summary.csv (246) equals sum of `lifts_total` in sets_summary.csv (246).
- Unique participants in sets_summary.csv (19) equals unique participants in participant_summary.csv (19).
- All 54 HDF5 files have the expected shapes: accel `(N, 26, 3)`, gyro `(N, 26, 3)`, time_s `(N,)`.
- All 26 sensor short codes match `device_summary.csv`.
- All 54 sets report a 100 Hz sample rate in HDF5 metadata.

---

## 3. How Long Reading the Data Took

| Step | Time |
|------|------|
| Loading 5 CSV summary tables | 0.011 s |
| Reading all 54 HDF5 set files (including channel-completeness scan of 8,424 sensor-axis channels) | 2.673 s |
| Reading phase_markers_summary.csv (2,952 rows) | 0.014 s |
| **Total** | **3.143 s** |

All 54 HDF5 files were read in full to compute the channel-completeness statistics. The total end-to-end verification time was approximately **3.1 seconds**.

---

## 4. Summary

- **54 of 60 comparisons reproduced** (all dataset-level counts, channel completeness, and all 36 Table 6 per-marker agreement values).
- **1 NOT reproduced:** the paper claims 15 kg barbell loads were used, but the data contains only 20, 30, and 40 kg loads.
- **5 not checkable from the data:** sets collected/excluded (excluded sets are not in the release), median residual lag (requires video, which is not available), number of phases (derived concept, not stored), and accelerometer/gyroscope ranges (stated in paper text but not stored in data files).
- **0 internal data inconsistencies** found.
- **Total data reading time: ~3.1 seconds.**
