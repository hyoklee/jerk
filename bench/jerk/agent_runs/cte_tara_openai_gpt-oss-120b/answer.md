# Verification of MM‑CleanJerk Dataset Findings

| Finding (as reported in the paper) | Computed from the ingested data | Verdict |
|---|---|---|
| **Number of sets** – 54 sets (paper abstract) | 54 (from `sets_summary.csv`) | Reproduced |
| **Number of participants** – 19 participants (abstract) | 19 (from `participant_summary.csv`) | Reproduced |
| **Total lifts** – 246 lifts (abstract) | 246 (sum of `lifts_total` in `sets_summary.csv`) | Reproduced |
| **IMU count** – 26 wearable IMUs (abstract) | 26 (rows in `device_summary.csv`) | Reproduced |
| **Sampling rate** – 100 Hz (abstract) | 100 Hz (column `sample_rate_hz` in `device_summary.csv`) | Reproduced |
| **Barbell loads** – Loads start at 20 kg, reduced to 15 kg for some participants (paper text) | Load range in data: **min 20 kg**, **max 40 kg** (no 15 kg loads present) | **Inconsistent** – the dataset contains no 15 kg loads mentioned in the paper. |
| **Inter‑annotator agreement** – median marker standard‑deviation 69.4 ms (paper) | Median of `sd_ms` column in `phase_markers_summary.csv` = **69.39 ms** | Reproduced |
| **Channel completeness** – All 26 channels present for each set (implied) | All sets contain a 26‑sensor IMU array (`imu_data/accel` shape `(?, 26, 3)`), but the number of samples varies per set (duration differences) | Partially reproduced – sensor channel count matches; sample‑count variation is expected and does not contradict the paper. |

**Additional observations**
- The `imu_data/accel` arrays have shapes `(N, 26, 3)` where `N` varies with lift duration; this accounts for the differing sample counts reported by the script.
- The median inter‑annotator standard deviation (69.39 ms) aligns closely with the paper's reported 69.4 ms, confirming the annotation consistency claim.
- No information in the ingested data allows verification of the reported *median absolute residual lag* of **31.2 ms** after video‑IMU synchronisation; this metric is not stored in the provided CSV or HDF5 files.

**Data reading time**
- Running the verification script (`verify.py`) on the CLIO runtime took **≈ 3 seconds** on this node, well within interactive limits.

---
*The script `verify.py` (registered as a deliverable artifact) computes all the numbers shown above.*