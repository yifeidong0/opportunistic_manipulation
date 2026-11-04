"""Held-out world-model prediction pool (frozen before the 2.10b world model is trained; never a training root): uniform goal-free play
(arm A, seed 77, 2,000 simulated ticks per dataset) in 12 groups = object ID/OOD x held tool ID/OOD x fixture none/ID/OOD (official in-domain
recipes = val set, OOD = ood set), 3 object-tool pairs per group drawn by a seeded rule. ID objects/tools: training targets/tools (fresh rollouts).
  python scripts/v210b/jobs_wmtest210b.py --snap s6 -> jobs/p210b_wmtest.txt ; data: results/oplay210b/wmtest/<group>/<object>/<tool>/ds"""
import argparse, json
from itertools import product
from pathlib import Path
import numpy as np
SP = json.load(open("docs/cross_effector_wm_2_11/SPLITS_210B.json")); ap = argparse.ArgumentParser(); ap.add_argument("--snap", required=True); a = ap.parse_args()
E = f"env PYTHONPATH=results/oplay210b/snap/{a.snap}/src OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json"; rng = np.random.default_rng(7710); L = []
for os_, ts, fs in product(("id", "ood"), ("id", "ood"), ("none", "id", "ood")):
    objs = SP["targets"]["train" if os_ == "id" else "test"]; tools = SP["tools"]["train" if ts == "id" else "test"]; g = f"o{os_}_t{ts}_f{fs}"
    for k in range(3):
        o = objs[int(rng.integers(len(objs)))]; t = tools[int(rng.integers(len(tools)))]; out = f"results/oplay210b/wmtest/{g}/{o}/{t.split(':')[1]}/ds"
        f = Path(out) / "index.json"
        if f.exists() and json.loads(f.read_text())["ticks"] >= 2000:
            continue
        L.append(f"p210b_wmt_{g}_{k} 3G -- {E} python -m opportunistic_play.play.play210b --asset {o} --tool {t} --arm A --budget 2000 --seed 77 --fixtures {fs} --eval-pool --out {out}")
Path("jobs/p210b_wmtest.txt").write_text("".join(x + "\n" for x in L)); Path("jobs/p210b_wmtest.txt.done").unlink(missing_ok=True); print(len(L), "jobs")
