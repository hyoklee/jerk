# Concept: phase markers

**Definition.** Each lift is split by 12 ordered markers:
`start, setup, first_pull, second_pull, clean, intermediate_rest,
jerk_split, jerk_recovery, overhead_hold, descend, post_rest, end`.
Three annotators marked each one on the reference video (30 fps). The
consensus frame is converted to an IMU sample with
`imu_idx = round(frame × 100 / 30)`.

**Where.** [[source-phase_markers_summary_csv]] holds the consensus. In each
[[source-set_h5]], `/phase_markers/consensus/*` and
`/phase_markers/annotators/*` hold the consensus and the per-annotator rows.

**Numbers** (from `../bench/jerk/results/reference_verify.json`):
- 2,952 consensus rows = 246 lifts × 12, all with `n_annotators` = 3;
  8,856 annotator rows.
- No order violations: within every lift, the marker frames never decrease.
- Lift duration (start → end): median 17.68 s, range 8.27–28.43 s.
- **Lift-count mismatch:** set_0001 has lifts 1–4 annotated and set_0003 has
  lifts 1–6, while `lifts_total` = 5 for both, in both the CSV and
  `/metadata`. The totals agree (246) only because the two errors cancel.
  Three agents found this before the reference did
  ([concept-alcf-models.md](concept-alcf-models.md)).

Related: [concept-inter-annotator-agreement.md](concept-inter-annotator-agreement.md),
[concept-paper-vs-data.md](concept-paper-vs-data.md).
