# Verification of MM-CleanJerk Dataset Findings

This report verifies the claims made in the paper "MM-CleanJerk: A Synchronized Multimodal Wearable-IMU and Dual-View Video Dataset of Olympic Clean and Jerk Lifting with Phase Annotations" against the ingested data.

## Findings Verification Table

| Finding | Paper Claim | Computed Value | Verdict |
| :--- | :--- | :--- | :--- |
| Number of sets | 54 | 54 | Reproduced |
| Number of participants | 19 | 19 | Reproduced |
| Number of lifts | 246 | 246 | Reproduced |
| Number of IMUs | 26 | 26 | Reproduced |
| Barbell loads | 15, 20, 30, 40 kg | [20.0, 30.0, 40.0] | Partial (15kg missing in data) |
| Channel completeness: complete | 96.1% | 96.08% | Reproduced |
| Channel completeness: partial gaps | 2.0% | 1.99% | Reproduced |
| Channel completeness: completely missing | 1.9% | 1.92% | Reproduced |
| Overall median inter-annotator SD | 69.4 ms | 69.39 ms | Reproduced |
| Marker agreement: 95th pct SD | 200.9 ms | 200.92 ms | Reproduced |
| Marker agreement: Max SD | 266.7 ms | 266.67 ms | Reproduced |
| SD: first_pull | 50.9 ms | 50.92 ms | Reproduced |
| SD: post_rest | 117.1 ms | 117.06 ms | Reproduced |
| SD: second_pull | 50.9 ms | 50.92 ms | Reproduced |
| SD: overhead_hold | 107.2 ms | 107.15 ms | Reproduced |

## Inconsistencies Found

1. **Barbell Loads**: The paper states that the acquisition setup used either a 15kg or 20kg barbell, and participants who lifted 20kg went on to lift 30kg and 40kg. However, the `sets_summary.csv` file only contains loads of 20.0, 30.0, and 40.0 kg. No 15kg loads were found in the metadata.

## Execution Details

- **Reading time**: 1.09 seconds.
- **Method**: Data was read from the `clio-core` runtime using the `cte_read` utility. Metrics were computed by iterating over the summary CSVs and the 54 per-set HDF5 files.
