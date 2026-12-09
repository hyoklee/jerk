"""Verification script for MM-CleanJerk dataset.
Computes key statistics from the ingested clio-core data and prints a JSON report.
The script uses the cte_read helper module provided in the workspace.
"""
import sys, os, json

# Add workspace root to Python path (where cte_read.py lives)
ROOT = os.path.abspath(os.path.dirname(__file__))
if ROOT not in sys.path:
    sys.path.append(ROOT)

import cte_read as cr
import numpy as np
import pandas as pd

def main():
    # Load CSV summaries
    sets_df = cr.read_csv("sets_summary.csv")
    participants_df = cr.read_csv("participant_summary.csv")
    device_df = cr.read_csv("device_summary.csv")
    phase_df = cr.read_csv("phase_markers_summary.csv")

    # Basic counts
    num_sets = len(sets_df)
    num_participants = len(participants_df)
    total_lifts = int(sets_df["lifts_total"].sum())
    mean_load = float(sets_df["load_kg"].mean())

    # Sensor configuration
    num_sensors = len(device_df)
    sample_rate_hz = device_df["sample_rate_hz"].iloc[0] if not device_df.empty else None

    # Channel completeness: check shape of accel dataset for each set
    expected_shape = None
    incomplete_sets = []
    for idx, row in sets_df.iterrows():
        set_id = row["set_id"]
        try:
            arr = cr.read_array(cr.set_tag(set_id, "imu_data/accel"))
        except Exception as e:
            incomplete_sets.append((set_id, str(e)))
            continue
        if expected_shape is None:
            expected_shape = arr.shape
        if arr.shape != expected_shape:
            incomplete_sets.append((set_id, f"shape {arr.shape} differs"))
    channel_complete = len(incomplete_sets) == 0

    # Inter‑annotator agreement: not directly stored; placeholder
    agreement_available = False

    report = {
        "num_sets": num_sets,
        "num_participants": num_participants,
        "total_lifts": total_lifts,
        "mean_load_kg": mean_load,
        "num_sensors": num_sensors,
        "sample_rate_hz": sample_rate_hz,
        "imu_array_shape": expected_shape,
        "channel_complete": channel_complete,
        "incomplete_sets": incomplete_sets,
        "inter_annotator_agreement_available": agreement_available,
    }
    print(json.dumps(report, indent=2))

if __name__ == "__main__":
    main()
