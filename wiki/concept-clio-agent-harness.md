# Concept: the unattended clio-agent harness

**Scripts.**
- [../bench/jerk/run_agent_jerk.sh](../bench/jerk/run_agent_jerk.sh) `<model> <cte|posix> [tara|minerva]`
- [sweep.sh](../bench/jerk/sweep.sh), which skips any run that already has
  `meta.json`
- [score_agents.py](../bench/jerk/score_agents.py) `--rerun`
- [summarize.py](../bench/jerk/summarize.py)

**Per run.**
1. Builds a fresh workspace `agent_runs/<mode>_<cluster>_<model>/` with
   `paper.txt` and the prompt. cte mode adds `cte_read.py`, `clio_env.sh`,
   the runtime YAML and the OMNI file, and first checks for 62 manifest
   rows. posix mode adds `Dataset.zip`.
2. Uses its own `CLIO_AGENT_HOME` on /lus/flare: /home hits per-OST quota
   (EDQUOT) on Aurora, and the server then misreports it as "no model
   provider".
3. Locks everything a run should not read with `chmod 000`: `src/`, `doc/`,
   `wiki/`, results, reference copies, other runs and agent homes. Unlocks on
   exit.
4. Starts `clio start` and waits for **`"readiness":"ready"`** in
   `/v1/health`. Then it runs `clio-agent -q --json --workspace` under a
   2,700 s timeout, with a Stop hook (`deliverables_stop_hook.py`) that
   re-drives the turn until `verify.py` and `answer.md` exist.

**Boot race (fixed).** On `develop` b4fd5bfab, `GET /v1/providers/lm`
answered `state: idle, configured: false` while the startup agent build was
still running. The client waits only on `configuring`, so 12 of 23 runs
failed in about 40 s. Fix: hyoklee/clio-agent
`fix/provider-status-during-agent-boot` (395e0990d), which reports
`configuring` while `want_agent` is set and the construction task is
pending. Includes a regression test.

A second failure hit 5 runs: the client's 30 s registration request timed
out while the 47 s marketplace sync was in flight. Waiting for `readiness`
(rather than `healthy`) avoids both failures.

**Testing clio-agent on Aurora.** `CLIO_TEST_RUNTIME_ROOT` must be inside the
checkout, which is on /home (EDQUOT). Instead, rsync the checkout without
`.git` to /lus/flare and run pytest there. The editable install still
imports `~/src/clio-agent/src`.

Related: [concept-alcf-models.md](concept-alcf-models.md).
