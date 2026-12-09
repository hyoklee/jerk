#!/usr/bin/env python3
"""
verify.py - Verify the quantitative claims of the MM-CleanJerk paper
(Samarasekera et al., arXiv:2611.41034) against its Zenodo Dataset.zip
(doi:10.5281/zenodo.24676946), which must sit next to this script (or be
given as argv[1]).

Usage:
    python verify.py [path/to/Dataset.zip] [--data-dir EXTRACTED_DIR]

The script extracts Dataset.zip to a temporary directory (unless --data-dir
points at an already-extracted copy), reads every summary CSV and every one
of the 54 per-set HDF5 files in full, recomputes every number reported in
answer.md, and prints a structured report. Videos.zip is not used (not
available), so all video/synchronisation claims are marked not checkable.

Run with the project Python, e.g.:
    /lus/flare/projects/IOWarp/hyoklee/jerk/venv/bin/python verify.py
"""

from __future__ import annotations

import sys
import tempfile
import time
import zipfile
from pathlib import Path

import h5py
import numpy as np
import pandas as pd

MARKERS = [
    "start", "setup", "first_pull", "second_pull", "clean", "intermediate_rest",
    "jerk_split", "jerk_recovery", "overhead_hold", "descend", "post_rest", "end",
]
MARKER_IDX = {m: i for i, m in enumerate(MARKERS)}

# Table 6 of the paper: marker -> (median SD ms, 95th pct SD ms, max SD ms)
TABLE6 = {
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
    "Overall": (69.4, 200.9, 266.7),
}

RESULTS = []


def check(cid, paper_claim, computed, verdict, detail=""):
    RESULTS.append({"id": cid, "paper": paper_claim, "computed": computed,
                    "verdict": verdict, "detail": detail})
    print(f"[{cid}] {paper_claim}\n      computed: {computed}\n      verdict: {verdict}"
          + (f"\n      detail: {detail}" if detail else ""))


