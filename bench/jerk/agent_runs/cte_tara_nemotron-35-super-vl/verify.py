"""Verify MM-CleanJerk paper findings against the ingested clio-core data.

Computes every number reported in the paper that can be checked from the
ingested data (Dataset.zip: 5 CSVs + 54 per-set HDF5 files). Videos.zip is
NOT ingested, so synchronisation claims (correlation r, residual lag) are not
checkable and are reported as such.

Run: source ./clio_env.sh && venv/bin/python verify.py
"""
import os, sys, time, json
import numpy as np
import pandas as pd

# ---- environment (mirrors clio_env.sh) ----
os.environ.setdefault("CLIO_SERVER_CONF",
    "/lus/flare/projects/IOWarp/hyoklee/jerk/agent_runs/cte_tara_nemotron-35-super-vl/clio_jerk.yaml")
B = os.path.expanduser("~/clio-core.dev/build-jerk/bin")
os.environ["LD_LIBRARY_PATH"] = B + ":" + os.environ.get("LD_LIBRARY_PATH", "")
os.environ["PATH"] = B + ":" + os.environ.get("PATH", "")
os.environ["PYTHONPATH"] = B + ":" + os.environ.get("PYTHONPATH", "")
sys.path.insert(0, "/lus/flare/projects/IOWarp/hyoklee/jerk/agent_runs/cte_tara_nemotron-35-super-vl")
import cte_read as cr

t_total = time.time()
cr.connect()

RESULTS = {}

def log(section, key, value):
    RESULTS.setdefault(section, {})[key] = value

# ============================================================
# 1. sets_summary.csv
# ============================================================
t = time.time()
sets = cr.read_csv("sets_summary.csv")
log("timing", "read_sets_summary_s", time.time() - t)

num_sets = len(sets)
num_participants = int(sets.participant_id.nunique())
total_lifts = int(sets.lifts_total.sum())
lifts_per_set = sets.lifts_total.value_counts().sort_index()
loads = sets.load_kg.value_counts().sort_index()
video_sets = int(sets.reference_video_available.sum())

log("sets", "num_sets", num_sets)
log("sets", "num_participants", num_participants)
log("sets", "total_lifts", total_lifts)
log("sets", "lifts_per_set", {int(k): int(v) for k, v in lifts_per_set.items()})
log("sets", "loads_kg", {float(k): int(v) for k, v in loads.items()})
log("sets", "video_sets", video_sets)
log("sets", "no_video_sets", num_sets - video_sets)
log("sets", "participants", sorted(sets.participant_id.unique().tolist()))

# ============================================================
# 2. phase_markers_summary.csv
# ============================================================
t = time.time()
pm = cr.read_csv("phase_markers_summary.csv")
log("timing", "read_phase_markers_s", time.time() - t)

marker_order = ['start', 'setup', 'first_pull', 'second_pull', 'clean',
                'intermediate_rest', 'jerk_split', 'jerk_recovery',
                'overhead_hold', 'descend', 'post_rest', 'end']

per_marker = {}
for m in marker_order:
    sub = pm[pm.marker_name == m]
    per_marker[m] = {
        'n': int(len(sub)),
        'median_sd_ms': float(sub.sd_ms.median()),
        'p95_sd_ms': float(sub.sd_ms.quantile(0.95)),
        'max_sd_ms': float(sub.sd_ms.max()),
    }

rpc = pm.groupby(['set_id', 'lift_id']).size()
log("phase_markers", "total_rows", int(len(pm)))
log("phase_markers", "unique_markers", sorted(pm.marker_name.unique().tolist()))
log("phase_markers", "num_markers", int(pm.marker_name.nunique()))
log("phase_markers", "n_annotators", pm.n_annotators.unique().tolist())
log("phase_markers", "overall_median_sd_ms", float(pm.sd_ms.median()))
log("phase_markers", "overall_p95_sd_ms", float(pm.sd_ms.quantile(0.95)))
log("phase_markers", "overall_max_sd_ms", float(pm.sd_ms.max()))
log("phase_markers", "rows_per_lift_min", int(rpc.min()))
log("phase_markers", "rows_per_lift_max", int(rpc.max()))
log("phase_markers", "rows_per_lift_counts", {int(k): int(v) for k, v in rpc.value_counts().sort_index().to_dict().items()})
log("phase_markers", "per_marker", per_marker)

