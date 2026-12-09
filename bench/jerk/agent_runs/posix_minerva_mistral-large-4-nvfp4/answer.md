# MM-CleanJerk (arXiv:2611.41034) — verification of the paper's claims against Dataset.zip

**Data used:** `Dataset.zip` in this directory (Zenodo doi:10.5281/zenodo.24676946, as downloaded):
5 root CSVs, `code/` (3 files), and 54 per-set HDF5 files `sets/set_0001.h5` … `sets/set_0054.h5`
(62 files, 168,094,580 bytes uncompressed). `Videos.zip` was not available and nothing was downloaded.

**How the numbers were computed:** every figure below is produced by [`verify.py`](verify.py)
(run: `python verify.py`, which extracts `Dataset.zip` to `Dataset_extracted/` if needed and prints a
full report plus a verdict table). The figure [`verify_figure.png`](verify_figure.png) is also produced
by `verify.py`. Python: `/lus/flare/projects/IOWarp/hyoklee/jerk/venv/bin/python`.

## Findings table — paper statement vs. computed from the data

| # | Paper states | Computed from data | Verdict |
|---|---|---|---|
| 1 | 54 released sets (60 collected, 6 excluded) | 54 `sets/set_XXXX.h5`, contiguous `set_0001`–`set_0054`; 54 rows in `sets_summary.csv`. The "60 collected / 6 excluded" part is not in the release | **reproduced** (54); 60→6 **not checkable from the data** |
| 2 | 19 participants/athletes | 19 rows in `participant_summary.csv` (P0001–P0019); 19 distinct `participant_id` in `sets_summary.csv`; 15 M / 4 F; experience 0–9 y | **reproduced** |
| 3 | 246 lifts | `sum(lifts_total) = 246` (42 sets × 5 + 12 sets × 3); 246 lifts × 12 markers = 2,952 rows in `phase_markers_summary.csv` | **reproduced** |
| 4 | Each set contains 3 or 5 consecutive lifts | `lifts_total ∈ {3, 5}` in `sets_summary.csv` and in every h5 `/metadata`. But annotated lifts per set include 4 and 6 (see inconsistencies) | **reproduced** for `lifts_total`; **not reproduced** for the annotation records |
| 5 | 12 phase markers per lift defining 11 phases | marker set = {start, setup, first_pull, second_pull, clean, intermediate_rest, jerk_split, jerk_recovery, overhead_hold, descend, post_rest, end}; every one of the 246 lifts has exactly 12 markers; markers monotonic in `imu_idx` in all 246 lifts | **reproduced** |
| 6 | All 2,952 marker instances identified by all three raters (100%) | `n_annotators == 3` for all 2,952 CSV rows; each h5 has exactly 3 annotator rows per (lift, marker); 3×consensus rows per set | **reproduced** |
| 7 | 26 IMUs on limbs and spine, nomenclature of Table 3 | `device_summary.csv` has exactly the 26 codes of Table 3 (L/R × S/E/W/H/K/A × P/D + US, LS); every h5 `sensor_names` equals that list, in the same order | **reproduced** |
| 8 | 100 Hz sampling, accel + gyro per IMU | `sample_rate_hz = 100.0` in `device_summary.csv`; `imu_fs_hz = 100` attr in all 54 files; `time_s` spacing exactly 0.01 s, `sample_idx = 0..N-1`, `time_s = sample_idx/100` in all files | **reproduced** |
| 9 | accel (N,26,3) float32 m/s², gyro (N,26,3) float32 deg/s, time_s (N,) float64, sample_idx (N,) int32, sensor_names (26,) S4, axis_names (3,) S2 (Table 5) | zero violations across all 54 files; `axis_names = [X,Y,Z]` everywhere; `imu_samples` = N and `duration_s` = N/100 in every file and match `sets_summary.csv` exactly | **reproduced** |
| 10 | Channel completeness: 8,424 channels (54×26×6); 8,094 (96.1%) complete, 168 (2.0%) partial, 162 (1.9%) fully missing | 8,424 channels; **8,094 complete (96.08%), 168 partial (1.99%), 162 all-NaN (1.92%)**. Missing channels are whole IMUs (all 6 channels): 27 IMUs across 12 sets; 15 of 54 sets have any gap; set_0008 has all 156 channels partial. accel and gyro NaN masks are identical in every set | **reproduced** exactly |
| 11 | Missing samples are NaN | 680,889 NaN in accel and the same 680,889 in gyro, identical positions | **reproduced** |
| 12 | Accelerometer range 4 × 9.81 m/s² (±39.24) | max \|accel\| over the whole dataset = **78.453 m/s²**; 6,018 samples exceed 39.24; all 26 sensors exceed 39.24 at least once; no sample sits at the 8 g rail 78.48 | **not reproduced** — the data are inconsistent with a ±4 g full-scale (they require ≥ ±78.5, i.e. 8 g) |
| 13 | Gyroscope range 1000 deg/s | max \|gyro\| = 999.024 deg/s; no sample at the rail | **reproduced** (consistent with ±1000 deg/s) |
| 14 | Overall inter-annotator SD of marker timestamps: median 69.4 ms; 95% within 200.9 ms; all within 266.7 ms | from `sd_ms` in the CSV and recomputed from raw annotator `time_s` (sample SD, ddof=1): median **69.39 ms**, 95th pct **200.92 ms**, max **266.67 ms** | **reproduced** |
| 15 | Table 6 per-marker median / 95th / max SD (n = 246 per marker) | all 12 rows match the paper to 0.1 ms when recomputed both from the CSV `sd_ms` and from the raw per-annotator timestamps (ddof=1; ddof=0 does not match, max deviation 48.9 ms). E.g. first_pull 50.92/170.23/250.19 vs paper 50.9/170.2/250.2; overhead_hold 107.15/232.32/266.67 vs 107.2/232.3/266.7; post_rest 117.06/216.88/250.19 vs 117.1/216.9/250.2 | **reproduced** (full per-marker table below) |
| 16 | Background text: first-pull marker median SD 50.9 ms, post-lift rest (post_rest) 117.1 ms | 50.92 ms and 117.06 ms | **reproduced** |
| 17 | Consensus = mean of annotators; frame/sample/time alignment | `frame = round(mean_frame)` for all 2,952 rows; `mean_frame` = mean of the 3 annotator frames (max dev 3.3e-5); `time_s = frame/30` to 3e-7 (30 fps video timeline); `imu_idx = round(frame×0.3)` (max dev 0.1 sample); `sd_ms = sd_frames×1000/30` (max dev 0.003); `phase_markers_summary.csv` equals the h5 `/phase_markers/consensus` groups field-for-field (0 diffs) | **reproduced** |
| 18 | Barbell loads: 15 or 20 kg bar ± 5/10 kg plates per side; 20 kg start, then 30/40 kg | observed loads: **20 kg × 42 sets, 30 kg × 7, 40 kg × 5**; `load_kg` in every h5 `/metadata` equals `sets_summary.csv`; no 15/25/35 kg set appears in the release | **reproduced** (observed set is a subset of the described possibilities; the 15 kg option never occurs) |
| 19 | Synchronised front+side video for 28 sets | `reference_video_available = True` for exactly 28 sets (flag in CSV and h5 agree) | **reproduced** (flag only — video files themselves are in Videos.zip, not available) |
| 20 | Video 30 fps, 1080×1920, H.264 MP4, portrait, blurred faces | marker `frame = time_s×30` is exactly consistent with a 30 fps timeline, but the video files are absent from Dataset.zip | **not checkable from the data** (30 fps timeline is consistent) |
| 21 | Synchronisation accuracy: median absolute residual lag 31.2 ms (p75 76.6, p95 363.5); Pearson r 0.14±0.28 → 0.79±0.10 | requires the video streams and the energy cross-correlation pipeline; h5 metadata contains no sync metrics | **not checkable from the data** |
| 22 | Dataset "totalling 123 files and 8.1 GB"; root contains README.md and checksums.sha256 | Dataset.zip contains **62 files / 0.168 GB** (5 CSV + 3 code + 54 h5). **No README.md and no checksums.sha256 in the zip**, although the paper says the root contains them. 62 + 56 videos + README + checksums = 120, not 123 | file count/size **not checkable** without Videos.zip (8.1 GB is presumably video-dominated); README.md/checksums.sha256 **not reproduced in Dataset.zip** |
| 23 | h5 `/metadata` and `/participant_metadata` match the CSVs | all `metadata` fields (set_id, participant_id, load_kg, lifts_total, imu_samples, duration_s, reference_video_available) match `sets_summary.csv` in all 54 files; numeric participant fields match; cosmetic difference only: CSV literal `None`/`NA` appear as empty strings in h5 attrs | **reproduced** (one cosmetic representation difference) |
| 24 | Dataset linked by keys set_id, participant_id, sensor short_code | all foreign keys resolve: every `pm.set_id`/`sets_summary` entry has an h5 file; every `participant_id` exists in `participant_summary.csv`; h5 `sensor_names` = `device_summary.short_code` | **reproduced** |

