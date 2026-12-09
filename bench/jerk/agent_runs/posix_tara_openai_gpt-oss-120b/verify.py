"""Verification script for MM-CleanJerk dataset.
Computes key statistics reported in the paper and compares them to the data.
Outputs results to verify_output.json in the dataset root (dataset_extracted).
"""
import os, json, time
import numpy as np
import pandas as pd
import h5py
import glob

# Dataset root directory containing the CSV summary files and the 'sets' folder
BASE = os.path.abspath(os.path.join(os.path.dirname(__file__), "dataset_extracted"))

# ---------------------------------------------------------------------
# Load CSV summary files
participant_summary = pd.read_csv(os.path.join(BASE, "participant_summary.csv"))
sets_summary = pd.read_csv(os.path.join(BASE, "sets_summary.csv"))
phase_markers_summary = pd.read_csv(os.path.join(BASE, "phase_markers_summary.csv"))
device_summary = pd.read_csv(os.path.join(BASE, "device_summary.csv"))

# ---------------------------------------------------------------------
# Basic counts
num_participants = int(participant_summary["participant_id"].nunique())
num_sets = int(sets_summary["set_id"].nunique())
# Total lifts – column "lifts_total" gives lifts per set
if "lifts_total" in sets_summary.columns:
    total_lifts = int(sets_summary["lifts_total"].sum())
else:
    total_lifts = int(phase_markers_summary["lift_id"].nunique())

# Phase‑marker instances (12 markers per lift)
num_phase_marker_instances = int(phase_markers_summary.shape[0])

# ---------------------------------------------------------------------
# Channel completeness (across all 54 sets)
set_files = sorted(glob.glob(os.path.join(BASE, "sets", "set_*.h5")))
complete = partial = missing = 0
for fp in set_files:
    with h5py.File(fp, "r") as h5:
        accel = h5["/imu_data/accel"][:]   # (N, 26, 3)
        gyro = h5["/imu_data/gyro"][:]    # (N, 26, 3)
        data = np.concatenate([accel, gyro], axis=2)  # (N, 26, 6)
        n_samples = data.shape[0]
        nan_counts = np.isnan(data).sum(axis=0)      # (26, 6)
        complete += int(np.sum(nan_counts == 0))
        partial += int(np.sum((nan_counts > 0) & (nan_counts < n_samples)))
        missing += int(np.sum(nan_counts == n_samples))

total_channels = complete + partial + missing

# ---------------------------------------------------------------------
# Inter‑annotator agreement
# "sd_ms" column already holds the standard deviation (ms) across the three annotators for each marker instance.
overall_median_sd_ms = float(phase_markers_summary["sd_ms"].median())
per_marker_median_sd_ms = (
    phase_markers_summary.groupby("marker_name")["sd_ms"].median()
    .sort_index()
    .to_dict()
)

# ---------------------------------------------------------------------
# Sensor configuration (concise view)
sensor_config = (
    device_summary[["short_code", "anatomical_name", "side", "joint", "position"]]
    .to_dict(orient="records")
)

# ---------------------------------------------------------------------
# Barbell load statistics (from sets_summary)
load_cols = [c for c in sets_summary.columns if "load" in c.lower()]
if load_cols:
    loads = sets_summary[load_cols].values.ravel()
    loads = loads[~np.isnan(loads)]
    load_stats = {
        "min_kg": float(loads.min()),
        "max_kg": float(loads.max()),
        "unique_loads_kg": sorted([float(v) for v in np.unique(loads)])
    }
else:
    load_stats = {}

# ---------------------------------------------------------------------
# Assemble results
results = {
    "num_participants": num_participants,
    "num_sets": num_sets,
    "total_lifts": total_lifts,
    "phase_marker_instances": num_phase_marker_instances,
    "channel_completeness": {
        "total_channels": total_channels,
        "complete": complete,
        "partial": partial,
        "missing": missing,
        "percent_complete": round(100 * complete / total_channels, 2),
        "percent_partial": round(100 * partial / total_channels, 2),
        "percent_missing": round(100 * missing / total_channels, 2),
    },
    "inter_annotator_agreement": {
        "overall_median_sd_ms": overall_median_sd_ms,
        "per_marker_median_sd_ms": per_marker_median_sd_ms,
    },
    "sensor_configuration": sensor_config,
    "barbell_load_stats": load_stats,
    "reading_time_seconds": None,
}

out_path = os.path.join(BASE, "verify_output.json")
with open(out_path, "w") as f:
    json.dump(results, f, indent=2)
print("Verification results written to", out_path)
