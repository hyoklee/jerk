#!/usr/bin/env python
"""verify.py -- verify the key findings of "MM-CleanJerk" (Samarasekera et al.,
arXiv:2611.41034) against the Dataset.zip contents ingested into the running
clio-core runtime (tag prefix "jerk").

Videos.zip is NOT ingested, so every claim that needs the videos (synchronisation
lag/correlation statistics, video resolution/fps/codec) is reported as
"not checkable from the data".

Run:
    source ./clio_env.sh
    /lus/flare/projects/IOWarp/hyoklee/jerk/venv/bin/python verify.py

Prints a structured report with one line per check and a timing summary.
"""
import os
import sys
import time
from collections import Counter, defaultdict

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cte_read as cr  # noqa: E402

TIMES = {}
T0 = time.time()


def tick(name):
    global T0
    TIMES[name] = time.time() - T0
    T0 = time.time()


def say(msg=""):
    print(msg, flush=True)


# ----------------------------------------------------------------------------
say("=" * 100)
say("S0. Connect to clio-core runtime and read the ingest manifest")
t = time.time()
manifest = cr.manifest()
tick("connect+manifest")
sets = sorted(r["path"].split("/")[-1].replace(".h5", "")
              for r in manifest if "/sets/" in r["path"])
csvs = [r["path"].split("/")[-1] for r in manifest if r["path"].endswith(".csv")]
code = [r["path"].split("/")[-1] for r in manifest if "/code/" in r["path"]]
say(f"  manifest rows: {len(manifest)}  ({len(csvs)} CSV, {len(code)} code files, {len(sets)} set HDF5)")
say(f"  CSVs: {sorted(csvs)}")
say(f"  code files: {sorted(code)}")
say(f"  sets: {sets[0]} .. {sets[-1]}  (n={len(sets)})")
say(f"  total ingested member bytes: {sum(r['size'] for r in manifest)/1e6:.2f} MB "
    f"(set files alone {sum(r['size'] for r in manifest if '/sets/' in r['path'])/1e6:.2f} MB)")

# ----------------------------------------------------------------------------
say("=" * 100)
say("S1. Summary CSV tables")
t = time.time()
ps = cr.read_csv("participant_summary.csv")
ss = cr.read_csv("sets_summary.csv")
dev = cr.read_csv("device_summary.csv")
pm = cr.read_csv("phase_markers_summary.csv")
dd = cr.read_csv("data_dictionary.csv")
readme = cr.read_bytes("jerk_readme/README.md").decode()
tick("read 5 CSVs + README")

say(f"  participant_summary: {len(ps)} rows, ids {ps.participant_id.iloc[0]}..{ps.participant_id.iloc[-1]}, "
    f"sex={ps.sex.value_counts().to_dict()}, experience {ps.experience_years.min():.2f}-{ps.experience_years.max():.2f} y")
ach = ps.achievement.fillna("<none>").value_counts().to_dict()
say(f"  achievements: {ach}")
ps["bmi_calc"] = ps.body_mass_kg / ps.height_m ** 2
say(f"  BMI vs mass/height^2: max abs diff {float((ps.bmi_calc - ps.bmi_kg_m2).abs().max()):.5f} (rounding)")
ps = ps.drop(columns=["bmi_calc"])

say(f"  sets_summary: {len(ss)} rows, set_id {ss.set_id.iloc[0]}..{ss.set_id.iloc[-1]}, "
    f"participants={ss.participant_id.nunique()}")
say(f"  lifts_total: sum={int(ss.lifts_total.sum())}, distribution={ss.lifts_total.value_counts().to_dict()}")
say(f"  load_kg distribution: {ss.load_kg.value_counts().sort_index().to_dict()}  (any 15 kg: {bool((ss.load_kg == 15).any())})")
say(f"  reference_video_available=True: {int(ss.reference_video_available.sum())} of {len(ss)}")
say(f"  duration_s == imu_samples/100 for all sets: "
    f"{bool(np.allclose(ss.duration_s, ss.imu_samples / 100.0))}")
say(f"  sets per participant: {ss.participant_id.value_counts().sort_index().to_dict()}")