### Per-marker inter-annotator SD recomputed from raw annotator timestamps (ddof=1) vs paper Table 6

| marker | computed median / p95 / max (ms) | paper Table 6 (ms) | match (0.1 ms) |
|---|---|---|---|
| start | 69.39 / 216.24 / 250.19 | 69.4 / 216.2 / 250.2 | yes |
| setup | 83.89 / 194.60 / 240.37 | 83.9 / 194.6 / 240.4 | yes |
| first_pull | 50.92 / 170.23 / 250.19 | 50.9 / 170.2 / 250.2 | yes |
| second_pull | 50.92 / 101.38 / 183.59 | 50.9 / 101.4 / 183.6 | yes |
| clean | 69.39 / 153.66 / 189.54 | 69.4 / 153.7 / 189.5 | yes |
| intermediate_rest | 98.11 / 214.30 / 251.66 | 98.1 / 214.3 / 251.7 | yes |
| jerk_split | 66.67 / 192.45 / 236.49 | 66.7 / 192.4 / 236.5 | yes |
| jerk_recovery | 83.89 / 207.04 / 250.19 | 83.9 / 207.0 / 250.2 | yes |
| overhead_hold | 107.15 / 232.32 / 266.67 | 107.2 / 232.3 / 266.7 | yes |
| descend | 69.39 / 183.59 / 214.30 | 69.4 / 183.6 / 214.3 | yes |
| post_rest | 117.06 / 216.88 / 250.19 | 117.1 / 216.9 / 250.2 | yes |
| end | 66.67 / 171.05 / 234.13 | 66.7 / 171.1 / 234.1 | yes |
| **Overall (2,952)** | **69.39 / 200.92 / 266.67** | **69.4 / 200.9 / 266.7** | yes |

