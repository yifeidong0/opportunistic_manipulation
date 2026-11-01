"""Second dev suite: every training object with two tools by a fixed rotation over the eight tools, start index 2, all three goals: 30 cells, 90 trials. Starts 0 and 1 stay reserved for the final evaluation, OOD objects are never used.
Representative of the final set, which the first dev suite was not.  python scripts/p28_dev2.py <name> '<planner json>' [--checkpoint X] [--pom Y] [--starts 2]"""
import argparse, json
ap = argparse.ArgumentParser(); ap.add_argument("name"); ap.add_argument("planner"); ap.add_argument("--checkpoint", default="results/oplay28/wm/s1"); ap.add_argument("--pom", default="results/oplay28/pom/f1"); ap.add_argument("--starts", nargs="+", default=["2"]); ap.add_argument("--policy", default="pom"); ap.add_argument("--mem", default="3G"); ap.add_argument("--objects", nargs="+"); ap.add_argument("--goals", nargs="+"); a = ap.parse_args()
S = json.load(open("docs/cross_object_2_8/SPLIT.json")); L = [f"# dev2 {a.name}: {a.planner}"]; T = S["tools"]
for i, o in enumerate(sorted(S["train"])):
    if a.objects and o not in a.objects:
        continue
    for t in (T[i % 8], T[(i + 3) % 8]):
        e = t.split(":")[1]; L.append(f"p28_fi_d2_{a.name}_{o}_{e} {a.mem} -- python -m opportunistic_play.planning.eval28 --asset {o} --tool {t} --policy {a.policy} --starts {' '.join(a.starts)}{' --goals ' + ' '.join(a.goals) if a.goals else ''} --planner-json '{a.planner}' --out results/oplay28/dev2/{a.name}/{o}/{e} --video-every 0 --checkpoint {a.checkpoint} --pom {a.pom}")
open(f"jobs/p28_dev2_{a.name}.txt", "w").write("\n".join(L) + "\n"); print(len(L) - 1, "cells")
