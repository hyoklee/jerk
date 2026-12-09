#!/bin/bash
# usage: perf_access.sh [reps]
# Data access for the MM-CleanJerk key-finding analysis, without and with
# clio-core, end to end (no agent):
#   posix: curl Dataset.zip from Zenodo -> unzip -> jerk_verify.py <dir> (h5py)
#   cte  : clio-cae omni (cold staging cache) -> jerk_verify.py --cte
# then 5 warm repeats of each analysis. Writes results/perf_access.jsonl.
reps=${1:-3}
here=$(cd "$(dirname "$0")" && pwd)
S=${JERK_SCRATCH:-/lus/flare/projects/IOWarp/hyoklee/jerk}
PY=$S/venv/bin/python
V=$here/../../src/ref/jerk_verify.py
out=$here/results/perf_access.jsonl
mkdir -p "$here/results" "$S/perf"
source "$here/clio_env.sh"
export CTP_LOG_LEVEL=error PYTHONPATH=$PYTHONPATH:$here
now() { date +%s.%N; }
el() { python3 -c "print(round($2-$1,3))"; }
URL=https://zenodo.org/records/24676946/files/Dataset.zip
for r in $(seq 1 "$reps"); do
  d=$S/perf/posix_$r.$(date +%s); mkdir -p "$d"
  t0=$(now); curl -s -L -m 900 -o "$d/Dataset.zip" "$URL"; t1=$(now)
  (cd "$d" && unzip -q Dataset.zip -d unz); t2=$(now)
  $PY "$V" "$d/unz" > "$d/verify.json"; t3=$(now)
  echo "{\"mode\":\"posix\",\"rep\":$r,\"download_s\":$(el $t0 $t1),\"unzip_s\":$(el $t1 $t2),\"analysis_s\":$(el $t2 $t3),\"total_s\":$(el $t0 $t3),\"inner\":$(python3 -c "import json;print(json.dumps(json.load(open('$d/verify.json'))['timings']))")}" | tee -a "$out"
  [ -d "$CAE_DATAVERSE_CACHE" ] && mv "$CAE_DATAVERSE_CACHE" "$S/perf/dvcache.$r.$(date +%s)"
  t0=$(now); (cd "$here/../.." && clio-cae omni/mm_cleanjerk.omni.yaml > "$S/perf/cae_$r.log" 2>&1); t1=$(now)
  (cd "$here" && $PY "$V" --cte > "$S/perf/cte_verify_$r.json" 2>/dev/null); t2=$(now)
  echo "{\"mode\":\"cte\",\"rep\":$r,\"ingest_s\":$(el $t0 $t1),\"analysis_s\":$(el $t1 $t2),\"total_s\":$(el $t0 $t2),\"inner\":$(python3 -c "import json;print(json.dumps(json.load(open('$S/perf/cte_verify_$r.json'))['timings']))")}" | tee -a "$out"
  python3 -c "
import json; a=json.load(open('$d/verify.json')); b=json.load(open('$S/perf/cte_verify_$r.json')); a.pop('timings'); b.pop('timings')
print('{\"mode\":\"check\",\"rep\":$r,\"identical\":%s}' % str(a==b).lower())" | tee -a "$out"
done
d=$(ls -d $S/perf/posix_1.* | head -1)/unz
for i in 1 2 3 4 5; do
  t0=$(now); $PY "$V" "$d" > /dev/null; t1=$(now)
  (cd "$here" && $PY "$V" --cte > /dev/null 2>&1); t2=$(now)
  echo "{\"mode\":\"warm\",\"rep\":$i,\"posix_analysis_s\":$(el $t0 $t1),\"cte_analysis_s\":$(el $t1 $t2)}" | tee -a "$out"
done
