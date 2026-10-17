"""Offline policy comparison on sweep rows (H1/H2/H3 first pass).

  python scripts/eval_policies.py results/bench_v1   -> results/bench_v1/policies.json

Splits: learned scorer trained leave-one-seed-out within a task (unseen scenes), and leave-one-tool-out (the tested
tool's rows never seen in training: unseen geometry). Full-task success uses stage 2 groups from the reference
stage-1 state of the same seed (EdgeLiftAndSeat: one continuous contact covers both stages).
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

root = Path(sys.argv[1] if len(sys.argv) > 1 else "results/bench_v1")
POL = ["random", "semantic", "geometry_generic_grasp", "physical", "learned_seed", "learned_lcb_seed", "learned_tool", "single_best_tool",
       "bare_gripper", "oracle"]
TASKS = ["slot_extract_align", "recessed_dial_slide", "edge_lift_seat"]
out = {}
for task in TASKS:
    rows = load_rows(root, task)
    if not rows:
        continue
    stages = (1, 2) if task not in ONE_PASS else (1, 2)
    # unit = (seed, stage, options); for edge_lift_seat both stages come from the stage-1 rows
    units = defaultdict(list)
    for r in rows:
        if task in ONE_PASS:
            for k in (1, 2):
                rr = dict(r)
                rr["_stage"] = k
                units[(r["seed"], k)].append(rr)
        else:
            rr = dict(r)
            rr["_stage"] = r["stage"]
            units[(r["seed"], r["stage"])].append(rr)
    for (s, k), opts in units.items():
        for r in opts:
            r["_ok"] = ok(r, k)
    seeds = sorted({s for s, _ in units})
    all_tools = sorted(set(TOOLS) & ({r["tool"] for r in rows} | {t for t in TOOLS if not t.endswith("_mid") and
                                                                   t not in ("hook_cranked", "spatula_xwide", "rod_long",
                                                                             "paddle_thin", "offset_pick_wide")}))
    # single best tool from other seeds (leave-one-seed-out)
    res = defaultdict(lambda: defaultdict(list))
    rng = np.random.default_rng(0)
    for (s, k), opts in sorted(units.items()):
        train = [r for (s2, k2), o in units.items() if s2 != s for r in o]
        # learned (unseen scene)
        X = np.stack([feature_vector(r) for r in train]) if train else None
        y = np.array([r["_ok"] for r in train], float) if train else None
        model_seed = train_scorer(X, y, seed=s) if train and 0 < y.mean() < 1 else (lambda Z: np.zeros(len(Z)))
        # single best tool = the tool with the best full-task rate on the other seeds (stage-1 rate x stage-2 rate)
        tool_rate = defaultdict(lambda: defaultdict(list))
        for r in train:
            tool_rate[r["tool"]][r["_stage"]].append(r["_ok"])
        best_tool = max(tool_rate, key=lambda t: np.prod([np.mean(tool_rate[t][q]) if tool_rate[t][q] else 0.0
                                                          for q in (1, 2)])) if tool_rate else None
        for pol in POL:
            for kk in (1, 3):
                if pol == "random":
                    v = np.mean([success_at(ranked("random", task, k, opts, all_tools, rng=rng), kk) for _ in range(50)])
                elif pol == "learned_seed":
                    v = success_at(ranked("learned", task, k, opts, all_tools, model=model_seed), kk)
                elif pol == "learned_lcb_seed":
                    v = success_at(ranked("learned_lcb", task, k, opts, all_tools, model=model_seed), kk)
                elif pol == "learned_tool":
                    # each candidate is scored by a model trained without any rows of its own tool (unseen geometry)
                    if "lt" not in locals() or lt[0] != (s, k):
                        models, p = {}, []
                        for r in opts:
                            if r["tool"] not in models:
                                tr = [q for q in train if q["tool"] != r["tool"]]
                                yy = np.array([q["_ok"] for q in tr], float)
                                models[r["tool"]] = (train_scorer(np.stack([feature_vector(q) for q in tr]), yy, seed=s,
                                                                  members=3, epochs=200)
                                                     if tr and 0 < yy.mean() < 1 else (lambda Z: np.zeros(len(Z))))
                            p.append(float(models[r["tool"]](feature_vector(r)[None])[0]))
                        lt = ((s, k), [opts[i] for i in np.argsort(-np.asarray(p))])
                    v = success_at(lt[1], kk)
                else:
                    v = success_at(ranked(pol, task, k, opts, all_tools, best_tool=best_tool), kk)
                res[(pol, k, kk)]["v"].append(v)
                res[(pol, k, kk)]["seed"].append(s)
    T = {}
    for (pol, k, kk), d in res.items():
        T.setdefault(pol, {})[f"stage{k}@{kk}"] = float(np.mean(d["v"]))
        T[pol][f"_seeds_stage{k}@{kk}"] = dict(zip(d["seed"], d["v"]))
    # full task (stage1 then stage2, same seed)
    for pol in T:
        for kk in (1, 3):
            s1 = T[pol].get(f"_seeds_stage1@{kk}", {})
            s2 = T[pol].get(f"_seeds_stage2@{kk}", {})
            T[pol][f"full@{kk}"] = float(np.mean([s1[s] * s2.get(s, 0.0) for s in s1])) if s1 else None
    out[task] = dict(seeds=seeds, n_rows=len(rows), policies=T)
    print(f"\n== {task} ({len(seeds)} seeds, {len(rows)} executed options)")
    print(f"{'policy':24s} " + " ".join(f"{c:>10s}" for c in ("st1@1", "st2@1", "full@1", "st1@3", "st2@3", "full@3")))
    for pol in POL:
        if pol in T:
            t = T[pol]
            print(f"{pol:24s} " + " ".join(f"{t.get(c, float('nan')):10.2f}" for c in
                                            ("stage1@1", "stage2@1", "full@1", "stage1@3", "stage2@3", "full@3")))
(root / "policies.json").write_text(json.dumps(out, indent=1, default=float))
