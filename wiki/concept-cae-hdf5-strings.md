# Concept: CAE and h5py strings and attributes

**Problem** (clio-core `dev` 3246e6379). The MM-CleanJerk files are written
by h5py, and the CAE HDF5 assimilator lost several of their parts:
- **variable-length string datasets** (`marker_name`, `annotator_id`) were
  stored as raw heap pointers;
- **UTF-8 attributes** (`/participant_metadata`) failed to convert, because
  the memory type was ASCII. This produced 162 HDF5-DIAG errors per ingest;
- **enum/bool attributes** (`reference_video_available`) became `null`;
- **attributes on non-root groups** (`/metadata`,
  `/participant_metadata`) were dropped.

**Fix.** hyoklee/core branch `fix/cae-hdf5-strings`, commit 43ab3a883, file
`context-assimilation-engine/core/src/factory/hdf5_file_assimilator.cc`:
- Attribute strings use the file type's charset for both vlen and
  fixed-length strings. Enums are written as their member name, with
  TRUE/FALSE as JSON booleans.
- Every non-root group that has attributes, and passes the filter or holds a
  selected dataset, gets a tag `<prefix>/<group path>` with an
  `attributes` blob.
- Vlen string datasets are read with a vlen memory type and stored as
  NUL-terminated records, described as `tensor<vstring, n>`. Fixed strings
  are described as `tensor<S<size>, n>`.
- Test: `test/unit/hdf5_assim/test_hdf5_assim.cc` (Dataset 6). Both
  `cae_hdf5_assim` and `cae_dataverse_ingest` (6/6) pass.

**Readers** must handle the new forms.
[../bench/jerk/cte_read.py](../bench/jerk/cte_read.py) `read_array()`
splits `vstring` on NUL into an object array, and maps `S<n>` to
`numpy.dtype("S<n>")`.

**Status.** Pushed to the fork only. No upstream pull request has been
opened yet.

Related: [concept-cae-web-zip-ingest.md](concept-cae-web-zip-ingest.md),
[[source-set_h5]].
