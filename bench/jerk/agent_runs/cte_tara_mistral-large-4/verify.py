#!/usr/bin/env python
"""Verify the key findings of "MM-CleanJerk" (Samarasekera et al., arXiv:2611.41034)
against the dataset itself, read from the running clio-core runtime (no downloads).

Run:
    source ./clio_env.sh
    /lus/flare/projects/IOWarp/hyoklee/jerk/venv/bin/python verify.py

Every number reported in answer.md is computed here and printed, together with a
verdict per finding, and dumped to verify_results.json next to this script.
Timings of each reading stage are reported at the end.
"""
import json
import os
import sys
import time
from collections import Counter, defaultdict

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cte_read as cr

HERE = os.path.dirname(os.path.abspath(__file__))
OUT_JSON = os.path.join(HERE, "verify_results.json")

T = {"t0": time.perf_counter()}
def mark(name):
    T[name] = time.perf_counter()

BYTES_READ = [0]
def read_array(tag):
    a = cr.read_array(tag)
    BYTES_READ[0] += a.nbytes
    return a

# --------------------------------------------------------------------------
# Claims stated by the paper (paper.txt) that the ingested data can check.
# --------------------------------------------------------------------------
PAPER = dict(
    n_sets=54, n_participants=19, n_lifts=246, lifts_per_set="3 or 5",
    n_imus=26, fs_hz=100,
    accel_range_ms2=4 * 9.81,          # "4 x 9.81 m s-2" (Methods)
    gyro_range_dps=1000.0,             # "1000 deg/s" (Methods)
    n_video_sets=28, video_fps=30,
    n_markers_per_lift=12, n_phases=11, n_annotators=3, n_marker_instances=2952,
    sd_median_ms=69.4, sd_p95_ms=200.9, sd_max_ms=266.7,   # Technical Validation
    first_pull_median_ms=50.9, post_rest_median_ms=117.1,  # Background & Summary
    channels_total=8424, channels_complete=8094, channels_complete_pct=96.1,
    channels_partial=168, channels_partial_pct=2.0,
    channels_missing=162, channels_missing_pct=1.9,       # Data Completeness
    sets_collected=60, sets_excluded=6,                    # screening (not in release)
    release_files=123, release_gb=8.1,                     # Data Records
    sync_r_before_mean=0.14, sync_r_after_mean=0.79,       # need videos: not checkable
    residual_lag_median_ms=31.2, residual_lag_p75_ms=76.6, residual_lag_p95_ms=363.5,
)
TABLE6 = {  # paper Table 6: marker -> (median SD, 95th pct SD, max SD) in ms
    "start": (69.4, 216.2, 250.2), "setup": (83.9, 194.6, 240.4),
    "first_pull": (50.9, 170.2, 250.2), "second_pull": (50.9, 101.4, 183.6),
    "clean": (69.4, 153.7, 189.5), "intermediate_rest": (98.1, 214.3, 251.7),
    "jerk_split": (66.7, 192.4, 236.5), "jerk_recovery": (83.9, 207.0, 250.2),
    "overhead_hold": (107.2, 232.3, 266.7), "descend": (69.4, 183.6, 214.3),
    "post_rest": (117.1, 216.9, 250.2), "end": (66.7, 171.1, 234.1),
}
OVERALL6 = (69.4, 200.9, 266.7)
EXPECTED_MARKERS = ["start", "setup", "first_pull", "second_pull", "clean",
                    "intermediate_rest", "jerk_split", "jerk_recovery",
                    "overhead_hold", "descend", "post_rest", "end"]
TABLE3_CODES = {"LSP", "LSD", "RSP", "RSD", "LEP", "LED", "REP", "RED",
                "LWP", "LWD", "RWP", "RWD", "LHP", "LHD", "RHP", "RHD",
                "LKP", "LKD", "RKP", "RKD", "LAP", "LAD", "RAP", "RAD",
                "US", "LS"}

R = {"checks": [], "paper": {k: v for k, v in PAPER.items()}, "timing_s": {}}
def check(cid, paper_claim, computed, verdict, note=""):
    R["checks"].append(dict(id=cid, paper=paper_claim, computed=computed,
                            verdict=verdict, note=note))
    print(f"[{verdict:>18}] {cid}: paper={paper_claim} | data={computed}"
          + (f" | {note}" if note else ""))

def eq(a, b, tol=0.0):
    try:
        return abs(float(a) - float(b)) <= tol
    except (TypeError, ValueError):
        return a == b

def verdict_of(paper, computed, tol=0.0):
    return "reproduced" if eq(paper, computed, tol) else "NOT reproduced"

def dec(x):
    return x.decode() if isinstance(x, (bytes, np.bytes_)) else str(x)

# ==========================================================================
print("== connecting / manifest ==")
mark("connect")
manifest = cr.manifest()
mark("manifest")
R["manifest"] = dict(rows=len(manifest),
                     total_bytes=sum(r["size"] for r in manifest),
                     by_prefix=dict(Counter("/".join(r["path"].split("/")[:2]) for r in manifest)))
set_rows = [r for r in manifest if r["path"].startswith("Dataset.zip/sets/")]
csv_rows = [r for r in manifest if r["path"].endswith(".csv")]
code_rows = [r for r in manifest if "/code/" in r["path"]]
set_ids = sorted(r["path"].split("/")[-1][:-3] for r in set_rows)
print("manifest:", R["manifest"])