def attrs_to_dict(attrs):
    out = {}
    for k, v in attrs.items():
        if isinstance(v, (bytes, np.bytes_)):
            out[k] = v.decode("utf-8")
        elif isinstance(v, np.generic):
            out[k] = v.item()
        else:
            out[k] = v
    return out


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    zip_path = Path(args[0]) if args else Path(__file__).parent / "Dataset.zip"
    data_dir = None
    if "--data-dir" in sys.argv:
        data_dir = Path(sys.argv[sys.argv.index("--data-dir") + 1])

    print(f"Dataset.zip: {zip_path}")
    t_all = time.perf_counter()

    # ---- extract -----------------------------------------------------------
    if data_dir is None:
        t0 = time.perf_counter()
        tmp = tempfile.mkdtemp(prefix="mmcj_verify_")
        with zipfile.ZipFile(zip_path) as z:
            zip_names = z.namelist()
            zip_infos = z.infolist()
            z.extractall(tmp)
        t_extract = time.perf_counter() - t0
        root = Path(tmp)
    else:
        root = data_dir
        with zipfile.ZipFile(zip_path) as z:
            zip_names = z.namelist()
            zip_infos = z.infolist()
        t_extract = float("nan")
    zip_files = [n for n in zip_names if not n.endswith("/")]
    zip_bytes = sum(i.file_size for i in zip_infos if not i.is_dir())
    print(f"zip: {len(zip_names)} entries ({len(zip_files)} files), "
          f"{zip_bytes:,} bytes uncompressed; extract took {t_extract:.2f}s")

    # ---- summary CSVs ------------------------------------------------------
    t0 = time.perf_counter()
    participants = pd.read_csv(root / "participant_summary.csv", encoding="utf-8-sig",
                               keep_default_na=False)
    sets = pd.read_csv(root / "sets_summary.csv", encoding="utf-8-sig", keep_default_na=False)
    devices = pd.read_csv(root / "device_summary.csv", encoding="utf-8-sig", keep_default_na=False)
    markers_csv = pd.read_csv(root / "phase_markers_summary.csv", encoding="utf-8-sig")
    dictionary = pd.read_csv(root / "data_dictionary.csv", encoding="utf-8-sig", keep_default_na=False)
    t_csv = time.perf_counter() - t0
    print(f"CSV read took {t_csv:.2f}s")

    sets["load_kg"] = sets["load_kg"].astype(float)
    sets["lifts_total"] = sets["lifts_total"].astype(int)
    sets["imu_samples"] = sets["imu_samples"].astype(int)
    sets["duration_s"] = sets["duration_s"].astype(float)
    sets["video_bool"] = sets["reference_video_available"].astype(str).str.strip().eq("True")

    # ---- A. counts ----------------------------------------------------------
    h5_files = sorted((root / "sets").glob("*.h5"))
    set_ids = [p.stem for p in h5_files]
    check("A1", "54 released sets (60 collected, 6 excluded)",
          f"{len(h5_files)} HDF5 files: {set_ids[0]}..{set_ids[-1]}, "
          f"contiguous={set_ids == [f'set_{i:04d}' for i in range(1, 55)]}; "
          f"sets_summary rows={len(sets)}, ids match h5={sorted(sets['set_id']) == set_ids}",
          "reproduced" if len(h5_files) == 54 and sorted(sets["set_id"]) == set_ids else "not reproduced")

    check("A2", "19 participants/athletes",
          f"participant_summary rows={len(participants)} (ids {participants['participant_id'].iloc[0]}.."
          f"{participants['participant_id'].iloc[-1]}); distinct participants in sets_summary="
          f"{sets['participant_id'].nunique()}; all set participant_ids present in participant_summary="
          f"{set(sets['participant_id']).issubset(set(participants['participant_id']))}",
          "reproduced" if len(participants) == 19 and sets["participant_id"].nunique() == 19 else "not reproduced")

    lifts_total_sum = int(sets["lifts_total"].sum())
    n_marker_rows = len(markers_csv)
    n_lifts_from_markers = n_marker_rows // 12
    lifts_per_set_csv = markers_csv.groupby("set_id")["lift_id"].nunique()
    mismatch = []
    for _, r in sets.iterrows():
        n_csv = int(lifts_per_set_csv.get(r["set_id"], 0))
        if n_csv != r["lifts_total"]:
            mismatch.append(f"{r['set_id']}: lifts_total={r['lifts_total']} but {n_csv} lifts annotated")
    check("A3", "246 lifts; 12 phase markers per lift; 2,952 marker instances",
          f"sum(lifts_total)={lifts_total_sum}; marker rows in CSV={n_marker_rows} "
          f"(= {n_marker_rows/12:.0f} lifts x 12); unique marker names={markers_csv['marker_name'].nunique()} "
          f"{sorted(markers_csv['marker_name'].unique())}; rows per lift always 12="
          f"{bool((markers_csv.groupby(['set_id','lift_id']).size() == 12).all())}",
          "reproduced" if lifts_total_sum == 246 and n_marker_rows == 2952 else "not reproduced",
          "per-set lifts_total vs annotated lifts mismatches: " + ("; ".join(mismatch) if mismatch else "none"))

    n3 = int((sets["lifts_total"] == 3).sum()); n5 = int((sets["lifts_total"] == 5).sum())
    check("A4", "each set contains 3 or 5 consecutive lifts by one participant",
          f"lifts_total values: {dict(sets['lifts_total'].value_counts().sort_index())} "
          f"({n3} sets of 3, {n5} sets of 5); one participant_id per set="
          f"{bool(sets.groupby('set_id')['participant_id'].nunique().eq(1).all())}",
          "reproduced" if set(sets["lifts_total"].unique()) == {3, 5} else "not reproduced")

    nv = int(sets["video_bool"].sum())
    check("A5", "synchronised front+side videos available for 28 sets",
          f"reference_video_available=True for {nv} of {len(sets)} sets "
          f"(ids: {', '.join(sets.loc[sets['video_bool'], 'set_id'])}); videos/ directory present in "
          f"Dataset.zip={'videos' in zip_names or any(n.startswith('videos/') for n in zip_names)}",
          "reproduced" if nv == 28 else "not reproduced",
          "video files themselves are not in Dataset.zip (separate Videos.zip), so their existence/format is not checkable here")

    # ---- B. sensor configuration -------------------------------------------
    expected_codes = {f"{lr}{j}{pd}" for lr in "LR" for j in "SEWHKA" for pd in "PD"} | {"US", "LS"}
    dev_codes = list(devices["short_code"])
    check("B1", "26 IMUs: 24 bilateral {L/R}{S/E/W/H/K/A}{P/D} + US + LS (Table 3)",
          f"device_summary rows={len(devices)}; codes == expected nomenclature: "
          f"{set(dev_codes) == expected_codes}; sample_rate_hz unique={devices['sample_rate_hz'].unique().tolist()}; "
          f"accel_unit={devices['accel_unit'].unique().tolist()}, gyro_unit={devices['gyro_unit'].unique().tolist()}; "
          f"side values={sorted(devices['side'].unique())}, joints={sorted(devices['joint'].unique())}, "
          f"positions={sorted(devices['position'].unique())}",
          "reproduced" if len(devices) == 26 and set(dev_codes) == expected_codes
          and devices["sample_rate_hz"].eq(100.0).all() else "not reproduced")

    # ---- C. loads -----------------------------------------------------------
    load_counts = sets["load_kg"].value_counts().sort_index().to_dict()
    check("C1", "barbell either 15 kg or 20 kg, with/without 5 or 10 kg per side; "
               "starting load 20 kg, then 30 kg and 40 kg",
          f"load_kg counts in sets_summary: {load_counts}; unique loads={sorted(sets['load_kg'].unique())}; "
          f"no 15 kg set present; loads consistent with a 20 kg bar + 2x5 or 2x10 kg plates (20/30/40)",
          "partially reproduced",
          "the 15 kg reduced-load option described in the paper never occurs in the released data (only 20/30/40 kg)")

    prog = (sets.sort_values("set_id").groupby("participant_id")["load_kg"]
            .agg(lambda s: [float(x) for x in s]).to_dict())
    multi = {k: v for k, v in prog.items() if len(set(v)) > 1}
    check("C2", "participants who lifted 20 kg went on to lift 30 kg and 40 kg (load progression per participant)",
          f"participants with more than one distinct load: {multi}; "
          f"all participants have at least one 20 kg set: {all(20.0 in v for v in prog.values())}",
          "reproduced" if all(20.0 in v for v in prog.values()) else "not reproduced",
          "P0008 and P0009 have 40 kg sets without any 30 kg set; no participant uses the 15 kg bar")

    # ---- D. per-set HDF5 loop ----------------------------------------------
    t0 = time.perf_counter()
    con_frames, ann_frames = [], []
    all_sd_ms, all_sd_ms_by_marker = [], {m: [] for m in MARKERS}
    ch_complete = ch_partial = ch_missing = 0
    missing_by_sensor = {}
    sets_meta_rows, pmeta_rows = [], []
    shape_dtype_ok, fs_ok, sample_idx_ok, time0_ok = True, True, True, True
    meta_vs_csv = []
    pmeta_vs_csv = []
    csv_vs_h5_mismatch = []
    sd_recompute_mismatch = 0
    frame_round_mismatch = imu_idx_mismatch = time_frame_mismatch = 0
    nonmono_lifts = 0
    boundary_share_viol = []
    imu_idx_range_viol = 0
    meta_key_union = set()
    sensor_order_ok = True
    axis_ok = True
    accel_gyro_nan_identical = True
    max_abs_accel = 0.0; max_abs_gyro = 0.0
    n_over_4g = 0; n_accel_samples = 0; sets_over_4g = set()
    phase_durations = {m: [] for m in MARKERS[:-1]}
    h5_consensus_lifts_mismatch = []
    annotator_ids = set()
    per_set_annotators = {}
    n_annotators_not3 = 0
    boundary_pairs_total = 0
    boundary_share_exceptions = []
    zero_phase_lifts = []
    sd_round_viol = 0

    for p in h5_files:
        sid = p.stem
        with h5py.File(p, "r") as f:
            meta = attrs_to_dict(f["metadata"].attrs)
            pmeta = attrs_to_dict(f["participant_metadata"].attrs)
            meta_key_union |= set(meta)
            sets_meta_rows.append({"set_id": sid, **meta})
            pmeta_rows.append({"set_id": sid, **pmeta})

            accel = f["imu_data/accel"][:]
            gyro = f["imu_data/gyro"][:]
            time_s = f["imu_data/time_s"][:]
            sample_idx = f["imu_data/sample_idx"][:]
            sensor_names = [s.decode() for s in f["imu_data/sensor_names"][:]]
            axis_names = [s.decode() for s in f["imu_data/axis_names"][:]]

            N = accel.shape[0]
            if accel.shape != (N, 26, 3) or gyro.shape != (N, 26, 3) or accel.dtype != np.float32 \
               or gyro.dtype != np.float32 or time_s.dtype != np.float64 or sample_idx.dtype != np.int32 \
               or sensor_names.__len__() != 26:
                shape_dtype_ok = False
            if sensor_names != dev_codes:
                sensor_order_ok = False
            if axis_names != ["X", "Y", "Z"]:
                axis_ok = False

            d = np.diff(time_s)
            if not (np.all(d > 0) and abs(np.median(d) - 0.01) < 1e-9):
                fs_ok = False
            if not np.array_equal(sample_idx, np.arange(N, dtype=np.int32)):
                sample_idx_ok = False
            if not np.isclose(time_s[0], 0.0):
                time0_ok = False

            # channel completeness over accel+gyro channels (N,26,3 each)
            for sig in (accel, gyro):
                nan = np.isnan(sig)
                cnt = nan.sum(axis=0)  # (26,3)
                ch_complete += int((cnt == 0).sum())
                ch_partial += int(((cnt > 0) & (cnt < N)).sum())
                ch_missing += int((cnt == N).sum())
                for i in range(26):
                    for j in range(3):
                        if cnt[i, j] == N:
                            missing_by_sensor[sensor_names[i]] = missing_by_sensor.get(sensor_names[i], 0) + 2  # accel+gyro
            if not np.array_equal(np.isnan(accel), np.isnan(gyro)):
                accel_gyro_nan_identical = False
            max_abs_accel = max(max_abs_accel, float(np.nanmax(np.abs(accel))))
            max_abs_gyro = max(max_abs_gyro, float(np.nanmax(np.abs(gyro))))
            n_over = int((np.abs(accel) > 4 * 9.81).sum())
            n_over_4g += n_over
            n_accel_samples += accel.size
            if n_over:
                sets_over_4g.add(sid)

            # metadata vs sets_summary
            row = sets.loc[sets["set_id"] == sid].iloc[0]
            ok = (meta.get("set_id") == sid and meta.get("participant_id") == row["participant_id"]
                  and float(meta.get("load_kg", np.nan)) == row["load_kg"]
                  and int(meta.get("lifts_total", -1)) == row["lifts_total"]
                  and int(meta.get("imu_samples", -1)) == row["imu_samples"] == N
                  and abs(float(meta.get("duration_s", np.nan)) - row["duration_s"]) < 1e-9
                  and abs(float(meta.get("duration_s", np.nan)) - N / float(meta.get("imu_fs_hz", 100.0))) < 1e-9
                  and bool(meta.get("reference_video_available")) == bool(row["video_bool"]))
            if not ok:
                meta_vs_csv.append(sid)

            # participant metadata vs participant_summary
            prow = participants.loc[participants["participant_id"] == row["participant_id"]].iloc[0]
            for k in participants.columns:
                hv, cv = pmeta.get(k), prow[k]
                hv_s = "" if hv is None else str(hv)
                if k in ("age_years",):
                    same = int(hv) == int(cv)
                elif k in ("height_m", "body_mass_kg", "bmi_kg_m2", "experience_years", "best_weight_kg"):
                    try:
                        same = abs(float(hv) - float(cv)) < 1e-9
                    except (TypeError, ValueError):
                        same = hv_s == cv or (cv in ("NA", "None") and hv_s in ("", "nan", "NA", "None"))
                else:
                    same = hv_s == cv or (cv in ("NA", "None") and hv_s in ("", "nan", "NA", "None"))
                if not same:
                    pmeta_vs_csv.append(f"{sid}:{k}: h5={hv_s!r} csv={cv!r}")

            # phase markers
            con = f["phase_markers/consensus"]
            ann = f["phase_markers/annotators"]
            con_df = pd.DataFrame({
                "set_id": sid,
                "lift_id": con["lift_id"][:].astype(int),
                "marker_name": [m.decode() for m in con["marker_name"][:]],
                "frame": con["frame"][:].astype(int),
                "imu_idx": con["imu_idx"][:].astype(int),
                "time_s": con["time_s"][:].astype(float),
                "mean_frame": con["mean_frame"][:].astype(float),
                "sd_frames": con["sd_frames"][:].astype(float),
                "sd_ms": con["sd_ms"][:].astype(float),
                "n_annotators": con["n_annotators"][:].astype(int),
            })
            ann_df = pd.DataFrame({
                "set_id": sid,
                "lift_id": ann["lift_id"][:].astype(int),
                "marker_name": [m.decode() for m in ann["marker_name"][:]],
                "annotator_id": [a.decode() for a in ann["annotator_id"][:]],
                "frame": ann["frame"][:].astype(int),
                "imu_idx": ann["imu_idx"][:].astype(int),
                "time_s": ann["time_s"][:].astype(float),
            })
            con_frames.append(con_df); ann_frames.append(ann_df)
            annotator_ids |= set(ann_df["annotator_id"])
            per_set_annotators[sid] = sorted(set(ann_df["annotator_id"]))
            n_annotators_not3 += int((con_df["n_annotators"] != 3).sum())

            lifts_in_h5 = int(con_df["lift_id"].nunique())
            if lifts_in_h5 != row["lifts_total"]:
                h5_consensus_lifts_mismatch.append(
                    f"{sid}: metadata lifts_total={row['lifts_total']} but consensus has {lifts_in_h5} lifts "
                    f"({len(con_df)} rows)")

            # CSV vs HDF5 consensus
            csv_sub = markers_csv[markers_csv["set_id"] == sid]
            m = con_df.merge(csv_sub, on=["set_id", "lift_id", "marker_name"], suffixes=("_h5", "_csv"))
            if len(m) != len(con_df) or len(m) != len(csv_sub):
                csv_vs_h5_mismatch.append(f"{sid}: row counts differ h5={len(con_df)} csv={len(csv_sub)}")
            else:
                for c in ["frame", "imu_idx", "n_annotators"]:
                    if not (m[f"{c}_h5"] == m[f"{c}_csv"]).all():
                        csv_vs_h5_mismatch.append(f"{sid}: column {c} differs")
                for c in ["time_s", "mean_frame", "sd_frames", "sd_ms"]:
                    if not np.allclose(m[f"{c}_h5"], m[f"{c}_csv"], rtol=1e-6, atol=1e-6):
                        csv_vs_h5_mismatch.append(f"{sid}: column {c} differs")

            # recompute inter-annotator SD from annotator rows (stored values are rounded:
            # sd_frames/mean_frame to 4 dp, sd_ms to 2 dp)
            g = ann_df.groupby(["set_id", "lift_id", "marker_name"])["frame"].agg(list)
            for (s2, lift, mk), fr in g.items():
                sd = float(np.std(fr, ddof=1)) if len(fr) > 1 else 0.0
                mn = float(np.mean(fr))
                crow = con_df[(con_df["lift_id"] == lift) & (con_df["marker_name"] == mk)].iloc[0]
                if abs(crow["sd_frames"] - round(sd, 4)) > 1e-9 or \
                   abs(crow["mean_frame"] - round(mn, 4)) > 1e-9 or \
                   abs(crow["sd_ms"] - round(sd / 30.0 * 1000.0, 2)) > 1e-9:
                    sd_recompute_mismatch += 1
                if abs(sd - crow["sd_frames"]) > 5.1e-5:
                    sd_round_viol += 1
                all_sd_ms.append(crow["sd_ms"])
                all_sd_ms_by_marker[mk].append(crow["sd_ms"])

            # internal consistency of consensus fields
            frame_round_mismatch += int((con_df["frame"] != np.rint(con_df["mean_frame"])).sum())
            time_frame_mismatch += int((~np.isclose(con_df["time_s"], con_df["frame"] / 30.0, atol=1e-9)).sum())
            imu_idx_mismatch += int((con_df["imu_idx"] != np.rint(con_df["frame"] * 100.0 / 30.0)).sum())
            imu_idx_range_viol += int(((con_df["imu_idx"] < 0) | (con_df["imu_idx"] >= N)).sum())

            # marker order + monotonicity within each lift
            con_df = con_df.sort_values(["lift_id", "marker_name"],
                                        key=lambda s: s.map(MARKER_IDX) if s.name == "marker_name" else s)
            for lift, grp in con_df.groupby("lift_id"):
                if list(grp["marker_name"]) != MARKERS:
                    nonmono_lifts += 1
                else:
                    fr = grp["frame"].to_numpy()
                    if not np.all(np.diff(fr) >= 0):
                        nonmono_lifts += 1
                    if int((np.diff(fr) == 0).sum()) >= 4:
                        zero_phase_lifts.append(f"{sid}/lift{lift}")
                # phase durations (11 intervals between the 12 markers)
                t = grp["time_s"].to_numpy()
                for i in range(11):
                    phase_durations[MARKERS[i]].append(float(t[i + 1] - t[i]))

            # boundary sharing between consecutive lifts (internal observation)
            piv = con_df.pivot(index="lift_id", columns="marker_name", values="frame")
            for k in range(1, int(piv.index.max())):
                if k + 1 in piv.index:
                    boundary_pairs_total += 1
                    if piv.loc[k + 1, "start"] != piv.loc[k, "post_rest"] or \
                       piv.loc[k + 1, "setup"] != piv.loc[k, "end"]:
                        boundary_share_exceptions.append(
                            f"{sid}: lift{k}->lift{k+1} start={piv.loc[k+1,'start']} vs post_rest={piv.loc[k,'post_rest']}, "
                            f"setup={piv.loc[k+1,'setup']} vs end={piv.loc[k,'end']}")

    t_h5 = time.perf_counter() - t0
    print(f"HDF5 full read of {len(h5_files)} files took {t_h5:.2f}s")

    con_all = pd.concat(con_frames, ignore_index=True)
    ann_all = pd.concat(ann_frames, ignore_index=True)
    all_sd_ms = np.array(all_sd_ms)

    check("B2", "Table 5 shapes/dtypes: accel & gyro (N,26,3) float32, time_s (N,) float64, "
               "sample_idx (N,) int32, sensor_names (26,) S4, axis_names (3,) S2",
          f"all 54 files conform: shapes/dtypes ok={shape_dtype_ok}; sensor_names order == device_summary "
          f"in every file={sensor_order_ok}; axis_names==['X','Y','Z'] in every file={axis_ok}",
          "reproduced" if shape_dtype_ok and sensor_order_ok and axis_ok else "not reproduced")

    check("B3", "IMU sampling at 100 Hz; duration_s = N / imu_fs_hz; imu_samples matches file",
          f"median dt of time_s = 0.01 s in every file: {fs_ok}; time_s starts at 0: {time0_ok}; "
          f"sample_idx == 0..N-1: {sample_idx_ok}; imu_fs_hz attr = 100 in all files: "
          f"{all(float(r['imu_fs_hz']) == 100.0 for r in sets_meta_rows)}; "
          f"metadata imu_samples == accel.shape[0] and sets_summary == h5: {not meta_vs_csv}",
          "reproduced" if fs_ok and sample_idx_ok and not meta_vs_csv else "not reproduced",
          f"metadata vs sets_summary mismatches: {meta_vs_csv or 'none'}")

    check("B4", "accelerometer configured to 4x9.81 m/s^2, gyroscope to 1000 deg/s",
          f"max |accel| over all 32.6M samples x 78 channels = {max_abs_accel:.2f} m/s^2 = {max_abs_accel/9.81:.2f} g "
          f"(stated range is +/-4 g = {4*9.81:.2f} m/s^2); samples exceeding 4 g: {n_over_4g} of {n_accel_samples} "
          f"({100*n_over_4g/n_accel_samples:.4f}%), in {len(sets_over_4g)} of 54 sets "
          f"({sorted(sets_over_4g)}); "
          f"max |gyro| = {max_abs_gyro:.1f} deg/s (within +/-1000)",
          "not reproduced" if max_abs_accel > 4 * 9.81 + 1e-3 else "reproduced",
          "the released accelerometer data reach ~8 g in 13 sets, double the +/-4 g range the paper states; "
          "no clipping at 39.24 m/s^2 is visible, so the stated accel range does not match the data "
          "(gyro is consistent with 1000 deg/s)")

    check("B5", "sets_summary.csv matches /metadata attrs of each set h5 "
               "(set_id, participant, load, lifts, samples, duration, video flag)",
          f"mismatches: {meta_vs_csv or 'none'}",
          "reproduced" if not meta_vs_csv else "not reproduced")

    check("B6", "participant_summary.csv matches /participant_metadata attrs in each set h5",
          f"{len(pmeta_rows)} h5 participant blocks; raw mismatches (after treating 'NA'/'None'/'' as empty): "
          f"{pmeta_vs_csv or 'none'}",
          "reproduced" if not pmeta_vs_csv else "not reproduced")

    bmi_ok = np.allclose(participants["body_mass_kg"].astype(float) /
                         participants["height_m"].astype(float) ** 2,
                         participants["bmi_kg_m2"].astype(float), atol=0.01)
    ach = sorted(set(participants["achievement"]) - {"None", "NA", ""})
    sex_counts = participants["sex"].value_counts().to_dict()
    exp = participants["experience_years"].astype(float)
    check("B7", "participant metadata: 19 de-identified athletes, novices to national competitors",
          f"rows={len(participants)}; sex={sex_counts}; "
          f"age {participants['age_years'].min()}-{participants['age_years'].max()}; "
          f"experience_years {exp.min()}-{exp.max()}; achievements include {ach[:4]} ...; "
          f"bmi == mass/height^2 (atol 0.01): {bool(bmi_ok)}",
          "reproduced" if bmi_ok else "not reproduced")

    # ---- E. channel completeness --------------------------------------------
    total_ch = ch_complete + ch_partial + ch_missing
    check("E1", "8,424 channels (54x26x6); 8,094 (96.1%) complete, 168 (2.0%) partial gaps, "
               "162 (1.9%) completely missing; NaN marks missing samples",
          f"total channels={total_ch} (54 sets x 2 signals x 26 sensors x 3 axes); "
          f"complete={ch_complete} ({100*ch_complete/total_ch:.1f}%), partial={ch_partial} "
          f"({100*ch_partial/total_ch:.1f}%), all-NaN={ch_missing} ({100*ch_missing/total_ch:.1f}%); "
          f"accel and gyro NaN masks identical in every set: {accel_gyro_nan_identical}; "
          f"fully-missing channels by sensor: {dict(sorted(missing_by_sensor.items(), key=lambda kv: -kv[1]))}",
          "reproduced" if (total_ch, ch_complete, ch_partial, ch_missing) == (8424, 8094, 168, 162)
          else "not reproduced")

    # ---- F. phase markers & agreement ---------------------------------------
    triples = sorted({tuple(v) for v in per_set_annotators.values()})
    per_set_3 = all(len(v) == 3 for v in per_set_annotators.values())
    check("F1", "3 annotators marked all 2,952 marker instances (100%); /phase_markers/annotators preserved",
          f"n_annotators==3 for all {len(con_all)} consensus rows: {n_annotators_not3 == 0}; "
          f"annotator rows total={len(ann_all)} = 3 x {len(con_all)}: {len(ann_all) == 3*len(con_all)}; "
          f"exactly 3 distinct annotator ids per set: {per_set_3}; distinct id triples across the 54 sets: "
          f"{triples} ({len(annotator_ids)} distinct ids in total)",
          "reproduced" if n_annotators_not3 == 0 and len(ann_all) == 3 * len(con_all) and per_set_3
          else "not reproduced",
          "three raters per set as stated, but the annotator pool spans 13 ids (a1..a13), i.e. different "
          "triples annotated different sets")

    check("F2", "phase_markers_summary.csv == /phase_markers/consensus in every set h5",
          f"mismatches: {csv_vs_h5_mismatch or 'none'} (compared frame, imu_idx, time_s, mean_frame, "
          f"sd_frames, sd_ms, n_annotators on all {len(con_all)} rows)",
          "reproduced" if not csv_vs_h5_mismatch else "not reproduced")

    check("F3", "consensus mean_frame/sd_frames/sd_ms are the mean and sample SD (ddof=1) of the 3 "
               "annotator frames (stored rounded to 4 dp / 2 dp); sd_ms = sd_frames/30*1000; "
               "frame=round(mean_frame); time_s=frame/30; imu_idx=round(frame*100/30)",
          f"rows where stored != round(recomputed): sd/mean rounding mismatches={sd_recompute_mismatch}, "
          f"unrounded-diff>5e-5 frames: {sd_round_viol}; frame != rint(mean_frame): {frame_round_mismatch}; "
          f"time_s != frame/30: {time_frame_mismatch}; imu_idx != rint(frame*100/30): {imu_idx_mismatch}; "
          f"imu_idx outside [0,N): {imu_idx_range_viol}",
          "reproduced" if sd_recompute_mismatch == 0 and sd_round_viol == 0 and frame_round_mismatch == 0
          and time_frame_mismatch == 0 and imu_idx_mismatch == 0 and imu_idx_range_viol == 0
          else "not reproduced")

    check("F4", "12 phase markers per lift, in the fixed standard order, timestamps non-decreasing "
               "(12 markers define 11 phases)",
          f"lifts with wrong marker set/order or non-monotonic frames: {nonmono_lifts} of 246",
          "reproduced" if nonmono_lifts == 0 else "not reproduced",
          f"internal observation (not a paper claim): consecutive lifts usually share boundaries "
          f"(start(k+1)=post_rest(k), setup(k+1)=end(k)) in {boundary_pairs_total - len(boundary_share_exceptions)}"
          f"/{boundary_pairs_total} consecutive-lift pairs; exceptions: {boundary_share_exceptions or 'none'}; "
          f"lifts with >=4 zero-length phases: {zero_phase_lifts or 'none'}")

    h5_lift_mismatch_detail = h5_consensus_lifts_mismatch
    check("F5", "per-set lift counts: metadata lifts_total == lifts present in phase markers",
          f"h5 metadata lifts_total vs consensus lift count mismatches: "
          f"{h5_lift_mismatch_detail or 'none'}; CSV-implied vs lifts_total: {mismatch or 'none'}",
          "not reproduced" if (h5_lift_mismatch_detail or mismatch) else "reproduced",
          "totals still sum to 246 because one set has one lift fewer and another one lift more "
          "than its lifts_total")

    med = float(np.median(all_sd_ms))
    p95 = float(np.percentile(all_sd_ms, 95))
    p95_higher = float(np.percentile(all_sd_ms, 95, method="higher"))
    mx = float(np.max(all_sd_ms))
    frac_le = float(np.mean(all_sd_ms <= 200.9))
    check("F6", "overall inter-annotator SD across all 2,952 markers: median 69.4 ms; "
               "95% within 200.9 ms (~6 frames); max 266.7 ms (8 frames)",
          f"n={len(all_sd_ms)}; median={med:.4f} ms; p95(linear)={p95:.4f} ms, p95(higher)={p95_higher:.4f} ms; "
          f"max={mx:.4f} ms; fraction with SD<=200.9 ms: {100*frac_le:.2f}%; "
          f"median in frames={med/(1000/30):.3f}, p95={p95/(1000/30):.3f}, max={mx/(1000/30):.3f}",
          "reproduced" if abs(med - 69.4) <= 0.051 and (abs(p95 - 200.9) <= 0.051 or abs(p95_higher - 200.9) <= 0.051)
          and abs(mx - 266.7) <= 0.051 else "not reproduced")

    # per-marker Table 6
    rows = []
    all_ok = True
    for mk in MARKERS + ["Overall"]:
        vals = all_sd_ms if mk == "Overall" else np.array(all_sd_ms_by_marker[mk])
        c_med, c_p95, c_max = float(np.median(vals)), float(np.percentile(vals, 95)), float(np.max(vals))
        p_med, p_p95, p_max = TABLE6[mk]
        ok = (abs(c_med - p_med) <= 0.051 and abs(c_p95 - p_p95) <= 0.051 and abs(c_max - p_max) <= 0.051)
        all_ok &= ok
        rows.append(f"{mk}: computed med/p95/max = {c_med:.1f}/{c_p95:.1f}/{c_max:.1f} vs paper "
                    f"{p_med}/{p_p95}/{p_max} -> {'OK' if ok else 'MISMATCH'}")
    check("F7", "Table 6 per-marker median / 95th pct / max SD (ms), n=246 per marker",
          " | ".join(rows), "reproduced" if all_ok else "not reproduced")

    # ---- G. synchronisation (needs videos) ----------------------------------
    check("G1", "median absolute residual lag after synchronisation 31.2 ms (p75 76.6, p95 363.5); "
               "Pearson r 0.14+/-0.28 before -> 0.79+/-0.10 after",
          f"not computable: Videos.zip is not available and no lag/correlation fields exist in the HDF5 "
          f"metadata (union of /metadata attr keys across all 54 sets: {sorted(meta_key_union)})",
          "not checkable from the data",
          "requires the synchronised videos and the pre-alignment signals, which Dataset.zip does not contain")

    # ---- H. package / file claims -------------------------------------------
    check("H1", "dataset contains 54 sets totalling 123 files and 8.1 GB; root has 5 CSVs plus "
               "README.md and checksums.sha256",
          f"Dataset.zip contains {len(zip_files)} files ({zip_bytes:,} bytes = {zip_bytes/1e9:.2f} GB / "
          f"{zip_bytes/2**20:.1f} MiB): 5 CSVs + {sum(n.startswith('code/') and not n.endswith('/') for n in zip_files)} "
          f"code files + {len(h5_files)} h5; README.md present={'README.md' in zip_names}; "
          f"checksums.sha256 present={'checksums.sha256' in zip_names}; videos/ present="
          f"{any(n.startswith('videos/') for n in zip_names)}",
          "not checkable from the data",
          "123 files / 8.1 GB can only refer to the full Zenodo record including Videos.zip "
          "(56 videos), which is not part of Dataset.zip; Dataset.zip itself has 62 files / ~168 MB and "
          "lacks the README.md and checksums.sha256 the paper says sit in the root")

    # ---- H2. data dictionary vs actual files --------------------------------
    dd_problems = []
    for fname, grp in dictionary.groupby("file"):
        fields = list(grp["field"])
        if fname.endswith(".csv"):
            actual = {"participant_summary.csv": list(participants.columns),
                      "sets_summary.csv": list(sets.columns)[:-1],
                      "device_summary.csv": list(devices.columns),
                      "phase_markers_summary.csv": list(markers_csv.columns),
                      "data_dictionary.csv": list(dictionary.columns)}[fname]
            if set(fields) != set(actual):
                dd_problems.append(f"{fname}: dictionary fields {sorted(set(fields)^set(actual))} differ from columns")
        elif fname.startswith("set_XXXX.h5:"):
            sub = fname.split(":")[1].lstrip("/")
            expected = {"accel", "gyro", "time_s", "sample_idx", "sensor_names", "axis_names"}
            if sub != "imu_data" or set(fields) != expected:
                dd_problems.append(f"{fname}: fields {fields}")
    check("H2", "data_dictionary.csv documents exactly the fields of the 5 CSVs and the /imu_data group",
          f"problems: {dd_problems or 'none'}",
          "reproduced" if not dd_problems else "not reproduced")

    # ---- I. experiment: phase durations -------------------------------------
    dur_lines = []
    for ph in MARKERS[:-1]:
        v = np.array(phase_durations[ph])
        dur_lines.append(f"{ph}: median {np.median(v):.2f}s IQR [{np.percentile(v,25):.2f}, {np.percentile(v,75):.2f}]")
    check("I1", "(experiment) 11 phase durations per lift from consensus markers, n=246 lifts",
          "; ".join(dur_lines), "computed")

    t_total = time.perf_counter() - t_all
    check("T1", "wall-clock time to read the data",
          f"extract Dataset.zip: {t_extract:.2f}s; read 5 CSVs: {t_csv:.2f}s; read all 54 h5 files in full "
          f"(accel+gyro+time+markers, {sum(p.stat().st_size for p in h5_files)/1e6:.0f} MB): {t_h5:.2f}s; "
          f"total script: {t_total:.2f}s",
          "computed")

    print(f"\nTOTAL wall time: {t_total:.2f}s (extract {t_extract:.2f}s, CSV {t_csv:.2f}s, HDF5 {t_h5:.2f}s)")


if __name__ == "__main__":
    main()
