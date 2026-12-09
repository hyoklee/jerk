#!/usr/bin/env python3
"""
Verification script for MM-CleanJerk dataset findings.

This script reads the dataset from clio-core and verifies the key findings
reported in the paper "MM-CleanJerk: A Synchronized Multimodal Wearable-IMU
and Dual-View Video Dataset of Olympic Clean and Jerk Lifting with Phase Annotations"
(Samarasekera et al., arXiv:2611.41034).
"""

import time
import cte_read as cr
import numpy as np
import pandas as pd


def main():
    start_time = time.time()
    
    print("=" * 80)
    print("MM-CleanJerk Dataset Verification")
    print("=" * 80)
    
    # Load summary tables
    print("\n[1] Loading summary tables...")
    sets_df = cr.read_csv('sets_summary.csv')
    participant_df = cr.read_csv('participant_summary.csv')
    device_df = cr.read_csv('device_summary.csv')
    phase_markers_df = cr.read_csv('phase_markers_summary.csv')
    
    # -------------------------------------------------------------------------
    # Finding 1: Dataset composition - 246 lifts, 54 sets, 19 participants
    # -------------------------------------------------------------------------
    print("\n[2] Verifying dataset composition...")
    n_sets = len(sets_df)
    n_participants = sets_df['participant_id'].nunique()
    n_lifts = sets_df['lifts_total'].sum()
    
    print(f"  Number of sets: {n_sets} (paper: 54)")
    print(f"  Number of participants: {n_participants} (paper: 19)")
    print(f"  Total lifts: {n_lifts} (paper: 246)")
    
    # -------------------------------------------------------------------------
    # Finding 2: Sensor configuration - 26 IMUs, 100 Hz
    # -------------------------------------------------------------------------
    print("\n[3] Verifying sensor configuration...")
    n_imus = len(device_df)
    sample_rates = device_df['sample_rate_hz'].unique()
    
    print(f"  Number of IMUs: {n_imus} (paper: 26)")
    print(f"  Sample rates: {sample_rates} Hz (paper: 100 Hz)")
    
    # Verify IMU placement matches Table 3
    print("  IMU placement (short_code, anatomical_name, side, joint, position):")
    for _, row in device_df.iterrows():
        print(f"    {row['short_code']:4s}  {row['anatomical_name']:30s}  {row['side']:6s}  {row['joint']:6s}  {row['position']}")
    
    # -------------------------------------------------------------------------
    # Finding 3: Video availability - 28 sets with video
    # -------------------------------------------------------------------------
    print("\n[4] Verifying video availability...")
    n_video = sets_df['reference_video_available'].sum()
    n_no_video = (~sets_df['reference_video_available']).sum()
    print(f"  Sets with synchronized video: {n_video} (paper: 28)")
    print(f"  Sets without video: {n_no_video}")
    
    # -------------------------------------------------------------------------
    # Finding 4: Barbell loads
    # -------------------------------------------------------------------------
    print("\n[5] Verifying barbell loads...")
    load_counts = sets_df['load_kg'].value_counts().sort_index()
    print("  Load distribution:")
    for load, count in load_counts.items():
        print(f"    {load} kg: {count} sets")
    
    # -------------------------------------------------------------------------
    # Finding 5: Phase markers - 12 markers per lift, 11 phases
    # -------------------------------------------------------------------------
    print("\n[6] Verifying phase markers...")
    unique_markers = sorted(phase_markers_df['marker_name'].unique())
    n_markers = len(unique_markers)
    markers_per_lift = phase_markers_df.groupby(['set_id', 'lift_id']).size().unique()
    
    print(f"  Unique phase markers: {n_markers} (paper: 12)")
    print(f"  Marker names: {unique_markers}")
    print(f"  Markers per lift: {markers_per_lift} (paper: 12)")
    
    # Verify total marker instances
    total_markers = len(phase_markers_df)
    expected_markers = n_lifts * n_markers
    print(f"  Total marker instances: {total_markers} (expected: {expected_markers})")
    
    # -------------------------------------------------------------------------
    # Finding 6: Annotators - 3 per marker
    # -------------------------------------------------------------------------
    print("\n[7] Verifying annotators...")
    n_annotators = phase_markers_df['n_annotators'].unique()
    print(f"  Annotators per marker: {n_annotators} (paper: 3)")
    
    # -------------------------------------------------------------------------
    # Finding 7: Inter-annotator agreement - overall statistics
    # -------------------------------------------------------------------------
    print("\n[8] Verifying inter-annotator agreement (overall)...")
    overall_median = phase_markers_df['sd_ms'].median()
    overall_p95 = phase_markers_df['sd_ms'].quantile(0.95)
    overall_max = phase_markers_df['sd_ms'].max()
    
    print(f"  Median SD: {overall_median:.1f} ms (paper: 69.4 ms)")
    print(f"  95th percentile SD: {overall_p95:.1f} ms (paper: 200.9 ms)")
    print(f"  Max SD: {overall_max:.1f} ms (paper: 266.7 ms)")
    
    # In frames
    overall_median_frames = phase_markers_df['sd_frames'].median()
    overall_p95_frames = phase_markers_df['sd_frames'].quantile(0.95)
    overall_max_frames = phase_markers_df['sd_frames'].max()
    print(f"  Median SD: {overall_median_frames:.1f} frames (paper: 2.1 frames)")
    print(f"  95th percentile SD: {overall_p95_frames:.1f} frames (paper: 6.0 frames)")
    print(f"  Max SD: {overall_max_frames:.1f} frames (paper: 8.0 frames)")
    
    # -------------------------------------------------------------------------
    # Finding 8: Inter-annotator agreement - per phase marker (Table 6)
    # -------------------------------------------------------------------------
    print("\n[9] Verifying inter-annotator agreement per phase marker (Table 6)...")
    print(f"  {'Phase Marker':20s}  {'Median (ms)':>12s}  {'95th pct (ms)':>15s}  {'Max (ms)':>10s}  {'Paper Median':>13s}  {'Paper 95th':>13s}  {'Paper Max':>11s}")
    print(f"  {'-'*20}  {'-'*12}  {'-'*15}  {'-'*10}  {'-'*13}  {'-'*13}  {'-'*11}")
    
    # Paper values from Table 6
    paper_values = {
        'start': (69.4, 216.2, 250.2),
        'setup': (83.9, 194.6, 240.4),
        'first_pull': (50.9, 170.2, 250.2),
        'second_pull': (50.9, 101.4, 183.6),
        'clean': (69.4, 153.7, 189.5),
        'intermediate_rest': (98.1, 214.3, 251.7),
        'jerk_split': (66.7, 192.4, 236.5),
        'jerk_recovery': (83.9, 207.0, 250.2),
        'overhead_hold': (107.2, 232.3, 266.7),
        'descend': (69.4, 183.6, 214.3),
        'post_rest': (117.1, 216.9, 250.2),
        'end': (66.7, 171.1, 234.1),
        'Overall': (69.4, 200.9, 266.7),
    }
    
    for marker in unique_markers:
        subset = phase_markers_df[phase_markers_df['marker_name'] == marker]
        median_sd = subset['sd_ms'].median()
        p95_sd = subset['sd_ms'].quantile(0.95)
        max_sd = subset['sd_ms'].max()
        
        p_median, p_p95, p_max = paper_values[marker]
        match_median = "✓" if abs(median_sd - p_median) < 0.1 else "✗"
        match_p95 = "✓" if abs(p95_sd - p_p95) < 0.1 else "✗"
        match_max = "✓" if abs(max_sd - p_max) < 0.1 else "✗"
        
        print(f"  {marker:20s}  {median_sd:12.1f}  {p95_sd:15.1f}  {max_sd:10.1f}  {p_median:13.1f}  {p_p95:13.1f}  {p_max:11.1f}  {match_median} {match_p95} {match_max}")
    
    # Overall
    p_median, p_p95, p_max = paper_values['Overall']
    match_median = "✓" if abs(overall_median - p_median) < 0.1 else "✗"
    match_p95 = "✓" if abs(overall_p95 - p_p95) < 0.1 else "✗"
    match_max = "✓" if abs(overall_max - p_max) < 0.1 else "✗"
    print(f"  {'Overall':20s}  {overall_median:12.1f}  {overall_p95:15.1f}  {overall_max:10.1f}  {p_median:13.1f}  {p_p95:13.1f}  {p_max:11.1f}  {match_median} {match_p95} {match_max}")
    
    # -------------------------------------------------------------------------
    # Finding 9: Channel completeness
    # -------------------------------------------------------------------------
    print("\n[10] Verifying channel completeness...")
    sets = [f'set_{i:04d}' for i in range(1, 55)]
    
    total_channels = 0
    complete_channels = 0
    partial_channels = 0
    missing_channels = 0
    
    for set_id in sets:
        accel = cr.read_array(cr.set_tag(set_id, 'imu_data/accel'))
        gyro = cr.read_array(cr.set_tag(set_id, 'imu_data/gyro'))
        
        for sensor_idx in range(26):
            for axis_idx in range(3):
                # Accel channel
                accel_channel = accel[:, sensor_idx, axis_idx]
                total_channels += 1
                nan_count = np.isnan(accel_channel).sum()
                if nan_count == 0:
                    complete_channels += 1
                elif nan_count == len(accel_channel):
                    missing_channels += 1
                else:
                    partial_channels += 1
                
                # Gyro channel
                gyro_channel = gyro[:, sensor_idx, axis_idx]
                total_channels += 1
                nan_count = np.isnan(gyro_channel).sum()
                if nan_count == 0:
                    complete_channels += 1
                elif nan_count == len(gyro_channel):
                    missing_channels += 1
                else:
                    partial_channels += 1
    
    print(f"  Total channels (54 sets × 26 IMUs × 6 axes): {total_channels} (paper: 8,424)")
    print(f"  Complete channels: {complete_channels} ({complete_channels/total_channels*100:.1f}%) (paper: 8,094, 96.1%)")
    print(f"  Partial channels: {partial_channels} ({partial_channels/total_channels*100:.1f}%) (paper: 168, 2.0%)")
    print(f"  Missing channels: {missing_channels} ({missing_channels/total_channels*100:.1f}%) (paper: 162, 1.9%)")
    
    # -------------------------------------------------------------------------
    # Finding 10: IMU data structure verification
    # -------------------------------------------------------------------------
    print("\n[11] Verifying IMU data structure (sample set_0001)...")
    set_id = 'set_0001'
    accel = cr.read_array(cr.set_tag(set_id, 'imu_data/accel'))
    gyro = cr.read_array(cr.set_tag(set_id, 'imu_data/gyro'))
    time_s = cr.read_array(cr.set_tag(set_id, 'imu_data/time_s'))
    sensor_names = cr.read_array(cr.set_tag(set_id, 'imu_data/sensor_names'))
    axis_names = cr.read_array(cr.set_tag(set_id, 'imu_data/axis_names'))
    
    print(f"  Accel shape: {accel.shape} (expected: (N, 26, 3))")
    print(f"  Gyro shape: {gyro.shape} (expected: (N, 26, 3))")
    print(f"  Time shape: {time_s.shape} (expected: (N,))")
    print(f"  Duration: {time_s[-1] - time_s[0]:.2f} s")
    print(f"  Sampling rate: {len(time_s) / (time_s[-1] - time_s[0]):.1f} Hz")
    print(f"  Sensor names: {sensor_names}")
    print(f"  Axis names: {axis_names}")
    
    # -------------------------------------------------------------------------
    # Finding 11: Phase markers consensus vs annotators structure
    # -------------------------------------------------------------------------
    print("\n[12] Verifying phase markers consensus/annotator structure...")
    consensus_fields = ['frame', 'imu_idx', 'lift_id', 'marker_name', 'mean_frame', 'n_annotators', 'sd_frames', 'sd_ms', 'time_s']
    annotator_fields = ['annotator_id', 'frame', 'imu_idx', 'lift_id', 'marker_name', 'time_s']
    
    print("  Consensus fields available:")
    for field in consensus_fields:
        try:
            arr = cr.read_array(f'jerk/Dataset.zip/sets/{set_id}.h5/phase_markers/consensus/{field}')
            print(f"    {field}: shape={arr.shape}, dtype={arr.dtype}")
        except Exception as e:
            print(f"    {field}: ERROR - {e}")
    
    print("  Annotator fields available:")
    for field in annotator_fields:
        try:
            arr = cr.read_array(f'jerk/Dataset.zip/sets/{set_id}.h5/phase_markers/annotators/{field}')
            print(f"    {field}: shape={arr.shape}, dtype={arr.dtype}")
        except Exception as e:
            print(f"    {field}: ERROR - {e}")
    
    # Check annotator IDs
    annotator_ids = cr.read_array(f'jerk/Dataset.zip/sets/{set_id}.h5/phase_markers/annotators/annotator_id')
    unique_annotators = np.unique(annotator_ids)
    print(f"  Annotator IDs: {unique_annotators}")
    
    # -------------------------------------------------------------------------
    # Findings NOT checkable from data
    # -------------------------------------------------------------------------
    print("\n[13] Findings NOT checkable from released data:")
    print("  - Synchronization accuracy (median absolute residual lag: 31.2 ms, 75th pct: 76.6 ms, 95th pct: 363.5 ms)")
    print("    -> Not stored in released dataset; computed during technical validation only")
    print("  - Sets excluded during screening (6 out of 60 collected)")
    print("    -> Excluded sets not included in release")
    print("  - IMU ranges (accel: ±4×9.81 m/s², gyro: ±1000 deg/s)")
    print("    -> Reported in paper methods, not stored in data")
    print("  - Video specs (30 fps, 1080p, H.264)")
    print("    -> Videos.zip not ingested; specs from paper only")
    print("  - Pearson correlation before/after sync (0.14 ± 0.28 → 0.79 ± 0.10)")
    print("    -> Not stored in released dataset")
    
    elapsed = time.time() - start_time
    print(f"\n{'='*80}")
    print(f"Verification complete in {elapsed:.1f} seconds")
    print(f"{'='*80}")


if __name__ == '__main__':
    main()