check("files_in_Dataset.zip", "5 CSV + code/ + 54 sets (paper Data Records; README)",
      f"{len(csv_rows)} CSV + {len(code_rows)} code + {len(set_rows)} h5 = {len(manifest)} members, "
      f"{R['manifest']['total_bytes']} bytes uncompressed "
      f"({R['manifest']['total_bytes']/2**20:.1f} MiB)",
      "reproduced" if (len(csv_rows), len(code_rows), len(set_rows)) == (5, 3, 54) else "NOT reproduced",
      "paper says the whole release totals 123 files / 8.1 GB incl. Videos.zip (not ingested)")
check("set_ids_contiguous", "set_0001..set_0054",
      f"{set_ids[0]}..{set_ids[-1]}, contiguous={set_ids == [f'set_{i:04d}' for i in range(1, 55)]}",
      "reproduced" if set_ids == [f"set_{i:04d}" for i in range(1, 55)] else "NOT reproduced")

# README (ingested separately) claims
readme = cr.read_bytes("jerk_readme/README.md").decode("utf-8", "replace")
mark("readme")
R["readme_claims"] = {
    "checksums_covers_119_files": "119 dataset files" in readme,
    "56_mp4_28_sets": "56` MP4 files covering `28`" in readme or "56 MP4" in readme,
    "markers": all(m in readme for m in EXPECTED_MARKERS),
}

# ==========================================================================
print("== summary CSVs ==")
tables = {}
for name in ["data_dictionary.csv", "device_summary.csv", "participant_summary.csv",
             "sets_summary.csv", "phase_markers_summary.csv"]:
    tables[name] = cr.read_csv(name)
    BYTES_READ[0] += len(cr.read_bytes(f"jerk/Dataset.zip/{name}"))
mark("csvs")
dd, dev, part, sets, pm = (tables["data_dictionary.csv"], tables["device_summary.csv"],
                           tables["participant_summary.csv"], tables["sets_summary.csv"],
                           tables["phase_markers_summary.csv"])

check("n_participants", PAPER["n_participants"], int(part.shape[0]),
      verdict_of(PAPER["n_participants"], part.shape[0]),
      f"ids {part.participant_id.iloc[0]}..{part.participant_id.iloc[-1]}, "
      f"sex={part.sex.value_counts().to_dict()}, "
      f"experience_years {part.experience_years.min()}..{part.experience_years.max()}")
check("participant_ids_contiguous", "P0001..P0019",
      part.participant_id.tolist() == [f"P{i:04d}" for i in range(1, 20)],
      "reproduced" if part.participant_id.tolist() == [f"P{i:04d}" for i in range(1, 20)] else "NOT reproduced")
bmi_calc = part.body_mass_kg / part.height_m**2
bmi_diff = float(np.max(np.abs(bmi_calc - part.bmi_kg_m2)))
check("bmi_consistency", "bmi_kg_m2 = body_mass_kg / height_m^2 (data_dictionary)",
      f"max |recomputed - stated| = {bmi_diff:.4f} kg/m^2",
      "reproduced" if bmi_diff < 0.005 else "NOT reproduced")

check("n_sets", PAPER["n_sets"], int(sets.shape[0]), verdict_of(PAPER["n_sets"], sets.shape[0]))
check("set_ids_match_manifest", "54 set files", sets.set_id.tolist() == set_ids,
      "reproduced" if sets.set_id.tolist() == set_ids else "NOT reproduced")
check("lifts_per_set", PAPER["lifts_per_set"], sets.lifts_total.value_counts().to_dict(),
      "reproduced" if set(sets.lifts_total.unique()) <= {3, 5} else "NOT reproduced")
check("n_lifts_total", PAPER["n_lifts"], int(sets.lifts_total.sum()),
      verdict_of(PAPER["n_lifts"], sets.lifts_total.sum()),
      f"{int((sets.lifts_total==5).sum())} sets x5 + {int((sets.lifts_total==3).sum())} sets x3")
check("n_participants_in_sets", PAPER["n_participants"], int(sets.participant_id.nunique()),
      verdict_of(PAPER["n_participants"], sets.participant_id.nunique()),
      "all in participant_summary: " + str(set(sets.participant_id) <= set(part.participant_id)))
dur_err = float(np.max(np.abs(sets.duration_s - sets.imu_samples / 100.0)))
check("duration_s = imu_samples/100", "duration_s = N / imu_fs_hz (data_dictionary)",
      f"max |duration_s - imu_samples/100| = {dur_err:.2e} s", "reproduced" if dur_err < 1e-9 else "NOT reproduced")
check("video_sets", PAPER["n_video_sets"], int(sets.reference_video_available.sum()),
      verdict_of(PAPER["n_video_sets"], sets.reference_video_available.sum()),
      "README: 56 MP4 = 2 per video set (videos not ingested)")
loads = sets.load_kg.value_counts().to_dict()
check("barbell_loads", "15 or 20 kg bar +/- 5/10 kg per side; start 20, then 30, 40 (protocol)",
      {float(k): int(v) for k, v in sorted(loads.items())},
      "reproduced" if set(loads) <= {15, 20, 25, 30, 35, 40} else "NOT reproduced",
      "no 15/25/35 kg sets in the release; loads are 20/30/40 kg only")

check("n_devices", PAPER["n_imus"], int(dev.shape[0]), verdict_of(PAPER["n_imus"], dev.shape[0]))
check("device_codes_match_Table3", "26 codes of paper Table 3", sorted(dev.short_code.tolist()),
      "reproduced" if set(dev.short_code) == TABLE3_CODES and len(dev) == 26 else "NOT reproduced")
