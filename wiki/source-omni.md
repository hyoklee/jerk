# Source: omni/mm_cleanjerk.omni.yaml

- **File:** [../omni/mm_cleanjerk.omni.yaml](../omni/mm_cleanjerk.omni.yaml)
- **Run:** `source bench/jerk/clio_env.sh && clio-cae omni/mm_cleanjerk.omni.yaml`
  against the private runtime in `bench/jerk/clio_jerk.yaml`: port 9813, RAM
  bdev 4 GB, CTE RAM tier 8 GB.

| Transfer | src | dst | Selection |
|---|---|---|---|
| 1 | `https://zenodo.org/records/24676946/files/Dataset.zip` | `iowarp::jerk` (format `hdf5`) | `Dataset.zip/*.csv`, `Dataset.zip/code/*`, `Dataset.zip/sets/*.h5`, `hdf5:*` |
| 2 | `.../files/README.md` | `iowarp::jerk_readme` (binary) | whole file |

The result is 62 manifest entries for Dataset.zip: 5 CSVs, 3 code files and
54 HDF5 files. The agent harness checks for these 62 rows before every run.
Videos.zip (7.9 GB) is deliberately not ingested. Mechanism:
[concept-cae-web-zip-ingest.md](concept-cae-web-zip-ingest.md).
