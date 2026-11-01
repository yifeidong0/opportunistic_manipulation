"""Geometry augmentation: training objects stretched along their body axes by a seeded factor in 0.75-1.3 per axis, two variants each, four tools each, played like any object. New shapes for the world model at no risk to the split: only training geometry is transformed.  python scripts/v2/make_play_var.py v 4000 63"""
import json, random, sys
import numpy as np
n, ticks, seed = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); S = json.load(open("docs/cross_object_2_8b/SPLIT_V2.json")); rng = np.random.default_rng(seed); L = [f"# v2 geometry augmentation {n}"]; J = []
for i, o in enumerate(S["train"]):
    e = np.array(S["objects"][o]["extents"])
    for v in (1, 2):
        sc = rng.uniform(0.75, 1.3, 3)
        while e.max() * sc.max() > 0.26:
            sc = rng.uniform(0.75, 1.2, 3)
        tag = ",".join(f"{x:.2f}" for x in sc)
        for j in range(4):
            t = S["tools"][(i + 2 * j + v) % 8]; J.append((o, v, tag, t))
random.Random(seed).shuffle(J)
for k, (o, v, tag, t) in enumerate(J):
    L.append(f"p2b_pl_{n}_{k:03d} 3G -- env OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V2.json python -m opportunistic_play.cli collect --config src/opportunistic_play/configs/phase28_play3.yaml --effector {t} --fixture step --teacher none --seed {seed * 1000 + k} --steps {ticks} --out results/oplay28b/play/{n}/{o}__v{v}/{t.split(':')[1]}/ds --wm-refit-every 0 --object split:{o}@{tag}")
open(f"jobs/p2b_play_{n}.txt", "w").write("\n".join(L) + "\n"); print(len(J), "pairs")
