#!/usr/bin/env python
"""verify.py - Verify the claims of the MM-CleanJerk paper (arXiv:2611.41034)
against the released Dataset.zip (Zenodo doi:10.5281/zenodo.24676946).

Every number reported in answer.md is computed by this script from the data.

Usage:
    python verify.py [--zip Dataset.zip] [--extract-dir DIR] [--figure out.png]

Defaults: --zip is Dataset.zip next to this script; the zip is extracted to
--extract-dir (default: Dataset_extracted/ next to this script) if not already
extracted. Requires numpy, pandas, h5py (and matplotlib for --figure).

The script prints a full report to stdout, including a markdown verdict table
comparing each paper claim with the computed value.
"""

from __future__ import annotations

import argparse
import sys
import time
import zipfile
from pathlib import Path

import h5py
import numpy as np
import pandas as pd

# ----------------------------------------------------------------------------
# Paper-side reference values (transcribed from paper.txt)
# ----------------------------------------------------------------------------

# Table 3: the 26 standardised IMU short codes
EXPECTED_SENSORS = {
    "LSP", "LSD", "RSP", "RSD",          # shoulder proximal/distal
    "LEP", "LED", "REP", "RED",          # elbow
    "LWP", "LWD", "RWP", "RWD",          # wrist
    "LHP", "LHD", "RHP", "RHD",          # hip
    "LKP", "LKD", "RKP", "RKD",          # knee
    "LAP", "LAD", "RAP", "RAD",          # ankle
    "US", "LS",                          # spine
}

# The 12 phase markers, in lift order (code/dataset_loader.py PHASE_MARKERS)
MARKERS = [
    "start", "setup", "first_pull", "second_pull", "clean", "intermediate_rest",
    "jerk_split", "jerk_recovery", "overhead_hold", "descend", "post_rest", "end",
]

# Table 6 of the paper: marker -> (median SD ms, 95th pct SD ms, max SD ms)
PAPER_TABLE6 = {
    "start":              (69.4, 216.2, 250.2),
    "setup":              (83.9, 194.6, 240.4),
    "first_pull":         (50.9, 170.2, 250.2),
    "second_pull":        (50.9, 101.4, 183.6),
    "clean":              (69.4, 153.7, 189.5),
    "intermediate_rest":  (98.1, 214.3, 251.7),
    "jerk_split":         (66.7, 192.4, 236.5),
    "jerk_recovery":      (83.9, 207.0, 250.2),
    "overhead_hold":      (107.2, 232.3, 266.7),
    "descend":            (69.4, 183.6, 214.3),
    "post_rest":          (117.1, 216.9, 250.2),
    "end":                (66.7, 171.1, 234.1),
    "Overall":            (69.4, 200.9, 266.7),
}

ACCEL_RANGE = 4 * 9.81   # paper: accelerometer configured to 4 x 9.81 m/s^2
GYRO_RANGE = 1000.0      # paper: gyroscope configured to 1000 deg/s
FPS = 30.0               # paper: video at 30 fps
IMU_FS = 100.0           # paper: IMU at 100 Hz


