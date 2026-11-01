"""Locked evaluation jobs of benchmark v2. Reads the frozen method from docs/cross_object_2_8b/FROZEN_V2.json; refuses to write test jobs without it. One cell = object, tool, start numbers 0 and 1, three goals.
  python scripts/v2/final.py <name> <policy> --split train|test [--planner json --checkpoint X --pom Y --library Z] [--video-every 2]"""
import argparse, json
from pathlib import Path
ap = argparse.ArgumentParser(); ap.add_argument("name"); ap.add_argument("policy"); ap.add_argument("--split", required=True); ap.add_argument("--planner"); ap.add_argument("--checkpoint"); ap.add_argument("--pom"); ap.add_argument("--library"); ap.add_argument("--video-every", type=int, default=2); ap.add_argument("--mem", default="4G"); a = ap.parse_args()
S = json.load(open("docs/cross_object_2_8b/SPLIT_V2.json")); Fz = Path("docs/cross_object_2_8b/FROZEN_V2.json"); assert Fz.exists(), "freeze the method first"; F = json.loads(Fz.read_text()); assert F.get("frozen"), "not frozen"
pl = a.planner or json.dumps(F["planner"]); ck = a.checkpoint or F.get("checkpoint"); pom = a.pom or F.get("pom"); O = S[a.split]; L = [f"# v2 final {a.name} {a.split}: {a.policy} {pl}"]; n = 0
for i, t in enumerate(S["tools"]):
    for o in O:
        e = t.split(":")[1]; c = f"env OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V2.json python -m opportunistic_play.planning.eval28 --asset {o} --tool {t} --policy {a.policy} --starts {2 * i} {2 * i + 1} --planner-json '{pl}' --out results/oplay28b/final/{a.name}/{a.split}/{o}/{e} --video-every {a.video_every}"
        c += f" --checkpoint {ck}" if ck and a.policy != "oracle" else ""; c += f" --pom {pom}" if pom and a.policy in ("pom",) else ""; c += f" --library {a.library}" if a.library else ""; L.append(f"p2b_fi_{a.name}_{a.split}_{n:03d} {a.mem} -- {c}"); n += 1
open(f"jobs/p2b_final_{a.name}_{a.split}.txt", "w").write("\n".join(L) + "\n"); print(n, "cells")
