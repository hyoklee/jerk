# Wiki Index

## Overview

- [Overview](overview.md) — MM-CleanJerk, what the data shows, clio-core and ALCF models in one page
- [Schema](CLAUDE.md) — how this wiki is kept
- [Log](log.md) — what was done, newest first

## Reports (../doc)

- [Key findings](../doc/jerk_key_findings.md) — every paper claim checked against Dataset.zip; 6 inconsistencies
- [2026-12-09 performance](../doc/20261209_jerk_clio_cae_alcf_models.md) — with/without clio-core timing; 12 ALCF models × {clio-core, zip}

## Sources

- [Paper](source-paper.md) — arXiv:2611.41034, the claims used as checks
- [sets_summary.csv](source-sets_summary_csv.md) — 54 sets: participant, load, lifts, samples, video flag
- [participant_summary.csv](source-participant_summary_csv.md) — 19 athletes (15 M / 4 F, 20–26 y)
- [phase_markers_summary.csv](source-phase_markers_summary_csv.md) — 2,952 consensus markers with SD
- [device_summary.csv, data_dictionary.csv, code/](source-device_summary_csv.md) — 26 IMUs; field dictionary
- [sets/set_XXXX.h5](source-set_h5.md) — per-set IMU tensors, metadata, consensus and annotator markers
- [OMNI](source-omni.md) — `omni/mm_cleanjerk.omni.yaml`: Zenodo zip → clio-core

## Concepts — data

- [Phase markers](concept-phase-markers.md) — 12 markers per lift; set_0001/0003 lift-count mismatch
- [Inter-annotator agreement](concept-inter-annotator-agreement.md) — Table 6 reproduced exactly
- [IMU sensor map and ranges](concept-imu-sensor-map.md) — 26 sensors; ±8 g in 13 sets; gyro saturation
- [Channel completeness](concept-channel-completeness.md) — 8,094 / 168 / 162 and where the gaps are
- [Paper vs data](concept-paper-vs-data.md) — running list of inconsistencies

## Concepts — clio-core and agents

- [CAE web-zip ingest](concept-cae-web-zip-ingest.md) — https zip members → CTE tags with ranged reads
- [CAE HDF5 strings fix](concept-cae-hdf5-strings.md) — vlen/UTF-8/enum/group attributes; fork branch fix/cae-hdf5-strings
- [clio-core performance](concept-clio-core-performance.md) — 23.7 s vs 52.4 s end to end; 2.7× warm
- [ALCF models](concept-alcf-models.md) — Tara and Minerva endpoints; sweep scores
- [clio-agent harness](concept-clio-agent-harness.md) — unattended runs, locks, boot-race fix

## Related wikis

- [NeuroFAIR](https://github.com/hyoklee/NeuroFAIR) — the wiki pattern this repo follows
