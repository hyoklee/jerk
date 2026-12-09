import pandas as pd, numpy as np, os

# Read summary CSVs
sets = pd.read_csv('Dataset/sets_summary.csv')
phase = pd.read_csv('Dataset/phase_markers_summary.csv')

# Basic counts
num_sets = len(sets)
num_participants = sets['participant_id'].nunique()
num_lifts = sets['lifts_total'].sum()
num_phase_markers = len(phase)

# Phase markers per lift average
phase_per_lift = phase.groupby('lift_id').size().mean()

# Annotators per marker stats
n_annotators = phase['n_annotators'].mean()

# Inter-annotator agreement metrics
mean_sd_frames = phase['sd_frames'].mean()
mean_sd_ms = phase['sd_ms'].mean()

# Sensor completeness: ratio of actual samples to expected (duration*100*27)
sets['expected_samples'] = sets['duration_s']*sets['sample_rate_hz']*27
sets['completeness'] = sets['imu_samples']/sets['expected_samples']
avg_completeness = sets['completeness'].mean()

# Barbell loads
unique_loads = sets['load_kg'].unique()
load_counts = sets['load_kg'].value_counts().to_dict()

print('num_sets', num_sets)
print('num_participants', num_participants)
print('num_lifts', num_lifts)
print('num_phase_markers', num_phase_markers)
print('average_phase_markers_per_lift', phase_per_lift)
print('mean_n_annotators', n_annotators)
print('average_sd_frames', mean_sd_frames)
print('average_sd_ms', mean_sd_ms)
print('average_completeness', avg_completeness)
print('unique_loads', unique_loads)
print('load_counts', load_counts)
