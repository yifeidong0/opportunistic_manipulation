"""Summarise online closed-loop policy episodes: python scripts/summarize_online.py results/online_v1"""
import json, sys
from collections import defaultdict
from pathlib import Path

root = Path(sys.argv[1] if len(sys.argv) > 1 else "results/online_v1")
out = {}
for f in sorted(root.glob("*/episodes.jsonl")):
    task = f.parent.name
    E = defaultdict(list)
    for l in f.read_text().splitlines():
        r = json.loads(l)
        E[r["policy"]].append(r)
    T = {}
    for pol, eps in E.items():
        s1 = [bool(e["stages"] and (e["stages"][0]["success"] if task != "edge_lift_seat" else e.get("stage1_success"))) for e in eps]
        full = [e["success"] for e in eps]
        tools = [" → ".join(s.get("tool") or "none" for s in e["stages"]) for e in eps]
        T[pol] = dict(n=len(eps), stage1=sum(s1) / len(eps), full=sum(full) / len(eps), tools=tools,
                      seeds=[e["seed"] for e in eps], videos=[e.get("video") for e in eps])
    out[task] = T
    print(f"\n== {task}")
    for pol, t in T.items():
        print(f"  {pol:10s} n={t['n']} stage1={t['stage1']:.2f} full={t['full']:.2f}  {t['tools']}")
(root / "summary.json").write_text(json.dumps(out, indent=1))
