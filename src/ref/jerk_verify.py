"""Reference verification of MM-CleanJerk (arXiv:2611.41034) claims.

Reads the Zenodo Dataset.zip contents from a directory (POSIX) or, with
--cte, from clio-core through bench/jerk/cte_read.py. Prints one JSON object.
usage: jerk_verify.py <unzipped-dir> | --cte
"""
import io, json, sys, time
import numpy as np, pandas as pd, h5py

MARKERS = ["start", "setup", "first_pull", "second_pull", "clean", "intermediate_rest",
           "jerk_split", "jerk_recovery", "overhead_hold", "descend", "post_rest", "end"]

def loader(arg):
    if arg == "--cte":
        import cte_read as cr
        csv = cr.read_csv
        def h5(sid):
            class H:  # minimal dict-like over CTE datasets
                def __getitem__(s, k):
                    return cr.read_array(cr.set_tag(sid, k))
            return H()
        return csv, h5
    d = arg.rstrip("/")
    csv = lambda n: pd.read_csv(f"{d}/{n}", encoding="utf-8-sig")
    def h5(sid):
        f = h5py.File(f"{d}/sets/{sid}.h5", "r")
        class H:
            def __getitem__(s, k):
                v = f[k][()]
                return v
        return H()
    return csv, h5

def main(arg):
    t0 = time.perf_counter(); out = {}
    csv, h5 = loader(arg)
    sets, parts = csv("sets_summary.csv"), csv("participant_summary.csv")
    pm, dev = csv("phase_markers_summary.csv"), csv("device_summary.csv")
    out["n_sets"], out["n_participants_csv"] = len(sets), len(parts)
    out["n_participants_in_sets"] = sets.participant_id.nunique()
    out["lifts_total"] = int(sets.lifts_total.sum())
    out["lifts_per_set"] = sets.lifts_total.value_counts().to_dict()
    out["video_sets"] = int(sets.reference_video_available.sum())
    out["loads"] = sets.load_kg.value_counts().sort_index().to_dict()
    out["n_devices"] = len(dev)
    out["marker_rows"] = len(pm)
    out["lifts_in_markers"] = int(pm.groupby(["set_id", "lift_id"]).ngroups)
    out["n_annotators_counts"] = pm.n_annotators.value_counts().to_dict()
    # lifts annotated per set vs sets_summary.lifts_total (totals agree: 246 both ways)
    ann = pm.groupby("set_id").lift_id.nunique()
    want = sets.set_index("set_id").lifts_total
    out["lift_count_mismatch"] = {s: dict(markers=int(ann.get(s, 0)), sets_summary=int(n))
                                  for s, n in want.items() if int(ann.get(s, 0)) != int(n)}
    sd = pm.sd_ms
    out["sd_ms_overall"] = dict(median=round(float(sd.median()), 1),
                                p95=round(float(sd.quantile(.95)), 1), max=round(float(sd.max()), 1))
    out["sd_ms_by_marker"] = {m: dict(median=round(float(g.median()), 1), p95=round(float(g.quantile(.95)), 1),
                                      max=round(float(g.max()), 1), n=int(len(g)))
                              for m, g in pm.groupby("marker_name").sd_ms}
    t_csv = time.perf_counter()
    # Per-set HDF5: channel completeness, sampling, recomputed SD, ranges
    comp = dict(complete=0, partial=0, missing=0)
    per_set_missing, sd_mismatch, fs_bad, nsamp_bad, sd_recomp = {}, 0, [], [], []
    amax, gmax, cons_vs_csv = 0.0, 0.0, 0
    for sid, nsamp in zip(sets.set_id, sets.imu_samples):
        f = h5(sid)
        acc, gyr, t = f["imu_data/accel"], f["imu_data/gyro"], f["imu_data/time_s"]
        if acc.shape[0] != nsamp: nsamp_bad.append(sid)
        dt = np.diff(t)
        if not np.allclose(dt, 0.01, atol=1e-6): fs_bad.append(sid)
        for arr in (acc, gyr):
            nanfrac = np.isnan(arr).mean(axis=0)  # (26,3)
            comp["complete"] += int((nanfrac == 0).sum())
            comp["missing"] += int((nanfrac == 1).sum())
            comp["partial"] += int(((nanfrac > 0) & (nanfrac < 1)).sum())
            per_set_missing[sid] = per_set_missing.get(sid, 0) + int((nanfrac == 1).sum())
        amax = max(amax, float(np.nanmax(np.abs(acc)))); gmax = max(gmax, float(np.nanmax(np.abs(gyr))))
        a_lift, a_mk, a_t = f["phase_markers/annotators/lift_id"], f["phase_markers/annotators/marker_name"], f["phase_markers/annotators/time_s"]
        a = pd.DataFrame(dict(lift=a_lift, mk=[m.decode() if isinstance(m, bytes) else m for m in a_mk], t=a_t))
        g = a.groupby(["lift", "mk"]).t.std(ddof=1) * 1000
        sd_recomp.extend(g.values.tolist())
        c = pm[pm.set_id == sid].set_index(["lift_id", "marker_name"]).sd_ms
        j = pd.concat([g.rename("re"), c.rename("csv")], axis=1, join="inner")
        sd_mismatch += int((~np.isclose(j.re, j.csv, atol=0.6)).sum())
    n = sum(comp.values())
    out["channels"] = dict(comp, total=n, pct={k: round(100 * v / n, 1) for k, v in comp.items()})
    out["sets_with_missing_channels"] = sum(1 for v in per_set_missing.values() if v)
    out["imu_samples_mismatch"], out["fs_not_100hz"] = nsamp_bad, fs_bad
    out["accel_abs_max"], out["gyro_abs_max"] = round(amax, 2), round(gmax, 1)
    r = np.array(sd_recomp)
    out["sd_recomputed_from_annotators"] = dict(n=len(r), median=round(float(np.median(r)), 1),
                                                p95=round(float(np.quantile(r, .95)), 1), max=round(float(r.max()), 1),
                                                mismatch_vs_csv=sd_mismatch)
    # Phase durations: same-total-time lifts with different internal timing (abstract claim)
    w = pm.pivot_table(index=["set_id", "lift_id"], columns="marker_name", values="time_s")[MARKERS]
    out["marker_order_violations"] = int((w.diff(axis=1).iloc[:, 1:] < 0).any(axis=1).sum())
    dur = (w["end"] - w["start"]); out["lift_duration_s"] = dict(median=round(float(dur.median()), 2),
                                                               min=round(float(dur.min()), 2), max=round(float(dur.max()), 2))
    out["timings"] = dict(csv_s=round(t_csv - t0, 3), total_s=round(time.perf_counter() - t0, 3))
    print(json.dumps(out, indent=1, default=str))

if __name__ == "__main__":
    main(sys.argv[1])
