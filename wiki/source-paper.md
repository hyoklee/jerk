# Source: the MM-CleanJerk paper

- **File:** [../doc/jerk.pdf](../doc/jerk.pdf)
- **Citation:** Samarasekera et al., "MM-CleanJerk: A Synchronized Multimodal
  Wearable-IMU and Dual-View Video Dataset of Olympic Clean and Jerk Lifting
  with Phase Annotations", arXiv:2611.41034 (2026).
- **Data:** Zenodo record 24676946 (doi:10.5281/zenodo.24676946), v1,
  CC-BY-4.0.

## Claims used as checks

| Section | Claim | Checked in |
|---|---|---|
| Abstract / Methods | 19 athletes, 54 sets, 246 lifts; 3 or 5 lifts per set | [[source-sets_summary_csv]] |
| Methods | 26 IMUs (6 joints × 2 sides × proximal/distal + upper/lower spine), 100 Hz; accel ±4 × 9.81 m/s², gyro ±1000 deg/s | [concept-imu-sensor-map.md](concept-imu-sensor-map.md) |
| Methods | Bar 15 or 20 kg plus 5/10 kg plates per side; start at 20 kg (15 kg if reduced), then 30 and 40 kg | [concept-paper-vs-data.md](concept-paper-vs-data.md) |
| Methods | Dual-view video at 30 fps for 28 sets | [[source-sets_summary_csv]] |
| Annotation | 12 phase markers per lift, 3 annotators | [concept-phase-markers.md](concept-phase-markers.md) |
| Technical Validation, Table 6 | SD of annotator frames: median 69.4, p95 200.9, max 266.7 ms; per-marker table | [concept-inter-annotator-agreement.md](concept-inter-annotator-agreement.md) |
| Technical Validation | 8,424 channels: 8,094 complete, 168 partial, 162 missing | [concept-channel-completeness.md](concept-channel-completeness.md) |
| Technical Validation | Sync: r 0.14 ± 0.28 → 0.79 ± 0.10; residual lag median 31.2, p75 76.6, p95 363.5 ms | not checkable without Videos.zip |
| Data Records | 123 files, 8.1 GB in total | Zenodo listing (Dataset.zip 162.6 MB + Videos.zip 7.9 GB) |

Plain text for agents: `pdftotext` output copied into every run workspace as
`paper.txt`. Scoring `paper.txt` as if it were an answer gives 10/18, and
0/8 on the discovery checks ([concept-alcf-models.md](concept-alcf-models.md)).
