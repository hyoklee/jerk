# Concept: paper vs data

Running list of where Dataset.zip disagrees with, or goes beyond,
[[source-paper]]. The full table, with what reproduces, is in
[../doc/jerk_key_findings.md](../doc/jerk_key_findings.md).

| ID | Finding | Page |
|---|---|---|
| I-1 | set_0001 has 4 annotated lifts and set_0003 has 6, while `lifts_total` = 5 for both | [concept-phase-markers.md](concept-phase-markers.md) |
| I-2 | 13 sets recorded at ±8 g (up to 78.45 m/s²); the paper states ±4 g | [concept-imu-sensor-map.md](concept-imu-sensor-map.md) |
| I-3 | No 15 kg load in any set (20 / 30 / 40 kg only); P0008 and P0009 went from 20 kg straight to 40 kg | [[source-sets_summary_csv]] |
| I-4 | Gyroscope saturates at 999 deg/s (908 samples) | [concept-imu-sensor-map.md](concept-imu-sensor-map.md) |
| I-5 | Partial channels only in sets 8 and 11; missing sensors in 13 other sets | [concept-channel-completeness.md](concept-channel-completeness.md) |
| I-6 | Synchronisation statistics (r 0.79, 31.2 ms lag) need Videos.zip; no sync fields are stored in the HDF5 files | — |

Agents were scored on 8 "discovery" checks: I-1 to I-6, with I-2 split into
"above 4 g" and "13 sets", plus the 42 × 5 / 12 × 3 lifts-per-set split. See
[concept-alcf-models.md](concept-alcf-models.md).
