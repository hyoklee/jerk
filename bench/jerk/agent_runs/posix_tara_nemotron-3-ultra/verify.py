#!/usr/bin/env python
"""
Verification script for MM-CleanJerk dataset.
Computes all key findings from the paper and compares them with the actual data.
"""

import time
import h5py
import numpy as np
import pandas as pd
from pathlib import Path
from collections import defaultdict

# Start timing
start_time = time.time()

# Load summary tables
print("Loading summary tables...")
participant_summary = pd.read_csv("participant_summary.csv", encoding="utf-8-sig")
participant_summary.columns = [str(c).strip() for c in participant_summary.columns]

sets_summary = pd.read_csv("sets_summary.csv", encoding="utf-8-sig")
sets_summary.columns = [str(c).strip() for c in sets_summary.columns]

device_summary = pd.read_csv("device_summary.csv", encoding="utf-8-sig")
device_summary.columns = [str(c).strip() for c in device_summary.columns]

phase_markers_summary = pd.read_csv("phase_markers_summary.csv", encoding="utf-8-sig")
phase_markers_summary.columns = [str(c).strip() for c in phase_markers_summary.columns]

# ============================================================
# FINDING 1: Number of sets, participants, lifts, phase markers
# ============================================================
print("\n=== FINDING 1: Dataset counts ===")
n_sets = len(sets_summary)
n_participants = len(participant_summary)
n_lifts = sets_summary['lifts_total'].sum()
n_phase_marker_instances = len(phase_markers_summary)

print(f"Number of sets: {n_sets} (paper claims: 54)")
print(f"Number of participants: {n_participants} (paper claims: 19)")
print(f"Total lifts: {n_lifts} (paper claims: 246)")
print(f"Phase marker instances (rows in phase_markers_summary): {n_phase_marker_instances} (paper claims: 2,952 = 246 lifts × 12 markers)")

# Verify 246 lifts × 12 markers = 2952
expected_marker_instances = 246 * 12
print(f"Expected marker instances (246 × 12): {expected_marker_instances}")

# ============================================================
# FINDING 2: Channel completeness statistics
# ============================================================
print("\n=== FINDING 2: Channel completeness ===")
# Paper says: 54 × 26 × 6 = 8,424 individual sensor-axis channels
# 8,094 (96.1%) complete, 168 (2.0%) partial gaps, 162 (1.9%) completely missing

sets_dir = Path("sets")
h5_files = sorted(sets_dir.glob("*.h5"))
print(f"Number of HDF5 files found: {len(h5_files)}")

total_channels = 0
complete_channels = 0
partial_channels = 0
missing_channels = 0

# Sensor names from device summary (26 sensors × 6 axes = 156 channels per set)
sensor_names = device_summary['short_code'].tolist()
n_sensors = len(sensor_names)
n_axes = 6  # 3 accel + 3 gyro

print(f"Number of sensors: {n_sensors}")
print(f"Expected channels per set: {n_sensors * n_axes} = {n_sensors * 6}")

# Sample a few HDF5 files to verify channel completeness
for h5_file in h5_files[:5]:  # Check first 5 sets for speed
    with h5py.File(h5_file, 'r') as f:
        accel = f['imu_data/accel'][:]
        gyro = f['imu_data/gyro'][:]
        
        # Shape is (N, 26, 3)
        n_samples, n_sensors_h5, n_axes_h5 = accel.shape
        assert n_sensors_h5 == 26 and n_axes_h5 == 3
        
        # Check each sensor-axis channel for NaN
        for s in range(n_sensors_h5):
            for a in range(n_axes_h5):
                total_channels += 1
                accel_channel = accel[:, s, a]
                gyro_channel = gyro[:, s, a]
                
                # Check accel
                nan_count_accel = np.isnan(accel_channel).sum()
                if nan_count_accel == 0:
                    complete_channels += 1
                elif nan_count_accel == len(accel_channel):
                    missing_channels += 1
                else:
                    partial_channels += 1
                
                # Check gyro
                nan_count_gyro = np.isnan(gyro_channel).sum()
                if nan_count_gyro == 0:
                    complete_channels += 1
                elif nan_count_gyro == len(gyro_channel):
                    missing_channels += 1
                else:
                    partial_channels += 1