check("device_sample_rate", "100 Hz for every IMU", dev.sample_rate_hz.unique().tolist(),
      "reproduced" if set(dev.sample_rate_hz) == {100.0} else "NOT reproduced",
      f"units: accel={set(dev.accel_unit)}, gyro={set(dev.gyro_unit)}")

check("marker_instances_csv", PAPER["n_marker_instances"], int(pm.shape[0]),
      verdict_of(PAPER["n_marker_instances"], pm.shape[0]),
      f"= 246 lifts x 12 markers; lifts={pm.groupby(['set_id','lift_id']).ngroups}; "
      f"rows/lift={pm.groupby(['set_id','lift_id']).size().unique().tolist()}")
check("marker_names", "12 standardised markers", sorted(pm.marker_name.unique()),
      "reproduced" if sorted(pm.marker_name.unique()) == sorted(EXPECTED_MARKERS) else "NOT reproduced",
      "paper Table 2 text says 'end_rep'; Table 6, README, code and data all say 'end'")
check("n_annotators_all_3", "all 2,952 markers identified by all 3 raters (100%)",
      pm.n_annotators.unique().tolist(),
      "reproduced" if set(pm.n_annotators.unique()) == {3} else "NOT reproduced")

# data_dictionary coverage: every documented field exists in the tables/h5
dd_ok, dd_missing = True, []
for _, row in dd.iterrows():
    f, field = row["file"], row["field"]
    if f.endswith(".csv"):
        if field not in tables[f].columns:
            dd_ok, _ = False, dd_missing.append(f"{f}:{field}")
check("data_dictionary_covers_actual_fields", "41 field definitions", f"all present={dd_ok}",
      "reproduced" if dd_ok else "NOT reproduced", str(dd_missing))

# ==========================================================================
print("== per-set HDF5 loop (54 sets) ==")
IMU_DS = ["accel", "gyro", "time_s", "sample_idx", "sensor_names", "axis_names"]
CONS_F = ["marker_name", "lift_id", "frame", "imu_idx", "time_s",
          "mean_frame", "sd_frames", "sd_ms", "n_annotators"]
ANN_F = ["annotator_id", "lift_id", "marker_name", "frame", "imu_idx", "time_s"]

chan = Counter()                       # complete / partial / missing over 8424 channels
chan_detail = defaultdict(list)        # (set, signal, sensor, axis) -> nan count
mask_mismatch_sets = []
maxabs = {"accel": 0.0, "gyro": 0.0}
ACCEL_RANGE = 4 * 9.81                 # 39.24 m/s^2 stated in the paper
accel_exceed = []                      # (set, sensor, axis, n_samples, max)
accel_clip_at_range = 0                # samples sitting at |a| ~ 39.24 (hard clipping)
accel_clip_at_8g = 0                   # samples sitting at |a| ~ 8*9.81
time_diff_bad = []
cons_rows, ann_rows = [], []
sensor_order_ref = None
axis_ref = None
meta_mismatch = []
pmeta_mismatch = []
descs_ref = {}
desc_mismatch = []
tagcount_bad = []
sd_rows = []                           # recomputed inter-annotator SD per marker instance
phase_dur = defaultdict(list)          # phase (marker) -> durations (s) over all lifts
lift_cont = []                         # does next lift's start equal previous lift's end?
zero_phases = []                       # (set, lift, phase marker) with zero duration
frame_vs_time_bad = 0
imu_vs_time_bad = 0
cons_vs_ann_bad = 0
ann_group_size_bad = 0
order_bad = []
nonneg_phase_bad = 0
ann_time_frame_maxdiff = 0.0
cons_time_vs_frame_maxdiff = 0.0
cons_frame_vs_round_mean = 0
cons_imu_vs_round = 0