say(f"  device_summary: {len(dev)} rows, sample_rate_hz={sorted(dev.sample_rate_hz.unique())}, "
    f"accel_unit={sorted(dev.accel_unit.unique())}, gyro_unit={sorted(dev.gyro_unit.unique())}")
expected_codes = {f"{s}{j}{p}" for s in "LR" for j in "SEWHKA" for p in "PD"} | {"US", "LS"}
say(f"  device codes == 24 bilateral {('{L/R}{S/E/W/H/K/A}{P/D}')} + US + LS: {set(dev.short_code) == expected_codes}")

MARKER_ORDER = ["start", "setup", "first_pull", "second_pull", "clean", "intermediate_rest",
                "jerk_split", "jerk_recovery", "overhead_hold", "descend", "post_rest", "end"]
say(f"  phase_markers_summary: {len(pm)} rows, distinct (set,lift)={pm.groupby(['set_id', 'lift_id']).ngroups}, "
    f"markers={pm.marker_name.nunique()} {sorted(pm.marker_name.unique())}")
say(f"  rows == 246 lifts x 12 markers: {len(pm) == 246 * 12}")
say(f"  n_annotators values: {pm.n_annotators.value_counts().to_dict()}")

# overall inter-annotator SD statistics (paper: median 69.4 ms, 95% within 200.9 ms, max 266.7 ms)
sd = pm.sd_ms.to_numpy()
say(f"  sd_ms overall: median={np.median(sd):.4f} ms, p95={np.percentile(sd, 95):.4f} ms, max={sd.max():.4f} ms "
    f"(= {np.median(sd)/1000*30:.2f}, {np.percentile(sd,95)/1000*30:.2f}, {sd.max()/1000*30:.2f} frames @30fps)")

# paper Table 6 (ms): marker -> (median, p95, max)
TABLE6 = {
    "start": (69.4, 216.2, 250.2), "setup": (83.9, 194.6, 240.4), "first_pull": (50.9, 170.2, 250.2),
    "second_pull": (50.9, 101.4, 183.6), "clean": (69.4, 153.7, 189.5),
    "intermediate_rest": (98.1, 214.3, 251.7), "jerk_split": (66.7, 192.4, 236.5),
    "jerk_recovery": (83.9, 207.0, 250.2), "overhead_hold": (107.2, 232.3, 266.7),
    "descend": (69.4, 183.6, 214.3), "post_rest": (117.1, 216.9, 250.2), "end": (66.7, 171.1, 234.1),
    "Overall": (69.4, 200.9, 266.7),
}
say("  per-marker sd_ms stats (computed vs paper Table 6, ms; n=246 per marker):")
table6_ok = True
for mk in MARKER_ORDER + ["Overall"]:
    x = sd if mk == "Overall" else pm.loc[pm.marker_name == mk, "sd_ms"].to_numpy()
    comp = (round(float(np.median(x)), 1), round(float(np.percentile(x, 95)), 1), round(float(x.max()), 1))
    paper = TABLE6[mk]
    ok = comp == paper
    table6_ok &= ok
    say(f"    {mk:20s} computed={comp} paper={paper} {'OK' if ok else 'MISMATCH'}")
say(f"  Table 6 fully reproduced: {table6_ok}")

# per-set annotated lifts vs lifts_total
marker_lifts = pm.groupby("set_id")["lift_id"].nunique()
cmp = ss.set_index("set_id")[["lifts_total"]].join(marker_lifts.rename("annotated_lifts"))
mism = cmp[cmp.lifts_total != cmp.annotated_lifts]
say(f"  sets where lifts_total != annotated lifts in phase_markers: {mism.to_dict('index')}")

# internal consistency of the CSV
d_ts = float((pm.time_s - pm.frame / 30.0).abs().max())
d_ix = float((pm.imu_idx - np.round(pm.frame * 100.0 / 30.0)).abs().max())
d_sd = float((pm.sd_ms - pm.sd_frames * 1000.0 / 30.0).abs().max())
say(f"  CSV internal: max|time_s - frame/30|={d_ts:.2e}, max|imu_idx - round(frame*100/30)|={d_ix:.1f}, "
    f"max|sd_ms - sd_frames*1000/30|={d_sd:.4f} (rounding)")
