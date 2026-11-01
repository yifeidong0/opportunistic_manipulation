"""Development suite of benchmark v2: every training object with two tools, reserve start, all goals (150 trials), plus the exposed objects with four tools (36 trials). Test objects and final starts are never used.
  python scripts/v2/dev.py <name> <policy> '<planner json>' [--checkpoint X] [--pom Y] [--objects ...] [--mem 3G]"""
import argparse, json
ap = argparse.ArgumentParser(); ap.add_argument("name"); ap.add_argument("policy"); ap.add_argument("planner"); ap.add_argument("--checkpoint"); ap.add_argument("--pom"); ap.add_argument("--objects", nargs="*"); ap.add_argument("--mem", default="3G"); ap.add_argument("--goals", nargs="*"); a = ap.parse_args()
S = json.load(open("docs/cross_object_2_8b/SPLIT_V2.json")); T = S["tools"]; L = [f"# v2 dev {a.name}: {a.policy} {a.planner}"]; n = 0
C = [(o, T[i % 8], 20 + i % 6, "train") for i, o in enumerate(S["train"])] + [(o, T[(i + 3) % 8], 20 + (i + 3) % 6, "train") for i, o in enumerate(S["train"])] + [(o, T[j], 20 + j // 2, "exposed") for o in S["dev_exposed"] for j in (0, 2, 4, 6)]
for o, t, k, g in C:
    assert o not in S["test"]
    if a.objects and o not in a.objects:
        continue
    e = t.split(":")[1]; c = f"env OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V2.json python -m opportunistic_play.planning.eval28 --asset {o} --tool {t} --policy {a.policy} --starts {k}{' --goals ' + ' '.join(a.goals) if a.goals else ''} --planner-json '{a.planner}' --out results/oplay28b/dev/{a.name}/{g}/{o}/{e} --video-every 0"
    c += f" --checkpoint {a.checkpoint}" if a.checkpoint else ""; c += f" --pom {a.pom}" if a.pom else ""; L.append(f"p2b_dv_{a.name}_{n:03d} {a.mem} -- {c}"); n += 1
open(f"jobs/p2b_dev_{a.name}.txt", "w").write("\n".join(L) + "\n"); print(n, "cells")
