# Concept: IMU sensor map and ranges

**Layout.** There are 26 IMUs:
- 6 joints (ankle, knee, hip, wrist, elbow, shoulder) × 2 sides × 2
  positions (proximal `P` / distal `D`);
- plus upper (`US`) and lower (`LS`) spine.

Short codes such as `RKP` (right knee proximal) and `LAD` (left ankle distal)
come from `device_summary.csv` ([[source-device_summary_csv]]). In each
[[source-set_h5]], `imu_data/accel` and `imu_data/gyro` are
`(samples, 26, 3)` float32, with the sensor order given by
`imu_data/sensor_names` (stored as `S4`) and the axes x/y/z.

**Sampling.** 100 Hz in every file (`imu_fs_hz`, `sample_rate_hz`). Also
`imu_samples` = `duration_s` × 100.

**Ranges against the paper** (stated ±4 × 9.81 m/s² and ±1000 deg/s):
- Accelerometer: 41 sets clip at 39.23 m/s² (4 g). In **13 sets** the values
  reach 78.45 m/s² (≈ 8 g), with 6,018 samples above 4 g, mostly on ankle and
  knee sensors. These are sets 0004–0009 and 0011 (participants P0003–P0006)
  and 0049–0054 (P0018–P0019). Those sessions were evidently recorded at
  ±8 g.
- Gyroscope: max 999.0 deg/s, with 908 samples at ≥ 999. The signal
  saturates at the rail, so peak angular velocities are clipped.

Related: [concept-paper-vs-data.md](concept-paper-vs-data.md),
[concept-channel-completeness.md](concept-channel-completeness.md).
