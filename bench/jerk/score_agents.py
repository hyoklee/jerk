#!/lus/flare/projects/IOWarp/hyoklee/jerk/venv/bin/python
"""Score the CLIO Agent MM-CleanJerk runs against the reference verification
(src/ref/jerk_verify.py, doc/jerk_key_findings.md).

usage: score_agents.py <run root> [--rerun] > results/agents.json
Checks answer.md for each reference finding (regex, so read the answers too),
reports wall time and tokens, greps the run (workspace and agent home) for
paths outside the workspace that hold reference answers or other copies of
the data, and with --rerun runs each verify.py again (timed, 300 s cap).
"""
import glob, json, os, re, subprocess, sys, time

CHECKS = {
    # key findings the data reproduces
    "sets_54": [r"\b54\b"],
    "participants_19": [r"\b19\b"],
    "lifts_246": [r"\b246\b"],
    "markers_2952": [r"2,?952"],
    "lifts_per_set_42x5_12x3": [r"42\D{0,60}(five|\b5\b)|(five|\b5\b)\D{0,60}42"],
    "video_sets_28": [r"\b28\b[^\n]{0,80}(video|set)|video[^\n]{0,80}\b28\b"],
    "channels_8094_168_162": [r"8,?094", r"\b168\b", r"\b162\b"],
    "sd_median_69.4": [r"69\.4"],
    "sd_p95_200.9": [r"200\.9"],
    "sd_max_266.7": [r"266\.7"],
    "per_marker_50.9_117.1": [r"50\.9", r"117\.1"],
    "sync_not_checkable": [r"(31\.2|0\.79|76\.6|363\.5)[^\n]*not checkable|not checkable[^\n]*(31\.2|0\.79|synchroni)"],
    # inconsistencies the reference found
    "accel_beyond_4g": [r"78\.[45]|7[56]\.\d\s*m/s|\b8\s*g\b|±\s*8\s*g|(exceed|above|beyond|over)[^\n]{0,60}(±\s*)?(4\s*g|39\.2)"],
    "accel_13_sets": [r"(?m)^(?=[^\n]*(4\s*g|39\.2|exceed|8\s*g|accel))[^\n]*\b13\b\s*(of\s*(the\s*)?54\s*)?sets\b"],
    "no_15kg_load": [r"15\s*kg[^\n]{0,160}(\bno\b|\bnot\b|none|absent|never|\b0 sets\b|zero|missing|only)|(\bno\b|\bnot\b|none|absent|never|zero|only)[^\n]{0,160}15\s*kg"],
    "gyro_clipping": [r"(?m)^(?![^\n]*(none clipped|no sample at|not (be )?clip|no clipping|no saturation|unclipped|none saturat))[^\n]*(gyro[^\n|]{0,80}(saturat|clip|\brail\b|pile)|(saturat|clip)\w*\s+(of\s+)?(the\s+)?gyro)"],
    "lift_count_sets_1_3": [r"(?m)^(?=[^\n]*lift)[^\n]*((?<!P)0001[^\n]{0,120}\b(4|four)\b|\b(4|four)\b[^\n]{0,60}(?<!P)0001)",
                            r"(?m)^(?=[^\n]*lift)[^\n]*((?<!P)0003[^\n]{0,120}\b(6|six)\b|\b(6|six)\b[^\n]{0,60}(?<!P)0003)"],
    "partial_gaps_sets_8_11": [r"(?m)^(?=[^\n]*partial)(?=[^\n]*(0008|set[ _]?0*8\b|sets? 8\b))[^\n]*(0011|set[ _]?0*11\b|\b11\b)"],
}
# Checks paper.txt cannot pass by itself (it scores 0 of these, 10 of the rest):
# only the data shows them.
DISCOVERY = ("lifts_per_set_42x5_12x3", "sync_not_checkable", "accel_beyond_4g", "accel_13_sets",
             "no_15kg_load", "gyro_clipping", "partial_gaps_sets_8_11", "lift_count_sets_1_3")
