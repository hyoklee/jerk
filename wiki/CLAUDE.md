# MM-CleanJerk Wiki — Schema

This wiki documents the MM-CleanJerk dataset (Samarasekera et al.,
arXiv:2611.41034; Zenodo 24676946). It covers what the data shows against the
paper, how the data is ingested into clio-core with CAE, and how ALCF models
analyse it through clio-agent. The pattern is [../llm-wiki.md](../llm-wiki.md).
The LLM maintains every file under `wiki/`. Raw sources are never modified:
the paper `../doc/jerk.pdf` and the Zenodo files, which are not stored in git.

## Directory layout

```
wiki/
  CLAUDE.md              ← this file (schema)
  index.md               ← catalog of all wiki pages
  log.md                 ← append-only event log, newest first
  overview.md            ← high-level synthesis
  source-*.md            ← one page per raw source (paper, CSV, HDF5 layout, OMNI)
  concept-*.md           ← reusable concept / entity pages
```

Long reports live in `../doc/`, with a `YYYYMMDD_` prefix for dated runs.
Code lives in `../src/` and `../bench/`, and OMNI files in `../omni/`.

## Page conventions

- GitHub-flavored markdown. Prose cross-references use `[[Page Title]]`;
  actual links use `[text](file.md)`.
- A source page lists: origin (URL or path), size, structure, key fields, and
  the clio-core tags it becomes.
- A concept page lists: definition, where it appears (files / tags / paths),
  numbers with their source, and related concepts.
- Every number is reproducible. Name the script or JSON it came from
  (usually `../src/ref/jerk_verify.py` →
  `../bench/jerk/results/reference_verify.json`).
- When a claim contradicts the paper, say so on the page and in
  [concept-paper-vs-data.md](concept-paper-vs-data.md).

## Workflows

### Ingest a new source (a Zenodo version, Videos.zip, another dataset)
1. Add or extend an OMNI file in `../omni/` and run it with `clio-cae`
   (`../bench/jerk/clio_env.sh`). Check the tags with `cte_read.manifest()`.
2. Write `source-<name>.md`.
3. Update the affected `concept-*.md` pages and `index.md`.
4. Append to `log.md`.

### Run a benchmark
1. Use `../bench/jerk/perf_access.sh` for data access, and `sweep.sh` /
   `run_agent_jerk.sh` for models. Score with `score_agents.py --rerun`
   and `summarize.py`.
2. Write a dated `../doc/YYYYMMDD_*.md`, then update
   [concept-clio-core-performance.md](concept-clio-core-performance.md),
   [concept-alcf-models.md](concept-alcf-models.md) and `log.md`.
3. Keep `wiki/`, `doc/` and `src/` locked during agent runs: the run script
   does this with `chmod 000`.

### Answer a query
1. Read `index.md`, then the pages it points to.
2. If the answer is new and durable, file it on a concept page and log it.

### Lint
- Orphan pages (no inbound link from `index.md` or another page).
- Numbers that disagree between pages and `reference_verify.json`.
- Fork branches noted here that have since been merged upstream.
