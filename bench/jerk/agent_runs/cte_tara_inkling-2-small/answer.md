# MM-CleanJerk (arXiv:2611.41034) — paper vs. data verification

**Scope.** The paper under test is `paper.txt` in this directory (Samarasekera et al., *MM-CleanJerk*).
All numbers below were computed from the 54 per-set HDF5 files and the five summary CSVs ingested in
clio-core (`jerk/Dataset.zip/...`), read via `cte_read.py` (`cr.read_csv` / `cr.read_array` / `cr.attributes`).
The Videos.zip archive was **not** ingested, so anything that requires the videos (synchronisation quality,
video resolution/fps, privacy blurring) is marked *not checkable*. No files were downloaded; no clio-core
runtime was started, stopped or modified.

**How to reproduce:** `source ./clio_env.sh && /lus/flare/projects/IOWarp/hyoklee/jerk/venv/bin/python verify.py`
(writes `verify_report.json` / `verify_report2.json`). A full pass takes **~5 s wall clock** on this machine;
the interactive exploration that preceded it took roughly a minute of tool time. All 54 HDF5 files plus the
five CSVs were read in full (≈33 M float32 samples per tensor).

---

## 1. Findings table

![Paper vs data: per-marker inter-annotator SD (left) and overall SD distribution (right)](artifact://artifact_ae7b9d32dd1c405e92a9547ef4fdb4b3)

The figure overlays the paper's Table 6 medians on the values recomputed from `phase_markers_summary.csv` (left) and shows the full distribution of the 2,952 marker-level inter-annotator SDs with the paper's reported median / 95th percentile / maximum (right). The bars essentially coincide, consistent with the numbers in the table below.

| # | Paper claim (location) | Computed from data | Verdict |
|---|------------------------|--------------------|---------|
| 1 | 54 sets, 19 participants, 246 lifts (abstract; Background) | `sets_summary.csv`: 54 rows, 19 unique `participant_id`, `lifts_total` sums to 246 | **Reproduced** |
| 2 | Each set has three or five lifts (Table 2, Methods) | sets_summary/H5 metadata: 42 sets × 5 lifts + 12 sets × 3 lifts = 246. **But** phase-marker annotations contain 4 lifts for set_0001 and 6 lifts for set_0003 (see §2.1) | Partially reproduced — inconsistent between metadata and annotations |
| 3 | 2,952 marker instances = 246 lifts × 12 markers, all identified by all three raters (Annotation Agreement) | `phase_markers_summary.csv`: 2,952 rows; 12 markers × 246 lift-lifts; `n_annotators == 3` for every row; 246 lifts per marker (100 %) | **Reproduced** |
| 4 | Median inter-annotator SD across all markers = 69.4 ms (abstract; Table 6 "Overall") | `median(sd_ms) = 69.39` ms | **Reproduced** |
| 5 | 95 % of boundaries agree within 200.9 ms (≈ 6 frames; Table 6 Overall 95th pct) | 94.5 % of marker SDs ≤ 200.9 ms; the 95th percentile is 200.92 ms; 95.1 % ≤ 200.92 ms | **Reproduced** (95th pct = 200.9 ms, as tabled; “95 % within 200.9 ms” is the same statement rounded) |
| 6 | All boundaries within 266.7 ms (8 frames) | max sd_ms = 266.67; 100 % ≤ 266.7 ms | **Reproduced** |
| 7 | Table 6 per-marker median / 95th / max (12 rows) | All 36 values match to ≤ 0.05 ms (frame↔ms conversions exact: sd_ms = sd_frames × 1000/30 to within 0.003 ms). E.g. first_pull 50.92 / 170.23 / 250.19 vs paper 50.9 / 170.2 / 250.2; post_rest 117.06 / 216.88 / 250.19 vs paper 117.1 / 216.9 / 250.2; overhead_hold 107.15 / 232.32 / 266.67 vs 107.2 / 232.3 / 266.7 | **Reproduced** |
| 8 | “median SD … 50.9 ms for the first-pull marker and 117.1 ms for the post-lift rest marker” (Background) | 50.92 ms and 117.06 ms | **Reproduced** |
| 9 | 8,424 channels (54 × 26 × 6); 8,094 complete (96.1 %), 168 partial (2.0 %), 162 fully missing (1.9 %) (Technical Validation) | Per set × sensor × axis × {accel, gyro}: 8,424 total; **8,094 complete (96.08 %), 168 partial (1.99 %), 162 missing (1.92 %)** — exact match | **Reproduced** |
| 10 | 26 IMUs, limbs + spine; 100 Hz; accel m/s², gyro deg/s; sensor codes match Table 3 (LSP…US) (Methods) | device_summary: 26 rows, all `sample_rate_hz = 100`, units m/s² and deg/s; short codes exactly match Table 3’s 24 limb + US/LS set; per-set `sensor_names` match device_summary; `imu_data/*` units attrs match; 6 axes per set, axis names X,Y,Z | **Reproduced** |
| 11 | Synchronised videos for a subset; 28 sets have video (Methods; Data Availability implied) | `sets_summary.reference_video_available` is True for exactly **28 of 54** sets | **Reproduced** (count only; video content not ingested) |
| 12 | Loads: 15/20 kg bar, ±5/10 kg per side; loads used … | Only 20, 30, 40 kg appear (20 kg: 42 sets/210 lifts; 30 kg: 7 sets/21 lifts; 40 kg: 5 sets/15 lifts) — consistent with a 20 kg bar with 0 / 2×5 / 2×10 kg. No 15 kg bar observed | **Reproduced / consistent** |
| 13 | Accelerometer configured to 4 × 9.81 = 39.24 m/s²; gyro configured to 1000 deg/s (Instrumentation) | accel range in data is ±78.45 m/s² (min −78.451, max +78.453 — just under **8 × 9.81 = 78.48**); 6,018 samples (0.018 %) exceed 4 g. Gyro max 999.02 deg/s with 908 samples > 999 (rail at 1000) | **Not reproduced — see §2.2** |
| 14 | Duration = N / 100 Hz (Table 4/5); imu_samples 3,783–11,843; total ≈ 4,184 s | `duration_s == imu_samples / 100` exactly for all 54 sets; total 4,183.91 s (~69.7 min) | **Reproduced** |
| 15 | 12 markers, 11 phases; marker names per figure/Table 2 | 12 distinct markers, 11 intervals; per lift the 12 markers are always present (246 × 12 = 2,952) | **Reproduced** |
| 16 | “individual annotations, consensus markers and barbell loads are available” | H5 `phase_markers/annotators` (per-annotator frame/imu_idx/time_s + annotator_id), `phase_markers/consensus/*`; loads in sets_summary + H5 metadata. Consensus = per-marker mean/std of the 3 annotators (max deviation 3.3e-5 frames for mean, 5.0e-5 for std) | **Reproduced** |
| 17 | Dataset totals “123 files and 8.1 GB” (Data Records) | Ingested Dataset.zip contains **62 files** (5 CSV + 3 code + 54 H5), **168,094,580 bytes ≈ 168 MB**. Videos.zip and the root README/checksums were not ingested, so the 123-file / 8.1 GB figures cannot be verified; note 62 + 56 video files (28 sets × 2) + README + checksums = 120, not 123 | **Not checkable** (ingested portion is far smaller; count does not obviously reconcile) |
| 18 | Median absolute residual sync lag 31.2 ms; mean r 0.14 → 0.79; p95 363.5 ms (Technical Validation) | Requires videos + sync pipeline outputs; videos not ingested | **Not checkable** |
| 19 | 60 sets collected, 6 excluded for incidents/data loss (Screening) | Excluded sets are not in the released data | **Not checkable** |
| 20 | Metadata consistency across the three tables (sets_summary ↔ H5 metadata ↔ participant_summary ↔ H5 participant_metadata) | All 54 sets × all checked fields (participant_id, load, lifts, samples, duration, video flag, and participant sex/age/height/mass/BMI/experience/best) match exactly (BMI agrees to ≤0.005, i.e. storage rounding) | **Reproduced** (internal consistency) |
| 21 | `phase_markers_summary.csv` agrees with H5 `phase_markers/consensus` | frame, marker_name, sd_ms, lift_id match exactly for all 54 sets; frame = round(mean_frame); imu_idx = round(time_s×100); time_s = frame/30 | **Reproduced** (internal consistency) |
| 22 | Participants are “novices to national competitors” | participant_summary: 15 M / 4 F, ages 20–26, experience 0–9 y, best_weight 30–130 kg; national-level achievements present (P0008, P0014, P0018, P0019) | **Reproduced** (qualitative) |
| 23 | Annotation quality: "Three annotators independently marked 12 phase markers for each lift" | Each set has exactly 3 annotators, but **13 distinct annotator IDs (a1–a13)** appear across the dataset (different trios per set) | **Reproduced with clarification** — 13 distinct raters, 3 per set |
| 24 | `end_rep` marker name (Table 2) | Data uses `end` (as in Table 6) | **Minor paper wording inconsistency** (Table 2 vs Table 6/data) |

---

## 2. Inconsistencies found

### 2.1 Per-set lift counts contradict each other (the only hard data inconsistency found)
- `sets_summary.csv` **and** each set’s H5 `metadata` attribute `lifts_total` say **5 lifts for both `set_0001` and `set_0003`** (and these two sources agree exactly, so the mismatch is not CSV-vs-H5).
- The phase-marker annotations (both `phase_markers_summary.csv` and the H5 `phase_markers` groups) contain **4 lifts for set_0001** (lift_ids 1–4, 48 marker rows) and **6 lifts for set_0003** (lift_ids 1–6, 72 marker rows).
- The grand totals still agree (2,952 marker rows = 246 lifts × 12; `sets_summary.lifts_total` sums to 246), so the discrepancy is a redistribution between these two sets, not a missing/extra lift overall.
- Consequence: anyone selecting "sets with N lifts" or aligning markers to `lifts_total` will get off-by-one errors for these two sets. The paper’s statement "Each set contains three or five consecutive lifts" is contradicted by the annotation layer for set_0003 (six annotated lifts) and set_0001 (four).
- Note the two marker tables (CSV and H5) agree with each other exactly, so this is not an ingestion artifact: either the summary `lifts_total` is wrong for these two sets, or one lift each was mis-assigned/dropped/duplicated in the annotation files. Not resolvable from the data alone.

### 2.2 Accelerometer range claim does not match the data
- Paper (Instrumentation): “The accelerometer and gyroscope were configured to 4 × 9.81 m s−2 and 1000 deg/s ranges respectively.”
- Data: acceleration values span **−78.45…+78.45 m/s²** (|a| max 78.45, just under 8 × 9.81 = 78.48). **6,018 samples (0.0184 %) exceed the stated 4 g bound.** There is no clipping pile-up at 39.24, and 353 samples exceed 78.0. The data are therefore consistent with an **±8 g** accelerometer range, not ±4 g — either the paper states the wrong range, or the sensors were not configured as claimed.
- The gyro claim (1000 deg/s) is consistent with the data: max |gyro| = 999.02 deg/s, 908 samples > 999, none ≥ 1000 (rail behaviour).

### 2.3 Paper-internal wording/figure issues (minor)
- Table 2 names the final marker `end_rep` (and the phase `end_rest`); the data and Table 6 use `end`. Twelve marker names in the data: `start, setup, first_pull, second_pull, clean, intermediate_rest, jerk_split, jerk_recovery, overhead_hold, descend, post_rest, end`.
- "95 % of boundaries agreeing within 200.9 ms" — precisely, 94.5 % of SDs are ≤ 200.9 ms; the 95th percentile is 200.92 ms, so the statement is true only as a percentile statement (or at ≈200.9 with rounding).
- Abstract/Table 6 report max 266.7 ms (= 8 frames) and median 69.4 ms — both exact to the printed precision.
- Marker timestamps decrease at lift boundaries by construction: for every set, `time_s` resets at the start of each lift (lift k+1’s `start` equals lift k’s `post_rest`, and `setup` equals lift k’s `end`), so the concatenated marker table is not time-monotonic. This is inherent to the chained-phase annotation scheme, not a corruption, but consumers iterating the CSV linearly should be aware.

### 2.4 Timing/derivation identities (all check out, reported for completeness)
- `sd_ms == sd_frames × 1000/30` (max err 0.003 ms); `frame == round(mean_frame)`; `time_s == frame/30` (max err 3.3e-7 s); `imu_idx == round(time_s × 100)`; `consensus == mean/std(ddof=1) of the three annotators` (max err 5e-5 frames); `duration_s == imu_samples/100` exactly; `bmi == mass/height²` to 0.005.
- `phase_markers_summary.csv` == H5 `phase_markers/consensus/` for all 54 sets (frame, lift_id, marker_name, sd_ms).
- `sets_summary.csv` == H5 `metadata`, and `participant_summary.csv` == H5 `participant_metadata`, for every checked field in all 54 sets.

### 2.5 Channel-completeness detail (supports paper §Technical Validation)
8,094 complete / 168 partial / 162 missing of 8,424 set×sensor×axis×modality channels — exact match to the paper (96.1 / 2.0 / 1.9 %). The 162 fully-missing channels are 27 whole sensors × 6 channels across 13 sets (e.g. set_0001: 3 sensors; set_0002/0033/0034: 4 each; the rest 1–2 each; LKD and RKD account for 5 sets each, LHD 3, LAP 3, others ≤ 2). Partial gaps: set_0008 (all 26 sensors, ≤0.35 % of samples each) and set_0011 (2 sensors × 6 axes, 3 samples each). Matches the paper’s “totals” exactly; the paper does not break this down per set.

### 2.6 Not checkable from the ingested data
- Videos (28 sets, 1080×1920 @ 30 fps, blurring) — Videos.zip not ingested.
- Synchronisation metrics (31.2 ms median residual lag; 0.14 → 0.79 mean r; 76.6/363.5 ms percentiles) — need videos.
- “60 collected / 54 released”, “8.1 GB / 123 files” — excluded sets and un-ingested files; ingested portion is 62 files / 168.1 MB. (62 + 56 video files + README + checksums = 120 ≠ 123; the remaining 3 files, if any, are unverifiable.)
- Equipment ranges beyond the data itself; ethics approval; recruitment.
- Whether the accel-range claim (§2.2) or the lift annotations (§2.1) reflect the authors’ intent — the data alone cannot adjudicate.

## 3. Bottom line
The headline quantitative claims — 54 sets / 19 athletes / 246 lifts, 2,952 markers, 26 IMUs at 100 Hz, the 96.1/2.0/1.9 % channel-completeness split, and the full per-marker agreement table (median 69.4 ms, 95 % ≤ 200.9 ms, max 266.7 ms) — **all reproduce exactly** from the ingested data. Two genuine data problems were found: (a) the per-set lift count in the annotations (4 or 6) contradicts `sets_summary.csv`/H5 metadata (5) for set_0001 and set_0003; (b) the accelerometer data span ±8 g, contradicting the paper’s stated 4 × 9.81 m/s² range. Smaller items: the paper’s file/byte totals cannot be verified (and do not obviously reconcile), and the paper uses `end_rep` where the data uses `end`.

## 4. Time to read the data
Full verification run (`verify.py`, all 54 HDF5 files + 5 CSVs read in full): **≈ 5 s wall clock** (~2.2 s for the core pass, plus ~2.5 s for the extended checks) on this node; a further ~1 minute was spent on interactive exploration and cross-checking. No network downloads were performed.
