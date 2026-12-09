# Overview

**MM-CleanJerk** ([[source-paper]]) is a weightlifting dataset. 19 athletes
performed 246 Olympic clean-and-jerk lifts in 54 sets. 26 wearable IMUs
recorded accelerometer and gyroscope signals at 100 Hz, 28 of the sets also
have dual-view video, and three annotators marked 12 phases in every lift.
The Zenodo release holds `Dataset.zip` (5 CSV tables, a loader, and 54
per-set HDF5 files) and `Videos.zip`.

## What the data says about the paper

Almost every quantitative claim reproduces exactly from Dataset.zip: the
counts, the 2,952 phase markers, every cell of Table 6 (inter-annotator SD),
and the 8,094 / 168 / 162 channel completeness split. See
[concept-phase-markers.md](concept-phase-markers.md),
[concept-inter-annotator-agreement.md](concept-inter-annotator-agreement.md)
and [concept-channel-completeness.md](concept-channel-completeness.md).

Six things do not match or are not stated
([concept-paper-vs-data.md](concept-paper-vs-data.md)):
- set_0001 and set_0003 have 4 and 6 annotated lifts but are listed with 5;
- 13 sets record accelerometer values up to ±8 g, although the stated range
  is ±4 g;
- the 15 kg load is never used;
- the gyroscope saturates at its 1000 deg/s rail;
- the partial channels are all in sets 8 and 11;
- the synchronisation claims cannot be checked without the videos.

## clio-core

[omni/mm_cleanjerk.omni.yaml](../omni/mm_cleanjerk.omni.yaml) has CAE
range-read the needed members straight out of the Zenodo zip
([concept-cae-web-zip-ingest.md](concept-cae-web-zip-ingest.md)). That
required a fix to the CAE HDF5 assimilator for h5py-written strings and
attributes ([concept-cae-hdf5-strings.md](concept-cae-hdf5-strings.md)).
With clio-core, getting the data and analysing it takes 23.7 s, against
52.4 s for download, unzip and h5py. Warm analysis is 2.7× faster
([concept-clio-core-performance.md](concept-clio-core-performance.md)).

## Models

12 ALCF endpoints (11 on Tara, plus mistral-large-4-nvfp4 on the new Minerva
cluster) were run through clio-agent, once with clio-core and once with the
raw zip ([concept-alcf-models.md](concept-alcf-models.md)).
- inkling-2-small found 7 of the 8 findings that are not in the paper, in
  both modes.
- mistral-large-4 and nemotron-35-super-vl reached 5/8.
- Three agents found the set_0001/0003 lift-count mismatch, which the
  reference script had missed.
