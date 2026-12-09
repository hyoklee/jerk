# Wiki Log

## [2026-12-09] perf | ALCF model sweep with clio-agent: clio-core vs Dataset.zip
- Ran 12 ALCF endpoints × {cte, posix} (24 runs) with clio-agent `develop`
  b4fd5bfab: 11 on Tara, plus mistral-large-4-nvfp4 on Minerva.
- The first sweep lost 17 runs to a clio-agent boot race ("no model
  provider"). Fixed on hyoklee/clio-agent
  `fix/provider-status-during-agent-boot` (395e0990d). The harness now waits
  for `readiness: ready`, and the 17 runs were repeated.
- Scoring was split into 18 checks plus 8 discovery checks that `paper.txt`
  cannot satisfy (paper: 10/18, 0/8). Regex false positives were found by
  reading every match and fixed.
- Best: inkling-2-small 7/8 in both modes. Then mistral-large-4 and
  nemotron-35-super-vl at 5/8.
- The agents found the set_0001/0003 lift-count mismatch, which was added to
  `src/ref/jerk_verify.py` as I-1.
- No contamination in any run.
- Created every page in this wiki. Reports:
  `doc/jerk_key_findings.md`, `doc/20261209_jerk_clio_cae_alcf_models.md`.

## [2026-12-08] perf | data access with and without clio-core
- `bench/jerk/perf_access.sh`, 3 cold reps plus 5 warm reps.
- curl, unzip and h5py: 52.4 s. CAE ingest and CTE reads: 23.7 s. Warm
  analysis: 3.01 s against 1.13 s.
- Identical JSON from both paths.

## [2026-12-08] ingest | MM-CleanJerk Dataset.zip into clio-core
- Updated clio-core to `dev` 3246e6379 and clio-agent to `develop`
  b4fd5bfab.
- Wrote `omni/mm_cleanjerk.omni.yaml`: CAE https source, ranged member reads
  from Zenodo, 62 manifest entries. Videos.zip is not ingested.
- The CAE HDF5 assimilator lost h5py vlen strings, UTF-8, enum and group
  attributes. Fixed on hyoklee/core `fix/cae-hdf5-strings` (43ab3a883), with
  unit tests.

## [2026-12-08] analysis | paper claims vs data
- Read `doc/jerk.pdf`. Wrote `src/ref/jerk_verify.py`, which reads either
  POSIX or clio-core.
- All counts, Table 6 and the channel-completeness numbers reproduce.
- Found: ±8 g in 13 sets, no 15 kg load, gyro saturation, the locations of
  the partial and missing channels, and that the synchronisation claims
  cannot be checked.

## [2026-12-08] models | ALCF endpoint check
- `list-endpoints` and the ALCF docs list 11 chat models on Tara (`ergo` is
  undocumented) and a new Minerva cluster.
- All of them answered a tool-call probe.
