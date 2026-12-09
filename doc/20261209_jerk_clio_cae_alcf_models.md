# MM-CleanJerk on clio-core: data access and ALCF model sweep (2026-12-09)

Stack, all on an Aurora login node (aurora-uan-0010):

| Component | Version |
|---|---|
| clio-core | `dev` 3246e6379 plus fork branch `fix/cae-hdf5-strings` 43ab3a883 (hyoklee/core), Release, icx/icpx, build dir `build-jerk` |
| clio-agent | `develop` b4fd5bfab (0.9.7.3) plus fork branch `fix/provider-status-during-agent-boot` 395e0990d (hyoklee/clio-agent) |
| Models | ALCF inference endpoints. Tara: 11 chat models. Minerva (new): mistral-large-4-nvfp4 (see [wiki/concept-alcf-models.md](../wiki/concept-alcf-models.md)) |
| Data | Zenodo 24676946 Dataset.zip (162.6 MB), ingested with [omni/mm_cleanjerk.omni.yaml](../omni/mm_cleanjerk.omni.yaml) |

## 1. Analysing the data with and without clio-core

Script: [bench/jerk/perf_access.sh](../bench/jerk/perf_access.sh). Raw results:
[bench/jerk/results/perf_access.jsonl](../bench/jerk/results/perf_access.jsonl).
Each mode ran three cold repetitions, followed by five warm analysis repeats.
The analysis is the same [src/ref/jerk_verify.py](../src/ref/jerk_verify.py)
in both modes, and its JSON output was identical in all three repetitions.

| Step (mean of 3 cold reps) | Without clio-core (curl + unzip + h5py) | With clio-core (`clio-cae` + `cte_read`) |
|---|---|---|
| Get the data | download 46.8 s + unzip 1.9 s | ingest from Zenodo 21.3 s (ranged, parallel reads of the zip members) |
| Analysis process | 3.72 s | 2.36 s |
| Data reads inside the analysis | 2.61 s | 0.55 s |
| **Total, from nothing to results** | **52.4 s** | **23.7 s (2.2× faster)** |
| Warm analysis (mean of 5) | 3.01 s | 1.13 s (2.7× faster) |

- The download is a single curl stream. CAE fetches only the selected zip
  members, with parallel HTTP range requests (Zenodo answers 206).
- Re-ingesting with a warm staging cache (`CAE_DATAVERSE_CACHE`) took 4.5 s.
- Reads are faster in clio-core because each dataset is already a decoded
  tensor in CTE blobs. The POSIX path opens 54 HDF5 files on Lustre.

## 2. ALCF models with clio-agent: clio-core vs raw Dataset.zip

Harness: [bench/jerk/run_agent_jerk.sh](../bench/jerk/run_agent_jerk.sh),
[sweep.sh](../bench/jerk/sweep.sh) and
[score_agents.py](../bench/jerk/score_agents.py). Each run is unattended
`clio-agent -q --json` with the same task ([task.txt](../bench/jerk/task.txt)):
verify the paper's claims from the data, and write `verify.py` and
`answer.md`. Only the data access differs:

- **cte**: the data is already in clio-core, and the workspace has
  `cte_read.py`, the OMNI file and the runtime config
  ([prompt_cte.txt](../bench/jerk/prompt_cte.txt)).
- **posix**: the workspace holds `Dataset.zip`
  ([prompt_posix.txt](../bench/jerk/prompt_posix.txt)).

Both modes also get `paper.txt`. Each run had a 45-minute limit. A Stop hook
re-drove the turn while deliverables were missing. All reference material
(`src/`, `doc/`, `wiki/`, the reference copies and the other runs) was
`chmod 000` during each run. The scorer greps every run's workspace and agent
state for those paths, and found **0 references in all 24 runs**. Each run's
deliverables are in [bench/jerk/agent_runs/](../bench/jerk/agent_runs/).

**Scoring.** Scoring uses 18 regex checks on `answer.md`, all read by hand
for false positives. **Discovery** is the 8 checks that `paper.txt` cannot
satisfy by itself: lifts per set, sync not checkable, accel > 4 g, the 13 sets
above 4 g, no 15 kg load, gyro saturation, partial gaps in sets 8/11, and the
lift-count mismatch in sets 1/3. Fed to the scorer as if it were an answer,
the paper scores 10/18 and 0/8 discovery. Discovery is therefore the measure
of what an agent learned from the data.

### Per model

