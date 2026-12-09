#!/usr/bin/env python
"""Verify paper claims about the MM-CleanJerk dataset against the data in clio-core.

Run: source ./clio_env.sh && /lus/flare/projects/IOWarp/hyoklee/jerk/venv/bin/python verify.py
Prints a JSON report to stdout and writes verify_report.json.
"""
import json, time, sys
import numpy as np
import pandas as pd

t0 = time.time()
import cte_read as cr

R = {}  # results

def add(key, value):
    R[key] = value
    print(f"[{time.time()-t0:6.1f}s] {key}: {value if not isinstance(value,(dict,list)) else json.dumps(value)[:400]}")

# ---------- 1. Manifest / file inventory ----------
manifest = cr.manifest()
add("manifest_files", len(manifest))
total_bytes = sum(r["size"] for r in manifest)
add("manifest_total_bytes", total_bytes)
kinds = {}
for r in manifest:
    m = r["member"]
    if m.endswith(".h5"): kinds["h5"] = kinds.get("h5",0)+1
    elif m.endswith(".csv"): kinds["csv"] = kinds.get("csv",0)+1
    else: kinds["other"] = kinds.get("other",0)+1
add("manifest_kinds", kinds)
h5_files = sorted(r["member"] for r in manifest if r["member"].endswith(".h5"))
add("n_h5_files", len(h5_files))

# ---------- 2. Summary CSVs ----------
sets = cr.read_csv("sets_summary.csv")
parts = cr.read_csv("participant_summary.csv")
devs = cr.read_csv("device_summary.csv")
markers = cr.read_csv("phase_markers_summary.csv")
add("sets_summary_rows", len(sets))
add("participants", int(parts.shape[0]))
add("unique_participants_in_sets", int(sets.participant_id.nunique()))
add("sets_per_participant", sets.groupby("participant_id").size().to_dict())
add("lifts_total_sum", int(sets.lifts_total.sum()))
add("lifts_per_set_values", sorted(sets.lifts_total.unique().tolist()))
add("sets_with_5_lifts", int((sets.lifts_total==5).sum()))
add("sets_with_3_lifts", int((sets.lifts_total==3).sum()))
add("videos_available_sets", int(sets.reference_video_available.sum()))
add("loads_kg", sorted(sets.load_kg.unique().tolist()))
add("load_counts", sets.load_kg.value_counts().sort_index().to_dict())
add("total_duration_s", float(sets.duration_s.sum()))
add("duration_eq_samples_over_100_max_err_s", float(np.abs(sets.duration_s - sets.imu_samples/100.0).max()))
add("imu_samples_min_max", [int(sets.imu_samples.min()), int(sets.imu_samples.max())])
add("lifts_per_load", sets.groupby("load_kg").lifts_total.sum().to_dict())

# participants checks
add("participant_sex_counts", parts.sex.value_counts().to_dict())
add("participant_age_range", [int(parts.age_years.min()), int(parts.age_years.max())])
bmi_calc = parts.body_mass_kg / parts.height_m**2
add("bmi_max_abs_err_vs_stored", float(np.abs(bmi_calc - parts.bmi_kg_m2).max()))

# device summary
add("n_devices", int(devs.shape[0]))
add("device_sample_rates", sorted(devs.sample_rate_hz.unique().tolist()))
add("device_accel_units", sorted(devs.accel_unit.unique().tolist()))
add("device_gyro_units", sorted(devs.gyro_unit.unique().tolist()))
add("device_short_codes", sorted(devs.short_code.tolist()))