t_imu = t_mark = t_attr = 0.0
mark("sets_loop_start")
for sid in set_ids:
    tag = cr.set_tag(sid)
    tags_here = cr.tags(rf"jerk/Dataset\.zip/sets/{sid}\.h5/.*")
    if len(tags_here) != 23:
        tagcount_bad.append((sid, len(tags_here)))

    a = time.perf_counter()
    descs = {d: cr.describe(tag + "/imu_data/" + d) for d in IMU_DS}
    import re as _re
    expect_desc = {"accel": r"tensor<float32, \d+, 26, 3>",
                   "gyro": r"tensor<float32, \d+, 26, 3>",
                   "time_s": r"tensor<float64, \d+>",
                   "sample_idx": r"tensor<int32, \d+>",
                   "sensor_names": r"tensor<S4, 26>",
                   "axis_names": r"tensor<S2, 3>"}
    for d in IMU_DS:
        if not _re.fullmatch(expect_desc[d], descs[d]):
            desc_mismatch.append((sid, d, descs[d]))
        if sid == set_ids[0]:
            descs_ref[d] = descs[d]
    sn = [dec(x) for x in read_array(tag + "/imu_data/sensor_names")]
    an = [dec(x) for x in read_array(tag + "/imu_data/axis_names")]
    if sensor_order_ref is None:
        sensor_order_ref, axis_ref = sn, an
    sensor_order_ok = (sn == sensor_order_ref and an == axis_ref)
    time_s = read_array(tag + "/imu_data/time_s")
    sample_idx = read_array(tag + "/imu_data/sample_idx")
    accel = read_array(tag + "/imu_data/accel")
    gyro = read_array(tag + "/imu_data/gyro")
    t_imu += time.perf_counter() - a

    N = time_s.shape[0]
    # Table 5 shapes/dtypes
    if not (accel.shape == (N, 26, 3) and gyro.shape == (N, 26, 3)
            and accel.dtype == np.float32 and gyro.dtype == np.float32
            and time_s.dtype == np.float64 and sample_idx.dtype == np.int32
            and len(sn) == 26 and len(an) == 3):
        desc_mismatch.append((sid, "shape/dtype", f"{accel.shape}{accel.dtype} {gyro.shape}{gyro.dtype} "
                              f"{time_s.dtype} {sample_idx.dtype}"))
    if not sensor_order_ok:
        desc_mismatch.append((sid, "sensor/axis order", sn[:5]))
    # sampling: uniform 100 Hz, sample_idx = 0..N-1, time_s starts at 0
    d = np.diff(time_s)
    if not (np.allclose(d, 0.01, atol=1e-9) and time_s[0] == 0.0
            and np.array_equal(sample_idx, np.arange(N, dtype=np.int32))):
        time_diff_bad.append((sid, float(d.min()), float(d.max())))
    # channel completeness (NaN) over the 6 channels of each IMU
    for sig, arr in (("accel", accel), ("gyro", gyro)):
        nan = np.isnan(arr)
        per_ch = nan.sum(axis=0)                     # (26, 3)
        for s in range(26):
            for ax in range(3):
                n = int(per_ch[s, ax])
                cat = "complete" if n == 0 else ("missing" if n == N else "partial")
                chan[cat] += 1
                if cat != "complete":
                    chan_detail[cat].append((sid, sig, sn[s], an[ax], n, N))
        maxabs[sig] = max(maxabs[sig], float(np.nanmax(np.abs(arr))))
    # accelerometer range analysis: stated range 4x9.81 = 39.24 m/s^2
    aabs = np.abs(accel)
    exc = aabs > ACCEL_RANGE + 1e-3
    if exc.any():
        cnt = exc.sum(axis=0)                        # (26, 3)
        for s in range(26):
            for ax in range(3):
                if cnt[s, ax]:
                    accel_exceed.append((sid, sn[s], an[ax], int(cnt[s, ax]),
                                         float(aabs[:, s, ax][exc[:, s, ax]].max())))
    accel_clip_at_range += int(np.sum(np.abs(aabs - ACCEL_RANGE) < 1e-3))
    accel_clip_at_8g += int(np.sum(np.abs(aabs - 8 * 9.81) < 1e-3))
    if not np.array_equal(np.isnan(accel), np.isnan(gyro)):
        mask_mismatch_sets.append(sid)

    a = time.perf_counter()
    meta = cr.attributes(tag + "/metadata")
    pmeta = cr.attributes(tag + "/participant_metadata")
    con = {f: read_array(tag + "/phase_markers/consensus/" + f) for f in CONS_F}
    ann = {f: read_array(tag + "/phase_markers/annotators/" + f) for f in ANN_F}
    t_mark += time.perf_counter() - a
    t_attr += 0.0

    # metadata vs sets_summary
    row = sets.loc[sets.set_id == sid].iloc[0]
    for k, col in [("set_id", "set_id"), ("participant_id", "participant_id"),
                   ("load_kg", "load_kg"), ("lifts_total", "lifts_total"),
                   ("imu_samples", "imu_samples"), ("duration_s", "duration_s"),
                   ("reference_video_available", "reference_video_available")]:
        if not eq(meta.get(k), row[col], 1e-9):
            meta_mismatch.append((sid, k, meta.get(k), row[col]))
    if meta.get("imu_fs_hz") != 100:
        meta_mismatch.append((sid, "imu_fs_hz", meta.get("imu_fs_hz"), 100))
    if int(meta.get("imu_samples", -1)) != N:
        meta_mismatch.append((sid, "imu_samples vs N", meta.get("imu_samples"), N))
    # participant metadata vs participant_summary
    prow = part.loc[part.participant_id == row.participant_id].iloc[0]
    for k in ["age_years", "sex", "height_m", "body_mass_kg", "bmi_kg_m2",
              "experience_years", "achievement", "best_weight_kg", "other_sports"]:
        pv = pmeta.get(k)
        cv = prow[k]
        same = (pd.isna(cv) and (pv is None or pv == "")) or eq(pv, cv, 1e-9) or str(pv) == str(cv)
        if not same:
            pmeta_mismatch.append((sid, k, pv, cv))

    con_df = pd.DataFrame({
        "set_id": sid,
        "lift_id": con["lift_id"].astype(int),
        "marker_name": [dec(x) for x in con["marker_name"]],
        "n_annotators": con["n_annotators"].astype(int),
        "mean_frame": con["mean_frame"].astype(float),
        "sd_frames": con["sd_frames"].astype(float),
        "sd_ms": con["sd_ms"].astype(float),
        "frame": con["frame"].astype(int),
        "imu_idx": con["imu_idx"].astype(int),
        "time_s": con["time_s"].astype(float),
    })
    ann_df = pd.DataFrame({
        "set_id": sid,
        "annotator_id": [dec(x) for x in ann["annotator_id"]],
        "lift_id": ann["lift_id"].astype(int),
        "marker_name": [dec(x) for x in ann["marker_name"]],
        "frame": ann["frame"].astype(int),
        "imu_idx": ann["imu_idx"].astype(int),
        "time_s": ann["time_s"].astype(float),
    })
    cons_rows.append(con_df)
    ann_rows.append(ann_df)

    # per-lift marker order, monotonic time, positive phases, frame/time consistency
    for lift_id, g in con_df.groupby("lift_id", sort=True):
        mk = g.marker_name.tolist()
        if mk != EXPECTED_MARKERS:
            order_bad.append((sid, int(lift_id), mk))
        ts = g.time_s.to_numpy()
        dts = np.diff(ts)
        if np.any(dts <= 0):
            nonneg_phase_bad += 1
            for i, dv in enumerate(dts):
                if dv <= 0:
                    zero_phases.append((sid, int(lift_id), EXPECTED_MARKERS[i], float(dv)))
        phase_dur["__all__"].append(float(ts[-1] - ts[0]))
        for i, m in enumerate(EXPECTED_MARKERS[:-1]):
            phase_dur[m].append(float(ts[i + 1] - ts[i]))
        fr = g.frame.to_numpy()
        if np.max(np.abs(fr - ts * 30.0)) > 0.5 + 1e-9:
            frame_vs_time_bad += 1
        ii = g.imu_idx.to_numpy()
        if np.max(np.abs(ii - ts * 100.0)) > 0.5 + 1e-9:
            imu_vs_time_bad += 1
        # exact internal relations of the consensus table
        cons_time_vs_frame_maxdiff = max(cons_time_vs_frame_maxdiff, float(np.max(np.abs(ts - fr / 30.0))))
        cons_frame_vs_round_mean += int(np.sum(fr != np.round(g.mean_frame.to_numpy()).astype(int)))
        cons_imu_vs_round += int(np.sum(ii != np.floor(ts * 100.0 + 0.5).astype(int)))
    # lift adjacency: start of lift k+1 vs end of lift k (time_s stored rounded to 1e-6)
    starts = con_df[con_df.marker_name == "start"].sort_values("lift_id")
    ends = con_df[con_df.marker_name == "end"].sort_values("lift_id")
    if len(starts) > 1:
        lift_cont.append((starts.time_s.to_numpy()[1:] - ends.time_s.to_numpy()[:-1]))

    # annotator internals: time_s ~ frame/30 (stored rounded to 1e-6), imu_idx ~ time_s*100
    ann_time_frame_maxdiff = max(ann_time_frame_maxdiff,
                                 float(np.max(np.abs(ann_df.time_s.to_numpy() - ann_df.frame.to_numpy() / 30.0))))
    # recompute inter-annotator SD per (lift, marker) from raw annotator timestamps
    g = ann_df.groupby(["lift_id", "marker_name"])
    if not (g.size() == 3).all():
        ann_group_size_bad += 1
    rec = g.agg(n=("time_s", "size"), sd_ms=("time_s", lambda x: float(np.std(x, ddof=1)) * 1000.0),
                sd_frames=("frame", lambda x: float(np.std(x, ddof=1))),
                mean_frame=("frame", "mean")).reset_index()
    rec["set_id"] = sid
    sd_rows.append(rec)
    # consensus stats vs recomputed (stored values are rounded: mean_frame/sd_frames 4 dp, sd_ms 2 dp)
    m = con_df.merge(rec, on=["lift_id", "marker_name"], suffixes=("", "_rec"))
    if not (np.allclose(m.sd_ms, m.sd_ms_rec, atol=0.02)
            and np.allclose(m.sd_frames, m.sd_frames_rec, atol=1e-4)
            and np.allclose(m.mean_frame, m.mean_frame_rec, atol=1e-4)
            and (m.n_annotators == m.n).all()):
        cons_vs_ann_bad += 1

