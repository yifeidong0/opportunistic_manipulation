"""Development suite of Phase 2.9: the Phase 2.8 list (training objects at reserve starts, development objects) for any planner and models.  python scripts/v2/dev29.py <name> <policy> '<planner json>' [--checkpoint X] [--pom Y] [--extra 'env A=b'] [--goals yaw90 yaw180 reorient]. Writes jobs/p29_dev_<name>.txt; results in results/oplay29/dev/<name>."""
import argparse, json
ap = argparse.ArgumentParser(); ap.add_argument("name"); ap.add_argument("policy"); ap.add_argument("planner"); ap.add_argument("--checkpoint"); ap.add_argument("--pom"); ap.add_argument("--goals", nargs="+", default=["yaw90", "yaw180", "reorient"]); ap.add_argument("--module", default="opportunistic_play.planning.eval28"); ap.add_argument("--mem", default="3G"); a = ap.parse_args()
SP = "docs/cross_object_2_8b/SPLIT_V3.json"; S = json.load(open(SP)); A = json.load(open("docs/cross_object_2_8b/SPLIT_V2.json")); T = S["tools"]
C = [(o, T[i % 8], 20 + i % 6, "train") for i, o in enumerate(A["train"])] + [(o, T[(i + 3) % 8], 20 + (i + 3) % 6, "train") for i, o in enumerate(A["train"])] + [(o, T[j], 20 + j // 2, "exposed") for o in A["dev_exposed"] for j in (0, 2, 4, 6)]
C = [c for c in C if c[0] in S["train"] + S["dev_exposed"]]; L = []
for n, (o, t, k, g) in enumerate(C):
    e = t.split(":")[1]; x = f" --checkpoint {a.checkpoint}" if a.checkpoint else ""; x += f" --pom {a.pom}" if a.pom else ""
    L.append(f"p29d_{a.name}_{n:03d} {a.mem} -- env OPLAY_SPLIT={SP} python -m {a.module} --asset {o} --tool {t} --policy {a.policy} --starts {k} --goals {' '.join(a.goals)} --planner-json '{a.planner}' --out results/oplay29/dev/{a.name}/{g}/{o}/{e} --video-every 0{x}")
open(f"jobs/p29_dev_{a.name}.txt", "w").write("\n".join(L) + "\n"); print(len(L), "cells")
