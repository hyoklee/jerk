import pandas as pd
import h5py
import numpy as np
import os
import time
from pathlib import Path

dataset_root = Path("/lus/flare/projects/IOWarp/hyoklee/jerk/agent_runs/posix_tara_google_gemma-4-31B-it-262k/dataset_extracted")

def verify_dataset():
    start_time = time.time()
    
    # 1. Basic Counts
    sets_df = pd.read_csv(dataset_root / "sets_summary.csv")
    participants_df = pd.read_csv(dataset_root / "participant_summary.csv")
    
    num_sets = len(sets_df)
    num_participants = participants_df['participant_id'].nunique()
    num_lifts = sets_df['lifts_total'].sum()
    
    # 2. Sensor Configuration
    device_df = pd.read_csv(dataset_root / "device_summary.csv")
    num_sensors = len(device_df)
    
    # 3. Barbell Loads
    barbell_loads = sorted(sets_df['load_kg'].unique())
    
    # 4. Channel Completeness
    total_channels = 0
    complete_channels = 0
    partial_channels = 0
    missing_channels = 0
    
    set_files = list((dataset_root / "sets").glob("*.h5"))
    for h5_path in set_files:
        with h5py.File(h5_path, 'r') as f:
            accel = f['imu_data/accel'][:] # (N, 26, 3)
            gyro = f['imu_data/gyro'][:]   # (N, 26, 3)
            
            for sensor_idx in range(26):
                for axis_idx in range(3):
                    # Accel axis
                    total_channels += 1
                    data = accel[:, sensor_idx, axis_idx]
                    nan_count = np.isnan(data).sum()
                    if nan_count == 0:
                        complete_channels += 1
                    elif nan_count < len(data):
                        partial_channels += 1
                    else:
                        missing_channels += 1
                        
                    # Gyro axis
                    total_channels += 1
                    data = gyro[:, sensor_idx, axis_idx]
                    nan_count = np.isnan(data).sum()
                    if nan_count == 0:
                        complete_channels += 1
                    elif nan_count < len(data):
                        partial_channels += 1
                    else:
                        missing_channels += 1
    
    # 5. Inter-annotator Agreement
    all_marker_sds = []
    markers_of_interest = [
        "start", "setup", "first_pull", "second_pull", "clean", 
        "intermediate_rest", "jerk_split", "jerk_recovery", 
        "overhead_hold", "descend", "post_rest", "end"
    ]
    
    for h5_path in set_files:
        with h5py.File(h5_path, 'r') as f:
            annotators_group = f['phase_markers/annotators']
            ann_ids = annotators_group['annotator_id'][:].astype(str)
            m_names = annotators_group['marker_name'][:].astype(str)
            times = annotators_group['time_s'][:]
            l_ids = annotators_group['lift_id'][:]
            
            df_ann = pd.DataFrame({
                'annotator': ann_ids,
                'marker': m_names,
                'time': times,
                'lift': l_ids
            })
            
            for marker in markers_of_interest:
                marker_data = df_ann[df_ann['marker'] == marker]
                if not marker_data.empty:
                    sds = marker_data.groupby('lift')['time'].std()
                    for lift, sd in sds.items():
                        all_marker_sds.append((marker, sd))
    
    results_agreement = {}
    for marker in markers_of_interest:
        marker_sds = np.array([sd for m, sd in all_marker_sds if m == marker])
        if len(marker_sds) > 0:
            results_agreement[marker] = {
                "median": np.median(marker_sds) * 1000,
                "p95": np.percentile(marker_sds, 95) * 1000,
                "max": np.max(marker_sds) * 1000,
            }
    
    overall_sds = np.array([sd for m, sd in all_marker_sds])
    overall_median = np.median(overall_sds) * 1000 if len(overall_sds) > 0 else np.nan
    
    end_time = time.time()
    duration = end_time - start_time
    
    return {
        "num_sets": num_sets,
        "num_participants": num_participants,
        "num_lifts": num_lifts,
        "num_sensors": num_sensors,
        "barbell_loads": barbell_loads,
        "completeness": {
            "total": total_channels,
            "complete": complete_channels,
            "partial": partial_channels,
            "missing": missing_channels,
        },
        "overall_median_sd": overall_median,
        "per_marker_agreement": results_agreement,
        "duration": duration
    }

if __name__ == "__main__":
    res = verify_dataset()
    print(res)
