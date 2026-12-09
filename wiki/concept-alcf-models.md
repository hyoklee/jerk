# Concept: ALCF inference models on MM-CleanJerk

**Endpoints checked 2026-12-08.** Sources: `list-endpoints` and the ALCF docs
models page.
- **Tara** (`https://inference-api.alcf.anl.gov/resource_server/tara/api/v1`),
  11 chat models:
  - the four from the newsletter: mistral-large-4, muse-spark-bf16,
    nemotron-35-super-vl, beam-1.0-fp8;
  - plus nemotron-3-ultra, google/gemma-4-31B-it-262k (262k context),
    openai/gpt-oss-120b (131k), openai/gpt-oss-20b (65k), inkling-2-small,
    inkling-bf16 and `ergo`. `ergo` is in list-endpoints but not in the docs
    table.
- **Minerva** (new cluster, `.../resource_server/minerva/api/v1`):
  mistral-large-4-nvfp4, inkling-2-small, muse-spark-bf16, ergo.
- clio-agent `develop` reaches all of them with provider `argonne_metis`
  and `CLIO_LM_API_BASE` set to the cluster's URL. Set
  `CLIO_LM_CONTEXT_WINDOW` per model: the gpt-oss and gemma models do not
  have 1M context.

**Sweep, 2026-12-09.** Each model ran once with the data in clio-core (cte)
and once with Dataset.zip (posix), with the same task and a 45-minute limit.
Harness: [concept-clio-agent-harness.md](concept-clio-agent-harness.md).
Scoring:
- 18 regex checks on `answer.md`, every match read by hand.
- **Discovery** is the 8 checks `paper.txt` cannot satisfy by itself
  ([concept-paper-vs-data.md](concept-paper-vs-data.md)). The paper scores
  10/18 and 0/8 discovery.
- No run touched any reference material.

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

**Takeaways.**
- **inkling-2-small** is the best model for this task: 7/8 discovery in both
  modes. It is the only model that found the gyro saturation.
- **mistral-large-4** (Tara 5/8; Minerva nvfp4 5/8 and 4/8) and
  **nemotron-35-super-vl** (5/8 with clio-core) come next.
- **gpt-oss-120b** is fast but copies paper numbers (1/8).
- **No usable answer:** gpt-oss-20b, beam-1.0-fp8, muse-spark-bf16 and ergo.
  muse-spark and ergo ran out the 45-minute limit; beam's output was
  truncated in one mode and produced no deliverables in the other.
- clio-core gave higher discovery for 4 models, lower for 1
  (nemotron-3-ultra, 2 vs 3) and equal for 3. With one run per cell, that is
  a tendency, not a result. The agents' scripts re-ran about 4× faster on
  clio-core.
- Agents beat the reference once: the set_0001/0003 lift-count mismatch
  ([concept-phase-markers.md](concept-phase-markers.md)).

Full tables:
[../doc/20261209_jerk_clio_cae_alcf_models.md](../doc/20261209_jerk_clio_cae_alcf_models.md).
Each run's deliverables:
[../bench/jerk/agent_runs/](../bench/jerk/agent_runs/).