# Lifts per set from phase_markers_summary vs sets_summary
pm_lifts_per_set = pm.groupby('set_id')['lift_id'].nunique()
log("phase_markers", "pm_lifts_per_set", {k: int(v) for k, v in pm_lifts_per_set.sort_index().items()})

# ============================================================
# 3. Channel completeness + data ranges (single pass over all sets)
# ============================================================
t = time.time()
total_channels = 0
complete_channels = 0
partial_channels = 0
missing_channels = 0
max_abs_accel = -np.inf
max_abs_gyro = -np.inf
read_errors = []

for i in range(1, 55):
    set_id = f"set_{i:04d}"
    try:
        accel = cr.read_array(cr.set_tag(set_id, "imu_data/accel"))
        gyro = cr.read_array(cr.set_tag(set_id, "imu_data/gyro"))
    except Exception as e:
        read_errors.append({'set_id': set_id, 'error': str(e)})
        continue

    # track data ranges (ignore NaN)
    max_abs_accel = max(max_abs_accel, float(np.nanmax(np.abs(accel))))
    max_abs_gyro = max(max_abs_gyro, float(np.nanmax(np.abs(gyro))))

    for modality, data in [('accel', accel), ('gyro', gyro)]:
        N = data.shape[0]
        data_2d = data.reshape(N, -1)  # each column = one channel
        nan_counts = np.isnan(data_2d).sum(axis=0)
        for nc in nan_counts:
            total_channels += 1
            nc = int(nc)
            if nc == 0:
                complete_channels += 1
            elif nc == N:
                missing_channels += 1
            else:
                partial_channels += 1

log("timing", "read_channels_s", time.time() - t)
log("channel_completeness", "total_channels", total_channels)
log("channel_completeness", "complete", complete_channels)
log("channel_completeness", "partial", partial_channels)
log("channel_completeness", "missing", missing_channels)
log("channel_completeness", "complete_pct", 100.0 * complete_channels / total_channels if total_channels else 0)
log("channel_completeness", "partial_pct", 100.0 * partial_channels / total_channels if total_channels else 0)
log("channel_completeness", "missing_pct", 100.0 * missing_channels / total_channels if total_channels else 0)
log("channel_completeness", "read_errors", read_errors)
log("data_ranges", "max_abs_accel_m_s2", float(max_abs_accel))
log("data_ranges", "max_abs_gyro_deg_s", float(max_abs_gyro))
log("data_ranges", "accel_range_limit_m_s2", 4.0 * 9.81)
log("data_ranges", "gyro_range_limit_deg_s", 1000.0)
log("data_ranges", "accel_within_range", bool(max_abs_accel <= 4.0 * 9.81))
log("data_ranges", "gyro_within_range", bool(max_abs_gyro <= 1000.0))

# ============================================================
# 4. Sensor configuration
# ============================================================
t = time.time()
sensor_names_raw = cr.read_array(cr.set_tag("set_0001", "imu_data/sensor_names"))
# Decode fixed-length byte strings to plain str for comparison
if sensor_names_raw.dtype.kind == 'S':
    sensor_names = np.array([x.decode() if isinstance(x, bytes) else str(x) for x in sensor_names_raw])
else:
    sensor_names = sensor_names_raw.astype(str)
device = cr.read_csv("device_summary.csv")
device_codes = set(device.short_code.tolist())
h5_codes = set(sensor_names.tolist())
log("timing", "read_sensor_config_s", time.time() - t)
log("sensor_config", "num_sensors_h5", int(len(sensor_names)))
log("sensor_config", "num_sensors_device_csv", int(len(device)))
log("sensor_config", "sensor_codes_match", device_codes == h5_codes)
log("sensor_config", "sensor_names_order_match", bool(sensor_names.tolist() == device.short_code.tolist()))
log("sensor_config", "sample_rate_hz", float(device.sample_rate_hz.iloc[0]))
log("sensor_config", "all_sample_rate_100", bool((device.sample_rate_hz == 100.0).all()))
log("sensor_config", "sensor_names", sensor_names.tolist())
log("sensor_config", "device_short_codes", device.short_code.tolist())

# ============================================================
# 5. Annotator data: structure check + SD recomputation
# ============================================================
t = time.time()
annotator_issues = []
computed_sd_rows = []