Distribution of the 2,952 SDs (paper Fig. 7 analogue) and the per-marker comparison are plotted in
[`verify_figure.png`](verify_figure.png).

## Inconsistencies found

**Between the paper and the data**

1. **Accelerometer range.** The paper (Methods, Instrumentation) states the accelerometer was
   "configured to 4 × 9.81 m s−2", i.e. ±39.24 m/s². The data contain 6,018 samples above 39.24 m/s²
   and reach **78.453 m/s²** (all 26 sensors exceed 39.24 at least once), so a ±4 g full-scale is
   impossible; the observed maximum is just under the ±8 g rail (78.48 m/s², never hit), i.e. the
   recordings are consistent with an 8 g range, not the stated 4 g. The gyro claim (1000 deg/s) is
   consistent: max 999.024 deg/s, none clipped.
2. **README.md and checksums.sha256 are missing.** The Data Records section says the root contains
   "a README.md quick-start guide and checksums.sha256 file integrity manifest"; Dataset.zip's root has
   only the 5 CSVs (62 files total, no README, no checksums).
3. **"123 files and 8.1 GB" is not matched by what is checkable.** Dataset.zip alone is 62 files /
   168,094,580 bytes (0.168 GB). Even adding the 56 videos (28 sets × 2) plus README and checksums
   gives 120 files, not 123; the 8.1 GB cannot be checked without Videos.zip. Flagged as unverifiable
   rather than wrong, but the arithmetic visible from Dataset.zip does not reach 123 files.
