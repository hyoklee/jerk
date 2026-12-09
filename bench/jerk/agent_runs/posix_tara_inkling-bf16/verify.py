#!/usr/bin/env python3
"""verify.py - Compute dataset statistics from MM-CleanJerk data."""
import time, os, sys, glob
sys.path.insert(0, os.getcwd())

# Timing
start_time = time.time()

import h5py, numpy as np, pandas as pd

dataset_dir = "/tmp/dataset_work"
sets_dir = os.path.join(dataset_dir, "sets")

# ================================================================
# 1. Load CSV summaries
# ================================================================
sets_df = pd.read_csv(os.path.join(dataset_dir, "sets_summary.csv"), dtype=str)
participants_df = pd.read_csv(os.path.join(dataset_dir, "participant_summary.csv"), dtype=str)
phase_df = pd.read_csv(os.path.join(dataset_dir, "phase_markers_summary.csv"), dtype=str)
device_df = pd.read_csv(os.path.join(dataset_dir, "device_summary.csv"), dtype=str)

# ================================================================
# 2. Basic counts (from CSV)
# ================================================================
n_sets_csv = len(sets_df)
n_participants_csv = len(participants_df)
n_video_available = int(sets_df["reference_video_available"].str.lower().map({"true":True,"false":False}).sum())

# Count total lifts from CSV
lifts_from_sets = sets_df["lifts_total"].astype(int).sum()

# Count phases from CSV (each row = 1 phase marker instance)
n_marker_instances_csv = len(phase_df)

print("=" * 60)
print("BASIC COUNTS FROM CSV")
print(f"  Sets: {n_sets_csv}")
print(f"  Participants: {n_participants_csv}")
print(f"  Video sets available: {n_video_available} (expected 28 from paper)")
print(f"  Total lifts from set summaries: {lifts_from_sets}")
print(f"  Phase marker instances in phase_markers_summary.csv: {n_marker_instances_csv} (paper: 2952)")

# ================================================================
# 3. Per-set analysis from HDF5 files
# ================================================================
set_files = sorted(glob.glob(os.path.join(sets_dir, "*.h5")))
n_set_files = len(set_files)

# Count actual lifts from HDF5 consensus data
h5_lift_ids_all = {}
h5_set_lifts = {}
h5_set_samples = {}
channel_stats = {"complete":0, "partial":0, "missing":0, "total":0}

for path in set_files:
    set_id = os.path.basename(path).replace(".h5", "")
    f = h5py.File(path, "r")
    
    # Actual lifts from consensus phase markers
    if "phase_markers/consensus/lift_id" in f:
        lift_ids = f["phase_markers/consensus/lift_id"][:]
        actual_lifts = len(set(lift_ids))
    else:
        actual_lifts = 0
    h5_set_lifts[set_id] = actual_lifts
    
    # IMU sample count
    accel = f["imu_data/accel"]
    n_samples = accel.shape[0]
    h5_set_samples[set_id] = n_samples
    
    # Channel completeness statistics: 26 sensors × 3 axes = 78 axis-channels per measurement type
    # For accel: (N, 26, 3) -> 26*3 = 78 axis-channels
    # For gyro: same 78 axis-channels
    # Each axis-channel = all samples along axis 0 for that sensor/axis
    # Paper says: 54 × 26 × 6 = 8,424 channels (26 sensors × 6 = accel(3)+gyro(3))
    # So one "channel" = one axis measurement (either accel or gyro) across all samples
    
    for data_key in ["accel", "gyro"]:
        data = f["imu_data/" + data_key]
        # data shape = (N, 26, 3)
        # Each (sensor, axis) = a channel = N values along first dim
        N, S, A = data.shape
        for s in range(S):
            for a in range(A):
                channel_stats["total"] += 1
                values = data[:, s, a]
                nan_count = np.sum(np.isnan(values))
                total = len(values)
                if nan_count == 0:
                    channel_stats["complete"] += 1
                elif nan_count == total:
                    channel_stats["missing"] += 1
                else:
                    channel_stats["partial"] += 1
    f.close()

n_actual_lifts_total = sum(h5_set_lifts.values())

# Compare CSV lifts vs HDF5 lifts
lift_mismatches = []
for _, row in sets_df.iterrows():
    sid = row["set_id"]
    csv_l = int(row["lifts_total"])
    h5_l = h5_set_lifts.get(sid, None)
    if h5_l is not None and csv_l != h5_l:
        lift_mismatches.append((sid, csv_l, h5_l))

