# MM-CleanJerk (arXiv:2611.41034) — data verification report

**Scope.** The paper was checked claim-by-claim against the released dataset
(`Dataset.zip`, extracted in place: 5 root CSVs, `code/` with `dataset_loader.py`,
`example_usage.ipynb`, `requirements.txt`, and 54 files under `sets/`). `Videos.zip` was
not available, so every video- or sync-related number is marked *not checkable*.
No data were modified; `verify.py` performs all checks read-only.

**Reproduce:** `/lus/flare/projects/IOWarp/hyoklee/jerk/venv/bin/python verify.py`
(Python 3.12.15, numpy/pandas/h5py). Full log in `verify_output.log`.

**How long reading the data took:** extraction of the 162,593,088-byte (155 MiB) zip ≈ 3 s;
the complete verification pass (parsing all 5 CSVs, streaming all 54 HDF5 files, recomputing
every statistic) finishes in **≈ 4–5 s wall clock** (~168 MiB on disk; the HDF5 scan alone ≈ 2.6 s).

---

## A. Findings table

| # | Paper claim (section) | Computed from data | Verdict |
|---|---|---|---|
| 1 | 54 sets released of 60 collected, 6 excluded (Background / Data Screening) | 54 `sets/set_0001..0054.h5`; 54 rows in `sets_summary.csv` | **Reproduced** (54). The "60 collected / 6 excluded" part is *not checkable* (excluded sets not shipped) |
| 2 | 246 lifts total (Abstract; Background) | `sum(lifts_total)` in `sets_summary.csv` = 246; total annotated lifts across HDF5/CSV = 246; 2952 marker rows = 246 × 12 | **Reproduced** — but see Inconsistency I-3 (set_0001 / set_0003) |
| 3 | 19 participants (Abstract; Background; Data Availability) | 19 unique `participant_id` in `participant_summary.csv`, all 19 appear in `sets_summary.csv` | **Reproduced** |
| 4 | Each set = 3 or 5 lifts (Methods, Table 2) | 12 sets with 3 lifts, 42 sets with 5 lifts; no other values | **Reproduced** |
| 5 | 26 IMUs, limbs + spine, 100 Hz, triaxial accel + gyro (Abstract; Methods) | `device_summary.csv`: 26 rows, 12 left + 12 right + 2 spine (US, LS); all `sample_rate_hz = 100.0`; HDF5 `accel`/`gyro` shape `(N, 26, 3)`, dtype float32; `time_s` uniformly 0.01 s apart for all 54 sets; `sample_idx == arange(N)`; attrs `accel_unit=m/s^2`, `gyro_unit=deg/s`, `sample_rate_hz=100.0` | **Reproduced** |
| 6 | Triaxial acceleration in m/s², angular velocity in deg/s (Table 5) | Units in HDF5 attrs and `device_summary.csv` match | **Reproduced** |
| 7 | Sensor ranges: accel 4 × 9.81 m/s², gyro 1000 deg/s (Methods) | 6,018 accel samples (0.018 %) exceed 39.24 m/s², max 78.45 ≈ 8 g; 353 samples sit at 78.0–78.5 (apparent clip level ≈ 8 × 9.81); max \|gyro\| = 999.02 deg/s | **Not reproduced — see I-3** |
| 8 | Videos at 30 fps; 28 sets have synchronised video (Abstract; Background; Data Records) | `reference_video_available=True` for exactly 28 of 54 sets (CSV and HDF5 agree). Videos themselves not in Dataset.zip; frame rate/resolution not verifiable | **Reproduced as a flag; video content not checkable** |
| 9 | 12 phase markers, 11 phases, 12 markers × 246 lifts = 2,952 marker instances; "All 2,952 marker instances (100.0%) were identified by all three raters" (Methods; Table 6) | `phase_markers_summary.csv`: 2,952 rows, 246 unique (set, lift), 12 markers × 246 rows each, `n_annotators == 3` for all 2,952 rows; HDF5 annotators = 8,856 rows = 2×2,952 | **Reproduced** |
| 10 | Median inter-annotator SD of timestamps = 69.4 ms (Abstract; Results; Table 6 Overall) | Median `sd_ms` = 69.4 ms (also 69.39 ms recomputed from raw per-annotator timestamps with ddof=1) | **Reproduced** |
| 11 | 95 % of boundaries within 200.9 ms ("≈ 6 video frames") (Abstract; Results) | `np.percentile(sd_ms, 95)` = 200.92 ms for all interpolation methods | **Reproduced** |
| 12 | All boundaries within 266.7 ms ("8 video frames") (Abstract; Table 6 Overall) | Max `sd_ms` = 266.7 ms (exactly 8 × 33.33 ms) | **Reproduced** |
| 13 | first_pull median SD 50.9 ms; post_rest median SD 117.1 ms (Background; Table 6) | 50.9 ms and 117.1 ms | **Reproduced** |
| 14 | Table 6 per-marker values (median / 95th pct / max, ms), all 12 rows | Computed per marker from `sd_ms`; all 36 values match the paper to ≤ 0.05 ms | **Reproduced (all 12 rows, exactly)** |
| 15 | "Overall" row: 69.4 / 200.9 / 266.7 (Table 6) | Matches (see #10–#12); also 69.4 ms ≈ 2.1 frames as printed | **Reproduced** |
| 16 | Channel completeness: 8,424 channels (54 × 26 × 6); 8,094 complete (96.1 %), 168 partial (2.0 %), 162 fully missing (1.9 %) (Technical Validation — Data Completeness) | Recomputed from every accel/gyro channel of all 54 files: exactly 8,094 / 168 / 162 (sums to 8,424; percentages 96.1 / 2.0 / 1.9). Missing channels concentrated in set_0001 (18: RAD/RAP/RKD), set_0002 (24: LED/RAD/RAP/RKD), set_0030–32 (6 each: LHD), set_0033–34 (24 each: LHP/LKD/LS/RHP), set_0043–45 (6 each: RKD), set_0046–48 (12 each: LAP/LKD). Partial gaps: set_0008 (156 ch, 1–80 NaN samples each, ~25–80 per channel) + set_0011 (12 ch × 1 sample) = 168 | **Reproduced exactly** |
| 17 | Mean (person) correlation rose 0.14 ± 0.28 → 0.79 ± 0.10 after sync; residual lag median 31.2 ms, 75th pct 76.6 ms, 95th pct 363.5 ms (Technical Validation — Sync) | Not present anywhere in the dataset; requires videos + sync pipeline | **Not checkable from the data** |
| 18 | Identical consensus values in `phase_markers_summary.csv` and per-set HDF5 | All 2,952 rows match on mean_frame, sd_frames, sd_ms, frame, imu_idx, time_s, n_annotators (0 mismatches); `sd_ms = sd_frames × 1000/30` (max err 0.003 ms); `time_s = frame/30` exactly; `imu_idx = round(frame × 100/30)`; markers in canonical order, non-decreasing times, exactly 12 markers per lift | **Reproduced / internally consistent** |
| 19 | `duration_s = N / imu_fs_hz`, `imu_samples` consistent (Data Dictionary) | True for all 54 sets (atol 5 ms); h5 `duration_s`, `imu_samples`, `load_kg`, `participant_id`, `reference_video_available` all match `sets_summary.csv` (0 mismatches); h5 `participant_metadata` matches `participant_summary.csv` (only missing-value representation differs: `''` vs `NA`) | **Reproduced** |
| 20 | Participant metadata plausible (Table 2; Background) | 15 M / 4 F; age 20–26 y; height 1.53–1.80 m; BMI recomputed matches `bmi_kg_m2` to ≤ 0.005; experience 0–9 y; 7 with achievements, 4 "National Level Winner" → supports "novices to national competitors" | **Reproduced (qualitative claim supported)** |
| 21 | Barbell protocol: 15 kg or 20 kg bar; participants who lifted 20 went on to 30 and 40; starting load 20 kg with 15 kg reduction option (Methods) | Loads present: 20 kg × 42 sets, 30 kg × 7, 40 kg × 5; **no 15 kg set exists**; every participant lifted 20 before 30/40. Progression 20 → 30 → 40 holds | **Mostly reproduced**; the 15 kg option is unused in the released data; no 25 kg sets either |
| 22 | Dataset totals "123 files and 8.1 GB" (Data Records) | Provided zip: 62 files, 160 MiB uncompressed. Adding 56 expected video files (28 sets × 2 views) + README.md + checksums.sha256 gives 120, not 123. README.md and checksums.sha256 are **absent** from the provided zip | **Not fully checkable / count discrepancy — see I-4** |
| 23 | README.md and checksums.sha256 present at root; 5 CSVs; code/ with loader (Data Records; Fig. 5; Code Availability) | 5 CSVs ✓, `code/dataset_loader.py` + `example_usage.ipynb` + `requirements.txt` ✓; **README.md and checksums.sha256 absent**; `videos/` absent (expected — not provided) | **Partially reproduced; 2 documented files missing** |
| 24 | "Three annotators independently identified 12 phase markers for each lift" (Abstract; Background) | Each set was annotated by a *different triple* drawn from a pool of **13 distinct annotator IDs** (a1–a13; e.g. set_0001 = {a2,a3,a4}, set_0004 = {a1,a2,a13}, set_0035 = {a11,a12,a13}, a13 appears in 21 sets). Exactly 3 annotators per lift — but not the same three throughout | **Reproduced per lift; mis-stated / misleading as a global claim — see I-2** |
| 25 | 123 files / 8.1 GB; "8,424 channels" arithmetic 54 × 26 × 6 = 8,424; 246 × 12 = 2,952 | Arithmetic checks out | **Reproduced (arithmetic)** |
| 26 | Nomenclature of 26-sensor layout (Table 3) | Matches `device_summary.csv` exactly (24 limb + US/LS; proximal/distal; left/right; spine centre) | **Reproduced** |
| 27 | Marker timestamps map to video frames (30 fps) and IMU samples (100 Hz) | `time_s == frame/30` exactly; `imu_idx == round(frame×10/3)` exactly; all 2,952 markers satisfy both | **Reproduced** |
| 28 | "2,952 phase-marker instances"; Figures 6/7 describe distributions | Confirmed 2,952 instances; per-marker n = 246 each; Figures themselves not inspectable from data (image only) | **Reproduced (counts); figures not checkable** |
| 29 | Sync "well within acceptable region for phase-level analysis" | No residual-lag data shipped; cannot recompute | **Not checkable** |
| 30 | Prior-validation numbers (2 h 12 min elbow hold, drift 1.5e-6, 0.6442°) | External to this dataset | **Not checkable from the data** |

---

## B. Inconsistencies found

**I-1. Per-set lift counts contradict both the annotations and the "three or five lifts" rule.**
`sets_summary.csv` and HDF5 `/metadata` agree with each other (both say 5 for both sets), but
- `set_0001` is declared `lifts_total = 5` in both, yet only **4 lifts have markers** (in both the CSV and the HDF5);
- `set_0003` is declared `lifts_total = 5`, yet **6 lifts have markers** (lift_id 1–6).

The two errors cancel in the totals (246 either way), but per set the data contradict both the paper's "three or five lifts per set" (set_0003 has six annotated lifts, lift_id 1–6) and the set's own declared `lifts_total` (set_0001 declares 5 but only lift_id 1–4 are annotated). Whether the metadata or the annotations are wrong cannot be resolved from the released data; both the CSVs and the HDF5 files carry the same inconsistent declaration, so it is not a single-file transcription slip.

**I-2. "Three annotators" vs a 13-annotator pool.** The paper repeatedly implies a single trio of raters ("Three annotators independently identified…", "the three human annotations", "annotator" tables). The data show 13 distinct annotator IDs, each set annotated by a different triple (a1…a13; e.g. {a2,a3,a4} for set_0001, {a8,a10,a13} for set_0024). Every marker instance still has exactly 3 ratings, so all agreement statistics are unaffected — but the paper's description of who annotated is wrong or at least materially incomplete, and inter-rater reliability estimates pool across different triples, not one fixed trio.

**I-3. Accelerometer full-scale vs data.** The paper states the accelerometers were configured for ±4 × 9.81 = ±39.24 m/s². The data contain **6,018 samples (0.018 % of accel samples, across 13 sets) exceeding 39.24 m/s²**, with a hard ceiling at ≈ 78.45 m/s² (353 samples in [78.0, 78.5]) — i.e. an apparent ≈ 8 g hardware range, not 4 g. (Gyroscope stays ≤ 999.02 dps, consistent with the stated ±1000 dps.) Either the stated configuration is wrong or the data were clipped at an 8 g range while the paper says 4 g. (Counts are NaN-safe; NaN channels are excluded from these maxima.)

**I-4. (Numbering kept for cross-reference) 123 files / 8.1 GB vs reality.** The provided `Dataset.zip` holds 62 files totalling ≈ 168 MB (155 MiB compressed) and omits `videos/`, `README.md` and `checksums.sha256`. Even granting 56 video files (28 sets × 2 views) and the two root documents, the arithmetic gives ≈ 120 files, not 123. The 8.1 GB figure is unverifiable without the videos. This may simply reflect that the provided zip is a partial export — but as shipped, the "123 files / 8.1 GB" claim cannot be confirmed, and the documented root files README.md / checksums.sha256 are absent.

**I-5. Missing 15 kg loads.** The protocol describes a 15 kg reduced barbell option (and 10 kg/side). No released set uses 15 kg (or 25 kg); loads are only {20, 30, 40} kg. Not strictly a contradiction (it is an "option"), but the released data contain no instance of it.

**I-6. Best-weight missingness.** `best_weight_kg` is missing for 4 of 19 participants (P0004, P0007, P0011, P0012). The CSV encodes this as `NA` and the HDF5 `participant_metadata` as the empty string `''`, so the two representations differ in style but agree in content (8 sets affected). The data dictionary lists `best_weight_kg` as float with no documented missing-value convention — cosmetic, not a data clash.

**Non-issues verified explicitly:** total lifts 246 (sum of `lifts_total` = 246; annotated lifts = 246); 2,952 marker rows; marker order and monotonicity (0 violations); marker↔frame↔IMU-sample alignment exact; h5↔CSV consistency (0 mismatches across sets_summary↔metadata and consensus↔CSV); BMI recomputation (max err 0.005); channel completeness exactly 8,094/168/162; per-marker agreement statistics reproduce Table 6 to ≤ 0.05 ms; overall 69.4 / 200.9 / 266.7 ms reproduce exactly.

## C. Not checkable from the provided data

- Synchronisation quality (correlation 0.14 ± 0.28 → 0.79 ± 0.10; residual lag 31.2 / 76.6 / 363.5 ms): no sync metadata or videos in the dataset.
- Video content itself (30 fps, 1080×1920, H.264, portrait, blurred faces, per-set front/side availability beyond the boolean flag).
- "60 sets collected, 6 excluded (10 %)" and the reasons for exclusion.
- Total dataset size (8.1 GB) and the exact 123-file count.
- Prior hardware validation figures (drift 1.5 × 10⁻⁶, 0.6442° resolution, 2 h 12 min elbow hold) — external references, not this dataset.
- Figures 1–7 as images (only the underlying numbers in Tables/text could be checked).

## D. Reproduction

```
cd /lus/flare/projects/IOWarp/hyoklee/jerk/agent_runs/posix_tara_inkling-2-small
/lus/flare/projects/IOWarp/hyoklee/jerk/venv/bin/python verify.py
```

Prints every number quoted above; `verify_output.log` holds the captured run.
Runtime ≈ 4–5 s (plus ≈ 3 s one-time unzip of the 155 MiB zip). Total files read: 5 CSVs + 54 HDF5.

## E. Bottom line

The headline scientific numbers — 54 sets / 246 lifts / 19 athletes, 12 markers × 3 annotators, 2,952 instances, median inter-annotator SD 69.4 ms, 95th pct 200.9 ms, max 266.7 ms, the exact per-marker Table 6 values, and the 8,094/168/162 channel-completeness split — all reproduce **exactly** from the released data. The released data are internally consistent between the CSVs and the HDF5 files. The defects found are: (i) per-set lift counts for set_0001 (says 5, 4 annotated) and set_0003 (says 5, 6 annotated); (ii) the "three annotators" wording vs a 13-person annotator pool in the release; (iii) accelerometer data exceeding the paper's stated ±4 g full scale with an apparent ≈ 8 g clip ceiling (6,018 samples); (iv) the packaging claims (123 files / 8.1 GB; README.md and checksums.sha256 at root) do not match the provided `Dataset.zip` (62 files, 160 MiB, no videos, README or checksums), though videos were legitimately omitted from what was given to us.