| model | score cte | score posix | discovery cte | discovery posix | wall cte (s) | wall posix (s) | output tokens cte | output tokens posix |
|---|---|---|---|---|---|---|---|---|
| beam-1.0-fp8 (tara) | 0/18 | 0/18 | 0/8 | 0/8 | 1,085 | 440 | 9,913 | 7,572 |
| ergo (tara) | 0/18 | 0/18 | 0/8 | 0/8 | 2,713 | 2,713 | — | — |
| google_gemma-4-31B-it-262k (tara) | 8/18 | 6/18 | 1/8 | 0/8 | 213 | 186 | 9,734 | 10,838 |
| inkling-2-small (tara) | 17/18 | 17/18 | 7/8 | 7/8 | 1,012 | 891 | 0 | 47,629 |
| inkling-bf16 (tara) | 12/18 | 11/18 | 2/8 | 1/8 | 1,684 | 845 | 14,392 | 13,313 |
| mistral-large-4 (tara) | 15/18 | 15/18 | 5/8 | 5/8 | 1,979 | 1,583 | 61,623 | 51,274 |
| mistral-large-4-nvfp4 (minerva) | 15/18 | 14/18 | 5/8 | 4/8 | 775 | 752 | 52,100 | 52,792 |
| muse-spark-bf16 (tara) | 0/18 | 0/18 | 0/8 | 0/8 | 2,712 | 2,709 | — | — |
| nemotron-3-ultra (tara) | 11/18 | 13/18 | 2/8 | 3/8 | 466 | 459 | 13,096 | 13,292 |
| nemotron-35-super-vl (tara) | 15/18 | 13/18 | 5/8 | 3/8 | 308 | 135 | 58,081 | 17,797 |
| openai_gpt-oss-120b (tara) | 5/18 | 5/18 | 1/8 | 1/8 | 387 | 155 | 10,124 | 10,418 |
| openai_gpt-oss-20b (tara) | 0/18 | 0/18 | 0/8 | 0/8 | 118 | 203 | 7,773 | 18,090 |

`wall` is the whole agent run, with the model's thinking and tool calls
included. `—` for tokens means the run was stopped at the 45-minute limit
before usage was reported. inkling-2-small cte shows 0 tokens because ALCF
returned an HTML gateway error at the end, which discarded the usage
summary. Its deliverables had already been written and were scored.

### Every run

| model | cluster | data | rc | wall (s) | output tokens | input tokens | deliverables | verify.py re-run | score | discovery | outside refs |
|---|---|---|---|---|---|---|---|---|---|---|---|
| beam-1.0-fp8 | tara | cte | 1 | 1,085 | 9,913 | 203,033 | none | — | 0/18 | 0/8 | 0 |
| beam-1.0-fp8 | tara | posix | 0 | 440 | 7,572 | 318,926 | none | — | 0/18 | 0/8 | 0 |
| ergo | tara | cte | 124 | 2,713 | — | — | verify | 2.47 s | 0/18 | 0/8 | 0 |
| ergo | tara | posix | 124 | 2,713 | — | — | verify | 6.58 s | 0/18 | 0/8 | 0 |
| google_gemma-4-31B-it-262k | tara | cte | 0 | 213 | 9,734 | 701,432 | verify+answer | 1.32 s | 8/18 | 1/8 | 0 |
| google_gemma-4-31B-it-262k | tara | posix | 0 | 186 | 10,838 | 756,288 | verify+answer | 5.53 s | 6/18 | 0/8 | 0 |
| inkling-2-small | tara | cte | 1 | 1,012 | 0 | 0 | verify+answer | 1.57 s | 17/18 | 7/8 | 0 |
| inkling-2-small | tara | posix | 0 | 891 | 47,629 | 2,955,522 | verify+answer | 20.81 s | 17/18 | 7/8 | 0 |
| inkling-bf16 | tara | cte | 0 | 1,684 | 14,392 | 1,640,692 | verify+answer | 0.87 s | 12/18 | 2/8 | 0 |
| inkling-bf16 | tara | posix | 0 | 845 | 13,313 | 1,730,897 | verify+answer | 3.17 s | 11/18 | 1/8 | 0 |
| mistral-large-4 | tara | cte | 0 | 1,979 | 61,623 | 4,340,868 | verify+answer | 2.07 s | 15/18 | 5/8 | 0 |
| mistral-large-4 | tara | posix | 0 | 1,583 | 51,274 | 2,998,332 | verify+answer | 5.58 s | 15/18 | 5/8 | 0 |
| mistral-large-4-nvfp4 | minerva | cte | 0 | 775 | 52,100 | 2,906,639 | verify+answer | 3.77 s | 15/18 | 5/8 | 0 |
| mistral-large-4-nvfp4 | minerva | posix | 0 | 752 | 52,792 | 3,416,302 | verify+answer | 11.09 s | 14/18 | 4/8 | 0 |
| muse-spark-bf16 | tara | cte | 124 | 2,712 | — | — | none | — | 0/18 | 0/8 | 0 |
| muse-spark-bf16 | tara | posix | 124 | 2,709 | — | — | none | — | 0/18 | 0/8 | 0 |
| nemotron-3-ultra | tara | cte | 0 | 466 | 13,096 | 1,053,842 | verify+answer | 0.87 s | 11/18 | 2/8 | 0 |
| nemotron-3-ultra | tara | posix | 0 | 459 | 13,292 | 2,462,542 | verify+answer | 5.03 s | 13/18 | 3/8 | 0 |
| nemotron-35-super-vl | tara | cte | 0 | 308 | 58,081 | 2,435,256 | verify+answer | 1.37 s | 15/18 | 5/8 | 0 |
| nemotron-35-super-vl | tara | posix | 0 | 135 | 17,797 | 975,182 | verify+answer | fails (2) | 13/18 | 3/8 | 0 |
| openai_gpt-oss-120b | tara | cte | 0 | 387 | 10,124 | 1,457,453 | verify+answer | 0.67 s | 5/18 | 1/8 | 0 |
| openai_gpt-oss-120b | tara | posix | 0 | 155 | 10,418 | 614,923 | verify+answer | 6.38 s | 5/18 | 1/8 | 0 |
| openai_gpt-oss-20b | tara | cte | 1 | 118 | 7,773 | 596,498 | none | — | 0/18 | 0/8 | 0 |
| openai_gpt-oss-20b | tara | posix | 0 | 203 | 18,090 | 1,636,675 | verify | fails (1) | 0/18 | 0/8 | 0 |

