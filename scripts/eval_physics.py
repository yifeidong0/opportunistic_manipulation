"""Physics-aware grounding evaluation (sprint items 2 and 4) on executed options annotated by annotate_physics.py.

  python scripts/eval_physics.py results/bench_v1 [results/crossover/*] -> <first>/physics_eval.json

1. Does the transmissible contact force predict grasp failures ("tool turned/slipped in the grasp") and stage failure?
   (AUC over executed options; higher capacity should mean fewer grasp failures.)
2. Selection with one try per stage, paired over the same (seed, stage[, variant]) groups, 95 % bootstrap CIs:
     geometry   : contact-fit score only
     rule       : the earlier hand-written physical rule (score_physical)
     physics    : lexicographic (margin >= 1, push-alignment bucket, transmissible force)
     learned    : MLP on geometric features (leave-one-group-out)
     learned+phys: same MLP with the physics features added
"""

import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from bdex.envs.tasks import ONE_PASS  # noqa: E402
from bdex.eval.policies import feature_vector, score_geometry, score_physical, train_scorer  # noqa: E402

PHYS = ["phys_cap_log", "phys_margin"]


def fv(r, with_phys):
    v = feature_vector(r)
    if with_phys:
        f = r["features"]
        v = np.concatenate([v, [f.get("phys_cap_log", 0.0), np.log10(max(f.get("phys_margin", 1e-6), 1e-6)),
                                min(f.get("push_margin", 10.0), 10.0)]])
    return v


def grasp_fail(r):
    return r.get("grasp_rot_drift_deg", 0) > 5 or r.get("grasp_drift_m", 0) > 0.01


def auc(score, label):
    s, y = np.asarray(score, float), np.asarray(label, bool)
    if y.all() or (~y).all():
        return None
    pos, neg = s[y], s[~y]
    return float((pos[:, None] > neg[None, :]).mean() + 0.5 * (pos[:, None] == neg[None, :]).mean())


def score_phys(r):            # identical to policies.ranked("physics")
    f = r["features"]
    return (float(f.get("phys_margin", 0) >= 1.0) + float(f.get("push_margin", 10.0) >= 2.0)
            + float(f.get("ins_margin", 10.0) >= 1.0),
            round(f.get("align", 0), 1), min(f.get("push_margin", 10.0), 6.0),
            float(np.log10(max(f.get("phys_margin", 1e-6), 1e-6))),
            -abs(f.get("grasp_s", 0)))


def score_phys_noins(r):      # D-20 ranking (before the insertion-precision term, D-23)
    f = r["features"]
    return (float(f.get("phys_margin", 0) >= 1.0) + float(f.get("push_margin", 10.0) >= 2.0),
            round(f.get("align", 0), 1), min(f.get("push_margin", 10.0), 6.0),
            float(np.log10(max(f.get("phys_margin", 1e-6), 1e-6))),
            -abs(f.get("grasp_s", 0)))


def score_grasp_only(r):    # ablation: grasp-side transmission only
    f = r["features"]
    return (float(f.get("phys_margin", 0) >= 1.0), round(f.get("align", 0), 1),
            float(np.log10(max(f.get("phys_margin", 1e-6), 1e-6))), -abs(f.get("grasp_s", 0)))


def score_push_only(r):     # ablation: B-side push stability only
    f = r["features"]
    return (float(f.get("push_margin", 10.0) >= 2.0), round(f.get("align", 0), 1), min(f.get("push_margin", 10.0), 6.0),
            -abs(f.get("grasp_s", 0)))


def boot_ci(x, n=2000, seed=0):
    x = np.asarray(x, float)
    rng = np.random.default_rng(seed)
    m = [x[rng.integers(0, len(x), len(x))].mean() for _ in range(n)]
    return float(x.mean()), float(np.percentile(m, 2.5)), float(np.percentile(m, 97.5))


def load(root):
    rows = []
    for f in sorted(Path(root).glob("*/rows_phys.jsonl")):
        task = f.parent.name
        for l in f.read_text().splitlines():
            if l.strip():
                r = json.loads(l)
                r["_task"] = task
                r["_root"] = str(root)
                rows.append(r)
    return rows


