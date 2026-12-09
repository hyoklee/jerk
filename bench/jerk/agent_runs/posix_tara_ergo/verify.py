#!/usr/bin/env python3
"""Verify the quantitative claims of MM-CleanJerk against Dataset.zip.

Reads the five summary CSVs, the code/ files and all 54 per-set HDF5 files
from Dataset.zip (no videos, no network).  Prints a JSON report and writes
verification_results.json next to this script.

Usage: /lus/flare/projects/IOWarp/hyoklee/jerk/venv/bin/python verify.py
"""
from __future__ import annotations

import json
import tempfile
import time
import zipfile
from collections import Counter
from pathlib import Path

import h5py
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent
ZIP_PATH = ROOT / "Dataset.zip"
OUT_PATH = ROOT / "verification_results.json"

MARKERS = [
    "start", "setup", "first_pull", "second_pull", "clean",
    "intermediate_rest", "jerk_split", "jerk_recovery",
    "overhead_hold", "descend", "post_rest", "end",
]
PAPER_TABLE6 = {
    "start": (69.4, 216.2, 250.2),
    "setup": (83.9, 194.6, 240.4),
    "first_pull": (50.9, 170.2, 250.2),
    "second_pull": (50.9, 101.4, 183.6),
    "clean": (69.4, 153.7, 189.5),
    "intermediate_rest": (98.1, 214.3, 251.7),
    "jerk_split": (66.7, 192.4, 236.5),
    "jerk_recovery": (83.9, 207.0, 250.2),
    "overhead_hold": (107.2, 232.3, 266.7),
    "descend": (69.4, 183.6, 214.3),
    "post_rest": (117.1, 216.9, 250.2),
    "end": (66.7, 171.1, 234.1),
}
PAPER_OVERALL = (69.4, 200.9, 266.7)


def decode(a):
    return [x.decode("utf-8") if isinstance(x, (bytes, np.bytes_)) else str(x) for x in a]


def attrs_dict(attrs):
    out = {}
    for k, v in attrs.items():
        if isinstance(v, (bytes, np.bytes_)):
            out[k] = v.decode("utf-8")
        elif isinstance(v, np.generic):
            out[k] = v.item()
        else:
            out[k] = v
    return out


def norm_missing(v):
    if v is None:
        return None
    if isinstance(v, float) and np.isnan(v):
        return None
    if isinstance(v, str) and v.strip() in {"", "NA", "None"}:
        return None
    return v


def r1(x):
    return round(float(x), 1)