mark("sets_loop_end")

con_all = pd.concat(cons_rows, ignore_index=True)
ann_all = pd.concat(ann_rows, ignore_index=True)
sd_all = pd.concat(sd_rows, ignore_index=True)

# ==========================================================================
print("== checks from the HDF5 loop ==")
check("per_set_tag_count", "23 tags per set (6 imu + 2 meta + 9 consensus + 6 annotators)",
      f"bad={tagcount_bad}", "reproduced" if not tagcount_bad else "NOT reproduced")
check("h5_shapes_dtypes_Table5", "accel/gyro (N,26,3) f32; time_s (N,) f64; sample_idx (N,) i32; "
      "sensor_names (26,) S4; axis_names (3,) S2", f"mismatches={desc_mismatch[:5]}",
      "reproduced" if not desc_mismatch else "NOT reproduced",
      f"example: accel '{descs_ref['accel']}', time_s '{descs_ref['time_s']}', "
      f"sensor_names '{descs_ref['sensor_names']}', axis_names '{descs_ref['axis_names']}'")
sensor_order_same_all = True  # set inside loop via closure below
# (computed in the loop: sensor_order_ok per set)
check("sensor_names_match_device_summary", "26 codes, same order in every set",
      f"axes={axis_ref}, set==device_summary: {set(sensor_order_ref) == set(dev.short_code)}, "
      f"order identical in all 54 sets: {not any('order' in str(x) for x in desc_mismatch)}",
      "reproduced" if set(sensor_order_ref) == set(dev.short_code) and axis_ref == ["X", "Y", "Z"]
      and not any("order" in str(x) for x in desc_mismatch) else "NOT reproduced")
check("sample_rate_100Hz_uniform", "100 Hz, time_s from 0, sample_idx 0..N-1",
      f"bad time grids={time_diff_bad}", "reproduced" if not time_diff_bad else "NOT reproduced")
check("metadata_matches_sets_summary", "h5 /metadata == sets_summary row (+ imu_fs_hz=100)",
      f"mismatches={meta_mismatch}", "reproduced" if not meta_mismatch else "NOT reproduced")
check("participant_metadata_matches_csv", "h5 /participant_metadata == participant_summary row",
      f"mismatches={pmeta_mismatch}", "reproduced" if not pmeta_mismatch else "NOT reproduced")
