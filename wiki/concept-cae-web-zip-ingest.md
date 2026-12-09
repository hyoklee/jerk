# Concept: CAE ingest of a zip on the web

**What.** In clio-core CAE, an `https://` source with an `iowarp::<tag>`
destination treats a remote zip like a one-file Dataverse dataset.
- CAE reads the zip's central directory with HTTP range requests.
- It selects members with `dataset_filter.include_patterns`, written as
  `<zip name>/<glob>`.
- It range-reads only those members (Zenodo answers `206 Partial Content`).
- Non-HDF5 members become byte blobs. HDF5 members go through the HDF5
  assimilator, where the `hdf5:*` pattern selects every dataset.

**Where.** [../omni/mm_cleanjerk.omni.yaml](../omni/mm_cleanjerk.omni.yaml)
([[source-omni]]).

**Tags produced.** `jerk/Dataset.zip/<member>` for the CSV and code files,
and `jerk/Dataset.zip/sets/set_XXXX.h5/<dataset path>` for the HDF5 datasets.
Blobs are `chunk_N`, `description` and `attributes`. A manifest lists the
members (62 for this OMNI). [../bench/jerk/cte_read.py](../bench/jerk/cte_read.py)
wraps the reads: `manifest()`, `read_csv()`, `read_array()` and `set_tag()`.

**Staging cache.** Members are staged under `CAE_DATAVERSE_CACHE`. This is
read by the *runtime*, so set it before `clio_run start`. With a warm cache,
a re-ingest takes 4.5 s instead of 21 s.

**Notes.**
- Members are fetched in parallel. The whole 162.6 MB zip is never
  downloaded, which is why the ingest beats a single curl download by about
  2× ([concept-clio-core-performance.md](concept-clio-core-performance.md)).
- Run the CAE unit tests directly (`cae_dataverse_ingest`,
  `cae_hdf5_assim`), not through ctest: ctest fixtures kill every running
  `clio_run`, private runtimes included.

Related: [concept-cae-hdf5-strings.md](concept-cae-hdf5-strings.md).
