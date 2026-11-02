"""Play job lists of Phase 2.9. One file per data round, shuffled so a partial round stays balanced over objects and tools; training objects only. Budgets are simulated seconds per object-tool pair.
  python scripts/v2/jobs29_play.py"""
import json, random
SP = "docs/cross_object_2_8b/SPLIT_V3.json"; S = json.load(open(SP)); assert not set(S["train"]) & set(S["test"]) and not set(S["train"]) & set(S["dev_exposed"]); P = [(o, t) for o in S["train"] for t in S["tools"]]
R = [("f1", "single", "active", 240, "{}"), ("c1", "canonical", "active", 300, "{}"), ("f2", "mixed", "active", 360, "{}"), ("u1", "mixed", "uniform", 150, '{"coverage": 1.0, "contact": 1.0, "transition": 1.0}'), ("c2", "canonical", "uniform", 100, '{"coverage": 1.0, "contact": 1.0, "transition": 1.0}')]
for r, (name, sc, sel, sec, mix) in enumerate(R):
    Q = list(P); random.Random(290 + r).shuffle(Q); L = [f"# Phase 2.9 play {name}: scenes {sc}, select {sel}, {sec} s per pair"]
    for i, (o, t) in enumerate(Q):
        L.append(f"p29p_{name}_{i:03d} 3G -- env OPLAY_SPLIT={SP} python -m opportunistic_play.play.play29 --asset {o} --tool {t} --seconds {sec} --seed {2900 + r} --scenes {sc} --select {sel} --reflex 2 --mix '{mix}' --out results/oplay29/play/{name}/{o}/{t.split(':')[1]}/ds")
    open(f"jobs/p29_play_{name}.txt", "w").write("\n".join(L) + "\n"); print(name, len(Q), "pairs", sec * len(Q) / 3600, "core-h")