# ---------- 3. Phase markers summary ----------
add("marker_rows", int(len(markers)))
add("markers_per_set_lift_ok", bool(markers.groupby(["set_id","lift_id"]).size().eq(12).all()))
add("n_marker_names", int(markers.marker_name.nunique()))
add("marker_names", sorted(markers.marker_name.unique().tolist()))
add("n_lifts_markers", int(markers.groupby(["set_id","lift_id"]).ngroups))
add("markers_per_set", markers.groupby("set_id").size().to_dict())
add("n_annotators_values", sorted(markers.n_annotators.unique().tolist()))
add("sd_ms_overall_median", float(markers.sd_ms.median()))
add("sd_ms_overall_mean", float(markers.sd_ms.mean()))
add("sd_ms_overall_p95", float(np.percentile(markers.sd_ms, 95)))
add("sd_ms_overall_max", float(markers.sd_ms.max()))
add("sd_ms_frac_le_200.9", float((markers.sd_ms <= 200.9).mean()))
add("sd_ms_frac_le_266.7", float((markers.sd_ms <= 266.7).mean()))
# frames<->ms consistency (30 fps)
conv = markers.sd_frames * 1000.0/30.0
add("sd_ms_vs_frames_max_abs_err", float(np.abs(conv - markers.sd_ms).max()))
# time_s vs frame
add("time_s_vs_frame_max_abs_err", float(np.abs(markers.frame/30.0 - markers.time_s).max()))
add("imu_idx_vs_time_max_abs_err", float(np.abs(markers.time_s*100 - markers.imu_idx).max()))
add("mean_frame_vs_consensus_check", None)

per_marker = markers.groupby("marker_name").agg(
    n=("sd_ms","size"),
    median_sd=("sd_ms","median"),
    p95_sd=("sd_ms", lambda s: np.percentile(s,95)),
    max_sd=("sd_ms","max"),
).round(3).to_dict("index")
add("per_marker_stats", per_marker)
add("markers_n_all_246", bool(markers.groupby("marker_name").size().eq(246).all()))

# ---------- 4. Cross-check sets_summary vs per-set H5 ----------
set_ids_csv = sorted(sets.set_id.tolist())
set_ids_h5 = sorted(m.replace("sets/","").replace(".h5","") for m in h5_files)
add("set_ids_match_csv_h5", set_ids_csv == set_ids_h5)

meta_mismatch = []
part_mismatch = []
for _, row in sets.iterrows():
    sid = row.set_id
    md = cr.attributes(cr.set_tag(sid, "metadata"))
    pm = cr.attributes(cr.set_tag(sid, "participant_metadata"))
    for k, csv_v in [("participant_id", row.participant_id), ("load_kg", row.load_kg),
                     ("lifts_total", row.lifts_total), ("imu_samples", row.imu_samples),
                     ("duration_s", row.duration_s), ("reference_video_available", bool(row.reference_video_available))]:
        hv = md.get(k)
        if hv is None or (isinstance(csv_v, float) and abs(float(hv) - csv_v) > 1e-6) or (not isinstance(csv_v, float) and hv != csv_v):
            meta_mismatch.append((sid, k, csv_v, hv))
    prow = parts[parts.participant_id == row.participant_id]
    if len(prow):
        p = prow.iloc[0]
        for k in ["sex","age_years","height_m","body_mass_kg","bmi_kg_m2","experience_years","best_weight_kg"]:
            pv = p[k]
            if pd.isna(pv):
                pv = "" if k in ("best_weight_kg",) else pv
            hv = pm.get(k)
            hv2 = hv if not (isinstance(hv,str) and hv=="") else (np.nan if k=="best_weight_kg" else hv)
            try:
                if k in ("sex",):
                    ok = str(hv) == str(pv)
                else:
                    ok = abs(float(hv) - float(pv)) < 1e-6
            except Exception:
                ok = (str(hv) == str(pv))
            if not ok:
                part_mismatch.append((sid, k, pv, hv))
add("metadata_mismatches_csv_vs_h5", meta_mismatch)
add("participant_metadata_mismatches_csv_vs_h5", part_mismatch)

