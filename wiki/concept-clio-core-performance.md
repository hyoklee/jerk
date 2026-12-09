# Concept: analysing MM-CleanJerk with and without clio-core

Measured 2026-12-08 on aurora-uan-0010 with
[../bench/jerk/perf_access.sh](../bench/jerk/perf_access.sh). Raw data:
[../bench/jerk/results/perf_access.jsonl](../bench/jerk/results/perf_access.jsonl).
The same analysis script ([../src/ref/jerk_verify.py](../src/ref/jerk_verify.py))
runs in both modes, and its output was identical in every repetition.

| Mean of 3 cold reps | Without (curl + unzip + h5py) | With clio-core |
|---|---|---|
| Get data | 46.8 s + 1.9 s | 21.3 s CAE ingest |
| Analysis | 3.72 s (reads 2.61 s) | 2.36 s (reads 0.55 s) |
| **Total** | **52.4 s** | **23.7 s** |
| Warm analysis (5 reps) | 3.01 s | 1.13 s |

**Why it is faster.**
- The ingest fetches only the needed zip members, with parallel ranged
  reads ([concept-cae-web-zip-ingest.md](concept-cae-web-zip-ingest.md)).
- Analysis reads decoded tensors from the CTE RAM tier, instead of opening
  54 HDF5 files on Lustre.

**Same effect inside agents.** The agents' own `verify.py` scripts re-run
in a median 1.4 s on clio-core against 6.0 s on the unzipped files (8
models). See [concept-alcf-models.md](concept-alcf-models.md).

Full report:
[../doc/20261209_jerk_clio_cae_alcf_models.md](../doc/20261209_jerk_clio_cae_alcf_models.md).
