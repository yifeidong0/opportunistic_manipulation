"""Large one-goal suite on training objects, for tests with enough trials to see a 5-point change: every object with every tool, one reserve start, one goal, 200 trials.  python scripts/v2/dev_goal.py <name> <policy> '<planner>' <goal> [--checkpoint X] [--pom Y]"""
import argparse, json
ap = argparse.ArgumentParser(); ap.add_argument("name"); ap.add_argument("policy"); ap.add_argument("planner"); ap.add_argument("goal"); ap.add_argument("--checkpoint"); ap.add_argument("--pom"); a = ap.parse_args(); S = json.load(open("docs/cross_object_2_8b/SPLIT_V2.json")); L = []; n = 0
for i, o in enumerate(S["train"]):
    for j, t in enumerate(S["tools"]):
        e = t.split(":")[1]; k = 16 + (i + j) % 6; c = f"env OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V2.json python -m opportunistic_play.planning.eval28 --asset {o} --tool {t} --policy {a.policy} --starts {k} --goals {a.goal} --planner-json '{a.planner}' --out results/oplay28b/dev/{a.name}/train/{o}/{e} --video-every 0"; c += f" --checkpoint {a.checkpoint}" if a.checkpoint else ""; c += f" --pom {a.pom}" if a.pom else ""; L.append(f"p2b_dv_{a.name}_{n:03d} 3G -- {c}"); n += 1
open(f"jobs/p2b_dev_{a.name}.txt", "w").write("\n".join(L) + "\n"); print(n, "cells")