print(f"Sampled channels (5 sets): total={total_channels}, complete={complete_channels}, partial={partial_channels}, missing={missing_channels}")
if total_channels > 0:
    print(f"  Complete: {complete_channels/total_channels*100:.1f}% (paper: 96.1%)")
    print(f"  Partial: {partial_channels/total_channels*100:.1f}% (paper: 2.0%)")
    print(f"  Missing: {missing_channels/total_channels*100:.1f}% (paper: 1.9%)")

# Full scan of all HDF5 files for accurate statistics
print("\nScanning all HDF5 files for complete channel statistics...")
total_channels = 0
complete_channels = 0
partial_channels = 0
missing_channels = 0

for h5_file in h5_files:
    with h5py.File(h5_file, 'r') as f:
        accel = f['imu_data/accel'][:]
        gyro = f['imu_data/gyro'][:]
        
        n_samples, n_sensors_h5, n_axes_h5 = accel.shape
        
        for s in range(n_sensors_h5):
            # Check 3 accel axes
            for a in range(n_axes_h5):
                total_channels += 1
                accel_channel = accel[:, s, a]
                nan_count_accel = np.isnan(accel_channel).sum()
                if nan_count_accel == 0:
                    complete_channels += 1
                elif nan_count_accel == len(accel_channel):
                    missing_channels += 1
                else:
                    partial_channels += 1
            
            # Check 3 gyro axes
            for a in range(n_axes_h5):
                total_channels += 1
                gyro_channel = gyro[:, s, a]
                nan_count_gyro = np.isnan(gyro_channel).sum()
                if nan_count_gyro == 0:
                    complete_channels += 1
                elif nan_count_gyro == len(gyro_channel):
                    missing_channels += 1
                else:
                    partial_channels += 1

print(f"Total channels (54 sets × 26 sensors × 6 axes): {total_channels} (expected: 54*26*6={54*26*6})")
print(f"Complete: {complete_channels} ({complete_channels/total_channels*100:.1f}%)")
print(f"Partial: {partial_channels} ({partial_channels/total_channels*100:.1f}%)")
print(f"Missing: {missing_channels} ({missing_channels/total_channels*100:.1f}%)")

# ============================================================
# FINDING 3: Inter-annotator agreement statistics
# ============================================================
print("\n=== FINDING 3: Inter-annotator agreement ===")

# Overall statistics from phase_markers_summary
all_sd_ms = phase_markers_summary['sd_ms'].values
print(f"Total marker instances with SD: {len(all_sd_ms)}")
print(f"Overall median SD: {np.median(all_sd_ms):.1f} ms (paper: 69.4 ms)")
print(f"Overall 95th percentile SD: {np.percentile(all_sd_ms, 95):.1f} ms (paper: 200.9 ms)")
print(f"Overall max SD: {np.max(all_sd_ms):.1f} ms (paper: 266.7 ms)")

# Per-phase marker statistics
phase_markers_order = [
    "start", "setup", "first_pull", "second_pull", "clean",
    "intermediate_rest", "jerk_split", "jerk_recovery",
    "overhead_hold", "descend", "post_rest", "end"
]

