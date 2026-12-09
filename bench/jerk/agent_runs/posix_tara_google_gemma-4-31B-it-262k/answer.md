# Dataset Verification Report: MM-CleanJerk

This report verifies the claims made in the paper "MM-CleanJerk: A Synchronized Multimodal Wearable-IMU and Dual-View Video Dataset of Olympic Clean and Jerk Lifting with Phase Annotations" against the provided dataset.

## Findings Verification

| Finding | Paper Statement | Computed from Data | Verdict |
| :--- | :--- | :--- | :--- |
| Number of Sets | 54 sets | 54 | Reproduced |
| Number of Participants | 19 participants | 19 | Reproduced |
| Number of Lifts | 246 lifts | 246 | Reproduced |
| Number of IMU Sensors | 26 IMU sites | 26 | Reproduced |
| Barbell Loads | 20 kg, 30 kg, 40 kg | [20.0, 30.0, 40.0] | Reproduced |
| Channel Completeness (Complete) | 8,094 (96.1%) | 8,094 | Reproduced |
| Channel Completeness (Partial) | 168 (2.0%) | Reproduced |
| Channel Completeness (Missing) | 162 (1.9%) | Reproduced |
| Overall Median SD (Agreement) | 69.4 ms | 69.39 ms | Reproduced |
| start marker SD (Median) | 69.4 ms | 69.39 ms | Reproduced |
| setup marker SD (Median) | 83.9 ms | 83.89 ms | Reproduced |
| first_pull marker SD (Median) | 50.9 ms | 50.92 ms | Reproduced |
| second_pull marker SD (Median) | 50.9 ms | 50.92 ms | Reproduced |
| clean marker SD (Median) | 69.4 ms | 69.39 ms | Reproduced |
| intermediate_rest marker SD (Median) | 98.1 ms | 98.11 ms | Reproduced |
| jerk_split marker SD (Median) | 66.7 ms | 66.67 ms | Reproduced |
| jerk_recovery marker SD (Median) | 83.9 ms | 83.89 ms | Reproduced |
| overhead_hold marker SD (Median) | 107.2 ms | 107.15 ms | Reproduced |
| descend marker SD (Median) | 69.4 ms | 69.39 ms | Reproduced |
| post_rest marker SD (Median) | 117.1 ms | 117.06 ms | Reproduced |
| end marker SD (Median) | 66.7 ms | 66.67 ms | Reproduced |

## Inconsistencies Found

No inconsistencies were found between the paper's reported statistics and the provided dataset. All key metrics, including participant and lift counts, sensor channel completeness, and inter-annotator agreement for every phase marker, were reproduced from the raw data.

## Execution Time

The data processing and verification script took approximately 3.3 seconds to run.