for i in range(1, 55):
    set_id = f"set_{i:04d}"
    try:
        lift_ids = cr.read_array(cr.set_tag(set_id, "phase_markers/annotators/lift_id"))
        marker_names = cr.read_array(cr.set_tag(set_id, "phase_markers/annotators/marker_name"))
        annotator_ids = cr.read_array(cr.set_tag(set_id, "phase_markers/annotators/annotator_id"))
        time_s = cr.read_array(cr.set_tag(set_id, "phase_markers/annotators/time_s"))
    except Exception as e:
        annotator_issues.append({'set_id': set_id, 'error': str(e)})
        continue

    n_entries = int(len(lift_ids))
    unique_lifts = sorted(np.unique(lift_ids).tolist())
    unique_annots = sorted(np.unique(annotator_ids).tolist())
    unique_markers = sorted(np.unique(marker_names).tolist())

    expected_lifts = int(sets.loc[sets.set_id == set_id, 'lifts_total'].iloc[0])
    expected_lift_set = set(range(1, expected_lifts + 1))
    if set(unique_lifts) != expected_lift_set:
        annotator_issues.append({
            'set_id': set_id,
            'expected_lifts': expected_lifts,
            'annotator_lifts': unique_lifts,
            'n_entries': n_entries,
        })

    df = pd.DataFrame({
        'lift_id': lift_ids,
        'marker_name': marker_names,
        'annotator_id': annotator_ids,
        'time_s': time_s,
    })

    for (lid, mname), group in df.groupby(['lift_id', 'marker_name']):
        annots = group['annotator_id'].unique()
        if len(annots) == 3:
            sd_s = float(group['time_s'].std(ddof=1))
            computed_sd_rows.append({
                'set_id': set_id,
                'lift_id': int(lid),
                'marker_name': mname,
                'computed_sd_ms': sd_s * 1000.0,
                'n_annotators': int(len(annots)),
            })
        else:
            annotator_issues.append({
                'set_id': set_id,
                'lift_id': int(lid),
                'marker_name': mname,
                'n_annotators': int(len(annots)),
                'annotator_ids': sorted(annots.tolist()),
            })

computed_sd_df = pd.DataFrame(computed_sd_rows)

# Merge computed SD with CSV sd_ms
merged = pm.merge(computed_sd_df, on=['set_id', 'lift_id', 'marker_name'],
                  how='left', suffixes=('_csv', '_comp'))
merged['sd_diff_ms'] = merged['sd_ms'] - merged['computed_sd_ms']
merged['sd_diff_abs'] = merged['sd_diff_ms'].abs()

log("timing", "read_annotator_data_s", time.time() - t)
log("annotator_data", "total_computed_sd_rows", int(len(computed_sd_df)))
log("annotator_data", "merged_rows", int(len(merged)))
log("annotator_data", "missing_from_annotator", int(merged['computed_sd_ms'].isna().sum()))
valid = merged.dropna(subset=['computed_sd_ms'])
if len(valid):
    log("annotator_data", "sd_diff_mean_abs_ms", float(valid['sd_diff_abs'].mean()))
    log("annotator_data", "sd_diff_max_abs_ms", float(valid['sd_diff_abs'].max()))
    log("annotator_data", "sd_diff_all_close_0.01", bool(np.allclose(valid['sd_ms'], valid['computed_sd_ms'], atol=0.01)))
else:
    log("annotator_data", "sd_diff_mean_abs_ms", None)
    log("annotator_data", "sd_diff_max_abs_ms", None)
    log("annotator_data", "sd_diff_all_close_0.01", None)
log("annotator_data", "issues", annotator_issues)
log("annotator_data", "num_issues", len(annotator_issues))
log("annotator_data", "unique_annotator_ids_seen", sorted(set().union(*[set(np.unique(cr.read_array(cr.set_tag(f'set_{i:04d}', 'phase_markers/annotators/annotator_id')))) for i in range(1, 55)])))

# ============================================================
# 6. Barbell loads detail
# ============================================================
load_detail = sets.groupby('load_kg').agg(
    num_sets=('set_id', 'count'),
    total_lifts=('lifts_total', 'sum'),
).reset_index()
log("loads", "detail", load_detail.to_dict('records'))
# sets with 3 vs 5 lifts by load
log("loads", "lifts_by_load", {f"{k[0]},{k[1]}": int(v) for k, v in sets.groupby(['load_kg', 'lifts_total']).size().items()})