# ---------- 5. Per-set H5 structure, sample rates, completeness ----------
EXPECTED_SENSORS = sorted(devs.short_code.tolist())
total_channels = 0
n_complete = n_partial = n_missing = 0
channel_report = {}
bad_rate = []
sensor_order_bad = []
imu_fs_mismatch = []
sample_idx_bad = []
time_step_err = []
axis_names_bad = []
sensor_names_mismatch = []
max_abs_accel = 0.0
max_abs_gyro = 0.0
shape_bad = []
consensus_vs_csv = []
per_set_lifts = {}
for sid in set_ids_h5:
    tag = cr.set_tag(sid)
    md = cr.attributes(cr.set_tag(sid, "metadata"))
    accel = cr.read_array(cr.set_tag(sid, "imu_data/accel"))
    gyro = cr.read_array(cr.set_tag(sid, "imu_data/gyro"))
    time_s = cr.read_array(cr.set_tag(sid, "imu_data/time_s"))
    sample_idx = cr.read_array(cr.set_tag(sid, "imu_data/sample_idx"))
    sensor_names = [s.decode() for s in cr.read_array(cr.set_tag(sid, "imu_data/sensor_names"))]
    axis_names = [s.decode() for s in cr.read_array(cr.set_tag(sid, "imu_data/axis_names"))]
    if accel.shape != (md["imu_samples"], 26, 3): shape_bad.append((sid,"accel",accel.shape))
    if gyro.shape != (md["imu_samples"], 26, 3): shape_bad.append((sid,"gyro",gyro.shape))
    if time_s.shape != (md["imu_samples"],): shape_bad.append((sid,"time_s",time_s.shape))
    if axis_names != ["X","Y","Z"]: axis_names_bad.append(sid)
    if sensor_names != EXPECTED_SENSORS and sorted(sensor_names) != EXPECTED_SENSORS:
        sensor_names_mismatch.append((sid, sensor_names))
    if md.get("imu_fs_hz") != 100: imu_fs_mismatch.append((sid, md.get("imu_fs_hz")))
    dt = np.diff(time_s)
    if not np.allclose(dt, 0.01, atol=1e-6): time_step_err.append((sid, float(np.abs(dt-0.01).max())))
    if not np.array_equal(sample_idx, np.arange(len(sample_idx), dtype=sample_idx.dtype)): sample_idx_bad.append(sid)
    max_abs_accel = max(max_abs_accel, float(np.nanmax(np.abs(accel))))
    max_abs_gyro = max(max_abs_gyro, float(np.nanmax(np.abs(gyro))))
    for arr_name, arr in (("accel", accel), ("gyro", gyro)):
        for si, s in enumerate(sensor_names):
            for ax in range(3):
                ch = arr[:, si, ax]
                n_nan = int(np.isnan(ch).sum())
                total_channels += 1
                if n_nan == 0: n_complete += 1
                elif n_nan == ch.shape[0]: n_missing += 1
                else: n_partial += 1
    # consensus markers vs CSV
    cm = cr.read_array(cr.set_tag(sid, "phase_markers/consensus/marker_name"))
    cframe = cr.read_array(cr.set_tag(sid, "phase_markers/consensus/frame"))
    clif = cr.read_array(cr.set_tag(sid, "phase_markers/consensus/lift_id"))
    csd = cr.read_array(cr.set_tag(sid, "phase_markers/consensus/sd_ms"))
    sub = markers[markers.set_id == sid].sort_values(["lift_id","marker_name"]).reset_index(drop=True)
    h5 = pd.DataFrame({"lift_id": clif, "marker_name": cm, "frame": cframe, "sd_ms": csd}).sort_values(["lift_id","marker_name"]).reset_index(drop=True)
    if len(sub) != len(h5):
        consensus_vs_csv.append((sid, "row_count", len(sub), len(h5)))
    else:
        if not (sub.marker_name.values == h5.marker_name.values).all(): consensus_vs_csv.append((sid,"marker_name",None,None))
        if not np.allclose(sub.frame.values, h5.frame.values): consensus_vs_csv.append((sid,"frame",None,None))
        if not np.allclose(sub.sd_ms.values, h5.sd_ms.values, atol=1e-6): consensus_vs_csv.append((sid,"sd_ms",None,None))
    per_set_lifts[sid] = int(md.get("lifts_total"))