print(f"  Actual HDF5 set files: {n_set_files}")
print(f"  Actual lifts from HDF5 consensus: {n_actual_lifts_total} (CSV said: {lifts_from_sets})")
print(f"  Lift count mismatches (set_id, csv, hdf5): {lift_mismatches}")
print(f"  IMU sample counts per set (from HDF5): {h5_set_samples}")

# ================================================================
# 4. Channel completeness statistics
# ================================================================
total_ch = channel_stats["total"]
print(f"  Channel completeness: complete={channel_stats['complete']}, partial={channel_stats['partial']}, missing={channel_stats['missing']}, total={total_ch}")
if total_ch > 0:
    print(f"    Complete %: {channel_stats['complete']/total_ch*100:.1f}%")
    print(f"    Partial %: {channel_stats['partial']/total_ch*100:.1f}%")
    print(f"    Missing %: {channel_stats['missing']/total_ch*100:.1f}%")
# Paper claims: 8,424 channels (54*26*6=8424) - let's verify
expected_total_channels = 54 * 26 * 6
print(f"    Expected total channels (54*26*6): {expected_total_channels}")

# ================================================================
# 5. Inter-annotator agreement from phase_markers_summary.csv
# ================================================================
phase_df["sd_ms"] = phase_df["sd_ms"].astype(float)
phase_df["n_annotators"] = phase_df["n_annotators"].astype(int)

# Overall statistics
median_sd = phase_df["sd_ms"].median()
mean_sd = phase_df["sd_ms"].mean()
pct_95_sd = phase_df["sd_ms"].quantile(0.95)
max_sd = phase_df["sd_ms"].max()

# Per-marker statistics
per_marker = phase_df.groupby("marker_name")["sd_ms"].agg(["median","mean","max", lambda x: x.quantile(0.95)]).rename(columns={"<lambda_0>":"pct95"})

print(f"\nINTER-ANNOTATOR AGREEMENT (from phase_markers_summary.csv):")
print(f"  Total instances: {len(phase_df)}")
print(f"  Median SD (ms): {median_sd:.1f}")
print(f"  Mean SD (ms): {mean_sd:.1f}")
print(f"  95th pct SD (ms): {pct_95_sd:.1f}")
print(f"  Max SD (ms): {max_sd:.1f}")
print(f"  Per-marker median SD (ms):")
for marker in sorted(per_marker.index):
    row = per_marker.loc[marker]
    print(f"    {marker:20s}: median={row['median']:6.1f}, 95pct={row["pct95"]:6.1f}, max={row['max']:6.1f}")

# ================================================================
# 6. Phase marker counts from HDF5
# ================================================================
# Count marker instances from HDF5 (each set has 12 markers × lifts)
h5_marker_total = 0
h5_lifts_with_all_12 = 0
for path in set_files:
    f = h5py.File(path, "r")
    lift_ids = set(f["phase_markers/consensus/lift_id"][:])
    h5_marker_total += len(lift_ids) * 12  # approximate
    f.close()
# More accurate: read all consensus rows
h5_consensus_rows = 0
for path in set_files:
    f = h5py.File(path, "r")
    if "phase_markers/consensus/marker_name" in f:
        rows = len(f["phase_markers/consensus/marker_name"][:])
        h5_consensus_rows += rows
    f.close()
print(f"\nPHASE MARKERS FROM HDF5:")
print(f"  Consensus rows across all sets: {h5_consensus_rows}")
# Check all 12 markers present per lift
all_markers = set()
for path in set_files:
    f = h5py.File(path, "r")
    markers = set(f["phase_markers/consensus/marker_name"][:])
    all_markers.update(markers)
    f.close()
print(f"  Unique markers in HDF5: {sorted([m.decode() if isinstance(m, bytes) else m for m in all_markers])}")
print(f"  Number of unique markers: {len(all_markers)} (expected 12)")

# ================================================================
# 7. Barbell load statistics
# ================================================================
loads = sets_df["load_kg"].astype(float)
print(f"\nBARBELL LOADS:")
print(f"  Loads: {sorted(loads.unique())}")
print(f"  Load distribution (kg -> count):")
for load in sorted(loads.unique()):
    count = (loads == load).sum()
    print(f"    {load}: {count} sets")

