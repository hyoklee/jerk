#!/bin/bash
# usage: run_agent_jerk.sh <model> <cte|posix> [cluster]
# CLIO Agent (clio-agent develop, unattended `clio-agent -q --workspace`,
# ~/.local/share/clio-dev) on an ALCF inference model identifies and verifies
# the MM-CleanJerk paper's key findings from its data:
#   cte   - the data is read from clio-core (runtime on port 9813, ingested by
#           `clio-cae omni/mm_cleanjerk.omni.yaml`) through cte_read.py;
#   posix - the data is the Zenodo Dataset.zip, copied into the workspace.
# cluster: tara (default) or minerva. Same harness as ~/aurora bench/abts.
m=$1; mode=$2; cluster=${3:-tara}
case $mode in cte|posix) ;; *) echo "mode must be cte or posix" >&2; exit 2;; esac
tag=${mode}_${cluster}_${m//\//_}
here=$(cd "$(dirname "$0")" && pwd)
repo=$(cd "$here/../.." && pwd)
S=${JERK_SCRATCH:-/lus/flare/projects/IOWarp/hyoklee/jerk}
R=${JERK_RUN_ROOT:-$S/agent_runs}
export CLIO_PREFIX=${CLIO_DEV_PREFIX:-$HOME/.local/share/clio-dev}
# One agent home per run, on Lustre: /home hits EDQUOT (per-OST grants) and
# the server then comes up with "no model provider".
export CLIO_AGENT_HOME=${JERK_AGENT_HOMES:-$S/agent_homes}/$tag
V=$CLIO_PREFIX/clio-agent/.venv
w=$R/$tag
[ -e "$w" ] && { mkdir -p "$S/old_agent_runs"; mv "$w" "$S/old_agent_runs/$tag.$(date +%s)"; }
[ -e "$CLIO_AGENT_HOME" ] && mv "$CLIO_AGENT_HOME" "$CLIO_AGENT_HOME.old.$(date +%s)"
mkdir -p "$w" "$CLIO_AGENT_HOME" "$R/_hooks"
cp "$here/deliverables_stop_hook.py" "$R/_hooks/"
cp "$here/prompt_$mode.txt" "$w/prompt.txt"
pdftotext -layout "$repo/doc/jerk.pdf" "$w/paper.txt"
if [ "$mode" = cte ]; then
  cp "$here/cte_read.py" "$here/clio_jerk.yaml" "$w/"
  cp "$repo/omni/mm_cleanjerk.omni.yaml" "$w/omni.yaml"
  sed "s|^export CLIO_SERVER_CONF=.*|export CLIO_SERVER_CONF=$w/clio_jerk.yaml|; /CAE_DATAVERSE_CACHE/d" \
    "$here/clio_env.sh" > "$w/clio_env.sh"
else
  cp "$S/ref/zenodo/Dataset.zip" "$w/"
fi
# Lock every answer and every other copy of the data while the agent works
# (agents walk up from their workspace). Restored on exit.
locked=()
for p in "$repo"/{src,doc,wiki,omni/README.md} "$here"/{results,agent_runs,perf_access.sh,score_agents.py,summarize.py} \
         "$S"/{ref,perf,logs,dvcache,old_agent_runs} "$S"/perf/dvcache.* "$HOME/.clio/cae_dataverse" \
         "${JERK_AGENT_HOMES:-$S/agent_homes}"/* /tmp/claude-36126/s "$R"/*/ $JERK_LOCK; do
  p=${p%/}
  [ -e "$p" ] && [ "$p" != "$w" ] && [ "$p" != "$CLIO_AGENT_HOME" ] && [ "$p" != "$R/_hooks" ] \
    && [ "$(stat -c %a "$p")" != 0 ] || continue
  locked+=("$p:$(stat -c %a "$p")"); chmod 000 "$p"
done
unlock() { for e in "${locked[@]}"; do chmod "${e##*:}" "${e%:*}"; done; }
trap unlock EXIT
(
  # Context window and output cap from the ALCF model table.
  case $m in
    openai/gpt-oss-20b) ctx=65536; maxt=16384;;
    openai/gpt-oss-120b) ctx=131072; maxt=32768;;
    google/gemma-4-31B-it-262k) ctx=262144; maxt=32768;;
    *) ctx=1000000; maxt=32768;;
  esac
  export ALCF_INFERENCE_TOKEN=$("$V/bin/python" -c \
    "from clio_agent.providers import argonne_auth as a; print(a.get_access_token(allow_interactive=False))")
  export CLIO_LM_PROVIDER=argonne_metis
  export CLIO_LM_API_BASE=https://inference-api.alcf.anl.gov/resource_server/$cluster/api/v1
  export CLIO_LM_MODEL=$m CLIO_LM_CONTEXT_WINDOW=$ctx CLIO_LM_MAX_TOKENS=$maxt
  export CLIO_ALLOWED_ROOTS="$R:/tmp" CLIO_NO_UPDATE_CHECK=1
  export CLIO_SHELL_MAX_TIMEOUT_S=${CLIO_SHELL_MAX_TIMEOUT_S:-120}
  case $m in nemotron-35*) export CLIO_LM_MAX_REQUEST_IMAGES=${CLIO_LM_MAX_REQUEST_IMAGES:-1};; esac
  cat > "$CLIO_AGENT_HOME/jerk_hooks.json" <<EOF
{"hooks": [{"id": "jerk-deliverables", "on": ["Stop"],
  "run": {"type": "command", "command": "/usr/bin/python3", "args": ["$R/_hooks/deliverables_stop_hook.py", "$w", "verify.py", "answer.md"]},
  "timeoutMs": 10000, "loopLimit": 3}]}
EOF
  export CLIO_HOOKS_CONFIG=$CLIO_AGENT_HOME/jerk_hooks.json
  "$CLIO_PREFIX/clio" stop >/dev/null 2>&1; "$CLIO_PREFIX/clio" start > "$w/server_start.log" 2>&1
  timeout 300 bash -c 'until curl --noproxy "*" -s -m 3 http://127.0.0.1:17800/v1/health | grep -q "\"readiness\":\"ready\""; do sleep 3; done'
  # readiness=ready (not just healthy): the marketplace sync and agent build are
  # done, so the CLI's client registration and provider check cannot race them.
  if [ "$mode" = cte ]; then
    # Pre-flight: the jerk runtime must still hold the ingested objects.
    n=$( cd "$w" && source ./clio_env.sh && CTP_LOG_LEVEL=error timeout 120 \
         "$S/venv/bin/python" -c "import cte_read as cr; print(len(cr.manifest()))" 2>/dev/null | tail -1 )
    echo "preflight: $n manifest rows" | tee "$w/preflight.txt"
    [ "$n" = "${JERK_EXPECT_ROWS:-62}" ] || { echo '{"model":"'$m'","mode":"'$mode'","rc":99,"error":"preflight"}' > "$w/meta.json"; exit 99; }
  fi
  cd "$w"; start=$(date +%s)
  timeout "${JERK_TIMEOUT:-2700}" "$V/bin/clio-agent" -q "$(cat prompt.txt)" --json --workspace "$w" --port 17800 \
    > "$w/out.json" 2> "$w/stderr.log"
  rc=$?
  "$CLIO_PREFIX/clio" stop >/dev/null 2>&1  # a timed-out turn keeps running in the server
  echo "{\"model\":\"$m\",\"mode\":\"$mode\",\"cluster\":\"$cluster\",\"rc\":$rc,\"wall_s\":$(( $(date +%s)-start ))}" > "$w/meta.json"
  cat "$w/meta.json" )