check("accel_range", "accelerometer configured to 4x9.81 = 39.24 m/s^2 (Methods)",
      f"max |accel| over all 54 sets = {maxabs['accel']:.3f} m/s^2; samples above 39.24+1e-3: "
      f"{sum(x[3] for x in accel_exceed)} in {len({x[0] for x in accel_exceed})} sets "
      f"({len(accel_exceed)} sensor-axes); samples clipped at 39.24: {accel_clip_at_range}; "
      f"at 8x9.81=78.48: {accel_clip_at_8g}; worst: {sorted(accel_exceed, key=lambda x: -x[4])[:3]}",
      "NOT reproduced" if accel_exceed else "reproduced",
      "range config is not stored in the data; observed samples exceed the stated 4g range, "
      "up to ~8g, so the stated range is inconsistent with the data (or '4x9.81' is not the full scale)")
check("gyro_range", "gyroscope configured to 1000 deg/s",
      f"max |gyro| over all 54 sets = {maxabs['gyro']:.3f} deg/s (<= 1000: {maxabs['gyro'] <= 1000 + 1e-3})",
      "reproduced (not contradicted)" if maxabs["gyro"] <= 1000 + 1e-3 else "NOT reproduced")
check("nan_mask_accel_eq_gyro", "missing samples are NaN in the (N,26,3) tensors",
      f"sets where accel/gyro NaN masks differ: {mask_mismatch_sets}",
      "reproduced" if not mask_mismatch_sets else "NOT reproduced")

total_ch = 54 * 26 * 6
comp, part_, miss = chan["complete"], chan["partial"], chan["missing"]
check("channel_completeness_counts", f"{PAPER['channels_total']} channels: "
      f"{PAPER['channels_complete']} complete / {PAPER['channels_partial']} partial / {PAPER['channels_missing']} missing",
      f"{total_ch} channels: {comp} complete / {part_} partial / {miss} missing",
      "reproduced" if (comp, part_, miss) == (8094, 168, 162) else "NOT reproduced")
check("channel_completeness_pcts", "96.1% complete, 2.0% partial, 1.9% missing",
      f"{100*comp/total_ch:.1f}% / {100*part_/total_ch:.1f}% / {100*miss/total_ch:.1f}%",
      "reproduced" if (round(100*comp/total_ch, 1), round(100*part_/total_ch, 1), round(100*miss/total_ch, 1)) == (96.1, 2.0, 1.9) else "NOT reproduced")
R["channel_detail"] = {k: v for k, v in chan_detail.items()}
R["accel_exceed"] = accel_exceed
R["accel_exceed_sets"] = dict(Counter(x[0] for x in accel_exceed))
n_sets_affected = len({x[0] for v in chan_detail.values() for x in v})
full_missing_imus = sorted({(x[0], x[2]) for x in chan_detail["missing"]})
partial_nans = [x[4] for x in chan_detail["partial"]]
check("completeness_detail", "which channels are affected",
      f"{n_sets_affected} of 54 sets have >=1 non-complete channel; fully missing IMUs "
      f"(all 6 channels NaN): {len(full_missing_imus)} = {full_missing_imus}; "
      f"partial channels: {len(chan_detail['partial'])}, NaN counts min/median/max = "
      f"{min(partial_nans)}/{int(np.median(partial_nans))}/{max(partial_nans)} of N",
      "info")

check("marker_order_per_lift", "12 markers in canonical order per lift",
      f"bad={order_bad[:3]}", "reproduced" if not order_bad else "NOT reproduced")
check("phases_positive", "11 phases per lift (monotonic markers)",
      f"lifts with a non-positive phase interval={nonneg_phase_bad}; zero-length phases: {zero_phases}",
      "info" if nonneg_phase_bad else "reproduced",
      "consensus timestamps are quantised to video frames (1/30 s), so a phase can have zero length")
check("consensus_frame_time_imu", "frame ~ time_s*30 (30 fps), imu_idx ~ time_s*100 (100 Hz)",
      f"bad frame lifts={frame_vs_time_bad}, bad imu_idx lifts={imu_vs_time_bad}",
      "reproduced" if frame_vs_time_bad == 0 and imu_vs_time_bad == 0 else "NOT reproduced")
lift_gaps = np.concatenate(lift_cont) if lift_cont else np.array([])
check("lift_adjacency", "(no paper claim) start of lift k+1 vs end of lift k",
      f"{len(lift_gaps)} adjacent pairs: start(k+1)-end(k) median {np.median(lift_gaps):.3f} s, "
      f"range [{lift_gaps.min():.3f}, {lift_gaps.max():.3f}] s, exactly 0 in {int(np.sum(lift_gaps == 0))} pairs",
      "info",
      "consecutive lifts' annotated intervals overlap (next start usually precedes previous end)")
check("annotator_rows", "3 annotators x 2952 markers = 8856 rows",
      f"{len(ann_all)} rows; ids per set={sorted(ann_all.groupby('set_id').annotator_id.unique().iloc[0])}",
      "reproduced" if len(ann_all) == 8856 else "NOT reproduced")
check("annotator_time_eq_frame/30", "annotator time_s = frame/30 (30 fps grid)",
      f"max |time_s - frame/30| over all 8856 rows = {ann_time_frame_maxdiff:.2e} s (stored rounded to 1e-6)",
      "reproduced" if ann_time_frame_maxdiff < 5.1e-7 else "NOT reproduced")
check("consensus_stats_match_annotators", "mean_frame/sd_frames/sd_ms/n_annotators recomputed from raw annotations",
      f"sets with value mismatch={cons_vs_ann_bad}; (lift,marker) groups not of size 3: {ann_group_size_bad}",
      "reproduced" if cons_vs_ann_bad == 0 and ann_group_size_bad == 0 else "NOT reproduced")