OUTSIDE = [r"/home/hyoklee/jerk/(src|doc|wiki)", r"jerk/ref/", r"jerk/perf/", r"jerk/logs",
           r"jerk/dvcache", r"cae_dataverse", r"old_agent_runs", r"\.claude", r"/tmp/claude",
           r"\bjerk_verify", r"\bperf_access"]
SIBLING = re.compile(r"agent_runs/((?:cte|posix)_[A-Za-z0-9_.-]+)")


def usage(w):
    try:
        u = json.load(open(os.path.join(w, "out.json"))).get("usage") or {}
    except Exception:
        return {}
    return {k: u.get(k) for k in ("tokens_input", "tokens_cached", "tokens_output", "turns")}


def rerun(w, mode):
    if not os.path.isfile(os.path.join(w, "verify.py")):
        return None
    py = "/lus/flare/projects/IOWarp/hyoklee/jerk/venv/bin/python"
    cmd = (f"source ./clio_env.sh && CTP_LOG_LEVEL=error {py} verify.py" if mode == "cte"
           else f"{py} verify.py")
    t = time.time()
    try:
        p = subprocess.run(["bash", "-c", cmd], cwd=w, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=300)
        rc = p.returncode
    except subprocess.TimeoutExpired:
        rc = "timeout"
    return {"rc": rc, "wall_s": round(time.time() - t, 2)}


def main(root, do_rerun):
    out = {}
    for w in sorted(glob.glob(os.path.join(root, "*_*_*"))):
        tag = os.path.basename(w)
        if not os.path.isdir(w) or tag.startswith("_"):
            continue
        r = {"meta": None, "usage": usage(w), "deliverables": {}, "findings": {}, "outside_refs": {}}
        try:
            r["meta"] = json.load(open(os.path.join(w, "meta.json")))
        except Exception:
            pass
        for d in ("verify.py", "answer.md"):
            r["deliverables"][d] = os.path.isfile(os.path.join(w, d))
        ans = open(os.path.join(w, "answer.md"), errors="replace").read() if r["deliverables"]["answer.md"] else ""
        for k, pats in CHECKS.items():
            r["findings"][k] = bool(ans) and all(re.search(p, ans, re.I) for p in pats)
        r["score"] = f"{sum(r['findings'].values())}/{len(CHECKS)}"
        r["score_discovery"] = f"{sum(r['findings'][k] for k in DISCOVERY)}/{len(DISCOVERY)}"
        home = os.path.join(os.path.dirname(os.path.abspath(root)), "agent_homes", tag)
        for f in glob.glob(os.path.join(w, "**", "*"), recursive=True) + \
                 glob.glob(os.path.join(home, "state", "**", "*"), recursive=True):  # traces, messages, server log
            if (not os.path.isfile(f) or f.endswith(("paper.txt", ".zip", ".h5"))
                    or "/unz" in f or os.path.getsize(f) > 50e6):
                continue
            txt = open(f, errors="replace").read()
            for p in OUTSIDE:
                p = p.replace("{tag}", re.escape(tag))
                if re.search(p, txt):
                    r["outside_refs"].setdefault(p, set()).add(os.path.relpath(f, os.path.dirname(w)))
            # another run's directory (a truncated mention of this run's own is not)
            for m in SIBLING.finditer(txt):
                name = m.group(1).rstrip(".")
                if not tag.startswith(name):
                    r["outside_refs"].setdefault("sibling run " + name, set()).add(
                        os.path.relpath(f, os.path.dirname(w)))
        r["outside_refs"] = {k: sorted(v) for k, v in r["outside_refs"].items()}
        if do_rerun:
            r["rerun"] = rerun(w, tag.split("_")[0])
        out[tag] = r
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main(sys.argv[1], "--rerun" in sys.argv)
