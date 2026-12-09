# source me: clio-core dev build with CAE http(s) + HDF5 (~/clio-core.dev/build-jerk)
B=${CLIO_CORE_BIN:-$HOME/clio-core.dev/build-jerk/bin}
export LD_LIBRARY_PATH=$B:/opt/aurora/26.181.0/oneapi/compiler/latest/lib:/home/hyoklee/miniconda3/envs/iowarp/lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}
export PATH=$B:$PATH
export PYTHONPATH=$B
export CLIO_SERVER_CONF=${CLIO_SERVER_CONF:-$HOME/jerk/bench/jerk/clio_jerk.yaml}
export CAE_DATAVERSE_CACHE=${CAE_DATAVERSE_CACHE:-/lus/flare/projects/IOWarp/hyoklee/jerk/dvcache}
