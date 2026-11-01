"""Unattended freeze and final evaluation. Waits for the listed dev queues, picks the best dev run by success then held count (training objects only), writes FROZEN.json, builds the final job files and hands over to the stage driver.
Selection reads dev runs only; sealed results cannot influence it because they do not exist yet.  python scripts/p28_finalize.py --runs a b c --queues q1 q2 --pom results/oplay28/pom/f1"""
import argparse, glob, json, re, shlex, subprocess, sys, time
from pathlib import Path
ap = argparse.ArgumentParser(); ap.add_argument("--runs", nargs="+", required=True); ap.add_argument("--queues", nargs="*", default=[]); ap.add_argument("--pom", default="results/oplay28/pom/f1"); ap.add_argument("--deadline-hours", type=float, default=5.0); ap.add_argument("--wait-max", type=float, default=2400); a = ap.parse_args(); t0 = time.time()
active = lambda q: subprocess.run(["systemctl", "--user", "is-active", f"bdex-{q}"], capture_output=True, text=True).stdout.strip() in ("active", "activating")
while any(active(q) for q in a.queues) and time.time() - t0 < a.wait_max:
    time.sleep(20)


def score(name):
    k = h = n = 0
    for f in glob.glob(f"results/oplay28/dev/{name}/*/*/eval.json"):
        for t in json.load(open(f))["trials"]:
            if not t["invalid_start"]:
                n += 1; k += bool(t["success30"]); h += bool(t["success30"]) and t["th_final_deg"] <= 30
    return k / max(n, 1), h / max(n, 1), n


S = {r: score(r) for r in a.runs}; S = {r: s for r, s in S.items() if s[2] >= 60}; best = max(S, key=lambda r: S[r][:2]); print("dev scores", S, "selected", best, flush=True); line = next(l for l in open(f"jobs/p28_dev_{best}.txt") if not l.startswith("#")); toks = shlex.split(line.split(" -- ", 1)[1]); opt = lambda f: toks[toks.index(f) + 1] if f in toks else None
C = dict(frozen=True, selected_from=S, dev_run=best, policy=opt("--policy"), planner=json.loads(opt("--planner-json")), checkpoint=opt("--checkpoint"), library=opt("--library"), pom=a.pom if opt("--pom") else None, starts=["0"])
Path("docs/cross_object_2_8/FROZEN.json").write_text(json.dumps(C, indent=1)); Path("artifacts/cross-object-2-8/data/config.json").write_text(json.dumps(dict(dev_run=best)))
B = dict(frozen=True, baseline=True, label="Phase 2.7 hybrid, cube library and model", policy="legacy", planner={}, checkpoint="results/oplay25/wm/w40", library="results/oplay28/lib/l40_paths.txt", starts=["0"]); Path("docs/cross_object_2_8/FROZEN_B0.json").write_text(json.dumps(B, indent=1)); stages = []
for name, cfg, start, vid in (("ours_s0", "FROZEN.json", "0", 2), ("b0_s0", "FROZEN_B0.json", "0", 0), ("ours_s1", "FROZEN.json", "1", 0), ("b0_s1", "FROZEN_B0.json", "1", 0)):
    subprocess.check_call([sys.executable, "scripts/p28_eval.py", name, "--config", f"docs/cross_object_2_8/{cfg}", "--set", "all", "--starts", start, "--mem", "5G"] + (["--video-every", str(vid)] if vid else [])); stages.append(dict(name=name, job=f"jobs/p28_final_{name}.txt", parallel=4, prefix="p28_fi", min_free_gb=7))
Path("docs/cross_object_2_8/AUTORUN.json").write_text(json.dumps(stages, indent=1)); subprocess.run(["git", "add", "docs/cross_object_2_8", "jobs"]); subprocess.run(["git", "commit", "-qm", "phase 2.8: configuration frozen from dev runs\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"])
sys.exit(subprocess.call([sys.executable, "scripts/p28_autorun.py", "--stages", "docs/cross_object_2_8/AUTORUN.json", "--deadline-hours", str(a.deadline_hours)]))
