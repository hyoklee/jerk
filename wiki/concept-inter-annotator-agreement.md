# Concept: inter-annotator agreement (Table 6)

**Definition.** For each marker of each lift, `sd_ms` is the standard
deviation of the three annotators' frames, converted to milliseconds at
30 fps (1 frame ≈ 33.3 ms).

**Reproduced exactly**, both from `sd_ms` in
[[source-phase_markers_summary_csv]] and recomputed from
`/phase_markers/annotators` in the 54 HDF5 files (0 mismatches):

| Scope | median | p95 | max (ms) |
|---|---|---|---|
| all 2,952 markers | 69.4 | 200.9 | 266.7 |
| first_pull | 50.9 | 170.2 | 250.2 |
| second_pull | 50.9 | 101.4 | 183.6 |
| end | 66.7 | 171.1 | 234.1 |
| jerk_split | 66.7 | 192.4 | 236.5 |
| clean | 69.4 | 153.7 | 189.5 |
| descend | 69.4 | 183.6 | 214.3 |
| start | 69.4 | 216.2 | 250.2 |
| jerk_recovery | 83.9 | 207.0 | 250.2 |
| setup | 83.9 | 194.6 | 240.4 |
| intermediate_rest | 98.1 | 214.3 | 251.7 |
| overhead_hold | 107.2 | 232.3 | 266.7 |
| post_rest | 117.1 | 216.9 | 250.2 |

Fast, well-defined events (the pulls) agree best. Rest and hold boundaries,
which have no sharp movement onset, agree worst.

Related: [concept-phase-markers.md](concept-phase-markers.md).