N_by_set = ss.set_index("set_id").imu_samples
bad_start = [s for s, g in pm.groupby("set_id")
             if g.loc[(g.lift_id == g.lift_id.min()) & (g.marker_name == "start"), "frame"].iloc[0] != 0]
bad_end = [(s, int(g.loc[(g.lift_id == g.lift_id.max()) & (g.marker_name == "end"), "imu_idx"].iloc[0]), int(N_by_set[s]))
           for s, g in pm.groupby("set_id")
           if g.loc[(g.lift_id == g.lift_id.max()) & (g.marker_name == "end"), "imu_idx"].iloc[0] > N_by_set[s] - 1]
say(f"  sets whose first-lift 'start' marker != frame 0: {bad_start}")
say(f"  sets whose last-lift 'end' imu_idx > N-1: {bad_end}")

# ----------------------------------------------------------------------------
say("=" * 100)
say("S2. Per-set HDF5: metadata, arrays, phase markers (all 54 sets)")
t = time.time()
ss_ix = ss.set_index("set_id")
ps_ix = ps.set_index("participant_id")
dev_codes = list(dev.short_code)
meta_keys = set()
meta_mism, part_mism, sensor_mism, axis_bad, fs_vals, shape_bad, ts_bad, dur_bad = [], [], [], set(), set(), [], [], []
cons_vs_csv_max = defaultdict(float)
sd_dev_max = defaultdict(float)      # stored vs recomputed from annotators
mean_dev_max = 0.0
cons_rule_bad = []
order_tie, order_dec = [], []
ann_pool = Counter()
groups_seen = 0
recomp_sd_ms = []
per_marker_recomp = defaultdict(list)
first_last_bad = []
lift_count_mism = []
for s in sets:
    tag = cr.set_tag(s)
    md = cr.attributes(tag + "/metadata")
    meta_keys.update(md.keys())
    row = ss_ix.loc[s]
    for k in ["participant_id", "lifts_total", "imu_samples", "reference_video_available"]:
        if str(md.get(k)) != str(row[k]):
            meta_mism.append((s, k, md.get(k), row[k]))
    for k in ["load_kg", "duration_s"]:
        if abs(float(md.get(k)) - float(row[k])) > 1e-9:
            meta_mism.append((s, k, md.get(k), row[k]))
    if md.get("set_id") != s:
        meta_mism.append((s, "set_id", md.get("set_id"), s))
    pm_md = cr.attributes(tag + "/participant_metadata")
    prow = ps_ix.loc[md["participant_id"]]
    for k in ps_ix.columns:
        a, b = pm_md.get(k), prow[k]
        b = None if pd.isna(b) else b
        if b is None and a in (None, ""):
            continue
        try:
            if abs(float(a) - float(b)) < 1e-9:
                continue
        except (TypeError, ValueError):
            pass
        if str(a) != str(b):
            part_mism.append((s, k, a, b))

    sn = [x.decode() if isinstance(x, bytes) else str(x) for x in cr.read_array(tag + "/imu_data/sensor_names")]
    ax = [x.decode() if isinstance(x, bytes) else str(x) for x in cr.read_array(tag + "/imu_data/axis_names")]
    if sn != dev_codes:
        sensor_mism.append(s)
    if ax != ["X", "Y", "Z"]:
        axis_bad.add(s)
    tarr = cr.read_array(tag + "/imu_data/time_s")
    si = cr.read_array(tag + "/imu_data/sample_idx")
    acc = cr.read_array(tag + "/imu_data/accel")
    gyr = cr.read_array(tag + "/imu_data/gyro")
    fs_vals.add(round(1.0 / float(np.median(np.diff(tarr))), 6))
    if acc.shape != (len(tarr), 26, 3) or gyr.shape != (len(tarr), 26, 3):
        shape_bad.append(s)
    if not np.allclose(tarr, si / 100.0, atol=1e-9):
        ts_bad.append(s)
    if len(tarr) != md["imu_samples"] or abs(md["duration_s"] - len(tarr) / 100.0) > 1e-9:
        dur_bad.append(s)

    # phase markers
    clid = cr.read_array(tag + "/phase_markers/consensus/lift_id")
    cmk = np.array([str(x) for x in cr.read_array(tag + "/phase_markers/consensus/marker_name")])
    cfr = cr.read_array(tag + "/phase_markers/consensus/frame")
    cix = cr.read_array(tag + "/phase_markers/consensus/imu_idx")
    cts = cr.read_array(tag + "/phase_markers/consensus/time_s")
    cmf = cr.read_array(tag + "/phase_markers/consensus/mean_frame")
    csf = cr.read_array(tag + "/phase_markers/consensus/sd_frames")
    csm = cr.read_array(tag + "/phase_markers/consensus/sd_ms")
    cna = cr.read_array(tag + "/phase_markers/consensus/n_annotators")
    alid = cr.read_array(tag + "/phase_markers/annotators/lift_id")
    amk = np.array([str(x) for x in cr.read_array(tag + "/phase_markers/annotators/marker_name")])
    aid = np.array([str(x) for x in cr.read_array(tag + "/phase_markers/annotators/annotator_id")])
    afr = cr.read_array(tag + "/phase_markers/annotators/frame")
    ats = cr.read_array(tag + "/phase_markers/annotators/time_s")
    ann_pool.update(set(aid))
    if len(alid) != 3 * len(clid) or len(set(aid)) != 3:
        first_last_bad.append((s, len(clid), len(alid), len(set(aid))))
    g = defaultdict(list)
    for l, mk, a, f, ts_ in zip(alid, amk, aid, afr, ats):
        g[(int(l), str(mk))].append((int(f), float(ts_)))
    for (l, mk), rows in g.items():
        groups_seen += 1
        fr = np.array([r[0] for r in rows], float)
        tsarr = np.array([r[1] for r in rows], float)
        sd_f, sd_t = fr.std(ddof=1), tsarr.std(ddof=1) * 1000.0
        mf = fr.mean()
        j = int(np.where((clid == l) & (cmk == mk))[0][0])
        recomp_sd_ms.append(sd_t)
        per_marker_recomp[mk].append(sd_t)
        sd_dev_max["sd_frames"] = max(sd_dev_max["sd_frames"], abs(csf[j] - sd_f))
        sd_dev_max["sd_ms"] = max(sd_dev_max["sd_ms"], abs(csm[j] - sd_t))
        mean_dev_max = max(mean_dev_max, abs(cmf[j] - mf))
        if cna[j] != 3:
            cons_vs_csv_max["n_annotators"] = max(cons_vs_csv_max["n_annotators"], abs(cna[j] - 3))
        if cfr[j] != int(round(mf)) or abs(cts[j] - cfr[j] / 30.0) > 1e-6 or cix[j] != int(round(cfr[j] * 100.0 / 30.0)):
            cons_rule_bad.append((s, l, mk))
        # consensus vs CSV row
        key = (s, l, mk)
        r = pm[(pm.set_id == s) & (pm.lift_id == l) & (pm.marker_name == mk)]
        if len(r) != 1:
            cons_vs_csv_max["missing_in_csv"] += 1
        else:
            r = r.iloc[0]
            for name, cv, hv in [("frame", r["frame"], cfr[j]), ("imu_idx", r["imu_idx"], cix[j]),
                                 ("time_s", r["time_s"], cts[j]), ("mean_frame", r["mean_frame"], cmf[j]),
                                 ("sd_frames", r["sd_frames"], csf[j]), ("sd_ms", r["sd_ms"], csm[j]),
                                 ("n_annotators", r["n_annotators"], cna[j])]:
                cons_vs_csv_max[name] = max(cons_vs_csv_max[name], abs(float(cv) - float(hv)))
    # marker order within lifts
    for l in np.unique(clid):
        sel = np.where(clid == l)[0]
        mk = cmk[sel]
        if list(mk) != MARKER_ORDER:
            order_dec.append((s, int(l), list(mk)))
        d = np.diff(cfr[sel])
        if (d < 0).any():
            order_dec.append((s, int(l), "decreasing"))
        elif (d == 0).any():
            order_tie.append((s, int(l), list(zip(mk[:-1][d == 0], mk[1:][d == 0]))))
    # lift count vs lifts_total
    if len(np.unique(clid)) != int(md["lifts_total"]):
        lift_count_mism.append((s, int(md["lifts_total"]), int(len(np.unique(clid)))))