def main():
    roots = [a for a in sys.argv[1:] if not a.startswith("--")] or ["results/bench_v1"]
    rows = [r for root in roots for r in load(root)]
    rows = [r for r in rows if "phys_cap_log" in r["features"]]
    if "--drop-self-colliding" in sys.argv:      # rows executed before D-21 with grasps the planner now rejects
        rows = [r for r in rows if r.get("grasp") != "pencil+34mm"]
    out = {}
    # ---- 1. prediction
    for task in sorted({r["_task"] for r in rows}):
        R = [r for r in rows if r["_task"] == task]
        k_ok = [bool(r["eval"].get(f"stage{2 if r['_task'] in ONE_PASS else r['stage']}")) for r in R]
        cap = [r["features"]["phys_cap_log"] for r in R]
        out.setdefault("prediction", {})[task] = dict(
            n=len(R), auc_cap_vs_no_grasp_failure=auc(cap, [not grasp_fail(r) for r in R]),
            auc_cap_vs_success=auc(cap, k_ok), grasp_fail_rate=float(np.mean([grasp_fail(r) for r in R])))
    # ---- 2. selection
    groups = defaultdict(list)
    for r in rows:
        stages = (1, 2) if r["_task"] in ONE_PASS else (r["stage"],)
        for k in stages:
            rr = dict(r)
            rr["_ok"] = bool(r["eval"].get(f"stage{k}"))
            groups[(r["_root"], r["_task"], r["seed"], k, json.dumps(r.get("override", {}), sort_keys=True))].append(rr)
    no_learn = "--no-learned" in sys.argv
    pols = ["geometry", "rule", "physics", "physics_noins", "grasp_only", "push_only", "oracle", "random"] + ([] if no_learn else ["learned", "learned+phys"])
    res = defaultdict(lambda: defaultdict(list))
    keys = sorted(groups)
    for g in keys:
        opts = groups[g]
        task = g[1]
        train = [r for g2 in keys if g2[1] == task and g2[2] != g[2] for r in groups[g2]]
        for pol in pols:
            if pol == "geometry":
                pick = max(opts, key=score_geometry)
            elif pol == "rule":
                pick = max(opts, key=score_physical)
            elif pol == "physics":
                pick = max(opts, key=score_phys)
            elif pol == "physics_noins":
                pick = max(opts, key=score_phys_noins)
            elif pol == "grasp_only":
                pick = max(opts, key=score_grasp_only)
            elif pol == "push_only":
                pick = max(opts, key=score_push_only)
            elif pol.startswith("learned"):
                wp = pol.endswith("phys")
                y = np.array([r["_ok"] for r in train], float)
                if len(train) < 10 or y.min() == y.max():
                    pick = max(opts, key=score_geometry)
                else:
                    m = train_scorer(np.stack([fv(r, wp) for r in train]), y, seed=g[2], members=3, epochs=200)
                    p = m(np.stack([fv(r, wp) for r in opts]))
                    pick = opts[int(np.argmax(p))]
            elif pol == "oracle":
                pick = max(opts, key=lambda r: r["_ok"])
            else:
                res[(task, pol)]["v"].append(float(np.mean([r["_ok"] for r in opts])))
                continue
            res[(task, pol)]["v"].append(float(pick["_ok"]))
    sel = {}
    for (task, pol), d in res.items():
        sel.setdefault(task, {})[pol] = boot_ci(d["v"])
    # paired difference physics - geometry and learned+phys - learned
    diffs = {}
    for task in sel:
        for a, b in (("physics", "geometry"), ("learned+phys", "learned"), ("physics", "rule"),
                     ("physics", "physics_noins")):
            x = np.array(res[(task, a)]["v"]) - np.array(res[(task, b)]["v"])
            diffs.setdefault(task, {})[f"{a}-{b}"] = boot_ci(x)
    out["selection"] = sel
    out["paired_diff"] = diffs
    out["n_groups"] = {t: sum(1 for g in keys if g[1] == t) for t in sel}
    dest = Path(roots[0]) / (("physics_ablation" if no_learn else "physics_eval")
                             + ("_d21" if "--drop-self-colliding" in sys.argv else "") + ".json")
    dest.write_text(json.dumps(out, indent=1))
    print(json.dumps(out["prediction"], indent=1))
    for t, d in sel.items():
        print(t, out["n_groups"][t], {k: tuple(round(x, 2) for x in v) for k, v in d.items()})
        print("   diffs", {k: tuple(round(x, 2) for x in v) for k, v in diffs[t].items()})


if __name__ == "__main__":
    main()