4. **Annotation pool.** "Three annotators independently marked 12 events" holds per marker (exactly 3
   annotator rows per (lift, marker) everywhere), but across the 54 sets **13 distinct annotator ids
   (a1–a13) appear in 17 different triples** (e.g. set_0001 uses a2/a3/a4, another set uses a11/a12/a13),
   so the annotations were not produced by one fixed trio of three people.

**Inside the data itself**

5. **`lifts_total` vs annotated lifts conflict in 2 of 54 sets.** `set_0001` has `lifts_total = 5` in both
   `sets_summary.csv` and the h5 `/metadata`, but only lifts 1–4 (48 markers) are annotated in
   `phase_markers_summary.csv` and in the h5 `/phase_markers` groups; `set_0003` has `lifts_total = 5`
   but lifts 1–6 (72 markers) are annotated. The two errors offset, so the totals (246 lifts, 2,952
   markers) still add up, but per-set the metadata and the phase markers disagree, and the claim "each
   set contains three or five lifts" is violated by the annotation records (4 and 6 annotated lifts).
6. **Minor/cosmetic.** (a) CSV uses the literal strings `None`/`NA` for missing `achievement`,
   `other_sports`, `best_weight_kg` (4 participants), while the h5 attrs store them as empty strings.
   (b) Consensus `time_s` is the video timeline (`time_s = frame/30`, exact to 3e-7 s), so it differs
   from `imu_idx/100` by up to 3.3 ms (nearest-frame rounding); `frame = round(mean_frame)` and
   `imu_idx = round(frame×0.3)` hold everywhere — a consistent alignment convention, not an error.
   (c) In 10 of 192 consecutive-lift pairs the rest markers are not shared (next lift's `start` ≠
   previous lift's `post_rest` and/or `setup` ≠ `end`; in the other 187/185 pairs they are shared).
   (d) Load sequences are non-monotonic for P0008 (20, 40, 20 kg) and P0014 (20, 20, 30, 40, 20, 20 kg);
   the paper does not forbid this, but "went on to lift 30 kg and 40 kg" reads as progression.
   (e) No 15 kg set exists in the release although the protocol describes a 15 kg option.
7. **Inside the paper itself.** Table 2 refers to the last marker as `end_rep` (and the protocol text to
   `start_rest`/`end_rest`), while Table 6, the CSVs and the h5 files all use `start`/`end` — marker
   naming is inconsistent within the paper.

**Not checkable from Dataset.zip** (need Videos.zip or the excluded sets): the sync residual-lag
statistics (31.2 / 76.6 / 363.5 ms), the before/after sync correlation (0.14±0.28 → 0.79±0.10), the
"60 sets collected, 6 excluded" screening claim, and the video file properties (30 fps, 1080×1920,
H.264, portrait, blurred faces) beyond the 30 fps timeline consistency noted in row 20.

## How long reading the data took

Measured by `verify.py` on this machine (Aurora node, warm page cache):

- `unzip` of Dataset.zip (168 MB uncompressed): **≈ 2 s**
- reading the 5 CSV tables with pandas: **0.01–0.14 s**
- full read of all 54 HDF5 files (accel + gyro arrays, time vectors, all attrs, consensus and
  annotator marker groups, NaN scans): **3.2–6.7 s** across runs
- whole `verify.py` run including the verdict table and figure: **≈ 8 s** (plus ≈ 8 s one-off matplotlib
  import for the figure)

So the entire 160 MiB of IMU data and all annotations can be read and checked in well under 10 seconds.