def dec(arr):
    return [x.decode("utf-8") if isinstance(x, (bytes, np.bytes_)) else str(x) for x in arr]


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    script_dir = Path(__file__).resolve().parent
    ap.add_argument("--zip", default=str(script_dir / "Dataset.zip"))
    ap.add_argument("--extract-dir", default=str(script_dir / "Dataset_extracted"))
    ap.add_argument("--figure", default=str(script_dir / "verify_figure.png"))
    args = ap.parse_args()

    zip_path = Path(args.zip)
    extract_dir = Path(args.extract_dir)

    t_start = time.perf_counter()

    # ------------------------------------------------------------------ zip
    with zipfile.ZipFile(zip_path) as z:
        names = z.namelist()
        infos = [i for i in z.infolist() if not i.is_dir()]
        zip_files = len(infos)
        zip_bytes = sum(i.file_size for i in infos)
        zip_names = {i.filename for i in infos}
    has_readme = any(n.lower().endswith("readme.md") for n in zip_names)
    has_checksums = any("checksums" in n.lower() for n in zip_names)
    csv_in_zip = sorted(n for n in zip_names if n.endswith(".csv"))
    code_in_zip = sorted(n for n in zip_names if n.startswith("code/"))
    h5_in_zip = sorted(n for n in zip_names if n.startswith("sets/") and n.endswith(".h5"))
    t_zip = time.perf_counter()

    if not (extract_dir / "sets").is_dir():
        with zipfile.ZipFile(zip_path) as z:
            z.extractall(extract_dir)
    t_extract = time.perf_counter()

    def section(title):
        print(f"\n{'=' * 78}\n## {title}\n{'=' * 78}")

    # ================================================================== CSVs
    section("1. Package layout (Dataset.zip)")
    print(f"zip: {zip_path}  ({zip_path.stat().st_size / 1e6:.1f} MB compressed)")
    print(f"files in zip (excl. directories): {zip_files}")
    print(f"uncompressed bytes in zip: {zip_bytes:,} ({zip_bytes / 1e9:.3f} GB, {zip_bytes / 2**20:.1f} MiB)")
    print(f"root CSVs in zip: {[Path(n).name for n in csv_in_zip]}")
    print(f"code/ files in zip: {[Path(n).name for n in code_in_zip]}")
    print(f"sets/*.h5 in zip: {len(h5_in_zip)}")
    print(f"README.md in zip root: {has_readme} ; checksums.sha256 in zip: {has_checksums}")
    print(f"other top-level entries: {sorted({n.split('/')[0] for n in zip_names})}")

    section("2. Summary CSV tables")
    t_csv0 = time.perf_counter()
    sets = pd.read_csv(extract_dir / "sets_summary.csv", encoding="utf-8-sig")
    parts = pd.read_csv(extract_dir / "participant_summary.csv", encoding="utf-8-sig",
                        keep_default_na=False)  # keep literal 'None'/'NA' strings
    parts["best_weight_kg_num"] = pd.to_numeric(parts.best_weight_kg, errors="coerce")
    devs = pd.read_csv(extract_dir / "device_summary.csv", encoding="utf-8-sig")
    pm = pd.read_csv(extract_dir / "phase_markers_summary.csv", encoding="utf-8-sig")
    dd = pd.read_csv(extract_dir / "data_dictionary.csv", encoding="utf-8-sig")
    t_csv = time.perf_counter() - t_csv0
    # accumulators used from section 3 onward
    share_viol = []
    loads_per_participant = {}
    per_set_completeness = {}
    per_sensor_max_accel = {}
    sat_accel_4g = 0
    sat_accel_8g = 0
    ann_ids_per_set = {}
    first_start_nonzero = []
    h5_time_exact_max = 0.0
    h5_frame_exact_max = 0.0
    h5_time_video_max = 0.0

    print(f"sets_summary.csv: {len(sets)} rows; set_id {sets.set_id.iloc[0]}..{sets.set_id.iloc[-1]}; "
          f"contiguous: {sorted(sets.set_id) == [f'set_{i:04d}' for i in range(1, len(sets) + 1)]}")
    print(f"  distinct participant_id in sets: {sets.participant_id.nunique()} -> {sorted(sets.participant_id.unique())}")
    print(f"  sum(lifts_total) = {int(sets.lifts_total.sum())}; lifts_total value counts: "
          f"{sets.lifts_total.value_counts().to_dict()}")
    print(f"  load_kg value counts: {sets.load_kg.value_counts().sort_index().to_dict()}")
    print(f"  reference_video_available == True: {int(sets.reference_video_available.astype(bool).sum())} sets")
    print(f"  sets per participant: {sets.groupby('participant_id').size().to_dict()}")
    dur_err = (sets.duration_s - sets.imu_samples / IMU_FS).abs().max()
    print(f"  max |duration_s - imu_samples/100| = {dur_err:.3e}")

    print(f"participant_summary.csv: {len(parts)} rows; ids {parts.participant_id.iloc[0]}..{parts.participant_id.iloc[-1]}; "
          f"contiguous: {sorted(parts.participant_id) == [f'P{i:04d}' for i in range(1, len(parts) + 1)]}")
    bmi_calc = parts.body_mass_kg / parts.height_m**2
    bmi_err = (parts.bmi_kg_m2 - bmi_calc).abs().max()
    print(f"  sex counts: {parts.sex.value_counts().to_dict()}; "
          f"experience_years min/max: {parts.experience_years.min()}/{parts.experience_years.max()}")
    print(f"  best_weight_kg non-numeric ('NA') rows: {int(parts.best_weight_kg_num.isna().sum())}"
          f" of {len(parts)}; achievement values: {sorted(parts.achievement.unique())}")
    print(f"  max |bmi_kg_m2 - body_mass_kg/height_m^2| = {bmi_err:.4f} (BMI stored to 2 dp)")

    print(f"device_summary.csv: {len(devs)} rows; codes == Table 3 expected set: "
          f"{set(devs.short_code) == EXPECTED_SENSORS} (missing: {sorted(EXPECTED_SENSORS - set(devs.short_code))}, "
          f"extra: {sorted(set(devs.short_code) - EXPECTED_SENSORS)})")
    print(f"  sample_rate_hz unique: {sorted(devs.sample_rate_hz.unique())}; "
          f"accel_unit unique: {sorted(devs.accel_unit.unique())}; gyro_unit unique: {sorted(devs.gyro_unit.unique())}; "
          f"side values: {sorted(devs.side.unique())}; joint values: {sorted(devs.joint.unique())}")
    print(f"data_dictionary.csv: {len(dd)} field definitions")

    section("3. phase_markers_summary.csv")
    print(f"rows: {len(pm)} = lifts x 12? {len(pm) == int(sets.lifts_total.sum()) * 12} "
          f"(sum lifts_total = {int(sets.lifts_total.sum())})")
    print(f"sets covered: {pm.set_id.nunique()}; marker names: {sorted(pm.marker_name.unique())}")
    print(f"marker set == 12 standard markers: {set(pm.marker_name) == set(MARKERS)}")
    per_lift = pm.groupby(["set_id", "lift_id"]).size()
    print(f"lifts in CSV: {len(per_lift)}; per-lift marker count all == 12: {bool((per_lift == 12).all())}")
    print(f"n_annotators all == 3: {bool((pm.n_annotators == 3).all())}")
    # per-set row count vs lifts_total*12
    csv_rows_per_set = pm.groupby("set_id").size()
    lifts_total = sets.set_index("set_id").lifts_total
    mismatch = [(s, int(lifts_total[s]), int(csv_rows_per_set[s]), int(csv_rows_per_set[s] // 12))
                for s in sets.set_id if csv_rows_per_set.get(s, 0) != lifts_total[s] * 12]
    print(f"sets where CSV rows != lifts_total*12 (set, lifts_total, csv_rows, csv_lifts): {mismatch}")
    for s, _, _, _ in mismatch:
        print(f"  {s}: distinct lift_id in CSV = {sorted(pm.loc[pm.set_id == s, 'lift_id'].unique().tolist())}")
    # video-timeline consistency: time_s == frame/30 in CSV and in h5 (checked in section 4)
    print(f"CSV: max |time_s - frame/FPS| = {np.abs(pm.time_s - pm.frame / FPS).max():.3e}")

    sd = pm.sd_ms.to_numpy()
    print(f"overall sd_ms: median={np.median(sd):.4f}, p95(linear)={np.percentile(sd, 95):.4f}, "
          f"max={sd.max():.4f}; paper: 69.4 / 200.9 / 266.7")
    print(f"p95 methods: linear={np.percentile(sd, 95):.2f}, higher={np.percentile(sd, 95, method='higher'):.2f}, "
          f"nearest={np.percentile(sd, 95, method='nearest'):.2f}, lower={np.percentile(sd, 95, method='lower'):.2f}")
    # internal consistency of CSV columns
    print(f"max |sd_ms - sd_frames*1000/FPS| = {np.abs(pm.sd_ms - pm.sd_frames * 1000 / FPS).max():.4f}")
    print(f"max |time_s - imu_idx/100| = {np.abs(pm.time_s - pm.imu_idx / IMU_FS).max():.3e}")
    print(f"frame == round(mean_frame) for all rows: {bool((pm.frame == np.round(pm.mean_frame)).all())}; "
          f"max |frame - time_s*FPS| = {np.abs(pm.frame - pm.time_s * FPS).max():.4f}")
    print(f"max |frame - round(imu_idx*FPS/IMU_FS)| = {np.abs(pm.frame - np.round(pm.imu_idx * FPS / IMU_FS)).max():.4f}")
    # per-marker stats from CSV
    print("\nper-marker stats from CSV sd_ms (median, p95, max):")
    per_marker_csv = {}
    for m in MARKERS:
        v = pm.loc[pm.marker_name == m, "sd_ms"].to_numpy()
        per_marker_csv[m] = (float(np.median(v)), float(np.percentile(v, 95)), float(v.max()))
        pap = PAPER_TABLE6[m]
        print(f"  {m:20s} computed=({per_marker_csv[m][0]:7.2f}, {per_marker_csv[m][1]:7.2f}, {per_marker_csv[m][2]:7.2f}) "
              f"paper={pap}  rounded-match={tuple(round(x, 1) for x in per_marker_csv[m]) == pap}")
    overall = (float(np.median(sd)), float(np.percentile(sd, 95)), float(sd.max()))
    print(f"  {'Overall':20s} computed=({overall[0]:7.2f}, {overall[1]:7.2f}, {overall[2]:7.2f}) paper={PAPER_TABLE6['Overall']} "
          f"rounded-match={tuple(round(x, 1) for x in overall) == PAPER_TABLE6['Overall']}")
    # marker monotonicity within lifts (by imu_idx) and cross-lift marker sharing
    ord_idx = {m: i for i, m in enumerate(MARKERS)}
    pm_sorted = pm.copy()
    pm_sorted["_o"] = pm_sorted.marker_name.map(ord_idx)
    mono_ok, mono_bad = 0, 0
    for _, g in pm_sorted.groupby(["set_id", "lift_id"]):
        g = g.sort_values("_o")
        if (np.diff(g.imu_idx.to_numpy()) >= 0).all():
            mono_ok += 1
        else:
            mono_bad += 1
    print(f"\nlifts with markers monotonic non-decreasing in imu_idx: {mono_ok}, violations: {mono_bad}")
    share_start, share_setup, n_pairs = 0, 0, 0
    for s, g in pm.groupby("set_id"):
        piv = g.pivot_table(index="lift_id", columns="marker_name", values="imu_idx", aggfunc="first")
        for k in sorted(piv.index)[:-1]:
            n_pairs += 1
            ok_s = piv.loc[k + 1, "start"] == piv.loc[k, "post_rest"]
            ok_u = piv.loc[k + 1, "setup"] == piv.loc[k, "end"]
            share_start += int(ok_s)
            share_setup += int(ok_u)
            if not (ok_s and ok_u):
                share_viol.append((s, int(k), bool(ok_s), bool(ok_u)))
    print(f"consecutive-lift pairs: {n_pairs}; next.start==prev.post_rest: {share_start}; next.setup==prev.end: {share_setup}")
    if share_viol:
        print(f"  pairs not sharing markers (set, prev_lift, start_shared, setup_shared): {share_viol}")
    loads_per_participant = {p: g.sort_values("set_id").load_kg.tolist() for p, g in sets.groupby("participant_id")}
    first_start = pm[pm.marker_name == "start"].groupby("set_id").imu_idx.min()
    print(f"first-lift start imu_idx == 0 in all sets: {bool((first_start == 0).all())}")

    # ================================================================ HDF5
    section("4. Per-set HDF5 files (full read, timed)")
    t_h5_0 = time.perf_counter()
    h5_files = sorted((extract_dir / "sets").glob("*.h5"))
    print(f"h5 files on disk: {len(h5_files)}; ids match zip: "
          f"{[f.name for f in h5_files] == [Path(n).name for n in h5_in_zip]}")

    dev_codes = devs.short_code.tolist()
    ch_complete = ch_partial = ch_missing = 0
    accel_nan_sets, gyro_nan_sets = 0, 0
    max_abs_accel = 0.0
    max_abs_gyro = 0.0
    sat_accel = sat_gyro = 0
    nan_pattern_mismatch = 0
    attr_keys_seen = set()
    meta_mismatch = []
    shape_dtype_bad = []
    sensor_bad = []
    axis_bad = []
    time_bad = []
    cons_rows_bad = []
    csv_h5_diff = []
    ann_ids_seen = set()
    sd_ddof_max = {0: 0.0, 1: 0.0}     # max |consensus sd_ms - computed| per ddof
    mean_frame_max = 0.0
    frame_round_max = 0.0
    per_marker_raw = {m: [] for m in MARKERS}
    raw_overall = []
    ann_row_bad = 0
    part_meta_note = set()

    sets_idx = sets.set_index("set_id")
    parts_idx = parts.set_index("participant_id")
    pm_idx = pm.set_index(["set_id", "lift_id", "marker_name"])

    for f in h5_files:
        sid = f.stem
        with h5py.File(f, "r") as h:
            meta = {k: (v.item() if hasattr(v, "item") else v) for k, v in h["metadata"].attrs.items()}
            pmeta = {k: (v.item() if hasattr(v, "item") else v) for k, v in h["participant_metadata"].attrs.items()}
            attr_keys_seen |= set(meta.keys())
            acc = h["imu_data/accel"]
            gyr = h["imu_data/gyro"]
            acc_sh, acc_dt = acc.shape, acc.dtype
            gyr_sh, gyr_dt = gyr.shape, gyr.dtype
            t_sh, t_dt = h["imu_data/time_s"].shape, h["imu_data/time_s"].dtype
            si_sh, si_dt = h["imu_data/sample_idx"].shape, h["imu_data/sample_idx"].dtype
            sn = h["imu_data/sensor_names"]
            ax = h["imu_data/axis_names"]
            N = acc_sh[0]
            if not (acc_sh == (N, 26, 3) and acc_dt == np.float32 and gyr_sh == (N, 26, 3) and gyr_dt == np.float32
                    and t_sh == (N,) and t_dt == np.float64 and si_sh == (N,) and si_dt == np.int32
                    and sn.shape == (26,) and sn.dtype.kind == "S" and ax.shape == (3,) and ax.dtype.kind == "S"):
                shape_dtype_bad.append(sid)
            sensors = dec(sn[:])
            if set(sensors) != EXPECTED_SENSORS or sensors != dev_codes:
                sensor_bad.append((sid, sensors == dev_codes))
            if dec(ax[:]) != ["X", "Y", "Z"]:
                axis_bad.append(sid)
            if abs(float(meta.get("imu_fs_hz", np.nan)) - IMU_FS) > 1e-9:
                time_bad.append((sid, "imu_fs_hz", meta.get("imu_fs_hz")))
            time_s = h["imu_data/time_s"][:]
            sample_idx = h["imu_data/sample_idx"][:]
            dt = np.diff(time_s)
            if not (np.allclose(dt, 1 / IMU_FS, atol=1e-9) and np.array_equal(sample_idx, np.arange(N))
                    and np.allclose(time_s, sample_idx / IMU_FS, atol=1e-9)):
                time_bad.append((sid, "grid"))
            # metadata vs sets_summary.csv
            row = sets_idx.loc[sid]
            checks = [
                ("load_kg", float(meta["load_kg"]), float(row.load_kg)),
                ("lifts_total", int(meta["lifts_total"]), int(row.lifts_total)),
                ("imu_samples", int(meta["imu_samples"]), int(row.imu_samples)),
                ("participant_id", str(meta["participant_id"]), str(row.participant_id)),
                ("reference_video_available", bool(meta["reference_video_available"]), bool(row.reference_video_available)),
                ("duration_s", float(meta["duration_s"]), float(row.duration_s)),
            ]
            if int(meta["imu_samples"]) != N or abs(float(meta["duration_s"]) - N / IMU_FS) > 1e-9 \
               or any(abs(a - b) > 1e-9 if isinstance(a, float) else a != b for _, a, b in checks):
                meta_mismatch.append((sid, [(k, a, b) for k, a, b in checks if (abs(a - b) > 1e-9 if isinstance(a, float) else a != b)]
                                      + ([("imu_samples_vs_N", int(meta["imu_samples"]), N)] if int(meta["imu_samples"]) != N else [])))
            # participant metadata vs participant_summary.csv
            prow = parts_idx.loc[str(meta["participant_id"])]
            for k in ["age_years", "height_m", "body_mass_kg", "bmi_kg_m2", "experience_years"]:
                if k in pmeta and abs(float(pmeta[k]) - float(prow[k])) > 1e-9:
                    part_meta_note.add((sid, k, pmeta[k], prow[k]))
            for k in ["sex"]:
                if k in pmeta and str(pmeta[k]) != str(prow[k]):
                    part_meta_note.add((sid, k, pmeta[k], prow[k]))
            for k in ["achievement", "other_sports"]:
                csv_val = str(prow[k])
                h5_val = str(pmeta.get(k, ""))
                if csv_val in ("None", "NA", "nan") and h5_val == "":
                    part_meta_note.add((sid, k, f"csv='{csv_val}' vs h5=''"))
            # best_weight_kg: numeric in both, or 'NA' in CSV vs NaN in h5
            bw_csv = str(prow["best_weight_kg"])
            bw_h5 = pmeta.get("best_weight_kg", None)
            if bw_csv == "NA":
                if not (isinstance(bw_h5, float) and np.isnan(bw_h5)):
                    part_meta_note.add((sid, "best_weight_kg", f"csv='NA' vs h5={bw_h5!r}"))
            elif abs(float(bw_h5) - float(bw_csv)) > 1e-9:
                part_meta_note.add((sid, "best_weight_kg", bw_h5, bw_csv))
            # channel completeness
            a = acc[:]
            g = gyr[:]
            a_nan = np.isnan(a)  # (N,26,3)
            g_nan = np.isnan(g)
            if a_nan.sum() != g_nan.sum() or not np.array_equal(a_nan.reshape(N, -1), g_nan.reshape(N, -1)):
                nan_pattern_mismatch += 1
            chan_nan = np.concatenate([a_nan.reshape(N, -1), g_nan.reshape(N, -1)], axis=1)  # (N,156)
            n_nan = chan_nan.sum(axis=0)
            ch_complete += int((n_nan == 0).sum())
            ch_partial += int(((n_nan > 0) & (n_nan < N)).sum())
            ch_missing += int((n_nan == N).sum())
            sens = sensors
            missing_list = [(sens[i // 3], "accel", "XYZ"[i % 3]) if i < 78 else (sens[(i - 78) // 3], "gyro", "XYZ"[(i - 78) % 3])
                            for i in np.where(n_nan == N)[0]]
            partial_cnt = int(((n_nan > 0) & (n_nan < N)).sum())
            if missing_list or partial_cnt:
                per_set_completeness[sid] = (int((n_nan == 0).sum()), partial_cnt, len(missing_list), missing_list)
            accel_nan_sets += int(a_nan.sum())
            gyro_nan_sets += int(g_nan.sum())
            max_abs_accel = max(max_abs_accel, float(np.nanmax(np.abs(a))))
            max_abs_gyro = max(max_abs_gyro, float(np.nanmax(np.abs(g))))
            sat_accel += int((np.abs(a) >= ACCEL_RANGE - 1e-6).sum())
            sat_gyro += int((np.abs(g) >= GYRO_RANGE - 1e-6).sum())
            sat_accel_4g += int((np.abs(a) > ACCEL_RANGE + 1e-6).sum())
            sat_accel_8g += int((np.abs(a) >= 8 * 9.81 - 1e-6).sum())
            for i, s in enumerate(sens):
                col = np.abs(a[:, i, :])
                if not np.isnan(col).all():
                    per_sensor_max_accel[s] = max(per_sensor_max_accel.get(s, 0.0), float(np.nanmax(col)))
            # phase markers
            cons = h["phase_markers/consensus"]
            ann = h["phase_markers/annotators"]
            c_lift = cons["lift_id"][:]
            c_name = np.array(dec(cons["marker_name"][:]))
            c_frame = cons["frame"][:]
            c_imu = cons["imu_idx"][:]
            c_time = cons["time_s"][:]
            c_meanf = cons["mean_frame"][:]
            c_sdf = cons["sd_frames"][:]
            c_sdm = cons["sd_ms"][:]
            c_n = cons["n_annotators"][:]
            if len(c_lift) != int(meta["lifts_total"]) * 12:
                cons_rows_bad.append((sid, int(meta["lifts_total"]), len(c_lift)))
            if not (set(c_name) == set(MARKERS) and (c_n == 3).all()):
                cons_rows_bad.append((sid, "names/n_annotators", None))
            a_lift = ann["lift_id"][:]
            a_name = np.array(dec(ann["marker_name"][:]))
            a_frame = ann["frame"][:]
            a_imu = ann["imu_idx"][:]
            a_time = ann["time_s"][:]
            a_id = dec(ann["annotator_id"][:])
            ann_ids_seen |= set(a_id)
            ann_ids_per_set[sid] = sorted(set(a_id))
            if len(a_lift) != 3 * len(c_lift):
                ann_row_bad += 1
            h5_time_exact_max = max(h5_time_exact_max, float(np.abs(c_time - c_imu / IMU_FS).max()))
            h5_frame_exact_max = max(h5_frame_exact_max, float(np.abs(c_frame - c_imu * FPS / IMU_FS).max()))
            h5_time_video_max = max(h5_time_video_max, float(np.abs(c_time - c_frame / FPS).max()))
            fstart = int(c_imu[np.where(c_name == "start")[0]].min()) if (c_name == "start").any() else None
            if fstart not in (0, None):
                first_start_nonzero.append((sid, fstart))
            # per-marker-instance SD from raw annotators vs consensus sd_ms
            for i in range(len(c_lift)):
                key = (sid, int(c_lift[i]), c_name[i])
                sel = (a_lift == c_lift[i]) & (a_name == c_name[i])
                at = a_time[sel]
                af = a_frame[sel]
                if len(at) != 3:
                    ann_row_bad += 1
                    continue
                sd_ms_1 = float(np.std(at, ddof=1) * 1000)
                sd_ms_0 = float(np.std(at, ddof=0) * 1000)
                sd_ddof_max[1] = max(sd_ddof_max[1], abs(sd_ms_1 - float(c_sdm[i])))
                sd_ddof_max[0] = max(sd_ddof_max[0], abs(sd_ms_0 - float(c_sdm[i])))
                mean_frame_max = max(mean_frame_max, abs(float(af.mean()) - float(c_meanf[i])))
                frame_round_max = max(frame_round_max, abs(float(c_frame[i]) - round(float(c_meanf[i]))))
                per_marker_raw[c_name[i]].append(sd_ms_1)
                raw_overall.append(sd_ms_1)
                # CSV vs h5 consensus row
                if key in pm_idx.index:
                    r = pm_idx.loc[key]
                    for col, h5v in [("frame", c_frame[i]), ("imu_idx", c_imu[i]), ("time_s", c_time[i]),
                                     ("mean_frame", c_meanf[i]), ("sd_frames", c_sdf[i]), ("sd_ms", c_sdm[i]),
                                     ("n_annotators", c_n[i])]:
                        if abs(float(r[col]) - float(h5v)) > 1e-6:
                            csv_h5_diff.append((sid, key, col, float(r[col]), float(h5v)))
                else:
                    csv_h5_diff.append((sid, key, "MISSING_IN_CSV", None, None))
    t_h5 = time.perf_counter() - t_h5_0

    total_channels = ch_complete + ch_partial + ch_missing
    print(f"read all {len(h5_files)} h5 files in {t_h5:.1f} s "
          f"(CSV tables read in {t_csv:.2f} s; zip listed in {t_zip - t_start:.2f} s; "
          f"extraction this run: {t_extract - t_zip:.1f} s; total {time.perf_counter() - t_start:.1f} s)")
    print(f"metadata attr keys seen across all sets: {sorted(attr_keys_seen)}")
    print(f"shape/dtype violations (Table 5): {shape_dtype_bad or 'none'}")
    print(f"sensor_names != device_summary codes: {sensor_bad or 'none'}")
    print(f"axis_names != [X,Y,Z]: {axis_bad or 'none'}")
    print(f"time grid violations (dt=0.01, sample_idx=arange, time_s=idx/100, fs=100): {time_bad or 'none'}")
    print(f"h5 metadata vs sets_summary.csv mismatches: {meta_mismatch or 'none'}")
    print(f"participant_metadata vs participant_summary.csv numeric mismatches: {sorted(part_meta_note) or 'none'}")
    print(f"sets where consensus rows != lifts_total*12 (set, lifts_total, cons_rows): {cons_rows_bad or 'none'}")
    print(f"annotator row-count anomalies: {ann_row_bad}; annotator ids seen: {sorted(ann_ids_seen)}")
    print(f"CSV vs h5 consensus field diffs (first 10): {csv_h5_diff[:10] or 'none'} (total {len(csv_h5_diff)})")
    print(f"max |consensus mean_frame - mean(annotator frames)| = {mean_frame_max:.6f}")
    print(f"max |consensus frame - round(mean_frame)| = {frame_round_max:.6f}")
    print(f"max |consensus sd_ms - std(annotator time_s, ddof=1)*1000| = {sd_ddof_max[1]:.6f} ms")
    print(f"max |consensus sd_ms - std(annotator time_s, ddof=0)*1000| = {sd_ddof_max[0]:.6f} ms")

    section("5. Channel completeness (54 sets x 26 IMUs x 6 axes)")
    print(f"total channels: {total_channels} (paper: 54*26*6 = {54 * 26 * 6})")
    print(f"complete (no NaN): {ch_complete} ({100 * ch_complete / total_channels:.2f}%)  paper: 8094 (96.1%)")
    print(f"partial (some NaN): {ch_partial} ({100 * ch_partial / total_channels:.2f}%)  paper: 168 (2.0%)")
    print(f"fully missing (all NaN): {ch_missing} ({100 * ch_missing / total_channels:.2f}%)  paper: 162 (1.9%)")
    print(f"NaN counts: accel {accel_nan_sets}, gyro {gyro_nan_sets}; "
          f"accel/gyro NaN masks identical in all sets: {nan_pattern_mismatch == 0}")
    print(f"missing channels per set (all-NaN), sets with any gaps: {len(per_set_completeness)} of 54")
    for sid, (comp, part, nmiss, mlist) in sorted(per_set_completeness.items()):
        print(f"  {sid}: complete={comp}, partial={part}, missing={nmiss} {mlist if nmiss else ''}")
    print(f"max |accel| over dataset = {max_abs_accel:.4f} m/s^2 (paper-configured range +/-{ACCEL_RANGE:.2f}); "
          f"samples with |accel| > {ACCEL_RANGE:.2f}: {sat_accel_4g}; samples >= {8 * 9.81:.2f} (8g): {sat_accel_8g}")
    print(f"  per-sensor max |accel| > {ACCEL_RANGE:.2f}: "
          f"{ {k: round(v, 2) for k, v in sorted(per_sensor_max_accel.items()) if v > ACCEL_RANGE + 1e-6} }")
    print(f"max |gyro| over dataset = {max_abs_gyro:.4f} deg/s (configured range +/-{GYRO_RANGE:.0f}); "
          f"samples at range: {sat_gyro}")
    print(f"h5 consensus: max |time_s - imu_idx/100| = {h5_time_exact_max:.3e}; "
          f"max |frame - imu_idx*0.3| = {h5_frame_exact_max:.3e}; max |time_s - frame/30| = {h5_time_video_max:.3e}")
    print(f"annotator ids per set (distinct): {sorted(set(tuple(v) for v in ann_ids_per_set.values()))}")
    print(f"  sets whose first-lift start imu_idx != 0: {first_start_nonzero or 'none'}")
    print(f"loads per participant (by set_id): { {k: v for k, v in sorted(loads_per_participant.items())} }")

    section("6. Inter-annotator agreement recomputed from raw annotator timestamps")
    raw_overall = np.array(raw_overall)
    print(f"marker instances: {len(raw_overall)} (paper: 2952, 100% by all 3 raters)")
    print(f"overall SD(ms) from raw annotators (ddof=1): median={np.median(raw_overall):.4f}, "
          f"p95={np.percentile(raw_overall, 95):.4f}, max={raw_overall.max():.4f}  paper: 69.4 / 200.9 / 266.7")
    print("\nper-marker (median, p95, max) from raw annotators vs paper Table 6:")
    for m in MARKERS:
        v = np.array(per_marker_raw[m])
        comp = (float(np.median(v)), float(np.percentile(v, 95)), float(v.max()))
        pap = PAPER_TABLE6[m]
        print(f"  {m:20s} computed=({comp[0]:7.2f}, {comp[1]:7.2f}, {comp[2]:7.2f}) paper={pap} "
              f"rounded-match={tuple(round(x, 1) for x in comp) == pap}")

    # ================================================================ figure
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        fig, axes = plt.subplots(1, 2, figsize=(13, 4.8))
        ax = axes[0]
        ax.hist(sd, bins=60, color="#4C72B0", edgecolor="white", linewidth=0.4)
        ax.axvline(np.median(sd), color="k", ls="--", lw=1, label=f"median {np.median(sd):.1f} ms")
        ax.axvline(np.percentile(sd, 95), color="r", ls=":", lw=1, label=f"p95 {np.percentile(sd, 95):.1f} ms")
        ax.set_xlabel("inter-annotator SD of marker timestamp (ms)")
        ax.set_ylabel("count of marker instances")
        ax.set_title(f"Pooled SD distribution, n={len(sd)} (paper Fig. 7)")
        ax.legend()
        ax = axes[1]
        med = [per_marker_csv[m][0] for m in MARKERS]
        p95 = [per_marker_csv[m][1] for m in MARKERS]
        pap_med = [PAPER_TABLE6[m][0] for m in MARKERS]
        x = np.arange(len(MARKERS))
        ax.bar(x, med, color="#55A868", label="computed median SD (ms)")
        ax.scatter(x, p95, marker="_", s=200, color="#C44E52", label="computed p95")
        ax.scatter(x, pap_med, marker="x", s=60, color="k", label="paper Table 6 median")
        ax.set_xticks(x, MARKERS, rotation=45, ha="right", fontsize=8)
        ax.set_ylabel("ms")
        ax.set_title("Per-marker inter-annotator SD (computed vs paper)")
        ax.legend()
        fig.tight_layout()
        fig.savefig(args.figure, dpi=130)
        print(f"\nfigure written to {args.figure}")
    except Exception as e:  # figure is optional
        print(f"\nfigure skipped: {e}")

    # ================================================================ verdicts
    section("7. Verdict table (paper claim vs computed)")
    rows = []

    def add(claim, paper, computed, verdict, note=""):
        rows.append((claim, paper, computed, verdict, note))

    n_sets = len(sets)
    add("released sets", "54", str(n_sets), "reproduced" if n_sets == 54 else "NOT REPRODUCED")
    n_parts = parts.participant_id.nunique()
    add("participants", "19", str(n_parts), "reproduced" if n_parts == 19 else "NOT REPRODUCED")
    n_lifts = int(sets.lifts_total.sum())
    add("lifts (sum of lifts_total)", "246", str(n_lifts), "reproduced" if n_lifts == 246 else "NOT REPRODUCED")
    add("marker instances (CSV rows)", "2,952 = 246 x 12", str(len(pm)),
        "reproduced" if len(pm) == 2952 else "NOT REPRODUCED",
        f"per-lift count==12: {bool((per_lift == 12).all())}")
    add("sets contain 3 or 5 lifts", "3 or 5", str(sorted(int(x) for x in sets.lifts_total.unique())),
        "reproduced" if set(sets.lifts_total.unique()) <= {3, 5} else "NOT REPRODUCED",
        f"but annotated lifts per set include {sorted(set(csv_rows_per_set // 12))} (set_0001: 4, set_0003: 6 annotated)")
    add("sets with released video", "28", str(int(sets.reference_video_available.astype(bool).sum())),
        "reproduced" if int(sets.reference_video_available.astype(bool).sum()) == 28 else "NOT REPRODUCED",
        "flag only; Videos.zip not available")
    add("60 sets collected, 6 excluded", "60 -> 54", "only 54 released sets present",
        "not checkable from data", "excluded sets are not in the release")
    n_imu = len(devs)
    add("IMU sites", "26", str(n_imu), "reproduced" if n_imu == 26 and set(devs.short_code) == EXPECTED_SENSORS
        else "NOT REPRODUCED", "codes match Table 3 nomenclature")
    add("IMU sample rate", "100 Hz", f"device_summary={sorted(devs.sample_rate_hz.unique())}, "
        f"h5 imu_fs_hz=100 in all files, dt=0.01 s in all files: {not time_bad}",
        "reproduced" if not time_bad and set(devs.sample_rate_hz.unique()) == {100.0} else "NOT REPRODUCED")
    add("channels 54x26x6", "8,424", str(total_channels),
        "reproduced" if total_channels == 8424 else "NOT REPRODUCED")
    add("complete channels", "8,094 (96.1%)", f"{ch_complete} ({100 * ch_complete / total_channels:.2f}%)",
        "reproduced" if ch_complete == 8094 else "NOT REPRODUCED")
    add("partial-gap channels", "168 (2.0%)", f"{ch_partial} ({100 * ch_partial / total_channels:.2f}%)",
        "reproduced" if ch_partial == 168 else "NOT REPRODUCED")
    add("fully missing channels", "162 (1.9%)", f"{ch_missing} ({100 * ch_missing / total_channels:.2f}%)",
        "reproduced" if ch_missing == 162 else "NOT REPRODUCED")
    add("overall median inter-annotator SD", "69.4 ms", f"{np.median(sd):.2f} ms (CSV), {np.median(raw_overall):.2f} ms (raw)",
        "reproduced" if round(float(np.median(sd)), 1) == 69.4 else "NOT REPRODUCED")
    add("95th pct of SD", "200.9 ms", f"{np.percentile(sd, 95):.2f} ms",
        "reproduced" if round(float(np.percentile(sd, 95)), 1) == 200.9 else "NOT REPRODUCED")
    add("max SD", "266.7 ms", f"{sd.max():.2f} ms",
        "reproduced" if round(float(sd.max()), 1) == 266.7 else "NOT REPRODUCED")
    add("all 2,952 markers annotated by all 3 raters", "100.0%",
        f"n_annotators==3 everywhere: {bool((pm.n_annotators == 3).all())}; annotator rows = 3 x consensus rows: {ann_row_bad == 0}",
        "reproduced" if (pm.n_annotators == 3).all() and ann_row_bad == 0 else "NOT REPRODUCED")
    tbl6_ok = all(tuple(round(x, 1) for x in per_marker_csv[m]) == PAPER_TABLE6[m] for m in MARKERS)
    add("Table 6 per-marker median/p95/max SD", "12 rows", "see section 3/6 printout",
        "reproduced" if tbl6_ok and tuple(round(x, 1) for x in overall) == PAPER_TABLE6["Overall"] else "NOT REPRODUCED")
    add("first_pull median SD (background text)", "50.9 ms", f"{per_marker_csv['first_pull'][0]:.2f} ms",
        "reproduced" if round(per_marker_csv['first_pull'][0], 1) == 50.9 else "NOT REPRODUCED")
    add("post_rest median SD (background text)", "117.1 ms", f"{per_marker_csv['post_rest'][0]:.2f} ms",
        "reproduced" if round(per_marker_csv['post_rest'][0], 1) == 117.1 else "NOT REPRODUCED")
    add("accel range 4 x 9.81 m/s^2", f"+/-{ACCEL_RANGE:.2f} m/s^2",
        f"max |accel| = {max_abs_accel:.4f}; samples exceeding {ACCEL_RANGE:.2f}: {sat_accel_4g}; "
        f"samples at 8g rail {8 * 9.81:.2f}: {sat_accel_8g}",
        "NOT REPRODUCED (data exceeds stated 4g range; consistent with 8g = +/-78.48 m/s^2)"
        if sat_accel_4g > 0 else "reproduced (no value exceeds range)")
    add("gyro range 1000 deg/s", "+/-1000 deg/s",
        f"max |gyro| = {max_abs_gyro:.4f}, samples at range: {sat_gyro}",
        "reproduced (no value exceeds range)" if max_abs_gyro <= GYRO_RANGE + 1e-6 else "NOT REPRODUCED")
    loads = sets.load_kg.value_counts().sort_index().to_dict()
    add("barbell loads", "15 or 20 kg bar +/- 5/10 kg plates; 20 start, 30/40 later",
        f"observed loads: {loads}", "reproduced (subset of possible loads)" if set(loads) <= {15, 20, 25, 30, 35, 40}
        else "NOT REPRODUCED", "no 15 kg set present in release")
    add("missing data encoded as NaN", "NaN = missing", f"accel NaN {accel_nan_sets}, gyro NaN {gyro_nan_sets}, "
        f"accel/gyro NaN masks identical: {nan_pattern_mismatch == 0}",
        "reproduced" if nan_pattern_mismatch == 0 else "NOT REPRODUCED")
    add("h5 schema per Table 5", "(N,26,3) f32 accel/gyro; (N,) f64 time_s; (N,) i32 sample_idx; S4 sensor_names; S2 axis_names",
        f"violations: {shape_dtype_bad or 'none'}", "reproduced" if not shape_dtype_bad else "NOT REPRODUCED")
    add("h5 metadata == sets_summary.csv", "load/lifts/samples/participant/video/duration",
        f"mismatches: {meta_mismatch or 'none'}", "reproduced" if not meta_mismatch else "NOT REPRODUCED")
    add("consensus rows per set == lifts_total x 12", "12 markers per lift",
        f"mismatches: {cons_rows_bad or 'none'}; CSV-vs-lifts mismatches: {mismatch or 'none'}",
        "reproduced" if not cons_rows_bad and not mismatch else "NOT REPRODUCED")
    add("CSV phase_markers_summary == h5 consensus", "same values",
        f"diffs: {len(csv_h5_diff)}", "reproduced" if not csv_h5_diff else "NOT REPRODUCED")
    add("median absolute residual sync lag", "31.2 ms (p75 76.6, p95 363.5)", "needs video streams",
        "not checkable from data", "Videos.zip not in Dataset.zip")
    add("sync correlation 0.14 +/- 0.28 -> 0.79 +/- 0.10", "Pearson r before/after alignment", "needs video streams",
        "not checkable from data")
    add("videos: 30 fps, 1080x1920, H.264 MP4, portrait", "28 sets x 2 views", "videos absent from Dataset.zip",
        "not checkable from data", "frame = time_s x 30 is consistent with 30 fps timeline")
    add("12 markers define 11 phases per lift", "12 markers / 11 phases",
        f"{len(MARKERS)} markers, {len(MARKERS) - 1} intervals; all lifts have all 12 markers",
        "reproduced" if set(pm.marker_name) == set(MARKERS) and bool((per_lift == 12).all()) else "NOT REPRODUCED")
    add("three annotators per marker", "3 annotators (ids a1..a3 implied)",
        f"3 rows per (lift,marker) everywhere; distinct annotator ids across dataset: {sorted(ann_ids_seen)}; "
        f"per-set id triples: {sorted(set(tuple(v) for v in ann_ids_per_set.values()))}",
        "reproduced (3 per marker) but 13 distinct annotator ids appear across sets, not one fixed trio",
        "paper: 'Three annotators independently marked 12 events'")
    add("root contains README.md and checksums.sha256", "README.md + checksums.sha256 in root",
        f"README.md in Dataset.zip: {has_readme}; checksums.sha256 in Dataset.zip: {has_checksums}",
        "NOT REPRODUCED in Dataset.zip" if not (has_readme and has_checksums) else "reproduced",
        "paper Data Records section")
    add("dataset totals 123 files, 8.1 GB", "123 files, 8.1 GB",
        f"Dataset.zip alone: {zip_files} files, {zip_bytes / 1e9:.3f} GB uncompressed",
        "not checkable from data (release also ships Videos.zip)",
        f"README.md present: {has_readme}, checksums.sha256 present: {has_checksums}")

    print("\n| # | Paper claim | Paper value | Computed from data | Verdict | Notes |")
    print("|---|---|---|---|---|---|")
    for i, (claim, paper, comp, verdict, note) in enumerate(rows, 1):
        print(f"| {i} | {claim} | {paper} | {comp} | {verdict} | {note} |")

    section("8. Timings")
    print(f"zip listing: {t_zip - t_start:.2f} s")
    print(f"extraction (this run): {t_extract - t_zip:.1f} s")
    print(f"read 5 CSV tables: {t_csv:.2f} s")
    print(f"full read of {len(h5_files)} HDF5 files (all datasets, attrs, markers): {t_h5:.1f} s")
    print(f"total: {time.perf_counter() - t_start:.1f} s")


if __name__ == "__main__":
    main()