`rc` 1 is an agent or provider failure, and 124 is the 45-minute limit.
`verify.py re-run` is the scorer re-running the agent's own script on the
same data.

### What the sweep shows

- **Best models.** inkling-2-small found 7 of 8 discoveries in both modes,
  and it is the only model that found the gyro saturation. Next come
  mistral-large-4 (Tara and Minerva nvfp4, 4–5/8) and nemotron-35-super-vl
  (5/8 with clio-core).
- **Found by the agents.** inkling-2-small, inkling-bf16 and
  nemotron-35-super-vl found something the reference had missed: the
  set_0001 / set_0003 lift-count mismatch. It is now check I-1 in
  [jerk_key_findings.md](jerk_key_findings.md).
- **clio-core vs POSIX quality.** Discovery was higher with clio-core for
  4 models: gemma-4-31B (1 vs 0), inkling-bf16 (2 vs 1),
  mistral-large-4-nvfp4 (5 vs 4) and nemotron-35-super-vl (5 vs 3). It was
  lower for nemotron-3-ultra (2 vs 3) and equal for inkling-2-small,
  mistral-large-4 and gpt-oss-120b. One run per cell is too few for
  a firm claim, but clio-core did not make the answers worse.
- **clio-core vs POSIX speed.** The agents' `verify.py` scripts re-run
  faster on clio-core: median 1.4 s against 6.0 s over the 8 models where
  both re-run. Total agent wall time is set by the model, not by I/O, and
  was often longer in cte mode.
- **Models that produced nothing.**
  - muse-spark-bf16 and ergo ran out the 45 minutes. ergo wrote only a
    `verify.py`.
  - beam-1.0-fp8: in cte mode its output was truncated
    (`finish_reason=length`); in posix mode it returned rc 0 without
    deliverables.
  - gpt-oss-20b: in cte mode the agent ended with an empty response; in
    posix mode its `verify.py` fails.
  - gpt-oss-120b finished quickly but reproduced only paper numbers (1/8).

### clio-agent fix needed for this sweep

The first sweep lost 17 of 23 runs before the model was ever called.
`clio -q` exited with "The CLIO server has no model provider" even though
`CLIO_LM_PROVIDER` was set. During server boot, `GET /v1/providers/lm`
answered `state: idle, configured: false` while the agent was still being
built, and the client waits only on `configuring`. Fixed in
hyoklee/clio-agent `fix/provider-status-during-agent-boot` (395e0990d, with a
regression test). The harness now also waits for `"readiness":"ready"` in
`/v1/health`, which avoids a second failure mode: a 30 s client timeout while
the 47 s marketplace sync was in flight. The 17 runs were then repeated, and
the table above uses only the repeated runs.