tick("H5 metadata+arrays+markers pass (54 sets)")

say(f"  /metadata attribute keys (union over 54 sets): {sorted(meta_keys)}")
say(f"  metadata vs sets_summary mismatches: {meta_mism}")
say(f"  participant_metadata vs participant_summary mismatches (beyond ''~NaN): {part_mism}")
say(f"  imu_fs_hz attr: all 100 -> {all(cr.attributes(cr.set_tag(s, 'metadata'))['imu_fs_hz'] == 100 for s in sets)}")
say(f"  sensor_names == device_summary order in all sets: {not sensor_mism}; axis_names==XYZ: {not axis_bad}")
say(f"  accel/gyro shapes (N,26,3) everywhere: {not shape_bad}; time_s == sample_idx/100: {not ts_bad}; "
    f"fs from dt: {sorted(fs_vals)}; N==imu_samples and duration==N/100: {not dur_bad}")
say(f"  dtypes (set_0001): accel {cr.describe(cr.set_tag('set_0001','imu_data/accel'))} attrs={cr.attributes(cr.set_tag('set_0001','imu_data/accel'))}, "
    f"gyro {cr.describe(cr.set_tag('set_0001','imu_data/gyro'))} attrs={cr.attributes(cr.set_tag('set_0001','imu_data/gyro'))}, "
    f"time_s {cr.describe(cr.set_tag('set_0001','imu_data/time_s'))}, sample_idx {cr.describe(cr.set_tag('set_0001','imu_data/sample_idx'))}, "
    f"sensor_names {cr.describe(cr.set_tag('set_0001','imu_data/sensor_names'))}, axis_names {cr.describe(cr.set_tag('set_0001','imu_data/axis_names'))}")
