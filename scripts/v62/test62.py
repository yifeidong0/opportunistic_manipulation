"""Phase 6.2 frozen test set TEST62 for Tables I-III (docs/cross_effector_wm_6_2/EXECUTION_62.md §1; paper Table I: "72 trials per split").
Five splits, as in the paper: in_domain (training cells of all 19 training objects, new starts and goals), unseen_combination (seen tool and
seen object never paired in training), ood_tool, ood_object, heldout_physics (friction / density region excluded from training). Per split
N_CAND candidate trials in a fixed order (tasks rotating reorient / reposition / repose, cells cycled in a seeded order); mpc61's goal rules
(goal validity, 0 / 1 fixture, no thin-box-upright goals) are applied when a trial runs, and each method is scored on the FIRST 72 trials per
split that have a valid goal (the same trials for every method, since the start, goal and physics are a pure function of cell, task, root).
Roots 940000+ (disjoint from collection, checks and TEST4_61). Written once; never regenerated after a method has been scored on it.
  python scripts/v62/test62.py   -> docs/cross_effector_wm_6_2/TEST62.json"""
import json, random
from pathlib import Path

CELLS = "docs/cross_effector_wm_6_1/CELLS_61.json"; ASSETS = "docs/cross_effector_wm_6_1/ASSETS_61.json"; OUT = Path("docs/cross_effector_wm_6_2/TEST62.json")
TASKS = ("reorient", "reposition", "repose"); N_SCORED = 72; N_CAND = 96; ROOT0 = 940000


def main():
    if OUT.exists():
        raise SystemExit(f"{OUT} exists (frozen); delete it by hand only if no method has been scored on it")
    C = json.loads(Path(CELLS).read_text()); systems = set(json.loads(Path(ASSETS).read_text())["systems"]); rng = random.Random(62)
    train = [dict(cell=k, **{f: v[f] for f in ("tool", "grasp", "system")}) for k, v in sorted(C["cells"].items()) if v.get("active", True)]
    by_obj = {}
    for e in train:
        by_obj.setdefault(e["system"], []).append(e)
    for v in by_obj.values():
        rng.shuffle(v)
    objs = sorted(by_obj); ind = [by_obj[o][i // len(objs) % len(by_obj[o])] for i, o in zip(range(N_CAND), objs * N_CAND)]   # round-robin over the 19 objects
    splits = dict(in_domain=[dict(e, phys="train") for e in ind])
    for s in ("unseen_combination", "ood_tool", "ood_object"):
        pool = [dict(e, phys="train") for e in C["test"][s] if e["system"] in systems]; rng.shuffle(pool); splits[s] = [pool[i % len(pool)] for i in range(N_CAND)]
    pool = [dict(e, phys="heldout") for e in C["test"]["heldout_physics"] if e["system"] in systems]; rng.shuffle(pool); splits["heldout_physics"] = [pool[i % len(pool)] for i in range(N_CAND)]
    trials = []
    for si, (s, L) in enumerate(splits.items()):
        for i, e in enumerate(L):
            trials.append(dict(group=s, suite=s, task=TASKS[i % 3], root=ROOT0 + 1000 * si + i, phys=e["phys"], cell=e["cell"], tool=e["tool"], grasp=e["grasp"], system=e["system"]))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(dict(kind="TEST62", rule=f"score the first {N_SCORED} trials with a valid goal per split, in this order", n_scored=N_SCORED,
                                   groups={s: N_CAND for s in splits}, trials=trials), indent=0))
    print(OUT, {s: len(set(t["cell"] for t in trials if t["suite"] == s)) for s in splits}, len(trials))


if __name__ == "__main__":
    main()
