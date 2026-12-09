# jerk

An LLM wiki for **MM-CleanJerk**: A Synchronized Multimodal Wearable-IMU and
Dual-View Video Dataset of Olympic Clean and Jerk Lifting with Phase
Annotations (Samarasekera et al., arXiv:2611.41034;
[doc/jerk.pdf](doc/jerk.pdf); data on Zenodo, doi:10.5281/zenodo.24676946).

It follows the [LLM wiki pattern](llm-wiki.md) used by
[NeuroFAIR](https://github.com/hyoklee/NeuroFAIR). Start at
[wiki/index.md](wiki/index.md).

## Results

- **Paper vs data** ([doc/jerk_key_findings.md](doc/jerk_key_findings.md)):
  - Counts, every Table 6 cell and the channel-completeness numbers
    reproduce exactly.
  - Six findings are not in the paper:
    - lift-count errors in set_0001 and set_0003;
    - ±8 g instead of ±4 g in 13 sets;
    - no 15 kg load;
    - gyroscope saturation;
    - the locations of the partial and missing channels;
    - the synchronisation claims cannot be checked without the videos.
- **clio-core**
  ([doc/20261209_jerk_clio_cae_alcf_models.md](doc/20261209_jerk_clio_cae_alcf_models.md)):
  getting and analysing the data takes 23.7 s with a CAE ingest straight
  from Zenodo, against 52.4 s for download, unzip and h5py. Warm analysis
  is 2.7× faster.
- **ALCF models through clio-agent** (same document): 12 endpoints on Tara
  and Minerva, each with clio-core and with the raw zip. inkling-2-small
  found 7 of 8 findings that are not in the paper.

## Layout

| Path | What |
|---|---|
| `wiki/` | the LLM-maintained wiki ([schema](wiki/CLAUDE.md)) |
| `doc/` | paper and reports |
| `omni/mm_cleanjerk.omni.yaml` | clio-core CAE OMNI: Zenodo Dataset.zip → `iowarp::jerk` |
| `src/ref/jerk_verify.py` | reference verification (`<unzipped dir>` or `--cte`) |
| `bench/jerk/` | runtime config, `cte_read.py`, timing script, agent harness, scorer, results, each agent run's deliverables |

## Reproduce

```bash
source bench/jerk/clio_env.sh                 # clio-core build with the CAE HDF5 fix
clio_run start &                              # private runtime, port 9813
clio-cae omni/mm_cleanjerk.omni.yaml          # ingest from Zenodo
PYTHONPATH=bench/jerk:$PYTHONPATH python src/ref/jerk_verify.py --cte
bench/jerk/perf_access.sh                     # with vs without clio-core
bench/jerk/sweep.sh && bench/jerk/score_agents.py <runs> --rerun > bench/jerk/results/agents.json
```

You need clio-core from hyoklee/core `fix/cae-hdf5-strings` and clio-agent
from hyoklee/clio-agent `fix/provider-status-during-agent-boot`, until both
fixes are merged upstream.