def main():
    t_start = time.perf_counter()

    # ---------------------------------------------------------------- zip
    with zipfile.ZipFile(ZIP_PATH) as z:
        infos = z.infolist()
        files = [i for i in infos if not i.is_dir()]
        zip_info = {
            "archive_bytes": ZIP_PATH.stat().st_size,
            "entries": len(infos),
            "files": len(files),
            "directories": len(infos) - len(files),
            "uncompressed_bytes": int(sum(i.file_size for i in infos)),
            "root_entries": sorted({i.filename.split("/")[0] for i in infos}),
            "has_readme": any("readme" in i.filename.lower() for i in infos),
            "has_checksums": any("checksum" in i.filename.lower() for i in infos),
            "has_videos_dir": any(i.filename.startswith("videos/") for i in infos),
            "code_files": sorted(
                i.filename for i in infos
                if i.filename.startswith("code/") and not i.is_dir()
            ),
            "n_set_h5_in_zip": sum(
                1 for i in files
                if i.filename.startswith("sets/") and i.filename.endswith(".h5")
            ),
        }
        tmp = tempfile.TemporaryDirectory(prefix="mmcj_verify_")
        t0 = time.perf_counter()
        z.extractall(tmp.name)
        extract_s = time.perf_counter() - t0
    root = Path(tmp.name)

    # ---------------------------------------------------------- CSV tables
    t0 = time.perf_counter()
    sets = pd.read_csv(root / "sets_summary.csv", encoding="utf-8-sig")
    participants = pd.read_csv(
        root / "participant_summary.csv", encoding="utf-8-sig", keep_default_na=False
    )
    devices = pd.read_csv(root / "device_summary.csv", encoding="utf-8-sig")
    phase = pd.read_csv(root / "phase_markers_summary.csv", encoding="utf-8-sig")
    data_dictionary = pd.read_csv(root / "data_dictionary.csv", encoding="utf-8-sig")

    # ------------------------------------------------------- read all HDF5
    h5 = {}
    for sid in sorted(sets.set_id):
        with h5py.File(root / "sets" / f"{sid}.h5", "r") as f:
            h5[sid] = {
                "metadata": attrs_dict(f["metadata"].attrs),
                "participant_metadata": attrs_dict(f["participant_metadata"].attrs),
                "accel": f["imu_data/accel"][:],
                "gyro": f["imu_data/gyro"][:],
                "time_s": f["imu_data/time_s"][:],
                "sample_idx": f["imu_data/sample_idx"][:],
                "sensor_names": decode(f["imu_data/sensor_names"][:]),
                "axis_names": decode(f["imu_data/axis_names"][:]),
                "accel_dtype": str(f["imu_data/accel"].dtype),
                "gyro_dtype": str(f["imu_data/gyro"].dtype),
                "time_dtype": str(f["imu_data/time_s"].dtype),
                "sample_idx_dtype": str(f["imu_data/sample_idx"].dtype),
                "sensor_names_dtype": str(f["imu_data/sensor_names"].dtype),
                "axis_names_dtype": str(f["imu_data/axis_names"].dtype),
                "consensus": pd.DataFrame(
                    {k: f["phase_markers/consensus"][k][:]
                     for k in f["phase_markers/consensus"].keys()}
                ),
                "annotators": pd.DataFrame(
                    {k: f["phase_markers/annotators"][k][:]
                     for k in f["phase_markers/annotators"].keys()}
                ),
            }
    read_s = time.perf_counter() - t0

    # ------------------------------------------------------------ analysis
    t0 = time.perf_counter()
    cons_list, ann_list = [], []
    for sid, d in h5.items():
        for key, dest in (("consensus", cons_list), ("annotators", ann_list)):
            df = d[key]
            df["marker_name"] = df["marker_name"].map(
                lambda x: x.decode() if isinstance(x, bytes) else str(x)
            )
            if key == "annotators":
                df["annotator_id"] = df["annotator_id"].map(
                    lambda x: x.decode() if isinstance(x, bytes) else str(x)
                )
            df["set_id"] = sid
            dest.append(df)
    cons = pd.concat(cons_list, ignore_index=True)
    ann = pd.concat(ann_list, ignore_index=True)

    # ---- basic counts / linkage
    set_ids = sorted(sets.set_id)
    n_sets = len(set_ids)
    n_participants = int(participants.participant_id.nunique())
    participants_in_sets = int(sets.participant_id.nunique())
    missing_participant_links = sorted(set(sets.participant_id) - set(participants.participant_id))
    missing_set_links = sorted(set(phase.set_id) - set(sets.set_id))
    h5_ids = sorted(h5)
    lifts_summary_total = int(sets.lifts_total.sum())
    lifts_phase_total = int(phase.groupby(["set_id", "lift_id"]).ngroups)
    lifts_cons_total = int(cons.groupby(["set_id", "lift_id"]).ngroups)
    lifts_ann_total = int(ann.groupby(["set_id", "lift_id"]).ngroups)

    # ---- per-set metadata / time base / schema
    per_set_rows = []
    metadata_mismatches = []
    participant_mismatches = []
    schema_variants = Counter()
    sensor_orders = {}
    time_axis_ok = True
    all_sensors = set()
    for sid in set_ids:
        d = h5[sid]
        row = sets.loc[sets.set_id == sid].iloc[0]
        md, pm = d["metadata"], d["participant_metadata"]
        n = int(d["accel"].shape[0])
        per_set_rows.append({
            "set_id": sid,
            "participant_id": row.participant_id,
            "load_kg": float(row.load_kg),
            "lifts_total_csv": int(row.lifts_total),
            "lifts_total_h5_metadata": int(md["lifts_total"]),
            "lifts_in_consensus": int(d["consensus"].lift_id.nunique()),
            "lifts_in_annotators": int(d["annotators"].lift_id.nunique()),
            "imu_samples_csv": int(row.imu_samples),
            "imu_samples_h5_metadata": int(md["imu_samples"]),
            "accel_shape": list(d["accel"].shape),
            "reference_video_available": bool(row.reference_video_available),
        })
        for k in ["set_id", "participant_id", "load_kg", "lifts_total",
                  "imu_samples", "duration_s", "reference_video_available"]:
            a, b = md[k], row[k]
            if isinstance(b, (bool, np.bool_)):
                ok = bool(a) == bool(b)
            elif isinstance(b, (int, float, np.integer, np.floating)):
                ok = abs(float(a) - float(b)) < 1e-9
            else:
                ok = str(a) == str(b)
            if not ok:
                metadata_mismatches.append([sid, k, a, b])
        prow = participants.loc[participants.participant_id == row.participant_id].iloc[0]
        for k in ["age_years", "sex", "height_m", "body_mass_kg", "bmi_kg_m2",
                  "experience_years", "achievement", "best_weight_kg", "other_sports"]:
            a, b = norm_missing(pm.get(k)), norm_missing(prow[k])
            if a is None and b is None:
                continue
            if isinstance(b, str):
                ok = str(a) == b
            else:
                try:
                    ok = abs(float(a) - float(b)) < 1e-9
                except (TypeError, ValueError):
                    ok = False
            if not ok:
                participant_mismatches.append([sid, k, a, b])
        schema_variants[(d["accel_dtype"], d["gyro_dtype"], d["time_dtype"],
                         d["sample_idx_dtype"], d["sensor_names_dtype"],
                         d["axis_names_dtype"], d["accel"].shape[1:],
                         d["gyro"].shape[1:])] += 1
        sensor_orders.setdefault(tuple(d["sensor_names"]), []).append(sid)
        all_sensors.update(d["sensor_names"])
        t, si = d["time_s"], d["sample_idx"]
        ok = (
            len(t) == n and len(si) == n and t[0] == 0.0 and si[0] == 0
            and si[-1] == n - 1 and len(np.unique(si)) == n
            and np.allclose(np.diff(t), 0.01, rtol=0, atol=1e-12)
            and abs(float(row.duration_s) - n / 100.0) < 1e-9
            and int(row.imu_samples) == n
        )
        time_axis_ok = time_axis_ok and bool(ok)
    per_set = pd.DataFrame(per_set_rows)
    lift_mismatch = per_set[
        (per_set.lifts_total_csv != per_set.lifts_in_consensus)
        | (per_set.lifts_total_csv != per_set.lifts_in_annotators)
        | (per_set.lifts_total_csv != per_set.lifts_total_h5_metadata)
    ]
    lift_count_dist_summary = {int(k): int(v) for k, v in sets.lifts_total.value_counts().sort_index().items()}
    lift_count_dist_actual = {
        int(k): int(v) for k, v in per_set.lifts_in_consensus.value_counts().sort_index().items()
    }

    # ---- channel completeness (paper's NaN rule)
    complete = partial = missing = 0
    constant_complete = zero_constant = nonzero_constant = 0
    constant_sensors = []
    whole_constant_sensors = []
    sensors_any_nan = sensors_all_nan = sensors_partial_nan = 0
    completeness_per_set = []
    for sid in set_ids:
        d = h5[sid]
        a, g = d["accel"], d["gyro"]
        n = a.shape[0]
        c = pt = mi = 0
        for si, s in enumerate(d["sensor_names"]):
            both = np.concatenate([a[:, si, :], g[:, si, :]], axis=1)
            nan = np.isnan(both)
            n_nan_axis = nan.sum(axis=0)
            if nan.any():
                sensors_any_nan += 1
            if nan.all():
                sensors_all_nan += 1
            elif nan.any():
                sensors_partial_nan += 1
            const_axes = []
            for ax in range(6):
                x = both[:, ax]
                if n_nan_axis[ax] == n:
                    mi += 1
                elif n_nan_axis[ax] > 0:
                    pt += 1
                else:
                    c += 1
                    if np.min(x) == np.max(x):
                        const_axes.append(ax)
                        constant_complete += 1
                        if np.max(x) == 0:
                            zero_constant += 1
                        else:
                            nonzero_constant += 1
            if const_axes:
                constant_sensors.append({
                    "set_id": sid, "sensor": s, "axes": const_axes,
                    "values": [float(both[0, ax]) for ax in const_axes],
                })
                if len(const_axes) == 6:
                    whole_constant_sensors.append([sid, s])
        complete += c
        partial += pt
        missing += mi
        completeness_per_set.append({
            "set_id": sid, "complete": c, "partial": pt, "missing": mi,
        })
    n_channels = n_sets * 26 * 6
    completeness = {
        "n_channels": n_channels,
        "complete": complete,
        "partial_gaps": partial,
        "completely_missing": missing,
        "complete_pct": 100 * complete / n_channels,
        "partial_pct": 100 * partial / n_channels,
        "missing_pct": 100 * missing / n_channels,
        "sensors_with_any_nan": sensors_any_nan,
        "sensors_entirely_missing": sensors_all_nan,
        "sensors_with_partial_gaps": sensors_partial_nan,
        "noncomplete_sets": [r for r in completeness_per_set if r["partial"] or r["missing"]],
        "constant_but_counted_complete_channels": constant_complete,
        "all_zero_channels": zero_constant,
        "constant_nonzero_channels": nonzero_constant,
        "sensors_with_constant_channels": constant_sensors,
        "entire_six_axis_sensors_constant": whole_constant_sensors,
    }

    # ---- sensor configuration and observed ranges
    max_acc = 0.0
    max_acc_where = None
    max_gyro = 0.0
    accel_channels_over_4g = 0
    sets_over_4g = set()
    samples_at_or_above_78_45 = 0
    finite_accel_values = 0
    gravity_medians = []
    for sid in set_ids:
        d = h5[sid]
        a, g = d["accel"], d["gyro"]
        norms = np.linalg.norm(a, axis=2)
        for si, s in enumerate(d["sensor_names"]):
            med = np.nanmedian(norms[:, si])
            if np.isfinite(med):
                gravity_medians.append(float(med))
            for ax in range(3):
                x = a[:, si, ax]
                if np.isfinite(x).any():
                    m = float(np.nanmax(np.abs(x)))
                    finite_accel_values += int(np.isfinite(x).sum())
                    if m > 4 * 9.81:
                        accel_channels_over_4g += 1
                        sets_over_4g.add(sid)
                    if m > max_acc:
                        max_acc, max_acc_where = m, [sid, s, ax]
                    samples_at_or_above_78_45 += int(np.nansum(np.abs(x) >= 78.45))
                y = g[:, si, ax]
                if np.isfinite(y).any():
                    max_gyro = max(max_gyro, float(np.nanmax(np.abs(y))))
    sensor_config = {
        "device_summary_rows": int(len(devices)),
        "device_summary_unique_short_codes": int(devices.short_code.nunique()),
        "h5_sensor_count": len(all_sensors),
        "h5_sensor_set_matches_device_summary": set(devices.short_code) == all_sensors,
        "all_sets_same_sensor_order": len(sensor_orders) == 1,
        "side_counts": {str(k): int(v) for k, v in devices.side.value_counts().items()},
        "joint_counts": {str(k): int(v) for k, v in devices.joint.value_counts().items()},
        "position_counts": {str(k): int(v) for k, v in devices.position.value_counts().items()},
        "sample_rates_hz": sorted(float(x) for x in devices.sample_rate_hz.unique()),
        "accel_units": sorted(devices.accel_unit.unique().tolist()),
        "gyro_units": sorted(devices.gyro_unit.unique().tolist()),
        "schema_variants": [
            {"dtypes_and_shapes": list(map(str, k[:6])) + [list(k[6]), list(k[7])],
             "n_sets": v}
            for k, v in schema_variants.items()
        ],
        "time_axis_all_100hz_and_duration_consistent": bool(time_axis_ok),
        "max_abs_accel_m_s2": max_acc,
        "max_abs_accel_where": max_acc_where,
        "nominal_4g_m_s2": 4 * 9.81,
        "accel_channels_exceeding_4g": accel_channels_over_4g,
        "accel_channels_total": n_sets * 26 * 3,
        "sets_with_accel_above_4g": len(sets_over_4g),
        "sets_with_accel_above_4g_ids": sorted(sets_over_4g),
        "accel_samples_at_or_above_78_45": samples_at_or_above_78_45,
        "finite_accel_values": finite_accel_values,
        "max_abs_gyro_deg_s": max_gyro,
        "median_of_per_sensor_median_accel_norm": float(np.median(gravity_medians)),
        "min_of_per_sensor_median_accel_norm": float(np.min(gravity_medians)),
        "max_of_per_sensor_median_accel_norm": float(np.max(gravity_medians)),
    }

    # ---- phase-marker integrity and agreement
    csv_merge = phase.merge(
        cons, on=["set_id", "lift_id", "marker_name"],
        how="outer", suffixes=("_csv", "_h5"), indicator=True,
    )
    csv_vs_h5 = {"rows": int(len(csv_merge)),
                 "both": int((csv_merge._merge == "both").sum())}
    for col in ["n_annotators", "frame", "imu_idx"]:
        diff = (csv_merge[f"{col}_csv"] - csv_merge[f"{col}_h5"]).abs()
        csv_vs_h5[f"{col}_max_abs_diff"] = float(diff.max())
    for col in ["mean_frame", "sd_frames", "sd_ms", "time_s"]:
        diff = (csv_merge[f"{col}_csv"] - csv_merge[f"{col}_h5"]).abs()
        csv_vs_h5[f"{col}_max_abs_diff"] = float(diff.max())

    g = ann.groupby(["set_id", "lift_id", "marker_name"], sort=False)
    stats = g.agg(
        n_calc=("time_s", "size"),
        mean_frame_calc=("frame", "mean"),
        sd_frames_calc=("frame", lambda x: np.std(x, ddof=1)),
        sd_ms_calc=("time_s", lambda x: np.std(x, ddof=1) * 1000),
    ).reset_index()
    chk = cons.merge(stats, on=["set_id", "lift_id", "marker_name"], how="left")
    sd_ms = chk.sd_ms_calc.to_numpy()
    overall = {
        "n_marker_instances": int(len(chk)),
        "n_annotator_rows": int(len(ann)),
        "n_annotators_per_marker_values": sorted(
            int(x) for x in phase.n_annotators.unique()
        ),
        "unique_annotator_ids": int(ann.annotator_id.nunique()),
        "annotator_ids": sorted(ann.annotator_id.unique().tolist()),
        "annotator_ids_per_set_distribution": {
            int(k): int(v) for k, v in ann.groupby("set_id").annotator_id.nunique()
            .value_counts().sort_index().items()
        },
        "median_sd_ms_recomputed": float(np.median(sd_ms)),
        "p95_sd_ms_recomputed": float(np.percentile(sd_ms, 95)),
        "max_sd_ms_recomputed": float(np.max(sd_ms)),
        "mean_sd_ms_recomputed": float(np.mean(sd_ms)),
        "median_sd_ms_csv": float(phase.sd_ms.median()),
        "p95_sd_ms_csv": float(np.percentile(phase.sd_ms, 95)),
        "max_sd_ms_csv": float(phase.sd_ms.max()),
        "pct_markers_sd_le_200_9ms": float(100 * np.mean(sd_ms <= 200.9)),
        "pct_markers_sd_le_266_7ms": float(100 * np.mean(sd_ms <= 266.7)),
        "max_abs_diff_mean_frame_vs_annotator_mean": float(
            (chk.mean_frame - chk.mean_frame_calc).abs().max()
        ),
        "max_abs_diff_sd_frames_vs_annotator_sample_sd": float(
            (chk.sd_frames - chk.sd_frames_calc).abs().max()
        ),
        "max_abs_diff_sd_ms_vs_annotator_sample_sd": float(
            (chk.sd_ms - chk.sd_ms_calc).abs().max()
        ),
        "consensus_frame_equals_rounded_annotator_mean_all": bool(
            np.all(chk.frame.to_numpy() == np.round(chk.mean_frame_calc.to_numpy()))
        ),
    }
    per_marker = {}
    all_table6_match = True
    for marker in MARKERS:
        x = chk.loc[chk.marker_name == marker, "sd_ms_calc"].to_numpy()
        vals = (float(np.median(x)), float(np.percentile(x, 95)), float(np.max(x)))
        rounded = tuple(r1(v) for v in vals)
        match = rounded == PAPER_TABLE6[marker]
        all_table6_match &= match
        per_marker[marker] = {
            "n": int(len(x)),
            "median_sd_ms": vals[0], "p95_sd_ms": vals[1], "max_sd_ms": vals[2],
            "median_frames": vals[0] * 30 / 1000,
            "p95_frames": vals[1] * 30 / 1000,
            "max_frames": vals[2] * 30 / 1000,
            "paper_median_p95_max_ms": PAPER_TABLE6[marker],
            "matches_paper_at_0_1ms": bool(match),
        }
    overall["matches_paper_overall_at_0_1ms"] = bool(
        (r1(overall["median_sd_ms_recomputed"]),
         r1(overall["p95_sd_ms_recomputed"]),
         r1(overall["max_sd_ms_recomputed"])) == PAPER_OVERALL
    )

    # Marker formula and ordering checks
    formula_imu_mismatch = int((ann.imu_idx != np.round(ann.frame * 100 / 30)).sum())
    formula_time_max_ms = float((ann.time_s - ann.frame / 30).abs().max() * 1000)
    order_violations = []
    zero_length = []
    out_of_bounds = []
    for (sid, lid), d in phase.groupby(["set_id", "lift_id"]):
        d = d.set_index("marker_name").reindex(MARKERS)
        fr = d.frame.to_numpy()
        im = d.imu_idx.to_numpy()
        if not np.all(np.diff(fr) >= 0):
            order_violations.append([sid, int(lid)])
        n = int(sets.loc[sets.set_id == sid, "imu_samples"].iloc[0])
        if im.min() < 0 or im.max() >= n:
            out_of_bounds.append([sid, int(lid), int(im.min()), int(im.max()), n])
        for i in np.where(np.diff(fr) == 0)[0]:
            zero_length.append([sid, int(lid), MARKERS[i], MARKERS[i + 1], int(fr[i])])
    annotator_order_violations = 0
    for _, d in ann.groupby(["set_id", "lift_id", "annotator_id"]):
        d = d.set_index("marker_name").reindex(MARKERS)
        annotator_order_violations += int((np.diff(d.frame.to_numpy()) < 0).sum())

    adj = []
    for sid, d in phase.groupby("set_id"):
        lifts = sorted(d.lift_id.unique())
        for a, b in zip(lifts[:-1], lifts[1:]):
            da = d[d.lift_id == a].set_index("marker_name")
            db = d[d.lift_id == b].set_index("marker_name")
            adj.append({
                "start_minus_prev_post_rest": int(db.loc["start", "frame"] - da.loc["post_rest", "frame"]),
                "setup_minus_prev_end": int(db.loc["setup", "frame"] - da.loc["end", "frame"]),
                "start_minus_prev_end": int(db.loc["start", "frame"] - da.loc["end", "frame"]),
            })
    adj_df = pd.DataFrame(adj)
    adjacency = {
        "n_adjacent_lift_pairs": int(len(adj_df)),
        "next_start_equals_prev_post_rest": int((adj_df.start_minus_prev_post_rest == 0).sum()),
        "next_setup_equals_prev_end": int((adj_df.setup_minus_prev_end == 0).sum()),
        "next_start_before_prev_end_overlap": int((adj_df.start_minus_prev_end < 0).sum()),
        "next_start_after_prev_end_gap": int((adj_df.start_minus_prev_end > 0).sum()),
    }
    marker_integrity = {
        "n_marker_names": int(phase.marker_name.nunique()),
        "marker_names": MARKERS,
        "n_phases_per_lift": len(MARKERS) - 1,
        "marker_rows": int(len(phase)),
        "expected_marker_rows_246x12": lifts_phase_total * 12,
        "consensus_vs_csv": csv_vs_h5,
        "annotator_imu_idx_formula_mismatches": formula_imu_mismatch,
        "annotator_time_formula_max_abs_diff_ms": formula_time_max_ms,
        "consensus_order_violations": order_violations,
        "annotator_order_negative_steps": annotator_order_violations,
        "out_of_bounds_lifts": out_of_bounds,
        "zero_length_consensus_intervals": zero_length,
        "n_zero_length_consensus_intervals": len(zero_length),
        "n_lifts_with_zero_length_consensus_interval": len({(x[0], x[1]) for x in zero_length}),
        "adjacency": adjacency,
        "first_lift_start_nonzero_sets": {
            str(k): int(v) for k, v in phase[phase.lift_id == 1].groupby("set_id").frame.min()
            .loc[lambda x: x != 0].items()
        },
    }

    # ---- loads, participants, video flags
    loads = {
        "unique_loads_kg": sorted(float(x) for x in sets.load_kg.unique()),
        "sets_by_load": {str(k): int(v) for k, v in sets.load_kg.value_counts().sort_index().items()},
        "lifts_by_load_from_sets_summary": {
            str(k): int(v) for k, v in sets.groupby("load_kg").lifts_total.sum().items()
        },
        "has_15kg_set": bool((sets.load_kg == 15).any()),
        "all_3lift_sets_are_30_or_40kg": bool(
            set(sets.loc[sets.lifts_total == 3, "load_kg"].unique()) <= {30.0, 40.0}
        ),
    }
    age = pd.to_numeric(participants.age_years)
    exp = pd.to_numeric(participants.experience_years)
    participant_stats = {
        "n": n_participants,
        "sex_counts": {str(k): int(v) for k, v in participants.sex.value_counts().items()},
        "age_min": int(age.min()), "age_max": int(age.max()),
        "experience_years_min": float(exp.min()),
        "experience_years_max": float(exp.max()),
        "experience_zero_count": int((exp == 0).sum()),
        "achievement_counts": {
            str(k): int(v) for k, v in participants.achievement.value_counts().items()
        },
        "best_weight_NA_count": int((participants.best_weight_kg == "NA").sum()),
        "other_sports_None_count": int((participants.other_sports == "None").sum()),
        "bmi_max_abs_diff_from_mass_height": float(
            (pd.to_numeric(participants.body_mass_kg)
             / pd.to_numeric(participants.height_m) ** 2
             - pd.to_numeric(participants.bmi_kg_m2)).abs().max()
        ),
    }
    video = {
        "sets_flagged_reference_video_available": int(sets.reference_video_available.sum()),
        "h5_metadata_matches_csv_all": not any(
            m[1] == "reference_video_available" for m in metadata_mismatches
        ),
        "video_files_present_in_dataset_zip": zip_info["has_videos_dir"],
    }

    # The paper's own component list implies this many files if there are
    # 2 videos for each of 28 sets (7 root + 3 code + 54 HDF5 + 56 videos).
    implied_full_files = 5 + 2 + len(zip_info["code_files"]) + n_sets + 2 * video[
        "sets_flagged_reference_video_available"
    ]

    analysis_s = time.perf_counter() - t0
    results = {
        "dataset_zip": zip_info,
        "paper_component_file_count_implied_by_text": implied_full_files,
        "counts": {
            "sets": n_sets,
            "set_ids_contiguous_0001_0054": set_ids == [f"set_{i:04d}" for i in range(1, 55)],
            "participants": n_participants,
            "participants_in_sets": participants_in_sets,
            "missing_participant_links": missing_participant_links,
            "missing_set_links_in_phase_markers": missing_set_links,
            "lifts_total_sum_sets_summary": lifts_summary_total,
            "lifts_distinct_in_phase_markers_csv": lifts_phase_total,
            "lifts_distinct_in_h5_consensus": lifts_cons_total,
            "lifts_distinct_in_h5_annotators": lifts_ann_total,
            "lift_count_distribution_sets_summary": lift_count_dist_summary,
            "lift_count_distribution_actual_annotations": lift_count_dist_actual,
            "per_set_lift_count_mismatches": lift_mismatch.to_dict(orient="records"),
            "total_imu_samples": int(sets.imu_samples.sum()),
            "total_duration_hours": float(sets.duration_s.sum() / 3600),
        },
        "metadata": {
            "set_metadata_mismatches_csv_vs_h5": metadata_mismatches,
            "participant_metadata_mismatches_csv_vs_h5": participant_mismatches,
            "data_dictionary_rows": int(len(data_dictionary)),
            "sets_summary_columns": sets.columns.tolist(),
            "sets_summary_has_timestamp_column": "timestamp" in sets.columns,
            "time_axis_all_100hz_and_duration_consistent": bool(time_axis_ok),
        },
        "completeness": completeness,
        "sensor_config": sensor_config,
        "agreement_overall": overall,
        "agreement_per_marker": per_marker,
        "all_table6_rows_match_paper_rounding": bool(all_table6_match),
        "marker_integrity": marker_integrity,
        "loads": loads,
        "participants": participant_stats,
        "video": video,
        "timing_seconds": {
            "zip_extraction": extract_s,
            "csv_and_all_54_h5_read": read_s,
            "analysis": analysis_s,
            "total": time.perf_counter() - t_start,
        },
    }
    with open(OUT_PATH, "w") as f:
        json.dump(results, f, indent=2, default=lambda o: o.item() if isinstance(o, np.generic) else str(o))
    print(json.dumps(results, indent=2, default=lambda o: o.item() if isinstance(o, np.generic) else str(o)))
    print(f"\nWrote {OUT_PATH}")
    tmp.cleanup()


if __name__ == "__main__":
    main()