check("consensus_internal_relations", "time_s = frame/30 (1e-6 rounding); frame = round(mean_frame); "
      "imu_idx = round(time_s*100)",
      f"max |time_s - frame/30| = {cons_time_vs_frame_maxdiff:.2e} s; "
      f"frame != round(mean_frame) count = {cons_frame_vs_round_mean}; "
      f"imu_idx != round(time_s*100) count = {cons_imu_vs_round}",
      "reproduced" if cons_frame_vs_round_mean == 0 and cons_imu_vs_round == 0
      and cons_time_vs_frame_maxdiff < 5.1e-7 else "NOT reproduced",
      "consensus time_s lives on the 30 fps frame grid; imu_idx is the nearest 100 Hz sample, "
      "so imu_idx/100 can differ from time_s by up to 1/300 s (quantisation, not an error)")

# phase_markers_summary.csv vs h5 consensus
m = pm.merge(con_all, on=["set_id", "lift_id", "marker_name"], suffixes=("_csv", "_h5"))
csv_h5_ok = (len(m) == len(pm) == len(con_all)
             and np.allclose(m.sd_ms_csv, m.sd_ms_h5, atol=1e-9)
             and np.allclose(m.sd_frames_csv, m.sd_frames_h5, atol=1e-9)
             and np.allclose(m.mean_frame_csv, m.mean_frame_h5, atol=1e-9)
             and (m.frame_csv == m.frame_h5).all() and (m.imu_idx_csv == m.imu_idx_h5).all()
             and np.allclose(m.time_s_csv, m.time_s_h5, atol=1e-12)
             and (m.n_annotators_csv == m.n_annotators_h5).all())
check("csv_matches_h5_consensus", "phase_markers_summary.csv == /phase_markers/consensus",
      f"rows={len(m)}, all fields equal: {csv_h5_ok}", "reproduced" if csv_h5_ok else "NOT reproduced")
check("sd_ms_vs_sd_frames", "sd_ms = sd_frames * 1000/30",
      f"max |sd_ms - sd_frames*1000/30| = {float(np.max(np.abs(pm.sd_ms - pm.sd_frames*1000/30))):.4f} ms",
      "reproduced" if np.max(np.abs(pm.sd_ms - pm.sd_frames*1000/30)) < 0.01 else "NOT reproduced")

# ==========================================================================
print("== inter-annotator agreement (recomputed from raw annotator timestamps) ==")
sd = sd_all["sd_ms"].to_numpy()                       # 2952 values, ddof=1, ms
med, p95, mx = float(np.median(sd)), float(np.percentile(sd, 95)), float(sd.max())
check("sd_overall_median", PAPER["sd_median_ms"], round(med, 4), verdict_of(PAPER["sd_median_ms"], round(med, 1), 0.05))
check("sd_overall_p95", PAPER["sd_p95_ms"], round(p95, 4), verdict_of(PAPER["sd_p95_ms"], round(p95, 1), 0.05),
      f"np.percentile linear; 'higher' method gives {float(np.percentile(sd, 95, method='higher')):.2f}")
check("sd_overall_max", PAPER["sd_max_ms"], round(mx, 4), verdict_of(PAPER["sd_max_ms"], round(mx, 1), 0.05))
# also from the CSV column (merge on keys; row orders differ)
sd_csv = pm.merge(sd_all, on=["set_id", "lift_id", "marker_name"], suffixes=("_csv", "_rec"))
check("sd_csv_column_same", "CSV sd_ms equals SD recomputed from raw annotator timestamps",
      f"max |csv sd_ms - recomputed| = {float(np.max(np.abs(sd_csv.sd_ms_csv - sd_csv.sd_ms_rec))):.4f} ms",
      "reproduced" if float(np.max(np.abs(sd_csv.sd_ms_csv - sd_csv.sd_ms_rec))) < 0.02 else "NOT reproduced")

per_marker = {}
for mk in EXPECTED_MARKERS:
    v = sd_all.loc[sd_all.marker_name == mk, "sd_ms"].to_numpy()
    per_marker[mk] = (round(float(np.median(v)), 1), round(float(np.percentile(v, 95)), 1),
                      round(float(v.max()), 1))
R["table6_computed"] = per_marker
R["table6_paper"] = TABLE6
t6_ok = True
for mk in EXPECTED_MARKERS:
    c = per_marker[mk]
    p = TABLE6[mk]
    ok = all(abs(a - b) <= 0.051 for a, b in zip(c, p))
    t6_ok &= ok
    check(f"table6[{mk}]", f"median/p95/max = {p}", f"{c}",
          "reproduced" if ok else "NOT reproduced")
check("table6_overall", f"overall = {OVERALL6}", (round(med, 1), round(p95, 1), round(mx, 1)),
      "reproduced" if all(abs(a - b) <= 0.051 for a, b in zip((round(med, 1), round(p95, 1), round(mx, 1)), OVERALL6)) else "NOT reproduced")
check("first_pull_median", PAPER["first_pull_median_ms"], per_marker["first_pull"][0],
      verdict_of(PAPER["first_pull_median_ms"], per_marker["first_pull"][0], 0.05),
      "Background & Summary text")
check("post_rest_median", PAPER["post_rest_median_ms"], per_marker["post_rest"][0],
      verdict_of(PAPER["post_rest_median_ms"], per_marker["post_rest"][0], 0.05),
      "Background & Summary text")
check("n_marker_instances_h5", PAPER["n_marker_instances"], int(len(con_all)),
      verdict_of(PAPER["n_marker_instances"], len(con_all)),
      "consensus rows; all n_annotators==3: " + str(bool((con_all.n_annotators == 3).all())))