# ================================================================
# 8. Participant statistics
# ================================================================
print(f"\nPARTICIPANT STATISTICS (from CSV):")
participants_df["sex"] = participants_df["sex"].fillna("")
participants_df["experience_years"] = participants_df["experience_years"].astype(float)
participants_df["best_weight_kg"] = pd.to_numeric(participants_df["best_weight_kg"], errors="coerce")
print(f"  Sex distribution: M={sum(participants_df['sex']=='M')}, F={sum(participants_df['sex']=='F')}")
print(f"  Age range: {participants_df['age_years'].astype(int).min()} - {participants_df['age_years'].astype(int).max()}")
print(f"  Experience (years): min={participants_df['experience_years'].min()}, max={participants_df['experience_years'].max()}, mean={participants_df['experience_years'].mean():.2f}")

# ================================================================
# 9. Set-level duration check
# ================================================================
sets_df["duration_s"] = sets_df["duration_s"].astype(float)
sets_df["imu_samples"] = sets_df["imu_samples"].astype(int)
sets_df["load_kg"] = sets_df["load_kg"].astype(float)
print(f"\nSET DURATION CHECK:")
sets_df["computed_duration"] = sets_df["imu_samples"] / 100.0
mismatched_dur = sets_df[abs(sets_df["duration_s"] - sets_df["computed_duration"]) > 0.01]
print(f"  Duration mismatches (duration_s vs samples/100): {len(mismatched_dur)}")
if len(mismatched_dur) > 0:
    for _, row in mismatched_dur.iterrows():
        print(f"    {row['set_id']}: csv={row['duration_s']:.2f}, computed={row['computed_duration']:.2f}, samples={row['imu_samples']}")
else:
    print("    All durations match sample count / 100.")

# ================================================================
# 10. Video availability vs actual files
# ================================================================
print(f"\nVIDEO AVAILABILITY:")
video_dir = os.path.join(dataset_dir, "videos")
if os.path.exists(video_dir):
    video_files = glob.glob(os.path.join(video_dir, "*"))
    print(f"  Video files found in dataset: {len(video_files)}")
else:
    print(f"  Video directory does NOT exist in dataset (expected - Videos.zip not available)")

# ================================================================
# 11. Synchronisation metrics from CSV (if present)
# ================================================================
# The phase_markers_summary includes mean_frame, but synchronisation stats are reported in text
# We can check the correlation improvement claim by computing from video/IMU if needed,
# but the paper reports aggregate statistics not per-row.

# ================================================================
# 12. Timing report
# ================================================================
elapsed = time.time() - start_time
print(f"\nDATA READING TIME: {elapsed:.2f} seconds ({elapsed/60:.2f} minutes)")

# ================================================================
# Save key numbers to file for reference
# ================================================================
results_path = "/lus/flare/projects/IOWarp/hyoklee/jerk/agent_runs/posix_tara_inkling-bf16/results_numbers.txt"
with open(results_path, "w") as out:
    out.write(f"Sets: {n_set_files}\n")
    out.write(f"Participants: {n_participants_csv}\n")
    out.write(f"Video sets available: {n_video_available}\n")
    out.write(f"Total lifts (CSV): {lifts_from_sets}\n")
    out.write(f"Total lifts (HDF5 consensus): {n_actual_lifts_total}\n")
    out.write(f"Lift mismatches: {lift_mismatches}\n")
    out.write(f"Phase marker instances (CSV): {n_marker_instances_csv}\n")
    out.write(f"Phase marker instances (HDF5 consensus): {h5_consensus_rows}\n")
    out.write(f"Median inter-annotator SD (ms): {median_sd:.2f}\n")
    out.write(f"95th pct SD (ms): {pct_95_sd:.2f}\n")
    out.write(f"Max SD (ms): {max_sd:.2f}\n")
    out.write(f"Total channels (accel+gyro axes): {total_ch}\n")
    out.write(f"Complete %: {channel_stats['complete']/total_ch*100:.2f}\n")
    out.write(f"Partial %: {channel_stats['partial']/total_ch*100:.2f}\n")
    out.write(f"Missing %: {channel_stats['missing']/total_ch*100:.2f}\n")
    out.write(f"Data reading time (s): {elapsed:.2f}\n")

print(f"\nResults saved to {results_path}")
