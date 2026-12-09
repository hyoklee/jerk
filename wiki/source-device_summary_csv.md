# Source: Dataset.zip/device_summary.csv and data_dictionary.csv

## device_summary.csv
- **clio-core tag:** `jerk/Dataset.zip/device_summary.csv`. 26 rows, one per
  IMU.
- **Columns:** `short_code`, `anatomical_name`, `side`, `joint`, `position`,
  `accel_unit` (m/s^2), `gyro_unit` (deg/s), `sample_rate_hz` (100).
- The row order is the sensor axis (axis 1) of `imu_data/accel` and `gyro`;
  see [concept-imu-sensor-map.md](concept-imu-sensor-map.md).

## data_dictionary.csv
- **clio-core tag:** `jerk/Dataset.zip/data_dictionary.csv`. 41 rows of
  `file, field, dtype, unit, description`, covering every CSV column and
  every HDF5 dataset.

## code/
- `dataset_loader.py`, `example_usage.ipynb`, `requirements.txt`, stored as
  bytes under `jerk/Dataset.zip/code/*`. Not needed for the checks.
