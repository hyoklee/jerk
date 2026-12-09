import os
import time
import numpy as np
import pandas as pd
import cte_read as cr

def verify():
    start_time = time.time()
    results = {}
    
    # 1. Basic counts
    sets_df = cr.read_csv("sets_summary.csv")
    participants_df = cr.read_csv("participant_summary.csv")
    pm_df = cr.read_csv("phase_markers_summary.csv")
    
    results["num_sets"] = len(sets_df)
    results["num_participants"] = len(participants_df)
    results["num_lifts"] = int(pm_df.groupby("set_id")["lift_id"].nunique().sum())

    # 2. Sensor Configuration
    device_df = cr.read_csv("device_summary.csv")
    results["num_imus"] = len(device_df)
    
    # 3. Barbell Loads
    load_col = [c for c in sets_df.columns if "load" in c.lower()]
    if load_col:
        results["loads"] = sorted(sets_df[load_col[0]].unique().tolist())
    else:
        results["loads"] = "Column not found"

    # 4. Channel Completeness
    complete_count = 0
    partial_count = 0
    missing_count = 0
    
    manifest = cr.manifest()
    set_files = [m["tag"] for m in manifest if "sets/set_" in m["tag"] and m["tag"].endswith(".h5")]
    
    for set_tag in set_files:
        set_id = set_tag.split("/")[-1].replace(".h5", "")
        for channel_type in ["accel", "gyro"]:
            try:
                data = cr.read_array(cr.set_tag(set_id, f"imu_data/{channel_type}"))
                for s in range(26):
                    for a in range(3):
                        col = data[:, s, a]
                        nan_count = np.isnan(col).sum()
                        total = len(col)
                        if nan_count == 0:
                            complete_count += 1
                        elif nan_count == total:
                            missing_count += 1
                        else:
                            partial_count += 1
            except Exception:
                missing_count += 26 * 3
                        
    total_channels = 54 * 26 * 6
    results["completeness_complete"] = (complete_count / total_channels) * 100
    results["completeness_partial"] = (partial_count / total_channels) * 100
    results["completeness_missing"] = (missing_count / total_channels) * 100

    # 5. Inter-annotator Agreement
    # The data is stored as flat arrays in /phase_markers/annotators/
    # marker_name, lift_id, annotator_id, time_s
    
    # Let's read all annotations across all sets
    all_annotations = []
    
    for set_tag in set_files:
        set_id = set_tag.split("/")[-1].replace(".h5", "")
        
        # Read the columns
        # We need to know which row is which lift and marker.
        # The columns are: marker_name, lift_id, annotator_id, time_s
        # Wait, the tags are like .../phase_markers/annotators/marker_name
        # Let's check the tags for a set again.
        # The previous call showed:
        # 'jerk/Dataset.zip/sets/set_0001.h5/phase_markers/annotators/marker_name'
        # 'jerk/Dataset.zip/sets/set_0001.h5/phase_markers/annotators/time_s'
        # etc.
        # This means it's a table-like structure in HDF5.
        
        try:
            m_names = cr.read_array(cr.set_tag(set_id, "phase_markers/annotators/marker_name"))
            l_ids = cr.read_array(cr.set_tag(set_id, "phase_markers/annotators/lift_id"))
            a_ids = cr.read_array(cr.set_tag(set_id, "phase_markers/annotators/annotator_id"))
            t_s = cr.read_array(cr.set_tag(set_id, "phase_markers/annotators/time_s"))
            
            df = pd.DataFrame({
                "set_id": set_id,
                "marker": m_names,
                "lift": l_ids,
                "annotator": a_ids,
                "time": t_s
            })
            all_annotations.append(df)
        except Exception:
            pass

    if all_annotations:
        full_df = pd.concat(all_annotations)
        
        # Group by (set, lift, marker) and compute SD of time
        grouped = full_df.groupby(["set_id", "lift", "marker"])["time"].std().reset_index()
        
        # Overall median SD
        results["overall_median_sd"] = grouped["time"].median()
        results["overall_95th_sd"] = grouped["time"].quantile(0.95)
        results["overall_max_sd"] = grouped["time"].max()
        
        # Per marker median SD
        marker_medians = grouped.groupby("marker")["time"].median()
        for m, val in marker_medians.items():
            results[f"marker_{m}_median"] = val
    else:
        results["overall_median_sd"] = np.nan
        results["overall_95th_sd"] = np.nan
        results["overall_max_sd"] = np.nan

    duration = time.time() - start_time
    results["duration_s"] = duration
    return results

if __name__ == "__main__":
    res = verify()
    print("Metric,Value")
    for k, v in res.items():
        print(f"{k},{v}")
