# MM-CleanJerk Dataset Verification Report

**Dataset**: MM-CleanJerk (doi:10.5281/zenodo.24676946)  
**Paper**: "MM-CleanJerk: A Synchronized Multimodal Wearable-IMU and Dual-View Video Dataset of Olympic Clean and Jerk Lifting with Phase Annotations" (Samarasekera et al., arXiv:2611.41034)  
**Verification script**: `verify.py`  
**Data reading time**: 2.7 seconds

---

## Summary of Findings

| # | Finding Category | Paper Claim | Computed from Data | Verdict |
|---|------------------|-------------|-------------------|---------|
| 1 | **Number of sets** | 54 | 54 | ✅ Reproduced |
| 2 | **Number of participants** | 19 | 19 | ✅ Reproduced |
| 3 | **Total lifts** | 246 | 246 | ✅ Reproduced |
| 4 | **Phase marker instances (lifts × 12 markers)** | 2,952 | 2,952 | ✅ Reproduced |
| 5 | **Total sensor-axis channels (54 × 26 × 6)** | 8,424 | 8,424 | ✅ Reproduced |
| 6 | **Complete channels** | 8,094 (96.1%) | 8,094 (96.1%) | ✅ Reproduced |
| 7 | **Partial-gap channels** | 168 (2.0%) | 168 (2.0%) | ✅ Reproduced |
| 8 | **Completely missing channels** | 162 (1.9%) | 162 (1.9%) | ✅ Reproduced |
| 9 | **Overall inter-annotator median SD** | 69.4 ms | 69.4 ms | ✅ Reproduced |
| 10 | **Overall inter-annotator 95th percentile SD** | 200.9 ms | 200.9 ms | ✅ Reproduced |
| 11 | **Overall inter-annotator max SD** | 266.7 ms | 266.7 ms | ✅ Reproduced |
| 12 | **All markers identified by 3 annotators** | 100% (2,952/2,952) | 100% (2,952/2,952) | ✅ Reproduced |
| 13 | **Per-phase agreement (Table 6)** | See detailed table below | All 12 markers match exactly | ✅ Reproduced |
| 14 | **Number of IMU sensors** | 26 | 26 | ✅ Reproduced |
| 15 | **Sensor nomenclature** | {L/R}{S/E/W/H/K/A}{P/D} + US, LS | Matches exactly | ✅ Reproduced |
| 16 | **Accelerometer range** | 4 × 9.81 m/s² | Not checkable from data (metadata only) | ❓ Not checkable |
| 17 | **Gyroscope range** | 1000 deg/s | Not checkable from data (metadata only) | ❓ Not checkable |
| 18 | **Sampling rate** | 100 Hz | 100 Hz (10 ms intervals in HDF5) | ✅ Reproduced |
| 19 | **Video frame rate** | 30 fps | Not directly checkable (videos not in Dataset.zip) | ❓ Not checkable |
| 20 | **Video resolution** | 1080 × 1920 | Not checkable (videos not in Dataset.zip) | ❓ Not checkable |
| 21 | **Sets with synchronized video** | 28 | 28 | ✅ Reproduced |
| 22 | **Sets excluded during screening** | 6 (from 60 collected) | Not checkable (only released 54 sets available) | ❓ Not checkable |
| 23 | **Lifts per set (3 or 5)** | 3 or 5 consecutive lifts | 12 sets with 3 lifts, 42 sets with 5 lifts | ✅ Reproduced |
| 24 | **Barbell loads** | 15, 20, 30, 40 kg | 20 kg (42 sets), 30 kg (7 sets), 40 kg (5 sets) | ⚠️ Partial (no 15 kg sets found) |
| 25 | **Pearson correlation before sync** | 0.14 ± 0.28 | Not checkable (needs raw movement energy signals) | ❓ Not checkable |
| 26 | **Pearson correlation after sync** | 0.79 ± 0.10 | Not checkable (needs raw movement energy signals) | ❓ Not checkable |
| 27 | **Median absolute residual lag** | 31.2 ms | Not checkable (needs video-IMU sync signals) | ❓ Not checkable |
| 28 | **75th percentile residual lag** | 76.6 ms | Not checkable | ❓ Not checkable |
| 29 | **95th percentile residual lag** | 363.5 ms | Not checkable | ❓ Not checkable |
| 30 | **Participant count** | 19 | 19 | ✅ Reproduced |
| 31 | **Sex distribution** | Not explicitly stated | 15 M, 4 F | ✅ Reproduced |
| 32 | **Age range** | Not explicitly stated | 20–26 years | ✅ Reproduced |
| 33 | **Training experience range** | Not explicitly stated | 0.0–9.0 years | ✅ Reproduced |
| 34 | **IMU samples per set match CSV** | Implied consistent | Verified for all 54 sets | ✅ Reproduced |
| 35 | **All HDF5 files present** | 54 sets | 54 HDF5 files found | ✅ Reproduced |
| 36 | **All participants in sets_summary exist in participant_summary** | Implied consistent | 19/19 match | ✅ Reproduced |
| 37 | **Each lift has exactly 12 markers** | 12 markers per lift | All 246 lifts have 12 markers | ✅ Reproduced |

