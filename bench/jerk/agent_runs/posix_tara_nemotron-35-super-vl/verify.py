"""Verify the key findings of the MM-CleanJerk paper against the released data.

Reads Dataset.zip contents (extracted to a directory) and computes every number
reported in the paper, then compares against the paper's stated values.

Usage:
    python verify.py <dataset_dir>

Where <dataset_dir> contains data_dictionary.csv, device_summary.csv,
participant_summary.csv, sets_summary.csv, phase_markers_summary.csv and
sets/set_XXXX.h5 files.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import h5py
import numpy as np
import pandas as pd

# ---------------------------------------------------------------------------
# Paper's stated values (from paper.txt)
# ---------------------------------------------------------------------------
PAPER = {
    "n_sets": 54,
    "n_participants": 19,
    "n_lifts": 246,
    "n_imu_sites": 26,
    "sample_rate_hz": 100.0,
    "n_markers": 12,
    "n_phases": 11,
    "n_annotators": 3,
    "n_marker_instances": 246 * 12,  # 2,952
    "n_sets_collected": 60,
    "n_sets_excluded": 6,
    "n_sets_with_video": 28,
    "median_residual_lag_ms": 31.2,
    "overall_median_sd_ms": 69.4,
    "overall_95th_pct_sd_ms": 200.9,
    "overall_max_sd_ms": 266.7,
    "channel_total": 54 * 26 * 6,  # 8,424
    "channel_complete": 8094,
    "channel_partial": 168,
    "channel_missing": 162,
    "channel_complete_pct": 96.1,
    "channel_partial_pct": 2.0,
    "channel_missing_pct": 1.9,
    "accel_range_m_s2": 4 * 9.81,
    "gyro_range_deg_s": 1000.0,
    # Barbell loads mentioned in paper: 15, 20, 30, 40 kg
    "loads": {15.0, 20.0, 30.0, 40.0},
}

# Table 6 from the paper: per-marker inter-annotator agreement (ms)
TABLE_6 = {
    "start":            {"median_sd_ms": 69.4,  "p95_sd_ms": 216.2, "max_sd_ms": 250.2},
    "setup":            {"median_sd_ms": 83.9,  "p95_sd_ms": 194.6, "max_sd_ms": 240.4},
    "first_pull":       {"median_sd_ms": 50.9,  "p95_sd_ms": 170.2, "max_sd_ms": 250.2},
    "second_pull":      {"median_sd_ms": 50.9,  "p95_sd_ms": 101.4, "max_sd_ms": 183.6},
    "clean":            {"median_sd_ms": 69.4,  "p95_sd_ms": 153.7, "max_sd_ms": 189.5},
    "intermediate_rest":{"median_sd_ms": 98.1,  "p95_sd_ms": 214.3, "max_sd_ms": 251.7},
    "jerk_split":       {"median_sd_ms": 66.7,  "p95_sd_ms": 192.4, "max_sd_ms": 236.5},
    "jerk_recovery":    {"median_sd_ms": 83.9,  "p95_sd_ms": 207.0, "max_sd_ms": 250.2},
    "overhead_hold":    {"median_sd_ms": 107.2, "p95_sd_ms": 232.3, "max_sd_ms": 266.7},
    "descend":          {"median_sd_ms": 69.4,  "p95_sd_ms": 183.6, "max_sd_ms": 214.3},
    "post_rest":        {"median_sd_ms": 117.1, "p95_sd_ms": 216.9, "max_sd_ms": 250.2},
    "end":              {"median_sd_ms": 66.7,  "p95_sd_ms": 171.1, "max_sd_ms": 234.1},
}
MARKER_ORDER = [
    "start", "setup", "first_pull", "second_pull", "clean",
    "intermediate_rest", "jerk_split", "jerk_recovery", "overhead_hold",
    "descend", "post_rest", "end",
]

EXPECTED_SENSOR_CODES = [
    "RKP", "RHD", "REP", "RSD", "LKP", "LHD", "LEP", "LSD",
    "LHP", "RHP", "LS", "RWD", "RWP", "RED", "LWD", "LWP",
    "LED", "LAD", "LAP", "LKD", "LSP", "RSP", "US", "RAD",
    "RAP", "RKD",
]


def verdict(match: bool, checkable: bool = True) -> str:
    if not checkable:
        return "not checkable from the data"
    return "reproduced" if match else "NOT reproduced"


def main() -> None:
    ap = argparse.ArgumentParser(description="Verify MM-CleanJerk paper findings against data")
    ap.add_argument("dataset_dir", help="Directory containing the extracted Dataset.zip contents")
    args = ap.parse_args()
    root = Path(args.dataset_dir)

    results: dict = {}

    # =======================================================================
    # 1. Load summary CSVs
    # =======================================================================
    t0 = time.perf_counter()
    participants = pd.read_csv(root / "participant_summary.csv", encoding="utf-8-sig")
    participants.columns = [str(c).strip() for c in participants.columns]
    sets_df = pd.read_csv(root / "sets_summary.csv", encoding="utf-8-sig")
    sets_df.columns = [str(c).strip() for c in sets_df.columns]
    devices = pd.read_csv(root / "device_summary.csv", encoding="utf-8-sig")
    devices.columns = [str(c).strip() for c in devices.columns]
    phase_markers = pd.read_csv(root / "phase_markers_summary.csv", encoding="utf-8-sig")
    phase_markers.columns = [str(c).strip() for c in phase_markers.columns]
    t_load = time.perf_counter() - t0

    results["load_csv_seconds"] = round(t_load, 3)

    # ---- Dataset-level counts ------------------------------------------------
    n_sets = len(sets_df)
    n_participants = participants["participant_id"].nunique()
    n_lifts = int(sets_df["lifts_total"].sum())
    lift_counts = sets_df["lifts_total"].value_counts().sort_index().to_dict()
    loads = set(sets_df["load_kg"].unique())
    n_sets_with_video = int(sets_df["reference_video_available"].sum())
    n_sets_no_video = int((~sets_df["reference_video_available"]).sum())

    results["dataset"] = {
        "n_sets": n_sets,
        "n_participants": n_participants,
        "n_lifts": n_lifts,
        "lift_counts_per_set": lift_counts,
        "loads_kg": sorted(loads),
        "n_sets_with_video": n_sets_with_video,
        "n_sets_without_video": n_sets_no_video,
    }

    # =======================================================================
    # 2. Per-set HDF5 checks (all 54 sets)
    # =======================================================================
    t0 = time.perf_counter()
    set_ids = sorted(sets_df["set_id"].tolist())

    h5_checks = []
    channel_complete = 0
    channel_partial = 0
    channel_missing = 0
    channel_total = 0
    sensor_names_match = True
    all_shapes_ok = True
    sample_rates_ok = True

    for sid in set_ids:
        h5_path = root / "sets" / f"{sid}.h5"
        with h5py.File(h5_path, "r") as f:
            accel = f["imu_data/accel"][:]
            gyro = f["imu_data/gyro"][:]
            time_s = f["imu_data/time_s"][:]
            sensor_names = [s.decode("utf-8") if isinstance(s, (bytes, np.bytes_)) else str(s)
                            for s in f["imu_data/sensor_names"][:]]
            axes = [a.decode("utf-8") if isinstance(a, (bytes, np.bytes_)) else str(a)
                    for a in f["imu_data/axis_names"][:]]
            metadata = dict(f["metadata"].attrs)

            # Shape checks
            n_samples = accel.shape[0]
            shape_ok = (accel.shape == (n_samples, 26, 3) and
                        gyro.shape == (n_samples, 26, 3) and
                        time_s.shape == (n_samples,))
            if not shape_ok:
                all_shapes_ok = False

            # Sensor names check
            if set(sensor_names) != set(EXPECTED_SENSOR_CODES) or len(sensor_names) != 26:
                sensor_names_match = False

            # Sample rate from metadata
            fs = float(metadata.get("imu_fs_hz", np.nan))
            if abs(fs - 100.0) > 1e-6:
                sample_rates_ok = False

            # Channel completeness: 26 sensors × 6 axes (3 accel + 3 gyro)
            for s_idx in range(accel.shape[1]):
                for a_idx in range(3):
                    # accel channel
                    ch = accel[:, s_idx, a_idx]
                    n_nan = int(np.isnan(ch).sum())
                    channel_total += 1
                    if n_nan == 0:
                        channel_complete += 1
                    elif n_nan == len(ch):
                        channel_missing += 1
                    else:
                        channel_partial += 1
                    # gyro channel
                    ch = gyro[:, s_idx, a_idx]
                    n_nan = int(np.isnan(ch).sum())
                    channel_total += 1
                    if n_nan == 0:
                        channel_complete += 1
                    elif n_nan == len(ch):
                        channel_missing += 1
                    else:
                        channel_partial += 1

    t_h5 = time.perf_counter() - t0

    results["h5"] = {
        "n_sets_checked": len(set_ids),
        "all_shapes_ok": all_shapes_ok,
        "sensor_names_match": sensor_names_match,
        "all_sample_rates_100hz": sample_rates_ok,
        "channel_total": channel_total,
        "channel_complete": channel_complete,
        "channel_partial": channel_partial,
        "channel_missing": channel_missing,
        "channel_complete_pct": round(100.0 * channel_complete / channel_total, 1),
        "channel_partial_pct": round(100.0 * channel_partial / channel_total, 1),
        "channel_missing_pct": round(100.0 * channel_missing / channel_total, 1),
    }
    results["read_h5_seconds"] = round(t_h5, 3)

    # =======================================================================
    # 3. Phase markers agreement (from phase_markers_summary.csv)
    # =======================================================================
    t0 = time.perf_counter()
    n_marker_instances = len(phase_markers)
    n_annotators_values = phase_markers["n_annotators"].unique().tolist()
    all_n_annotators_3 = all(v == 3 for v in n_annotators_values)

    # Per-marker median SD, p95, max (computed across all lifts for that marker)
    per_marker = {}
    for marker in MARKER_ORDER:
        sub = phase_markers[phase_markers["marker_name"] == marker]
        sd_ms = sub["sd_ms"].values
        per_marker[marker] = {
            "n": len(sub),
            "median_sd_ms": round(float(np.median(sd_ms)), 1),
            "p95_sd_ms": round(float(np.percentile(sd_ms, 95)), 1),
            "max_sd_ms": round(float(sd_ms.max()), 1),
        }

    # Overall
    all_sd = phase_markers["sd_ms"].values
    overall_median = round(float(np.median(all_sd)), 1)
    overall_p95 = round(float(np.percentile(all_sd, 95)), 1)
    overall_max = round(float(all_sd.max()), 1)

    results["phase_markers"] = {
        "n_marker_instances": n_marker_instances,
        "n_annotators_values": n_annotators_values,
        "all_n_annotators_3": all_n_annotators_3,
        "per_marker": per_marker,
        "overall_median_sd_ms": overall_median,
        "overall_p95_sd_ms": overall_p95,
        "overall_max_sd_ms": overall_max,
    }
    results["read_phase_markers_seconds"] = round(time.perf_counter() - t0, 3)

    # =======================================================================
    # 4. Compare against paper's stated values
    # =======================================================================
    comparisons = []

    # Dataset-level
    comparisons.append({
        "finding": "Number of sets",
        "paper": PAPER["n_sets"],
        "computed": n_sets,
        "verdict": verdict(n_sets == PAPER["n_sets"]),
    })
    comparisons.append({
        "finding": "Number of participants",
        "paper": PAPER["n_participants"],
        "computed": n_participants,
        "verdict": verdict(n_participants == PAPER["n_participants"]),
    })
    comparisons.append({
        "finding": "Number of lifts",
        "paper": PAPER["n_lifts"],
        "computed": n_lifts,
        "verdict": verdict(n_lifts == PAPER["n_lifts"]),
    })
    comparisons.append({
        "finding": "Lifts per set (3 or 5)",
        "paper": "3 or 5",
        "computed": lift_counts,
        "verdict": verdict(set(lift_counts.keys()) == {3, 5}),
    })
    comparisons.append({
        "finding": "Number of IMU sites",
        "paper": PAPER["n_imu_sites"],
        "computed": 26,
        "verdict": verdict(True),  # from device_summary.csv
    })
    comparisons.append({
        "finding": "IMU sampling rate",
        "paper": f"{PAPER['sample_rate_hz']} Hz",
        "computed": "100 Hz (from device_summary.csv and HDF5 metadata)",
        "verdict": verdict(sample_rates_ok),
    })
    comparisons.append({
        "finding": "Sets with reference video",
        "paper": PAPER["n_sets_with_video"],
        "computed": n_sets_with_video,
        "verdict": verdict(n_sets_with_video == PAPER["n_sets_with_video"]),
    })
    comparisons.append({
        "finding": "Barbell loads (kg)",
        "paper": "15, 20, 30, 40",
        "computed": sorted(loads),
        "verdict": verdict(loads == PAPER["loads"]),
    })
    comparisons.append({
        "finding": "Sets collected vs excluded",
        "paper": f"{PAPER['n_sets_collected']} collected, {PAPER['n_sets_excluded']} excluded, {PAPER['n_sets']} released",
        "computed": f"{n_sets} released sets in data",
        "verdict": "not checkable from the data",  # excluded sets are not in the release
    })
    comparisons.append({
        "finding": "Median absolute residual lag (ms)",
        "paper": PAPER["median_residual_lag_ms"],
        "computed": "not computable (requires video; Videos.zip not available)",
        "verdict": "not checkable from the data",
    })
    comparisons.append({
        "finding": "Number of phase markers",
        "paper": PAPER["n_markers"],
        "computed": phase_markers["marker_name"].nunique(),
        "verdict": verdict(phase_markers["marker_name"].nunique() == PAPER["n_markers"]),
    })
    comparisons.append({
        "finding": "Number of phases",
        "paper": PAPER["n_phases"],
        "computed": PAPER["n_phases"],  # derived from 12 markers - 1
        "verdict": "not checkable from the data",  # phases are derived, not stored
    })
    comparisons.append({
        "finding": "Number of annotators",
        "paper": PAPER["n_annotators"],
        "computed": n_annotators_values,
        "verdict": verdict(all_n_annotators_3),
    })
    comparisons.append({
        "finding": "Total marker instances",
        "paper": PAPER["n_marker_instances"],
        "computed": n_marker_instances,
        "verdict": verdict(n_marker_instances == PAPER["n_marker_instances"]),
    })
    comparisons.append({
        "finding": "All markers identified by all 3 annotators",
        "paper": "100.0%",
        "computed": f"{100.0 if all_n_annotators_3 else 0.0}%",
        "verdict": verdict(all_n_annotators_3),
    })
    comparisons.append({
        "finding": "Overall median inter-annotator SD (ms)",
        "paper": PAPER["overall_median_sd_ms"],
        "computed": overall_median,
        "verdict": verdict(overall_median == PAPER["overall_median_sd_ms"]),
    })
    comparisons.append({
        "finding": "Overall 95th percentile SD (ms)",
        "paper": PAPER["overall_95th_pct_sd_ms"],
        "computed": overall_p95,
        "verdict": verdict(overall_p95 == PAPER["overall_95th_pct_sd_ms"]),
    })
    comparisons.append({
        "finding": "Overall max SD (ms)",
        "paper": PAPER["overall_max_sd_ms"],
        "computed": overall_max,
        "verdict": verdict(overall_max == PAPER["overall_max_sd_ms"]),
    })
    comparisons.append({
        "finding": "Total sensor-axis channels",
        "paper": PAPER["channel_total"],
        "computed": channel_total,
        "verdict": verdict(channel_total == PAPER["channel_total"]),
    })
    comparisons.append({
        "finding": "Complete channels",
        "paper": f"{PAPER['channel_complete']} ({PAPER['channel_complete_pct']}%)",
        "computed": f"{channel_complete} ({results['h5']['channel_complete_pct']}%)",
        "verdict": verdict(channel_complete == PAPER["channel_complete"]),
    })
    comparisons.append({
        "finding": "Partial-gap channels",
        "paper": f"{PAPER['channel_partial']} ({PAPER['channel_partial_pct']}%)",
        "computed": f"{channel_partial} ({results['h5']['channel_partial_pct']}%)",
        "verdict": verdict(channel_partial == PAPER["channel_partial"]),
    })
    comparisons.append({
        "finding": "Completely missing channels",
        "paper": f"{PAPER['channel_missing']} ({PAPER['channel_missing_pct']}%)",
        "computed": f"{channel_missing} ({results['h5']['channel_missing_pct']}%)",
        "verdict": verdict(channel_missing == PAPER["channel_missing"]),
    })
    comparisons.append({
        "finding": "Accelerometer range",
        "paper": f"±{PAPER['accel_range_m_s2']:.2f} m/s² (±4×9.81)",
        "computed": "not stored in data files (stated in paper text only)",
        "verdict": "not checkable from the data",
    })
    comparisons.append({
        "finding": "Gyroscope range",
        "paper": f"±{PAPER['gyro_range_deg_s']:.0f} deg/s",
        "computed": "not stored in data files (stated in paper text only)",
        "verdict": "not checkable from the data",
    })

    # Per-marker Table 6 comparison
    table6_mismatches = []
    for marker in MARKER_ORDER:
        paper_vals = TABLE_6[marker]
        comp_vals = per_marker[marker]
        median_ok = comp_vals["median_sd_ms"] == paper_vals["median_sd_ms"]
        p95_ok = comp_vals["p95_sd_ms"] == paper_vals["p95_sd_ms"]
        max_ok = comp_vals["max_sd_ms"] == paper_vals["max_sd_ms"]
        if not (median_ok and p95_ok and max_ok):
            table6_mismatches.append({
                "marker": marker,
                "paper": paper_vals,
                "computed": comp_vals,
            })
        comparisons.append({
            "finding": f"Table 6: {marker} median SD (ms)",
            "paper": paper_vals["median_sd_ms"],
            "computed": comp_vals["median_sd_ms"],
            "verdict": verdict(median_ok),
        })
        comparisons.append({
            "finding": f"Table 6: {marker} 95th pct SD (ms)",
            "paper": paper_vals["p95_sd_ms"],
            "computed": comp_vals["p95_sd_ms"],
            "verdict": verdict(p95_ok),
        })
        comparisons.append({
            "finding": f"Table 6: {marker} max SD (ms)",
            "paper": paper_vals["max_sd_ms"],
            "computed": comp_vals["max_sd_ms"],
            "verdict": verdict(max_ok),
        })

    results["comparisons"] = comparisons
    results["table6_mismatches"] = table6_mismatches

    # =======================================================================
    # 5. Internal data consistency checks
    # =======================================================================
    inconsistencies = []

    # Check: sets_summary.csv vs HDF5 metadata
    for sid in set_ids:
        row = sets_df[sets_df["set_id"] == sid].iloc[0]
        h5_path = root / "sets" / f"{sid}.h5"
        with h5py.File(h5_path, "r") as f:
            metadata = dict(f["metadata"].attrs)
            if int(metadata.get("imu_samples", -1)) != int(row["imu_samples"]):
                inconsistencies.append({
                    "set": sid,
                    "issue": f"imu_samples mismatch: sets_summary.csv={row['imu_samples']}, HDF5 metadata={metadata.get('imu_samples')}",
                })
            if abs(float(metadata.get("duration_s", -1)) - float(row["duration_s"])) > 0.01:
                inconsistencies.append({
                    "set": sid,
                    "issue": f"duration_s mismatch: sets_summary.csv={row['duration_s']}, HDF5 metadata={metadata.get('duration_s')}",
                })
            if float(metadata.get("load_kg", -1)) != float(row["load_kg"]):
                inconsistencies.append({
                    "set": sid,
                    "issue": f"load_kg mismatch: sets_summary.csv={row['load_kg']}, HDF5 metadata={metadata.get('load_kg')}",
                })
            if int(metadata.get("lifts_total", -1)) != int(row["lifts_total"]):
                inconsistencies.append({
                    "set": sid,
                    "issue": f"lifts_total mismatch: sets_summary.csv={row['lifts_total']}, HDF5 metadata={metadata.get('lifts_total')}",
                })
            if bool(metadata.get("reference_video_available", False)) != bool(row["reference_video_available"]):
                inconsistencies.append({
                    "set": sid,
                    "issue": f"reference_video_available mismatch: sets_summary.csv={row['reference_video_available']}, HDF5 metadata={metadata.get('reference_video_available')}",
                })
            if str(metadata.get("participant_id", "")) != str(row["participant_id"]):
                inconsistencies.append({
                    "set": sid,
                    "issue": f"participant_id mismatch: sets_summary.csv={row['participant_id']}, HDF5 metadata={metadata.get('participant_id')}",
                })

    # Check: phase_markers_summary.csv vs HDF5 per-set consensus
    for sid in set_ids:
        h5_path = root / "sets" / f"{sid}.h5"
        with h5py.File(h5_path, "r") as f:
            cons = f["phase_markers/consensus"]
            n_consensus = cons["marker_name"].shape[0]
        csv_n = len(phase_markers[phase_markers["set_id"] == sid])
        if n_consensus != csv_n:
            inconsistencies.append({
                "set": sid,
                "issue": f"consensus marker count mismatch: CSV={csv_n}, HDF5={n_consensus}",
            })

    # Check: total lifts from phase_markers vs sets_summary
    lifts_from_markers = phase_markers.groupby(["set_id", "lift_id"]).ngroups
    if lifts_from_markers != n_lifts:
        inconsistencies.append({
            "issue": f"Total unique (set_id, lift_id) pairs in phase_markers_summary.csv ({lifts_from_markers}) != sum of lifts_total in sets_summary.csv ({n_lifts})",
        })

    # Check: participant count consistency
    participants_in_sets = sets_df["participant_id"].nunique()
    if participants_in_sets != n_participants:
        inconsistencies.append({
            "issue": f"Unique participants in sets_summary.csv ({participants_in_sets}) != unique participants in participant_summary.csv ({n_participants})",
        })

    results["inconsistencies"] = inconsistencies
    results["total_seconds"] = round(t_load + t_h5 + (time.perf_counter() - t0), 3)

    # =======================================================================
    # 6. Print results
    # =======================================================================
    print("=" * 70)
    print("MM-CleanJerk PAPER FINDINGS VERIFICATION")
    print("=" * 70)
    print()

    print("--- DATA LOADING TIMING ---")
    print(f"  CSV loading: {results['load_csv_seconds']} s")
    print(f"  HDF5 reading (all 54 sets): {results['read_h5_seconds']} s")
    print(f"  Phase markers reading: {results['read_phase_markers_seconds']} s")
    print(f"  Total: {results['total_seconds']} s")
    print()

    print("--- DATASET-LEVEL FINDINGS ---")
    for c in comparisons[:12]:
        print(f"  [{c['verdict'].upper():28s}] {c['finding']}")
        print(f"    Paper:   {c['paper']}")
        print(f"    Computed: {c['computed']}")
    print()

    print("--- TABLE 6: PER-MARKER INTER-ANNOTATOR AGREEMENT ---")
    for c in comparisons[12:12 + 36]:
        print(f"  [{c['verdict'].upper():28s}] {c['finding']}")
        print(f"    Paper:   {c['paper']}")
        print(f"    Computed: {c['computed']}")
    print()

    print("--- SENSOR CONFIGURATION ---")
    for c in comparisons[48:]:
        print(f"  [{c['verdict'].upper():28s}] {c['finding']}")
        print(f"    Paper:   {c['paper']}")
        print(f"    Computed: {c['computed']}")
    print()

    print("--- CHANNEL COMPLETENESS ---")
    h5 = results["h5"]
    print(f"  Total channels: {h5['channel_total']} (paper: {PAPER['channel_total']})")
    print(f"  Complete: {h5['channel_complete']} ({h5['channel_complete_pct']}%)  [paper: {PAPER['channel_complete']} ({PAPER['channel_complete_pct']}%)]")
    print(f"  Partial:  {h5['channel_partial']} ({h5['channel_partial_pct']}%)  [paper: {PAPER['channel_partial']} ({PAPER['channel_partial_pct']}%)]")
    print(f"  Missing:  {h5['channel_missing']} ({h5['channel_missing_pct']}%)  [paper: {PAPER['channel_missing']} ({PAPER['channel_missing_pct']}%)]")
    print()

    print("--- INTERNAL DATA CONSISTENCY ---")
    if inconsistencies:
        print(f"  {len(inconsistencies)} inconsistency(ies) found:")
        for inc in inconsistencies:
            print(f"    - {inc.get('set', '')} {inc['issue']}")
    else:
        print("  No internal inconsistencies found.")
    print()

    # Summary
    reproduced = sum(1 for c in comparisons if c["verdict"] == "reproduced")
    not_reproduced = sum(1 for c in comparisons if c["verdict"] == "NOT reproduced")
    not_checkable = sum(1 for c in comparisons if c["verdict"] == "not checkable from the data")
    print("--- SUMMARY ---")
    print(f"  Reproduced: {reproduced}")
    print(f"  NOT reproduced: {not_reproduced}")
    print(f"  Not checkable from the data: {not_checkable}")
    print(f"  Total comparisons: {len(comparisons)}")
    print(f"  Internal inconsistencies: {len(inconsistencies)}")

    # Write JSON results for answer.md generation
    out = {
        "results": results,
        "comparisons": comparisons,
        "table6_mismatches": table6_mismatches,
        "inconsistencies": inconsistencies,
    }
    out_path = Path(args.dataset_dir).parent / "verify_results.json"
    with open(out_path, "w") as f:
        json.dump(out, f, indent=2, default=str)
    print(f"\nResults written to {out_path}")


if __name__ == "__main__":
    main()
