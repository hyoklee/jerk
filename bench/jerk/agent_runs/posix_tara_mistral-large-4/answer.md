# MM-CleanJerk verification report

Paper: Samarasekera et al., "MM-CleanJerk: A Synchronized Multimodal Wearable-IMU and Dual-View Video
Dataset of Olympic Clean and Jerk Lifting with Phase Annotations", arXiv:2611.41034 (text: `paper.txt`).
Data: `Dataset.zip` from Zenodo (doi:10.5281/zenodo.24676946) — the five summary CSVs, `code/`, and
`sets/set_0001.h5` … `sets/set_0054.h5`. `Videos.zip` was **not** available and nothing was downloaded.

Every number below is computed by `verify.py` in this directory. Re-run with:

```
/lus/flare/projects/IOWarp/hyoklee/jerk/venv/bin/python verify.py
```

(`verify.py` extracts `Dataset.zip` to a temp dir itself, reads all 5 CSVs and all 54 HDF5 files in
full, and prints the same report. Verdicts: **reproduced** = data match the paper; **not reproduced** =
data contradict the paper; **not checkable** = needs `Videos.zip` or information not in `Dataset.zip`.)

## Findings table

| # | Paper states | Computed from Dataset.zip | Verdict |
|---|--------------|---------------------------|---------|
| 1 | 246 lifts in 54 sets by 19 athletes (abstract, Table 1) | 54 HDF5 files `set_0001`–`set_0054` (contiguous), 54 rows in `sets_summary.csv`, 19 participants `P0001`–`P0019`; `sum(lifts_total)=246`; `phase_markers_summary.csv` has 2,952 rows = 246 lifts × 12 markers | reproduced |
| 2 | 60 sets collected, 6 (10%) excluded, 54 released | 54 released sets confirmed; the 60 collected / 6 excluded is not recorded anywhere in the release | reproduced (54 released); "60 collected, 6 excluded" not checkable |
| 3 | Each set = 3 or 5 consecutive lifts by one participant | `lifts_total` ∈ {3, 5}: 12 sets of 3, 42 sets of 5; exactly one `participant_id` per set | reproduced |
| 4 | Synchronised front+side videos for 28 sets | `reference_video_available=True` for exactly 28 of 54 sets | reproduced (flag count); the video files themselves are not in Dataset.zip, so 30 fps / 1080×1920 / H.264 claims are not checkable |
| 5 | 26 IMUs: 24 bilateral `{L/R}{S/E/W/H/K/A}{P/D}` + `US` + `LS`; 100 Hz; accel m/s², gyro deg/s (Table 3) | `device_summary.csv` has exactly those 26 codes, `sample_rate_hz=100.0`, units m/s^2 and deg/s; every HDF5 `sensor_names` (26,) equals the device table in the same order; `axis_names=['X','Y','Z']`; median `diff(time_s)`=0.01 s in all 54 files, `time_s` starts at 0, `sample_idx`=0…N−1, `imu_fs_hz`=100 | reproduced |
| 6 | Table 5 HDF5 schema: accel/gyro (N,26,3) float32, `time_s` (N,) float64, `sample_idx` (N,) int32, `sensor_names` (26,) S4, `axis_names` (3,) S2, consensus (C,) and annotators (M,) per set | all 54 files conform exactly; consensus rows = 12×lifts, annotator rows = 3× that, per set | reproduced |
| 7 | Summary tables cross-link and match the HDF5 metadata | `sets_summary.csv` == `/metadata` attrs of every set h5 (set_id, participant_id, load_kg, lifts_total, imu_samples, duration_s, reference_video_available, imu_fs_hz); `participant_summary.csv` == `/participant_metadata` attrs (54 blocks); `duration_s` = N/100 = `imu_samples`/`imu_fs_hz`; BMI = mass/height² for all 19; `phase_markers_summary.csv` == `/phase_markers/consensus` on all 2,952 rows (frame, imu_idx, time_s, mean_frame, sd_frames, sd_ms, n_annotators); `data_dictionary.csv` matches the actual CSV columns and `/imu_data` fields | reproduced |
| 8 | Channel completeness: 8,424 channels (54×26×6); 8,094 (96.1%) complete, 168 (2.0%) partial, 162 (1.9%) fully missing; NaN = missing | exactly 8,424 channels; **complete = 8,094 (96.1%), partial = 168 (2.0%), all-NaN = 162 (1.9%)**; accel and gyro NaN masks identical in every set. Fully-missing channels concentrate in RKD (60 ch), LKD (60), LHD (36), LAP (36), RAD/RAP/LHP/RHP/LS (24 each), LED (12) | reproduced |
| 9 | All 2,952 marker instances (100%) marked by all 3 raters; individual annotations preserved | `n_annotators`=3 on all 2,952 consensus rows; 8,856 annotator rows = 3×2,952; exactly 3 distinct annotator ids per set. (Pool-wide there are 13 ids, a1…a13, in 17 different triples — see inconsistencies) | reproduced |
| 10 | Overall inter-annotator SD: median 69.4 ms; 95% within 200.9 ms (≈6 frames); all within 266.7 ms (8 frames) | over all 2,952 stored `sd_ms`: median = 69.39 ms, 95th pct = 200.92 ms (6.03 frames), max = 266.67 ms (8.00 frames); 94.55% of instances ≤ 200.9 ms | reproduced |
| 11 | Table 6 per-marker median / 95th pct / max SD (n=246 each); text cites first_pull 50.9 ms, post_rest 117.1 ms | all 13 rows of Table 6 match to 0.1 ms (e.g. start 69.4/216.2/250.2, overhead_hold 107.2/232.3/266.7, post_rest 117.1/216.9/250.2, Overall 69.4/200.9/266.7); first_pull 50.9, post_rest 117.1 confirmed | reproduced |
| 12 | Consensus/agreement fields are derived from the annotator rows; markers carry frame + IMU sample + timestamp; 30 fps frame↔time mapping | recomputed from `/phase_markers/annotators`: `mean_frame` = mean and `sd_frames` = sample SD (ddof=1) of the 3 annotator frames (stored rounded to 4 dp), `sd_ms` = `sd_frames`×1000/30 (rounded to 2 dp); `frame` = round(`mean_frame`), `time_s` = `frame`/30 exactly, `imu_idx` = round(`frame`×100/30), all `imu_idx` in [0, N) — 0 mismatches on 2,952 rows | reproduced |
| 13 | 12 phase markers per lift define 11 phases | every one of the 246 lifts has exactly the 12 markers in the fixed standard order with non-decreasing frames | reproduced |
| 14 | Sync accuracy: median absolute residual lag 31.2 ms (p75 76.6, p95 363.5); Pearson r 0.14±0.28 → 0.79±0.10 | not computable: needs the videos (movement-energy cross-correlation); no lag/correlation fields exist in the HDF5 metadata (attr keys are only duration_s, imu_fs_hz, imu_samples, lifts_total, load_kg, participant_id, reference_video_available, set_id) | not checkable from the data |
| 15 | Barbell: 15 kg or 20 kg bar, ±5/10 kg plates per side; start 20 kg, then 30 and 40 kg | loads in data: 20 kg ×42 sets, 30 kg ×7, 40 kg ×5 — all consistent with a 20 kg bar + plates; **no 15 kg set exists**; every participant has ≥1 20 kg set; P0008 and P0009 have 40 kg sets without a 30 kg set | partially reproduced (15 kg option never occurs) |
| 16 | Accelerometer configured to 4×9.81 m/s², gyroscope to 1000 deg/s | max |gyro| = 999.0 deg/s (consistent with ±1000); max |accel| = **78.45 m/s² = 8.00 g**, with 6,018 of 32,634,498 samples (0.018%) above 4 g, in 13 of 54 sets (set_0004–0009, 0011, 0049–0054); no clipping at 39.24 m/s² visible | **not reproduced** for the accelerometer; gyro reproduced |
| 17 | "54 recording sets, totalling 123 files and 8.1 GB"; root has 5 CSVs + README.md + checksums.sha256 | Dataset.zip contains **62 files, 168,094,580 bytes (160 MiB)**: 5 CSVs + 3 code files + 54 h5; **no README.md, no checksums.sha256, no videos/** | not checkable as stated (123 files / 8.1 GB can only refer to the full Zenodo record incl. Videos.zip); Dataset.zip itself lacks the README.md and checksums.sha256 the paper says are in the root |

Experiment (phase structure, from consensus markers, n=246 lifts): median phase durations —
start 2.73 s, setup 1.83 s, first_pull 0.70 s, second_pull 0.20 s, clean 1.67 s,
intermediate_rest 1.17 s, jerk_split 1.40 s, jerk_recovery 1.47 s, overhead_hold 1.03 s,
descend 2.15 s, post_rest 2.37 s (11 phases; IQRs printed by `verify.py`, check I1).

## Inconsistencies found

**Between the paper and the data**

1. **Accelerometer range.** The paper states the accelerometer was configured to 4×9.81 m/s² (±4 g),
   but the released accelerometer data reach 78.45 m/s² ≈ 8.0 g in 13 sets (6,018 samples, 0.018%,
   above 4 g; sets set_0004–0009, set_0011, set_0049–0054). There is no clipping at ±39.24 m/s², so
   the stated ±4 g range does not describe the released data (possibly an ±8 g range was used, or the
   paper misstates it). Gyroscope (1000 deg/s) is consistent: max 999.0 deg/s.
2. **15 kg barbell never used.** The protocol text describes a reduced 15 kg starting load, but every
   released set is 20, 30 or 40 kg. Either no released set used the 15 kg bar, or the description does
   not match the release.
3. **"123 files and 8.1 GB" / README / checksums.** Dataset.zip (all we have) holds 62 files /
   168 MB and contains neither the `README.md` nor the `checksums.sha256` the Data Records section
   says sit in the root. The 123-file/8.1-GB figure can only be true of the full Zenodo record
   including Videos.zip (not checkable here).
4. **Paper-internal naming:** Table 2 calls the final marker `end_rep`; Table 6, the CSVs and the HDF5
   files all use `end`.

**Inside the data itself**

5. **Per-set lift counts disagree with the annotations in two sets.** `set_0001`: `lifts_total`=5 in
   both `sets_summary.csv` and the h5 `/metadata`, but only 4 lifts are annotated (48 consensus rows;
   the CSV agrees with the h5). The recording ends at 65.0 s immediately after lift 4's `end` marker
   (imu_idx 6497 of 6500), i.e. the 5th lift was never annotated. `set_0003`: `lifts_total`=5 but
   **6** lifts are annotated (72 rows). The two errors cancel, so the headline total of 246 lifts is
   still correct.
6. **Boundary sharing between consecutive lifts is not universal.** In 182 of 192 consecutive-lift
   pairs, `start(k+1)` = `post_rest(k)` and `setup(k+1)` = `end(k)`; 10 pairs violate it (set_0003
   lift1→2, set_0024 lift2→3 and 4→5, set_0030 lift4→5, set_0033 lift1→2, 2→3, 4→5, set_0041 lift1→2,
   set_0045 lift4→5, set_0046 lift4→5 — some off by 1–3 frames, set_0024 lift2→3 and set_0030 lift4→5
   have genuinely separate rest intervals).
7. **Degenerate lift:** set_0030 lift 5 has its last five markers (jerk_recovery, overhead_hold,
   descend, post_rest, end) all at frame 2873 — at least 4 zero-length phases in one lift (the only
   lift with ≥4).
8. **Annotator pool larger than "three annotators" suggests.** Each set has exactly 3 annotator ids,
   but across the 54 sets there are 13 distinct ids (a1…a13) forming 17 different triples, so the same
   three people did not annotate every set.
9. **Cosmetic:** `participant_summary.csv` encodes empty fields as the strings `None`/`NA` where the
   h5 `/participant_metadata` attrs use `''`/NaN; stored `sd_frames`/`mean_frame` are rounded to 4 dp
   and `sd_ms` to 2 dp (rounding only — recomputed values match after rounding).

## How long reading the data took

Measured by `verify.py` on this machine (final clean run, zip extracted by the script itself):

| step | time |
|------|------|
| extract Dataset.zip (62 files, 168 MB) to temp dir | 1.17 s |
| read the 5 summary CSVs (incl. 182 KB phase_markers_summary.csv) | 0.01 s |
| read all 54 HDF5 files in full — accel + gyro (N,26,3) float32, time_s, sample_idx, metadata attrs, consensus + annotator markers — 168 MB total | 4.21 s |
| **total wall time of `verify.py`** | **5.41 s** |

(A first cold-cache run of the same script took 11.2 s total, 10.5 s of it in the HDF5 read; the
numbers above are from the repeat run.)