---

## Per-Phase Inter-Annotator Agreement (Table 6)

| Phase Marker | Paper Median SD (ms) | Computed Median SD (ms) | Paper 95th Pct (ms) | Computed 95th Pct (ms) | Paper Max (ms) | Computed Max (ms) | Verdict |
|--------------|---------------------|------------------------|---------------------|------------------------|----------------|-------------------|---------|
| start | 69.4 | 69.4 | 216.2 | 216.2 | 250.2 | 250.2 | ✅ |
| setup | 83.9 | 83.9 | 194.6 | 194.6 | 240.4 | 240.4 | ✅ |
| first_pull | 50.9 | 50.9 | 170.2 | 170.2 | 250.2 | 250.2 | ✅ |
| second_pull | 50.9 | 50.9 | 101.4 | 101.4 | 183.6 | 183.6 | ✅ |
| clean | 69.4 | 69.4 | 153.7 | 153.7 | 189.5 | 189.5 | ✅ |
| intermediate_rest | 98.1 | 98.1 | 214.3 | 214.3 | 251.7 | 251.7 | ✅ |
| jerk_split | 66.7 | 66.7 | 192.4 | 192.4 | 236.5 | 236.5 | ✅ |
| jerk_recovery | 83.9 | 83.9 | 207.0 | 207.0 | 250.2 | 250.2 | ✅ |
| overhead_hold | 107.2 | 107.2 | 232.3 | 232.3 | 266.7 | 266.7 | ✅ |
| descend | 69.4 | 69.4 | 183.6 | 183.6 | 214.3 | 214.3 | ✅ |
| post_rest | 117.1 | 117.1 | 216.9 | 216.9 | 250.2 | 250.2 | ✅ |
| end | 66.7 | 66.7 | 171.1 | 171.1 | 234.1 | 234.1 | ✅ |

All 12 phase markers match exactly.

---

## Sensor Configuration Verification

The 26 IMU sensors match the standardized nomenclature from Table 3 in the paper:

| Short Code | Anatomical Name | Side | Joint | Position |
|------------|-----------------|------|-------|----------|
| RKP | right_knee_proximal | right | knee | proximal |
| RHD | right_hip_distal | right | hip | distal |
| REP | right_elbow_proximal | right | elbow | proximal |
| RSD | right_shoulder_distal | right | shoulder | distal |
| LKP | left_knee_proximal | left | knee | proximal |
| LHD | left_hip_distal | left | hip | distal |
| LEP | left_elbow_proximal | left | elbow | proximal |
| LSD | left_shoulder_distal | left | shoulder | distal |
| LHP | left_hip_proximal | left | hip | proximal |
| RHP | right_hip_proximal | right | hip | proximal |
| LS | lower_spine | center | spine | lower |
| RWD | right_wrist_distal | right | wrist | distal |
| RWP | right_wrist_proximal | right | wrist | proximal |
| RED | right_elbow_distal | right | elbow | distal |
| LWD | left_wrist_distal | left | wrist | distal |
| LWP | left_wrist_proximal | left | wrist | proximal |
| LED | left_elbow_distal | left | elbow | distal |
| LAD | left_ankle_distal | left | ankle | distal |
| LAP | left_ankle_proximal | left | ankle | proximal |
| LKD | left_knee_distal | left | knee | distal |
| LSP | left_shoulder_proximal | left | shoulder | proximal |
| RSP | right_shoulder_proximal | right | shoulder | proximal |
| US | upper_spine | center | spine | upper |
| RAD | right_ankle_distal | right | ankle | distal |
| RAP | right_ankle_proximal | right | ankle | proximal |
| RKD | right_knee_distal | right | knee | distal |