add("total_channels", total_channels)
add("channels_complete", n_complete)
add("channels_partial", n_partial)
add("channels_missing", n_missing)
add("pct_complete", round(100*n_complete/total_channels, 2))
add("pct_partial", round(100*n_partial/total_channels, 2))
add("pct_missing", round(100*n_missing/total_channels, 2))
add("shape_bad", shape_bad)
add("time_step_err_sets", time_step_err)
add("sample_idx_bad_sets", sample_idx_bad)
add("axis_names_bad", axis_names_bad)
add("sensor_names_mismatch", sensor_names_mismatch)
add("imu_fs_mismatch", imu_fs_mismatch)
add("max_abs_accel_m_s2", max_abs_accel)
add("max_abs_gyro_deg_s", max_abs_gyro)
add("consensus_vs_csv_mismatch", consensus_vs_csv)
add("h5_lifts_total_sum", int(sum(per_set_lifts.values())))

# annotator-level check: 3 annotators identified all markers
add("all_markers_3_annotators", bool((markers.n_annotators==3).all()))

add("wall_time_s", round(time.time()-t0, 1))
with open("verify_report.json","w") as f:
    json.dump(R, f, indent=2, default=str)
print("WROTE verify_report.json")

# ================= appended checks =================
print("\n--- extended checks ---")
R2 = {}
def add2(key, value):
    R2[key] = value
    print(f"{key}: {value if not isinstance(value,(dict,list)) else json.dumps(value)[:600]}")

# per-set lift counts: markers vs sets_summary vs H5 metadata
mpl = markers.groupby('set_id').lift_id.nunique()
csv_l = sets.set_index('set_id').lifts_total
per_set_mismatch = []
lift_total_markers = 0
for sid in set_ids_h5:
    ml = int(mpl[sid]); lift_total_markers += ml
    md = cr.attributes(cr.set_tag(sid, 'metadata'))
    if not (ml == int(csv_l[sid]) == int(md['lifts_total'])):
        per_set_mismatch.append({'set_id': sid, 'markers_lifts': ml, 'csv_lifts': int(csv_l[sid]), 'h5_lifts': int(md['lifts_total'])})
add2('per_set_lift_count_mismatches', per_set_mismatch)
add2('total_lifts_from_markers', int(lift_total_markers))

# marker time monotonicity at lift boundaries is expected to reset (lift N+1 start == lift N post_rest)
mono_breaks = []
for sid in set_ids_h5:
    sub = markers[markers.set_id == sid].sort_values(['lift_id'], kind='stable')
    t = sub.time_s.to_numpy()
    br = int((np.diff(t) < 0).sum())
    mono_breaks.append((sid, br))
add2('sets_with_backwards_time_steps', [b for b in mono_breaks if b[1] > 0])
add2('max_marker_time_vs_duration_ok', bool(all(markers.groupby('set_id').time_s.max() <= sets.set_index('set_id').duration_s)))

# annotator ids per set
ann_per_set = {}
all_ann = set()
for sid in set_ids_h5:
    aid = cr.read_array(cr.set_tag(sid, 'phase_markers/annotators/annotator_id'))
    ids = sorted(set(str(x) for x in aid))
    ann_per_set[sid] = ids
    all_ann.update(ids)
add2('distinct_annotator_ids', sorted(all_ann))
add2('n_distinct_annotator_ids', len(all_ann))
add2('annotators_per_set_all_3', all(len(v) == 3 for v in ann_per_set.values()))