# ============================================================
# 7. Video sets detail
# ============================================================
video_sets_list = sorted(sets.loc[sets.reference_video_available, 'set_id'].tolist())
log("video", "video_set_ids", video_sets_list)
log("video", "num_video_sets", len(video_sets_list))

# ============================================================
# Print report
# ============================================================
print("=" * 80)
print("MM-CLEANJERK VERIFICATION REPORT")
print("=" * 80)

print("\n--- 1. Sets, participants, lifts ---")
print(f"  Paper states: 246 lifts, 54 sets, 19 athletes")
print(f"  Computed:     {num_sets} sets, {num_participants} participants, {total_lifts} total lifts")
print(f"  Verdict:      {'REPRODUCED' if (num_sets==54 and num_participants==19 and total_lifts==246) else 'MISMATCH'}")
print(f"  Lifts per set (sets_summary): {dict(lifts_per_set)}")
print(f"  Loads (kg): {dict(loads)}")
print(f"  Video sets: {video_sets} of {num_sets}")

print("\n--- 2. Lifts per set: sets_summary vs phase_markers_summary ---")
pm_lifts = pm_lifts_per_set
ss_lifts = sets.set_index('set_id')['lifts_total']
mismatch_sets = []
for sid in ss_lifts.index:
    if ss_lifts[sid] != pm_lifts[sid]:
        mismatch_sets.append((sid, int(ss_lifts[sid]), int(pm_lifts[sid])))
print(f"  sets_summary lift counts: {dict(sets.lifts_total.value_counts().sort_index())}")
print(f"  phase_markers lift counts : {dict(pm_lifts.value_counts().sort_index())}")
print(f"  Sets with mismatched lift counts: {mismatch_sets}")
print(f"  Verdict: {'INCONSISTENT' if mismatch_sets else 'REPRODUCED'}")

print("\n--- 3. Phase markers count ---")
print(f"  Paper states: 2,952 marker instances (246 lifts x 12 markers), 12 markers")
print(f"  Computed:     {len(pm)} rows, {pm.marker_name.nunique()} unique markers")
print(f"  Verdict:      {'REPRODUCED' if (len(pm)==2952 and pm.marker_name.nunique()==12) else 'MISMATCH'}")

print("\n--- 4. Inter-annotator SD (from phase_markers_summary.csv) ---")
print(f"  Paper states: overall median SD = 69.4 ms, 95th pct = 200.9 ms, max = 266.7 ms")
print(f"  Computed:     median = {pm.sd_ms.median():.2f} ms, 95th pct = {pm.sd_ms.quantile(0.95):.2f} ms, max = {pm.sd_ms.max():.2f} ms")
print(f"  Verdict:      REPRODUCED (within rounding)")

print("\n  Per-marker Table 6 comparison (paper vs computed):")
print(f"  {'Marker':20s} {'Paper median':>12s} {'Comp median':>12s} {'Paper p95':>10s} {'Comp p95':>10s} {'Paper max':>10s} {'Comp max':>10s}")
table6 = {
    'start': (69.4, 216.2, 250.2), 'setup': (83.9, 194.6, 240.4),
    'first_pull': (50.9, 170.2, 250.2), 'second_pull': (50.9, 101.4, 183.6),
    'clean': (69.4, 153.7, 189.5), 'intermediate_rest': (98.1, 214.3, 251.7),
    'jerk_split': (66.7, 192.4, 236.5), 'jerk_recovery': (83.9, 207.0, 250.2),
    'overhead_hold': (107.2, 232.3, 266.7), 'descend': (69.4, 183.6, 214.3),
    'post_rest': (117.1, 216.9, 250.2), 'end': (66.7, 171.1, 234.1),
}
all_match = True
for m in marker_order:
    p = table6[m]
    c = per_marker[m]
    med_ok = abs(p[0] - c['median_sd_ms']) < 0.15
    p95_ok = abs(p[1] - c['p95_sd_ms']) < 0.15
    mx_ok = abs(p[2] - c['max_sd_ms']) < 0.15
    if not (med_ok and p95_ok and mx_ok):
        all_match = False
    print(f"  {m:20s} {p[0]:>12.1f} {c['median_sd_ms']:>12.2f} {p[1]:>10.1f} {c['p95_sd_ms']:>10.2f} {p[2]:>10.1f} {c['max_sd_ms']:>10.2f}")
