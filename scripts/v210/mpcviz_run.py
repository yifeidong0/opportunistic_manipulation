import json, subprocess, sys
from pathlib import Path
sys.path.insert(0, "scripts/v210")
from summary import load
M = json.loads(Path("docs/cross_effector_wm_2_10/MANIFEST_official.json").read_text()); cell = {t["id"]: c for c in M["cells"].values() for t in c["trials"]}
A = load("results/oplay210/eval", "ours", "official", light=True); B = load("results/oplay210/eval", "base29", "official", light=True)
tri = lambda i: cell[i]["target"] == "test" and cell[i]["tool"] == "test" and cell[i]["fixtures"] == "ood"
pool = sorted(i for i in A if i in B and tri(i) and A[i]["success"] and not B[i]["success"]) + sorted(i for i in A if A[i]["success"] and not A[i]["invalid_start"])
env = dict(__import__("os").environ, PYTHONPATH="results/oplay210/snap/frozen/src")                      # the recorded re-runs use the frozen controller code
renv = dict(env, PYTHONPATH=__import__("os").environ.get("RENDER_SRC", env["PYTHONPATH"]))             # the renders may use a later snapshot (in-scene goal ring)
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
            subprocess.run([sys.executable, "scripts/v210/render_mpc210.py", "--rec", f"results/oplay210/clips/mpc/{c}/{i}.json", "--manifest", "official", "--out", f"results/oplay210/clips/mpc/{c}_rec.mp4", "--title", ("Planner at work: ours (frozen Phase 2.10)" if c == "ours" else "Planner at work: baseline (Phase 2.9 + goal interface)") + f", official trial {i}"], env=renv, check=True)
        Path("results/oplay210/clips/mpc/selection.json").write_text(json.dumps(dict(trial=i, rule="first triple-OOD trial ours solved and base29 did not; re-runs reproduced both counted outcomes and action counts")))
        break