# consistency of derived columns
add2('frame_eq_round_mean_frame_max_err', float(np.abs(markers.frame - markers.mean_frame.round()).max()))
add2('imu_idx_eq_round_time_x100_max_err', float(np.abs(markers.imu_idx - markers.time_s * 100).round().max() if False else np.abs(markers.imu_idx - (markers.time_s * 100).round()).max()))
add2('time_s_eq_frame_over_30_max_err', float(np.abs(markers.time_s - markers.frame / 30).max()))
add2('sd_ms_eq_frames_x33p33ms_max_err', float(np.abs(markers.sd_ms - markers.sd_frames * 1000 / 30).max()))
add2('frac_sd_le_200.9', float((markers.sd_ms <= 200.9).mean()))
add2('frac_sd_le_200.92', float((markers.sd_ms <= 200.92).mean()))
add2('frac_sd_le_266.7', float((markers.sd_ms <= 266.7).mean()))

# consensus = mean/std(ddof=1) of individual annotator frames
max_mean_err = 0.0; max_sd_err = 0.0
for sid in set_ids_h5:
    af = cr.read_array(cr.set_tag(sid, 'phase_markers/annotators/frame'))
    al = cr.read_array(cr.set_tag(sid, 'phase_markers/annotators/lift_id'))
    am = cr.read_array(cr.set_tag(sid, 'phase_markers/annotators/marker_name'))
    cf = cr.read_array(cr.set_tag(sid, 'phase_markers/consensus/frame'))
    cmf = cr.read_array(cr.set_tag(sid, 'phase_markers/consensus/mean_frame'))
    csd = cr.read_array(cr.set_tag(sid, 'phase_markers/consensus/sd_frames'))
    cl = cr.read_array(cr.set_tag(sid, 'phase_markers/consensus/lift_id'))
    cm = cr.read_array(cr.set_tag(sid, 'phase_markers/consensus/marker_name'))
    d = pd.DataFrame({'l': al, 'm': am, 'f': af.astype(float)})
    g = d.groupby(['l', 'm']).f
    gm = g.mean(); gs = g.std(ddof=1)
    cons = {(int(l), str(m)): (float(mf_), float(sdf)) for l, m, mf_, sdf in zip(cl, cm, cmf, csd)}
    for (l, m), v in gm.items():
        max_mean_err = max(max_mean_err, abs(v - cons[(l, m)][0]))
        max_sd_err = max(max_sd_err, abs(gs[(l, m)] - cons[(l, m)][1]))
add2('consensus_mean_vs_annotator_mean_max_err', max_mean_err)
add2('consensus_sd_vs_annotator_std_max_err', max_sd_err)

# accelerometer range check (paper: accel configured to 4 x 9.81 = 39.24 m/s^2)
over_4g = over_8g = 0; acc_max = 0.0; acc_min = 0.0; gyro_max = 0.0; gyro_over_999 = 0; tot = 0
for sid in set_ids_h5:
    a = cr.read_array(cr.set_tag(sid, 'imu_data/accel'))
    g = cr.read_array(cr.set_tag(sid, 'imu_data/gyro'))
    aa = np.abs(a); gg = np.abs(g)
    tot += aa.size
    over_4g += int((aa > 39.24).sum()); over_8g = max(over_8g, 0)
    acc_max = max(acc_max, float(aa.max())); acc_min = min(acc_min, float(a.min()))
    gyro_max = max(gyro_max, float(gg.max())); gyro_over_999 += int((gg > 999).sum())
add2('accel_absmax_m_s2', acc_max)
add2('accel_samples_exceeding_4g', over_4g)
add2('accel_frac_exceeding_4g', over_4g / tot)
add2('accel_min_m_s2', acc_min)
add2('gyro_absmax_deg_s', gyro_max)
add2('gyro_samples_exceeding_999deg_s', gyro_over_999)

# manifest bytes and counts
add2('manifest_total_bytes', total_bytes)
add2('manifest_total_MB', round(total_bytes / 1e6, 1))

with open('verify_report2.json', 'w') as f:
    json.dump(R2, f, indent=2, default=str)
print("WROTE verify_report2.json")
