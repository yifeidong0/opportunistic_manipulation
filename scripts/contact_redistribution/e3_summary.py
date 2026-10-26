"""E3: turn with the table-top teacher 9625, planned and evaluated at a 320-step horizon, seeds 5-14 (runs *_9625_e3_s*), four arms.
Prints per-arm held-out mean with Wilson intervals, seeds with a planning success, and paired sign tests (teacher vs task, teacher vs goal-only).
  python scripts/contact_redistribution/e3_summary.py"""
import glob, json
from math import comb
from pathlib import Path

import numpy as np

PL = Path("results/contact_redistribution/plans"); ARMS = ["goal_only", "wvm_task_WVM", "wvm_teacher_WVM", "wvm_shuffled_WVM"]


def wilson(k, n, z=1.96):
    p = k / n; d = 1 + z * z / n; c = (p + z * z / (2 * n)) / d; h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (c - h, c + h)


def sign_test(a, b):
    pos = sum(1 for x, y in zip(a, b) if x > y); neg = sum(1 for x, y in zip(a, b) if x < y); m = pos + neg
    return pos, neg, (sum(comb(m, k) for k in range(pos, m + 1)) / 2 ** m if m else 1.0)


def main():
    runs = {}
    for f in sorted(glob.glob(str(PL / "cuboid_01_jaw_wall_9625_e3_s*" / "plans.json"))):
        d = json.loads(Path(f).read_text()); seed = int(Path(f).parent.name.rsplit("_s", 1)[1])
        for m in ARMS:
            r = d["methods"].get(m)
            if r is None:
                continue
            pf = Path(f).parent / f"{m}_{r['best_graph'].replace('+', '_')}.json"; p = json.loads(pf.read_text())["predicted"]
            runs.setdefault(m, {})[seed] = dict(h=r["heldout"]["success_rate"], found=p.get("rollouts_to_first_success") is not None)
    seeds = sorted(set.intersection(*[set(v) for v in runs.values()])) if runs else []
    print("E3 seeds:", seeds)
    out = {}
    for m in ARMS:
        hs = [runs[m][s]["h"] for s in seeds]; out[m] = dict(mean=float(np.mean(hs)), ci=wilson(int(round(np.mean(hs) * 32)), 32), found=sum(runs[m][s]["found"] for s in seeds), per_seed=[round(h, 2) for h in hs])
        print("  %-18s mean %.2f [%.2f, %.2f]  found %d/%d  per seed %s" % (m, out[m]["mean"], *out[m]["ci"], out[m]["found"], len(seeds), out[m]["per_seed"]))
    t = [runs["wvm_teacher_WVM"][s]["h"] for s in seeds]; k = [runs["wvm_task_WVM"][s]["h"] for s in seeds]; g = [runs["goal_only"][s]["h"] for s in seeds]
    for name, b in (("task W+V+M", k), ("goal-only", g)):
        pos, neg, p = sign_test(t, b); print("  teacher vs %s: better on %d, worse on %d, sign p = %.3f" % (name, pos, neg, p))
    Path("results/wvm/e3_summary.json").write_text(json.dumps(dict(seeds=seeds, arms=out), indent=1))


if __name__ == "__main__":
    main()