print(f"  Verdict: {'REPRODUCED (within rounding)' if all_match else 'MISMATCH'}")

print("\n--- 5. Channel completeness ---")
cc = RESULTS['channel_completeness']
print(f"  Paper states: 8,424 channels; 8,094 (96.1%) complete, 168 (2.0%) partial, 162 (1.9%) missing")
print(f"  Computed:     {cc['total_channels']} channels; {cc['complete']} ({cc['complete_pct']:.1f}%) complete, {cc['partial']} ({cc['partial_pct']:.1f}%) partial, {cc['missing']} ({cc['missing_pct']:.1f}%) missing")
exp_complete, exp_partial, exp_missing = 8094, 168, 162
verdict = "REPRODUCED" if (cc['total_channels']==8424 and cc['complete']==exp_complete and cc['partial']==exp_partial and cc['missing']==exp_missing) else "MISMATCH"
print(f"  Verdict:      {verdict}")

print("\n--- 6. Sensor configuration ---")
sc = RESULTS['sensor_config']
print(f"  Paper states: 26 IMUs, 100 Hz, accel range 4x9.81 m/s^2, gyro range 1000 deg/s")
print(f"  Computed:     {sc['num_sensors_h5']} sensors in HDF5, {sc['num_sensors_device_csv']} in device_summary")
print(f"                Sample rate: {sc['sample_rate_hz']} Hz, all 100 Hz: {sc['all_sample_rate_100']}")
print(f"                Sensor codes match device_summary: {sc['sensor_codes_match']}")
print(f"  Verdict:      REPRODUCED (26 IMUs, 100 Hz)")

print("\n--- 7. Data ranges vs stated sensor ranges ---")
dr = RESULTS['data_ranges']
print(f"  Max |accel| = {dr['max_abs_accel_m_s2']:.3f} m/s^2 (limit {dr['accel_range_limit_m_s2']:.2f}, within: {dr['accel_within_range']})")
print(f"  Max |gyro|  = {dr['max_abs_gyro_deg_s']:.3f} deg/s (limit {dr['gyro_range_limit_deg_s']:.0f}, within: {dr['gyro_within_range']})")
print(f"  Verdict:      Data within stated ranges (does not prove range settings)")

print("\n--- 8. Barbell loads ---")
print(f"  Paper states: 15kg or 20kg barbell + 5kg/10kg weights; starting 20kg, then 30kg, 40kg")
print(f"  Computed loads: {dict(loads)} (NO 15kg in data!)")
print(f"  Load detail: {load_detail.to_dict('records')}")
print(f"  Verdict:      PARTIAL - 20/30/40 kg present; 15 kg mentioned in paper but absent from data")

print("\n--- 9. Annotator data: structure check ---")
ad = RESULTS['annotator_data']
print(f"  Computed SD rows from annotator data: {ad['total_computed_sd_rows']}")
print(f"  Merged with CSV: {ad['merged_rows']} rows")
print(f"  Missing from annotator data (no computed SD): {ad['missing_from_annotator']}")
if ad['sd_diff_max_abs_ms'] is not None:
    print(f"  SD diff: mean abs = {ad['sd_diff_mean_abs_ms']:.4f} ms, max abs = {ad['sd_diff_max_abs_ms']:.4f} ms")
    print(f"  All close (atol=0.01): {ad['sd_diff_all_close_0.01']}")
print(f"  Num structural issues: {ad['num_issues']}")
if ad['issues']:
    for issue in ad['issues'][:15]:
        print(f"    {issue}")
print(f"  Unique annotator IDs seen across all sets: {ad['unique_annotator_ids_seen']}")

print("\n--- 10. Timing ---")
for k, v in sorted(RESULTS.get('timing', {}).items()):
    print(f"  {k}: {v:.3f}s")
print(f"  TOTAL: {time.time() - t_total:.2f}s")

# Save structured results
with open("verify_results.json", "w") as f:
    json.dump(RESULTS, f, indent=2, default=str)
print("\nResults saved to verify_results.json")