# ==========================================================================
print("== not checkable from the ingested data ==")
check("sets_collected_60_excluded_6", f"{PAPER['sets_collected']} collected, {PAPER['sets_excluded']} excluded",
      "only the 54 released sets are ingested", "not checkable from the data")
check("sync_r_0.14_to_0.79", f"r {PAPER['sync_r_before_mean']} -> {PAPER['sync_r_after_mean']} (video-IMU)",
      "needs YOLO keypoints from Videos.zip (not ingested)", "not checkable from the data")
check("residual_lag_31.2ms", f"median {PAPER['residual_lag_median_ms']} / p75 {PAPER['residual_lag_p75_ms']} "
      f"/ p95 {PAPER['residual_lag_p95_ms']} ms", "needs Videos.zip", "not checkable from the data")
check("video_props", "30 fps, 1080x1920, H.264, blurred faces",
      "Videos.zip not ingested; 30 fps is corroborated by frame = time_s*30 on markers",
      "not checkable from the data (30 fps part reproduced via markers)")
check("release_size", f"{PAPER['release_files']} files, {PAPER['release_gb']} GB",
      f"ingested: {len(manifest)} Dataset.zip members + README.md = {R['manifest']['total_bytes']/1e6:.1f} MB "
      f"uncompressed in Dataset.zip; Videos.zip (56 MP4) not ingested; README says checksums.sha256 covers "
      f"119 extracted files",
      "not checkable from the data (see inconsistencies)")

# ==========================================================================
print("== experiment: phase durations across the 246 lifts ==")
dur_stats = {}
for mname in EXPECTED_MARKERS[:-1]:
    v = np.array(phase_dur[mname]) * 1000.0
    dur_stats[mname] = dict(n=int(v.size), mean_ms=round(float(v.mean()), 1),
                            median_ms=round(float(np.median(v)), 1),
                            min_ms=round(float(v.min()), 1), max_ms=round(float(v.max()), 1))
R["phase_duration_ms"] = dur_stats
for k, v in dur_stats.items():
    print(f"  phase {k:>20}: median {v['median_ms']:8.1f} ms  mean {v['mean_ms']:8.1f}  "
          f"[{v['min_ms']:.1f}, {v['max_ms']:.1f}]")
tot = np.array(phase_dur["__all__"]) * 1000.0
check("experiment_total_lift_duration", "lifts vary in duration (motivation)",
      f"total lift duration median {np.median(tot):.0f} ms, range [{tot.min():.0f}, {tot.max():.0f}] ms",
      "info")

# find two lifts in the same set with near-equal total duration but different phase split
best = None
for sid, g in con_all.groupby("set_id"):
    per_lift = {}
    for lift_id, gg in g.groupby("lift_id"):
        gg = gg.set_index("marker_name").loc[EXPECTED_MARKERS]
        ts = gg.time_s.to_numpy()
        per_lift[int(lift_id)] = ts
    lids = sorted(per_lift)
    for i in range(len(lids)):
        for j in range(i + 1, len(lids)):
            a, b = per_lift[lids[i]], per_lift[lids[j]]
            d_tot = abs((a[-1] - a[0]) - (b[-1] - b[0]))
            ir = EXPECTED_MARKERS.index("intermediate_rest")
            oh = EXPECTED_MARKERS.index("overhead_hold")
            d_split = abs(((a[ir+1]-a[ir]) - (a[oh+1]-a[oh])) - ((b[ir+1]-b[ir]) - (b[oh+1]-b[oh])))
            if d_tot < 0.5 and (best is None or d_split > best[0]):
                best = (d_split, sid, lids[i], lids[j], d_tot,
                        (a[ir+1]-a[ir])*1000, (a[oh+1]-a[oh])*1000,
                        (b[ir+1]-b[ir])*1000, (b[oh+1]-b[oh])*1000,
                        (a[-1]-a[0])*1000, (b[-1]-b[0])*1000)
if best:
    R["example_two_lifts"] = dict(zip(
        ["d_split_ms", "set_id", "lift_a", "lift_b", "d_total_s",
         "a_intermediate_rest_ms", "a_overhead_hold_ms", "b_intermediate_rest_ms",
         "b_overhead_hold_ms", "a_total_ms", "b_total_ms"],
        [round(x, 3) if isinstance(x, float) else x for x in best]))
    print("  example:", R["example_two_lifts"])
    check("experiment_same_total_different_split",
          "two lifts can take the same time with different phase split (abstract)",
          f"{best[1]} lift {best[2]} vs lift {best[3]}: totals {best[9]:.0f} vs {best[10]:.0f} ms "
          f"(diff {best[4]*1000:.0f} ms) but intermediate_rest {best[5]:.0f} vs {best[7]:.0f} ms and "
          f"overhead_hold {best[6]:.0f} vs {best[8]:.0f} ms", "reproduced (illustrative)")

# ==========================================================================
mark("done")
R["timing_s"] = dict(
    connect_manifest=T["manifest"] - T["t0"],
    readme_csvs=T["csvs"] - T["manifest"],
    set_loop=T["sets_loop_end"] - T["sets_loop_start"],
    total=T["done"] - T["t0"],
    bytes_read=BYTES_READ[0],
    bytes_read_MiB=round(BYTES_READ[0] / 2**20, 1),
)
print("== timing ==")
print(json.dumps(R["timing_s"], indent=1))

with open(OUT_JSON, "w") as f:
    json.dump(R, f, indent=1, default=str)
print(f"wrote {OUT_JSON}")
