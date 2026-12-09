# Concept: channel completeness

**Definition.** A channel is one (set, sensor, axis, modality):
54 × 26 × 3 × 2 = 8,424 channels.
- *complete*: no NaN;
- *partial*: some NaN;
- *missing*: all NaN, meaning the sensor was absent for that set.

**Numbers** (match the paper): 8,094 complete (96.1 %), 168 partial
(2.0 %), 162 missing (1.9 %).

**Where (not in the paper):**
- Partial: all 168 are in set_0008 (156 channels; every sensor has a few
  NaN samples) and set_0011 (12 channels; 2 sensors × 6, one sample each).
- Missing: 27 whole sensors × 6 channels, in 13 sets: 0001, 0002, 0030–0034
  and 0043–0048. Different sensors drop out in different sets; LKD and RKD
  are the most frequent.

Related: [concept-imu-sensor-map.md](concept-imu-sensor-map.md),
[[source-set_h5]].