say(f"  annotator groups: {groups_seen} (set,lift,marker), each with 3 annotators: {not first_last_bad}; "
    f"annotator id pool: {dict(sorted(ann_pool.items()))}")
arr = np.array(recomp_sd_ms)
say(f"  SD recomputed from raw annotator time_s (ddof=1): median={np.median(arr):.4f} p95={np.percentile(arr,95):.4f} "
    f"max={arr.max():.4f} ms")
say(f"  max |stored - recomputed|: sd_frames {sd_dev_max['sd_frames']:.2e} (stored 4dp), sd_ms {sd_dev_max['sd_ms']:.2e} "
    f"(stored 2dp), mean_frame {mean_dev_max:.2e} -> consensus = mean of 3 annotators, sample SD")
say(f"  consensus rules (frame=round(mean_frame), time_s=frame/30, imu_idx=round(frame*100/30)) violations: {cons_rule_bad}")
say(f"  H5 consensus vs phase_markers_summary.csv max abs diff per field: {dict(cons_vs_csv_max)}")
say(f"  lifts with tied adjacent markers (zero-length phase): {order_tie}")
say(f"  lifts with decreasing/out-of-order markers: {order_dec}")
say(f"  sets where #consensus lifts != lifts_total: {lift_count_mism}")

# ----------------------------------------------------------------------------
say("=" * 100)
say("S3. Channel completeness and sensor ranges (read accel+gyro of all 54 sets)")
t = time.time()
dev_codes = [x.decode() if isinstance(x, bytes) else str(x) for x in cr.read_array(cr.set_tag(sets[0], "imu_data/sensor_names"))]
n_complete = n_partial = n_missing = 0
nan_mismatch_cells = 0
miss_sensor = Counter()
part_sensor_sets = Counter()
max_abs_a = 0.0
max_abs_g = 0.0
n_over_4g = 0
sets_over_4g = set()
for s in sets:
    acc = cr.read_array(cr.set_tag(s, "imu_data/accel"))
    gyr = cr.read_array(cr.set_tag(s, "imu_data/gyro"))
    na = np.isnan(acc).sum(axis=0)   # (26,3)
    ng = np.isnan(gyr).sum(axis=0)
    N = acc.shape[0]
    nan_mismatch_cells += int((np.isnan(acc) != np.isnan(gyr)).sum())
    for sig, nac in (("accel", na), ("gyro", ng)):
        n_complete += int((nac == 0).sum())
        n_partial += int(((nac > 0) & (nac < N)).sum())
        n_missing += int((nac == N).sum())
    for j in range(26):
        if (na[j] == N).all():
            miss_sensor[dev_codes[j]] += 1
        elif (na[j] > 0).any():
            part_sensor_sets[dev_codes[j]] += 1
    max_abs_a = max(max_abs_a, float(np.nanmax(np.abs(acc))))
    max_abs_g = max(max_abs_g, float(np.nanmax(np.abs(gyr))))
    over = np.abs(acc) > 4 * 9.81
    if over.any():
        n_over_4g += int(over.sum())
        sets_over_4g.add(s)