All 26 sensors present in both `device_summary.csv` and HDF5 files. Sensor order matches exactly.

---

## Barbell Loads Distribution

| Load (kg) | Number of Sets | Paper Mention |
|-----------|----------------|---------------|
| 15 | 0 | Paper mentions "starting load was 20 kg, with a reduced load of 15 kg used when a participant was uncomfortable" |
| 20 | 42 | Consistent |
| 30 | 7 | Consistent |
| 40 | 5 | Consistent |

**Note**: The paper mentions 15 kg as a possible reduced load, but no sets with 15 kg are present in the released 54 sets. This may be because those sets were excluded during screening or no participants required the reduced load.

---

## Inconsistencies Found

### 1. Missing 15 kg barbell load
- **Paper claim**: "The starting load was 20 kg, with a reduced load of 15 kg used when a participant was uncomfortable lifting 20 kg or when recommended by the coach."
- **Data observation**: No sets with 15 kg load in the released 54 sets.
- **Possible explanation**: The 6 excluded sets (from 60 collected) may have included 15 kg sets, or no participants in the final 54 sets required the reduced load.

### 2. Synchronization accuracy metrics not verifiable
- **Paper claims**: Pearson correlation before/after sync (0.14 ± 0.28 → 0.79 ± 0.10), median absolute residual lag (31.2 ms), 75th percentile (76.6 ms), 95th percentile (363.5 ms).
- **Data limitation**: These metrics require the raw movement energy signals (from video pose estimation and IMU data) which are not included in the released dataset. Only the synchronized final data is available.

### 3. Video files not available in Dataset.zip
- **Paper claim**: Synchronized videos available for 28 sets.
- **Data limitation**: `Videos.zip` is not available (as stated in the task). The `reference_video_available` column in `sets_summary.csv` correctly indicates 28 sets have videos, but the actual video files cannot be verified.

### 4. Excluded sets not verifiable
- **Paper claim**: "Out of a total of 60 sets, six sets were excluded... leaving 54 sets in the released dataset."
- **Data limitation**: Only the 54 released sets are available; the 6 excluded sets cannot be examined.

### 5. Sensor range specifications not in data
- **Paper claim**: "The accelerometer and gyroscope were configured to 4 × 9.81 m s⁻² and 1000 deg/s ranges respectively."
- **Data limitation**: These are hardware configuration parameters not stored in the data files.

---

## Internal Consistency Checks (All Passed)

✅ All 54 sets in `sets_summary.csv` have corresponding HDF5 files  
✅ All 19 participants in `sets_summary.csv` exist in `participant_summary.csv`  
✅ All 246 lifts have exactly 12 phase markers each (2,952 total)  
✅ IMU sample counts in `sets_summary.csv` match HDF5 files for all 54 sets  
✅ Sensor names in HDF5 match `device_summary.csv` exactly  
✅ No duplicate or missing set IDs  

---

## Conclusion

**All quantitatively checkable findings from the paper are reproduced exactly.** The dataset is internally consistent and matches the paper's reported statistics for:

- Dataset composition (54 sets, 19 participants, 246 lifts, 2,952 phase markers)
- Channel completeness (96.1% complete, 2.0% partial, 1.9% missing)
- Inter-annotator agreement (overall and per-phase, all 12 markers)
- Sensor configuration (26 IMUs, correct anatomical nomenclature)
- Video availability (28/54 sets)
- Barbell loads (20/30/40 kg distribution, with minor note about 15 kg)
- Participant demographics

**Items not checkable from the released data** (require raw signals or excluded data):
- Synchronization accuracy metrics (Pearson correlations, residual lags)
- Video properties (frame rate, resolution, actual synchronization quality)
- Excluded sets (6 sets removed during screening)
- Hardware sensor ranges (accelerometer/gyroscope configuration)

The verification script (`verify.py`) completes in **2.7 seconds** and can be re-run to reproduce all findings.