print("\nPer-phase marker agreement (Table 6 in paper):")
print(f"{'Marker':<20} {'Median SD (ms)':<15} {'95th pct (ms)':<15} {'Max (ms)':<10} {'Paper Median':<15} {'Paper 95th':<15} {'Paper Max':<10}")
for marker in phase_markers_order:
    marker_data = phase_markers_summary[phase_markers_summary['marker_name'] == marker]['sd_ms'].values
    if len(marker_data) > 0:
        median_sd = np.median(marker_data)
        p95_sd = np.percentile(marker_data, 95)
        max_sd = np.max(marker_data)
        
        # Paper values from Table 6
        paper_values = {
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
        paper_median, paper_p95, paper_max = paper_values.get(marker, (0, 0, 0))
        print(f"{marker:<20} {median_sd:<15.1f} {p95_sd:<15.1f} {max_sd:<10.1f} {paper_median:<15.1f} {paper_p95:<15.1f} {paper_max:<10.1f}")

# Also verify: "All 2,952 marker instances (100.0%) were identified by all three raters"
n_annotators_check = (phase_markers_summary['n_annotators'] == 3).sum()
print(f"\nMarker instances with 3 annotators: {n_annotators_check} / {len(phase_markers_summary)} ({(n_annotators_check/len(phase_markers_summary)*100):.1f}%)")

# ============================================================
# FINDING 4: Sensor configuration
# ============================================================
print("\n=== FINDING 4: Sensor configuration ===")
print(f"Number of sensors in device_summary: {len(device_summary)} (paper claims: 26)")
print("Sensor list:")
for _, row in device_summary.iterrows():
    print(f"  {row['short_code']}: {row['anatomical_name']} ({row['side']}, {row['joint']}, {row['position']})")

# Verify sensor names in HDF5 match
with h5py.File(h5_files[0], 'r') as f:
    h5_sensor_names = [s.decode('utf-8') if isinstance(s, bytes) else str(s) 
                       for s in f['imu_data/sensor_names'][:]]
    print(f"\nSensors in HDF5 (first set): {h5_sensor_names}")
    print(f"Match with device_summary: {set(h5_sensor_names) == set(device_summary['short_code'].tolist())}")

# ============================================================
# FINDING 5: Barbell loads
# ============================================================
print("\n=== FINDING 5: Barbell loads ===")
print("Load distribution across sets:")
load_counts = sets_summary['load_kg'].value_counts().sort_index()
for load, count in load_counts.items():
    print(f"  {load} kg: {count} sets")

# Per participant loads
print("\nLoads per participant:")
for pid in sorted(sets_summary['participant_id'].unique()):
    participant_loads = sets_summary[sets_summary['participant_id'] == pid]['load_kg'].unique()
    print(f"  {pid}: {sorted(participant_loads)} kg")

# ============================================================
# FINDING 6: Synchronization accuracy
# ============================================================
print("\n=== FINDING 6: Synchronization accuracy ===")
# Paper claims:
# - Mean Pearson correlation increased from 0.14 ± 0.28 to 0.79 ± 0.10
# - Median absolute residual lag: 31.2 ms
# - 75th percentile: 76.6 ms
# - 95th percentile: 363.5 ms
# Note: These require the raw movement energy signals which we don't have
# We can only verify the HDF5 timestamps are consistent

# Check time_s array in HDF5 for first few sets
for h5_file in h5_files[:3]:
    with h5py.File(h5_file, 'r') as f:
        time_s = f['imu_data/time_s'][:]
        dt = np.diff(time_s)
        print(f"  {h5_file.name}: {len(time_s)} samples, mean dt={np.mean(dt)*1000:.2f} ms, std dt={np.std(dt)*1000:.2f} ms")

# ============================================================
# FINDING 7: Videos availability
# ============================================================
print("\n=== FINDING 7: Video availability ===")
video_available = sets_summary['reference_video_available'].sum()
print(f"Sets with reference video: {video_available} / {len(sets_summary)} (paper claims: 28)")

# ============================================================
# FINDING 8: Lifts per set (3 or 5)
# ============================================================
print("\n=== FINDING 8: Lifts per set ===")
lifts_per_set = sets_summary['lifts_total'].value_counts().sort_index()
print("Lifts per set distribution:")
for lifts, count in lifts_per_set.items():
    print(f"  {lifts} lifts: {count} sets")

# ============================================================
# FINDING 9: Participants details
# ============================================================
print("\n=== FINDING 9: Participant details ===")
print(f"Total participants: {len(participant_summary)}")
print(f"Sex distribution: {participant_summary['sex'].value_counts().to_dict()}")
print(f"Age range: {participant_summary['age_years'].min()}-{participant_summary['age_years'].max()} years")
print(f"Experience range: {participant_summary['experience_years'].min()}-{participant_summary['experience_years'].max()} years")

# ============================================================
# FINDING 10: Check for internal inconsistencies
# ============================================================
print("\n=== FINDING 10: Internal consistency checks ===")

# Check: Each set in sets_summary has corresponding HDF5 file
set_ids_csv = set(sets_summary['set_id'].tolist())
set_ids_h5 = set(f.stem for f in h5_files)
print(f"Sets in CSV: {len(set_ids_csv)}")
print(f"Sets in HDF5: {len(set_ids_h5)}")
print(f"Missing HDF5 files: {set_ids_csv - set_ids_h5}")
print(f"Extra HDF5 files: {set_ids_h5 - set_ids_csv}")

# Check: Each participant in sets_summary exists in participant_summary
participants_in_sets = set(sets_summary['participant_id'].unique())
participants_in_summary = set(participant_summary['participant_id'].tolist())
print(f"\nParticipants in sets_summary: {len(participants_in_sets)}")
print(f"Participants in participant_summary: {len(participants_in_summary)}")
print(f"Missing participants: {participants_in_sets - participants_in_summary}")

# Check: phase_markers_summary has entries for all lifts
# Each lift should have 12 markers
expected_markers_per_lift = 12
total_expected_markers = n_lifts * expected_markers_per_lift
print(f"\nExpected marker rows (lifts × 12): {total_expected_markers}")
print(f"Actual marker rows in phase_markers_summary: {len(phase_markers_summary)}")

# Check for missing markers per lift
marker_counts = phase_markers_summary.groupby(['set_id', 'lift_id']).size()
missing_markers = marker_counts[marker_counts != 12]
print(f"Lifts with != 12 markers: {len(missing_markers)}")
if len(missing_markers) > 0:
    for idx, count in missing_markers.items():
        print(f"  {idx}: {count} markers")

# Check: Verify that imu_samples in sets_summary matches HDF5
print("\nVerifying imu_samples in sets_summary vs HDF5...")
for _, row in sets_summary.head(5).iterrows():
    set_id = row['set_id']
    expected_samples = row['imu_samples']
    h5_path = sets_dir / f"{set_id}.h5"
    if h5_path.exists():
        with h5py.File(h5_path, 'r') as f:
            actual_samples = f['imu_data/time_s'].shape[0]
            match = "✓" if expected_samples == actual_samples else "✗"
            print(f"  {set_id}: CSV={expected_samples}, HDF5={actual_samples} {match}")

# ============================================================
# Summary
# ============================================================
elapsed = time.time() - start_time
print(f"\n=== VERIFICATION COMPLETE ===")
print(f"Time elapsed: {elapsed:.1f} seconds")

# Save results for answer.md
results = {
    'n_sets': n_sets,
    'n_participants': n_participants,
    'n_lifts': int(n_lifts),
    'n_phase_marker_instances': n_phase_marker_instances,
    'total_channels': total_channels,
    'complete_channels': complete_channels,
    'partial_channels': partial_channels,
    'missing_channels': missing_channels,
    'complete_pct': complete_channels/total_channels*100,
    'partial_pct': partial_channels/total_channels*100,
    'missing_pct': missing_channels/total_channels*100,
    'overall_median_sd_ms': np.median(all_sd_ms),
    'overall_p95_sd_ms': np.percentile(all_sd_ms, 95),
    'overall_max_sd_ms': np.max(all_sd_ms),
    'n_annotators_3': n_annotators_check,
    'video_available': int(video_available),
    'elapsed_time': elapsed,
}

print("\nResults dict:", results)