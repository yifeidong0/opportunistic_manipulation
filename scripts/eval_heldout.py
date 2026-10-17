"""Unseen-tool generalisation: train the learned scorer on all default-inventory sweep rows (bench_v1) and rank the
options of the held-out-inventory sweeps (bench_heldout); compare with rule-based policies on the same groups.

  python scripts/eval_heldout.py  -> results/bench_heldout/policies.json
"""
import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from bdex.eval.policies import TOOLS, feature_vector, load_rows, ok, ranked, success_at, train_scorer  # noqa: E402
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))  # noqa: E402
from bdex.envs.tasks import ONE_PASS  # noqa: E402

TR, TE = Path("results/bench_v1"), Path("results/bench_heldout")
POL = ["random", "semantic", "geometry_generic_grasp", "physical", "learned", "learned_lcb", "oracle"]
out = {}


def units_of(rows, task):
    U = defaultdict(list)
    for r in rows:
        for k in ((1, 2) if task in ONE_PASS else (r["stage"],)):
            rr = dict(r)
            rr["_stage"] = k
            rr["_ok"] = ok(r, k)
            U[(r["seed"], k)].append(rr)
    return U


for task in ("slot_extract_align", "recessed_dial_slide", "edge_lift_seat"):
    tr, te = load_rows(TR, task), load_rows(TE, task)
    if not tr or not te:
        continue
    Utr, Ute = units_of(tr, task), units_of(te, task)
    train = [r for o in Utr.values() for r in o]
    X = np.stack([feature_vector(r) for r in train])
    y = np.array([r["_ok"] for r in train], float)
    model = train_scorer(X, y, seed=0)
    tools = sorted({r["tool"] for r in te})
    res = defaultdict(list)
    rng = np.random.default_rng(0)
    for (s, k), opts in sorted(Ute.items()):
        for pol in POL:
            for kk in (1, 3):
                if pol == "random":
                    v = np.mean([success_at(ranked("random", task, k, opts, tools, rng=rng), kk) for _ in range(50)])
                elif pol in ("learned", "learned_lcb"):
                    v = success_at(ranked(pol, task, k, opts, tools, model=model), kk)
                else:
                    v = success_at(ranked(pol, task, k, opts, tools), kk)
                res[(pol, k, kk)].append((s, v))
    T = {}
    for (pol, k, kk), sv in res.items():
        T.setdefault(pol, {})[f"stage{k}@{kk}"] = float(np.mean([v for _, v in sv]))
        T[pol][f"_seeds_stage{k}@{kk}"] = dict(sv)
    for pol in T:
        for kk in (1, 3):
            s1, s2 = T[pol].get(f"_seeds_stage1@{kk}", {}), T[pol].get(f"_seeds_stage2@{kk}", {})
            T[pol][f"full@{kk}"] = float(np.mean([s1[s] * s2.get(s, 0.0) for s in s1])) if s1 else None
    out[task] = dict(seeds=sorted({s for s, _ in Ute}), n_rows=len(te), policies=T)
    print(f"\n== {task} (unseen tools, {len(out[task]['seeds'])} seeds)")
    for pol in POL:
        t = T[pol]
        print(f"{pol:24s} " + " ".join(f"{t.get(c, float('nan')):6.2f}" for c in ("stage1@1", "stage2@1", "full@1", "full@3")))
(TE / "policies.json").write_text(json.dumps(out, indent=1, default=float))