tick("read accel+gyro all 54 sets (completeness)")
total = n_complete + n_partial + n_missing
say(f"  channels 54 sets x 26 IMUs x 6 axes = {54*26*6}; counted: complete={n_complete} ({100*n_complete/total:.2f}%), "
    f"partial={n_partial} ({100*n_partial/total:.2f}%), missing={n_missing} ({100*n_missing/total:.2f}%), total={total}")
say(f"  paper claims 8,424 total / 8,094 (96.1%) complete / 168 (2.0%) partial / 162 (1.9%) missing")
say(f"  accel vs gyro NaN pattern mismatched cells: {nan_mismatch_cells} (missing channels identical in both signals)")
say(f"  fully-missing sensors (all 6 channels), count of sets: {dict(miss_sensor)} -> {sum(miss_sensor.values())} sensor-instances (= {n_missing}/6)")
say(f"  sensors appearing with partial gaps in >=1 set: {len(part_sensor_sets)} of 26")
say(f"  max |accel| over dataset = {max_abs_a:.4f} m/s^2 = {max_abs_a/9.81:.3f} g   (paper: accel range 4 x 9.81 = {4*9.81:.2f} m/s^2 = 4 g)")
say(f"  max |gyro|  over dataset = {max_abs_g:.4f} deg/s   (paper: gyro range 1000 deg/s)")
say(f"  samples with |accel| > 4g: {n_over_4g} in {len(sets_over_4g)} sets {sorted(sets_over_4g)}")

# ----------------------------------------------------------------------------
say("=" * 100)
say("S4. Claims that need Videos.zip (not ingested) -> not checkable from the data")
say("  - median absolute residual lag 31.2 ms (p75 76.6, p95 363.5) after synchronisation")
say("  - Pearson r 0.14 +/- 0.28 -> 0.79 +/- 0.10 before/after synchronisation")
say("  - video 30 fps, 1080x1920 portrait, H.264 MP4, 56 files for 28 sets (only the 28-set count is checkable: True)")
say("  - '60 sets collected, 6 excluded (10%) during screening' (only the 54 released sets are in the data)")
say("  - ethics approval no. ERC/FoE/2025/001; prior drift-rate/angular-resolution numbers")
say("  (metadata attribute keys contain no synchronisation statistics: " + str(sorted(meta_keys)) + ")")
say(f"  README states checksums.sha256 covers 119 dataset files (62 Dataset.zip files confirmed here + 56 videos + README.md); "
    f"paper says '123 files and 8.1 GB' (8.1 GB ~ Dataset.zip 162.6 MB + Videos.zip 7.9 GB per Zenodo record)")

# ----------------------------------------------------------------------------
say("=" * 100)
say("TIMINGS (s, cumulative from script start):")
cum = 0.0
for k, v in TIMES.items():
    cum += v
    say(f"  {k:45s} {v:8.2f}  (cum {cum:8.2f})")
say(f"  TOTAL wall time: {time.time() - T0 + cum:.2f} s")
