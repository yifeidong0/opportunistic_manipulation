#!/usr/bin/env bash
# Planner-at-work videos for ours and base29 on one counted official trial, after the official run. Rule (fixed 02:35, before the trial pool was
# complete): the first trial id, sorted, among triple-OOD cells (unseen object, tool and fixture layout) where ours succeeded and base29 failed; if none,
# the first where ours succeeded. Both controllers are re-run with --record from the frozen snapshot; a video is made only if the re-run reproduces
# the counted outcome and action count (else the next trial by the same rule).
cd "$(dirname "$0")/../.."; source $HOME/miniconda3/etc/profile.d/conda.sh; conda activate opman; export OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json
until [ $(ls results/oplay210/eval/ours/official | wc -l) -ge 1440 ] && [ $(ls results/oplay210/eval/base29/official | wc -l) -ge 1440 ]; do sleep 120; done
python - <<'PY'
import json, subprocess, sys
from pathlib import Path
sys.path.insert(0, "scripts/v210")
from summary import load
M = json.loads(Path("docs/cross_effector_wm_2_10/MANIFEST_official.json").read_text()); cell = {t["id"]: c for c in M["cells"].values() for t in c["trials"]}
A = load("results/oplay210/eval", "ours", "official"); B = load("results/oplay210/eval", "base29", "official")
tri = lambda i: cell[i]["target"] == "test" and cell[i]["tool"] == "test" and cell[i]["fixtures"] == "ood"
pool = sorted(i for i in A if i in B and tri(i) and A[i]["success"] and not B[i]["success"]) + sorted(i for i in A if A[i]["success"] and not A[i]["invalid_start"])
env = dict(__import__("os").environ, PYTHONPATH="results/oplay210/snap/frozen/src")
for i in pool[:6]:
    ok = True
    for c, R in (("ours", A), ("base29", B)):
        out = Path(f"results/oplay210/clips/mpc/{c}"); f = out / f"{i}.json"
        if not f.exists():
            subprocess.run([sys.executable, "-m", "opportunistic_play.bench210.eval210", "--manifest", "docs/cross_effector_wm_2_10/MANIFEST_official.json", "--ctrl", c, "--record", "--out", str(out), "--ids", i], env=env, check=True)
        r = json.loads(f.read_text()); ok = ok and r["success"] == R[i]["success"] and r["n_actions"] == R[i]["n_actions"]
        print(i, c, "reproduced" if (r["success"] == R[i]["success"] and r["n_actions"] == R[i]["n_actions"]) else f"NOT reproduced ({r['success']}/{r['n_actions']} vs {R[i]['success']}/{R[i]['n_actions']})", flush=True)
    if ok:
        for c in ("ours", "base29"):
            subprocess.run([sys.executable, "scripts/v210/render_mpc210.py", "--rec", f"results/oplay210/clips/mpc/{c}/{i}.json", "--manifest", "official", "--out", f"results/oplay210/clips/mpc/{c}_rec.mp4", "--title", ("Planner at work: ours (frozen Phase 2.10)" if c == "ours" else "Planner at work: baseline (Phase 2.9 + goal interface)") + f", official trial {i}"], env=env, check=True)
        Path("results/oplay210/clips/mpc/selection.json").write_text(json.dumps(dict(trial=i, rule="first triple-OOD trial ours solved and base29 did not; re-runs reproduced both counted outcomes and action counts")))
        break
PY
